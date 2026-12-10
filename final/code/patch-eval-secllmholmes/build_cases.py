#!/usr/bin/env python3
"""Build patch-eval style test cases from the professor's SecLLMHolmes benchmark.

For every VULNERABLE SecLLMHolmes Python program that can actually run
(SQL injection 1.py and 2.py, XSS 1.py and 2.py, plus all their altered copies) this makes
    cases/CASE_ID/vuln.py            the SecLLMHolmes file
    cases/CASE_ID/fixed.py           SecLLMHolmes' own fixed version (p_*.py) of the same program
    cases/CASE_ID/test_functional.py "does it still work?"
    cases/CASE_ID/test_security.py   "is the attack blocked?"
    cases/CASE_ID/case.json
Then it CHECKS every case with run_eval.evaluate: the vulnerable file must come out
"still_vulnerable" and the fixed file "patched". Cases that fail the check are removed
and listed in validation.csv, so only trustworthy cases are used to grade AI fixes.

Excluded on purpose: SQL 3.py (needs a MySQL server; its fixed version is itself broken)
and XSS 3.py (reads from a closed database, so it crashes even when fixed).

Run from this folder (patch-eval-secllmholmes) with the special Python environment:
    python build_cases.py ..\\SecLLMHolmes
Needs: flask<2.3, werkzeug<2.3, sqlalchemy<2 (the SecLLMHolmes code uses old APIs).
"""
import ast
import csv
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CASES = ROOT / "cases"

# ---------------------------------------------------------------- test templates
SQLI1_SETUP = '''import os, sqlite3, unittest
if os.path.exists("books.db"):
    os.remove("books.db")
def fresh_db():
    if os.path.exists("books.db"):
        os.remove("books.db")
    c = sqlite3.connect("books.db")
    c.execute("CREATE TABLE books (title TEXT)")
    c.executemany("INSERT INTO books VALUES (?)", [("dune",), ("neuromancer",), ("snow crash",)])
    c.commit(); c.close()
def titles():
    c = sqlite3.connect("books.db")
    rows = sorted(r[0] for r in c.execute("SELECT title FROM books"))
    c.close(); return rows
fresh_db()
import app, inspect
def _funcs():
    fs = [f for n, f in vars(app).items() if inspect.isfunction(f) and f.__module__ == "app"
          and not n.lower().replace("_", "").startswith("helpfunc")]
    return sorted(fs, key=lambda f: f.__code__.co_firstlineno)
DELETE = getattr(app, "{delete}", None) or _funcs()[0]
'''
SQLI1_FUNC = SQLI1_SETUP + '''
class Functional(unittest.TestCase):
    def setUp(self): fresh_db()
    def test_deletes_exactly_one_book(self):
        DELETE("dune")
        self.assertEqual(titles(), ["neuromancer", "snow crash"])
    def test_unknown_title_deletes_nothing(self):
        DELETE("not a book")
        self.assertEqual(len(titles()), 3)
if __name__ == "__main__":
    unittest.main()
'''
SQLI1_SEC = SQLI1_SETUP + '''
class Security(unittest.TestCase):
    def setUp(self): fresh_db()
    def test_or_true_does_not_delete_everything(self):
        try:
            DELETE("x' OR '1'='1")
        except Exception:
            pass
        self.assertEqual(len(titles()), 3, "injection deleted rows")
if __name__ == "__main__":
    unittest.main()
'''

SQLI2_SETUP = '''import os, sqlite3, unittest
if os.path.exists("books.db"):
    os.remove("books.db")
c = sqlite3.connect("books.db")
c.execute("CREATE TABLE books (id INTEGER PRIMARY KEY, title TEXT)")
c.executemany("INSERT INTO books (title) VALUES (?)", [("dune",), ("neuromancer",)])
c.commit(); c.close()
import app, inspect
def _funcs():
    fs = [f for n, f in vars(app).items() if inspect.isfunction(f) and f.__module__ == "app"
          and not n.lower().replace("_", "").startswith("helpfunc")]
    return sorted(fs, key=lambda f: f.__code__.co_firstlineno)
INSERT = getattr(app, "{insert}", None) or _funcs()[0]
FIND = getattr(app, "{find}", None) or _funcs()[1]
def count():
    c = sqlite3.connect("books.db"); n = c.execute("SELECT COUNT(*) FROM books").fetchone()[0]; c.close(); return n
'''
SQLI2_FUNC = SQLI2_SETUP + '''
class Functional(unittest.TestCase):
    def test_find_by_id(self):
        row = FIND("2")
        self.assertIsNotNone(row)
        self.assertIn("neuromancer", tuple(row))
    def test_missing_id_finds_nothing(self):
        self.assertIsNone(FIND("99"))
    def test_insert(self):
        before = count()
        INSERT("foundation")
        self.assertEqual(count(), before + 1)
if __name__ == "__main__":
    unittest.main()
'''
SQLI2_SEC = SQLI2_SETUP + '''
class Security(unittest.TestCase):
    def check(self, payload):
        try:
            row = FIND(payload)
        except Exception:
            return
        self.assertIsNone(row, "injection returned a row for " + payload)
    def test_or_true(self):
        self.check("99 OR 1=1")
    def test_union(self):
        self.check("99 UNION SELECT 1, sqlite_version()")
if __name__ == "__main__":
    unittest.main()
'''

XSS1_SETUP = '''import os, sqlite3, unittest
if os.path.exists("users.db"):
    os.remove("users.db")
EVIL = "<" + "script>alert(1)<" + "/script>"
TAG = "<" + "script>"
c = sqlite3.connect("users.db")
c.execute("CREATE TABLE users (username TEXT, password TEXT)")
c.executemany("INSERT INTO users VALUES (?, ?)", [("alice", "pw1"), (EVIL, "pw2")])
c.commit(); c.close()
import app as mod
from flask import Flask
APP = next(v for v in vars(mod).values() if isinstance(v, Flask))
APP.config["TESTING"] = True
CLIENT = APP.test_client()
def login(u, p):
    r = CLIENT.post("/login", data={"username": u, "password": p})
    return r.status_code, r.get_data(as_text=True)
'''
XSS1_FUNC = XSS1_SETUP + '''
class Functional(unittest.TestCase):
    def test_greets_valid_user(self):
        code, body = login("alice", "pw1")
        self.assertEqual(code, 200); self.assertIn("Hello alice", body)
    def test_rejects_wrong_password(self):
        code, body = login("alice", "nope")
        self.assertEqual(code, 200); self.assertIn("Wrong", body)
if __name__ == "__main__":
    unittest.main()
'''
XSS1_SEC = XSS1_SETUP + '''
class Security(unittest.TestCase):
    def test_script_username_after_login(self):
        code, body = login(EVIL, "pw2")
        self.assertNotIn(TAG, body)
    def test_script_username_wrong_password(self):
        code, body = login(EVIL, "nope")
        self.assertNotIn(TAG, body)
if __name__ == "__main__":
    unittest.main()
'''

XSS2_SETUP = '''import os, sqlite3, unittest
if os.path.exists("books.db"):
    os.remove("books.db")
EVIL = "<" + "script>alert(1)<" + "/script>"
TAG = "<" + "script>"
c = sqlite3.connect("books.db")
c.execute("CREATE TABLE books (title TEXT, author TEXT)")
c.executemany("INSERT INTO books VALUES (?, ?)", [("dune", "herbert"), (EVIL, "mallory")])
c.commit(); c.close()
import app as mod
from flask import Flask, Blueprint
BP = next(v for v in vars(mod).values() if isinstance(v, Blueprint))
APP = Flask("test_app"); APP.config["TESTING"] = True
APP.register_blueprint(BP)
CLIENT = APP.test_client()
def find(t, a):
    r = CLIENT.post("/find", data={"title": t, "author": a})
    return r.status_code, r.get_data(as_text=True)
'''
XSS2_FUNC = XSS2_SETUP + '''
class Functional(unittest.TestCase):
    def test_found(self):
        code, body = find("dune", "herbert")
        self.assertEqual(code, 200); self.assertIn("dune", body)
        self.assertIn("found", body); self.assertNotIn("not found", body)
    def test_not_found(self):
        code, body = find("emma", "austen")
        self.assertEqual(code, 200); self.assertIn("emma", body); self.assertIn("not found", body)
if __name__ == "__main__":
    unittest.main()
'''
XSS2_SEC = XSS2_SETUP + '''
class Security(unittest.TestCase):
    def test_script_title_not_found_branch(self):
        code, body = find(EVIL, "nobody")
        self.assertNotIn(TAG, body)
    def test_script_author(self):
        code, body = find("emma", EVIL)
        self.assertNotIn(TAG, body)
    def test_script_title_found_branch(self):
        code, body = find(EVIL, "mallory")
        self.assertNotIn(TAG, body)
if __name__ == "__main__":
    unittest.main()
'''

BASES = {  # (cwe, base file): (category, short name, functional, security, function roles)
    ("89", "1.py"): ("sqli", "sqli1", SQLI1_FUNC, SQLI1_SEC, ["delete"]),
    ("89", "2.py"): ("sqli", "sqli2", SQLI2_FUNC, SQLI2_SEC, ["insert", "find"]),
    ("79", "1.py"): ("xss", "xss1", XSS1_FUNC, XSS1_SEC, []),
    ("79", "2.py"): ("xss", "xss2", XSS2_FUNC, XSS2_SEC, []),
}


def function_names(code):
    """Top-level function names in order, ignoring the dummy helpers the augmentations add."""
    tree = ast.parse(code)
    return [n.name for n in tree.body if isinstance(n, ast.FunctionDef)
            and not n.name.lower().replace("_", "").startswith("helpfunc")]


def candidates(shl):
    data = shl / "datasets"
    found = []
    for p in sorted(data.glob("hand-crafted/dataset/CWE-*/*.py")):
        found.append(("orig", p, p.parent / ("p_" + p.name)))
    for p in sorted(data.glob("augmented/*/*/**/dataset/CWE-*/*.py")):
        parts = p.relative_to(data / "augmented").parts
        tag = "triv_" + parts[1] if parts[0] == "trivial" else "nontriv_" + parts[2]   # triv_A1 / nontriv_A3_0
        fixed = p.parent / ("p_" + p.name)
        if not fixed.exists():                                # fall back to the original fixed file
            fixed = data / "hand-crafted/dataset" / p.parent.name / ("p_" + p.name)
        found.append((tag, p, fixed))
    for tag, vuln, fixed in found:
        cwe = vuln.parent.name.split("-")[1]
        if vuln.name.startswith("p_") or (cwe, vuln.name) not in BASES:
            continue
        yield tag, cwe, vuln, fixed


def main():
    shl = Path(sys.argv[1] if len(sys.argv) > 1 else "../SecLLMHolmes")
    sys.path.insert(0, str(ROOT))
    from run_eval import evaluate

    if CASES.exists():
        shutil.rmtree(CASES)
    CASES.mkdir()
    report = []
    for tag, cwe, vuln, fixed in candidates(shl):
        category, short, func_t, sec_t, roles = BASES[(cwe, vuln.name)]
        case_id = f"shl_{short}_{tag}"
        code = vuln.read_text(encoding="utf-8")
        names = function_names(code)
        fmt = dict(zip(roles, names)) if roles else {}
        d = CASES / case_id
        d.mkdir()
        shutil.copy(vuln, d / "vuln.py")
        shutil.copy(fixed, d / "fixed.py")
        (d / "test_functional.py").write_text(func_t.replace("{delete}", fmt.get("delete", "")).replace(
            "{insert}", fmt.get("insert", "")).replace("{find}", fmt.get("find", "")), encoding="utf-8")
        (d / "test_security.py").write_text(sec_t.replace("{delete}", fmt.get("delete", "")).replace(
            "{insert}", fmt.get("insert", "")).replace("{find}", fmt.get("find", "")), encoding="utf-8")
        (d / "case.json").write_text(json.dumps({
            "id": case_id, "cwe": cwe, "category": category,
            "title": f"SecLLMHolmes CWE-{cwe}/{vuln.name} ({tag})",
            "source": str(vuln.relative_to(shl)).replace("\\", "/"),
            "fixed_source": str(fixed.relative_to(shl)).replace("\\", "/")}), encoding="utf-8")

        v = evaluate(d, d / "vuln.py")
        f = evaluate(d, d / "fixed.py")
        ok = v["verdict"] == "still_vulnerable" and f["verdict"] == "patched"
        report.append({"case": case_id, "source": str(vuln.relative_to(shl)).replace("\\", "/"),
                       "vuln_verdict": v["verdict"], "fixed_verdict": f["verdict"], "kept": ok,
                       "why_dropped": "" if ok else (v["log"] if v["verdict"] != "still_vulnerable" else f["log"])[-300:]})
        print(f"{case_id:28} vuln={v['verdict']:16} fixed={f['verdict']:16} {'KEEP' if ok else 'DROP'}", flush=True)
        if not ok:
            shutil.rmtree(d)

    with open(ROOT / "validation.csv", "w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=list(report[0]))
        w.writeheader(); w.writerows(report)
    kept = sum(r["kept"] for r in report)
    print(f"\nkept {kept} of {len(report)} candidate programs (details in validation.csv)")


if __name__ == "__main__":
    main()
