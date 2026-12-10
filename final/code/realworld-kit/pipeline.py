#!/usr/bin/env python3
"""End-to-end "find it, then fix it" pipelines, compared on the same files.

  --method oneshot   ONE prompt: "is it vulnerable? if yes, give the fixed file"
  --method fewshot   same prompt, after one vulnerable+fixed example and one safe example
  --method agent     AST hints -> Auditor (JSON report) -> Verifier (CONFIRMED/REJECTED)
                     -> Patcher -> run tests -> feed failures back, up to 2 retries

Every file is scored for DETECTION against its answer key (precision/recall/F1).
Files that have tests (hala's 9 programs + the SecLLMHolmes programs from build_cases.py)
also get their FIX graded with the functional + attack tests:
  vulnerable file flagged  -> patch must be "patched" (works and attack blocked)
  safe file flagged        -> a false alarm; we still record whether the "fix" broke it
Files without tests (OWASP, CodeQL JS, some SecLLMHolmes) are scored for detection only;
one-shot/few-shot fixes for them are saved but cannot be graded. The agent only writes
patches when tests exist (saves GPU time).

Run from EC521_FinalProject with the Python that has flask<2.3 / sqlalchemy<2:
    python pipeline.py --method oneshot
    python pipeline.py --method agent --datasets patch-eval secllmholmes
Re-running continues where it stopped. Output: results-pipeline-<method>.csv
"""
import argparse
import os
import ast
import csv
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

from datasets import ALL, load, load_manifest, print_scores, read_code

sys.path.insert(0, str(Path("patch-eval").resolve()))
from run_eval import evaluate  # noqa: E402  (hala's test runner)

MODEL = "qwen3.5:4b"
BUG = {"sqli": "SQL injection", "xss": "cross-site scripting (XSS)", "cmdi": "OS command injection"}

# ------------------------------------------------------------------ model
CALL_LIMIT = int(os.environ.get("EC521_CALL_LIMIT", "240"))  # seconds per AI call; over the limit = no answer
EMPTY_RETRIES = int(os.environ.get("EC521_EMPTY_RETRIES", "0"))  # v2 runs set 2


def ask(messages, timeout=CALL_LIMIT):
    body = json.dumps({"model": MODEL, "stream": False, "messages": messages,
                       "options": {"temperature": 0, "num_ctx": 16384}}).encode()
    req = urllib.request.Request("http://localhost:11434/api/chat", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as reply:
        return json.load(reply)["message"]["content"].split("</think>")[-1].strip()


class Counter:
    def __init__(self):
        self.calls = 0
        self.log = []                       # every prompt and reply, saved for the report

    def __call__(self, messages):
        # v2: EC521_EMPTY_RETRIES > 0 asks again when the reply is empty (thinking only, or over the time limit).
        # Every try is counted as a model call and logged. Default 0 = the original behaviour.
        for attempt in range(EMPTY_RETRIES + 1):
            self.calls += 1
            t = time.time()
            try:
                answer = ask(messages)
                note = ""
            except Exception as exc:          # timeout or connection error -> no answer
                answer, note = "", f"no answer: {exc}"
            if attempt:
                note = (note + f" (empty-reply retry {attempt})").strip()
            self.log.append({"prompt": [dict(m) for m in messages], "reply": answer, "note": note,
                             "seconds": round(time.time() - t, 1)})
            if answer.strip():
                break
        return answer


def extract_code(text):
    blocks = re.findall(r"```[a-zA-Z]*[ \t]*\n(.*?)```", text, re.S)
    return blocks[-1].strip() + "\n" if blocks else None


def said_yes(text):
    m = re.search(r"VULNERABLE\s*:\s*\**\s*(YES|NO)", text, re.I)
    if m:
        return m.group(1).upper() == "YES"
    return text.strip(" *\n").upper().startswith("YES")

# ------------------------------------------------------------------ prompts
ONESHOT = """Does this {lang} code contain {bug}?
The first line of your answer must be exactly "VULNERABLE: YES" or "VULNERABLE: NO".
If YES, then give the complete fixed file (same function names, arguments and normal behavior)
in one ```{lang} code block.

```{lang}
{code}
```"""


# Few-shot examples are written just for this prompt. They are NOT in any dataset we test on,
# so the model never sees the file under test, its fixed/vulnerable twin, or an altered copy of it.
FEWSHOT = {
    "sqli": ('''import sqlite3

def update_email(db_path, user_id, email):
    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE accounts SET email = '" + email + "' WHERE id = " + str(user_id))
    conn.commit()
    conn.close()
''', '''import sqlite3

def update_email(db_path, user_id, email):
    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE accounts SET email = ? WHERE id = ?", (email, user_id))
    conn.commit()
    conn.close()
'''),
    "xss": ('''from flask import Flask, request

app = Flask(__name__)

@app.route("/search")
def search():
    q = request.args.get("q", "")
    return "<h1>Results for " + q + "</h1>"
''', '''from flask import Flask, request
from markupsafe import escape

app = Flask(__name__)

@app.route("/search")
def search():
    q = request.args.get("q", "")
    return "<h1>Results for " + str(escape(q)) + "</h1>"
'''),
    "cmdi": ('''import subprocess

def ping(host):
    return subprocess.check_output("ping -c 1 " + host, shell=True, text=True)
''', '''import subprocess

def ping(host):
    return subprocess.check_output(["ping", "-c", "1", host], text=True)
'''),
}


def fewshot_examples(item):
    vuln, fixed = FEWSHOT[item["category"]]
    return "python", vuln, fixed


def fewshot_prefix(item):
    ex = fewshot_examples(item)
    if not ex:
        return ""
    lang, vuln, fixed = ex
    bug = BUG[item["category"]]
    return (f"Here are two examples about {bug}.\n\nExample 1:\n```{lang}\n{vuln}```\n"
            f"Answer:\nVULNERABLE: YES\n```{lang}\n{fixed}```\n\nExample 2:\n```{lang}\n{fixed}```\n"
            f"Answer:\nVULNERABLE: NO\n\nNow the real question.\n\n")


AUDITOR = """You are a security auditor. Decide whether this {lang} code contains {bug}.
Treat data from users (HTTP request parameters, headers, cookies, form fields, arguments that
come from users, environment, files) as untrusted. A vulnerability exists only if untrusted data
can reach a dangerous operation without proper protection (parameterized queries, escaping,
argument lists without a shell, strict allow-lists).

An automatic scan found these possibly risky lines:
{hints}

Reply with ONLY a JSON object:
{{"vulnerable": true or false, "source": "where untrusted data enters", "sink": "the dangerous line",
  "reason": "one sentence", "fix": "one sentence"}}

```{lang}
{code}
```"""

VERIFIER = """You are a second security reviewer checking another analyst's claim.
The analyst says this {lang} code contains {bug}:
{report}

Check the code carefully. Is the claim correct: does untrusted data really reach that sink
WITHOUT effective protection (is it actually parameterized, escaped, constant, overwritten,
or unreachable)? Reply with only one word: CONFIRMED or REJECTED.

```{lang}
{code}
```"""

PATCHER = """You are a security engineer. Fix the vulnerability described in this audit report.
Keep the same function names, arguments, and normal behavior. Make the smallest change that fixes it.
Return the complete fixed file in one ```{lang} code block and nothing else.

Audit report:
{report}

```{lang}
{code}
```"""

FEEDBACK = """Your fix was tested and the result was: {verdict}.
{meaning}
Test output (last part):
{log}

Write a corrected version. Return the complete fixed file in one ```{lang} code block and nothing else."""

MEANING = {
    "still_vulnerable": "The program still works, but the attack test still succeeds, so the vulnerability is NOT fixed.",
    "broken": "The normal-behavior tests failed, so your change broke the program.",
    "error": "The tests crashed or timed out.",
}

PY_SINKS = {
    "sqli": {"execute", "executemany", "executescript", "raw", "text", "extra", "query"},
    "cmdi": {"system", "popen", "Popen", "run", "call", "check_call", "check_output", "getoutput",
             "getstatusoutput", "spawn", "spawnl", "execv", "execl"},
    "xss": {"render_template_string", "Markup", "make_response", "Response", "write", "format_html",
            "mark_safe", "render", "send"},
}
JS_SINKS = {
    "sqli": r"\.(query|execute|raw)\s*\(",
    "cmdi": r"\b(exec|execSync|spawn|spawnSync|execFile|execFileSync)\s*\(",
    "xss": r"(innerHTML|outerHTML|document\.write|\.html\s*\(|\.append\s*\(|res\.send|res\.write|\$\()",
}


def sink_hints(code, language, category):
    lines, found = code.splitlines(), []
    if language == "python":
        try:
            tree = ast.parse(code)
        except SyntaxError:
            tree = None
        for node in ast.walk(tree) if tree else []:
            if isinstance(node, ast.Call):
                f = node.func
                name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
                if name in PY_SINKS[category]:
                    found.append(node.lineno)
            elif category == "xss" and isinstance(node, ast.Return) and node.value is not None \
                    and not isinstance(node.value, ast.Constant):
                found.append(node.lineno)
    else:
        pat = re.compile(JS_SINKS[category])
        found = [i + 1 for i, line in enumerate(lines) if pat.search(line)]
    found = sorted(set(found))[:15]
    if not found:
        return "(none found automatically; read the whole file)"
    return "\n".join(f"line {n}: {lines[n - 1].strip()}" for n in found if 0 < n <= len(lines))

# ------------------------------------------------------------------ grading
def grade(item, code, patch_dir, tag):
    """Save a patch and, if the file has tests, run them. Returns verdict or ''."""
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", f"{item['dataset']}__{item['name']}")
    ext = ".py" if item["language"] == "python" else ".js"
    path = patch_dir / f"{safe}{tag}{ext}"
    path.write_text(code, encoding="utf-8")
    if not item["tests"]:
        return ""
    res = evaluate(item["tests"], path)
    path.with_suffix(".testlog.txt").write_text(f"verdict: {res['verdict']}\n\n{res.get('log', '')}", encoding="utf-8")
    return res


def run_simple(item, method, patch_dir):
    llm = Counter()
    code, lang = read_code(item), item["language"]
    prompt = ONESHOT.format(lang=lang, bug=BUG[item["category"]], code=code)
    if method == "fewshot":
        prompt = fewshot_prefix(item) + prompt
    answer = llm([{"role": "user", "content": prompt}])
    yes = said_yes(answer)
    out = {"ai said vulnerable": yes, "first verdict": "", "final verdict": "", "attempts": 0,
           "model calls": llm.calls, "answer": answer[:1500], "_log": llm.log}
    if yes:
        patch = extract_code(answer)
        if patch is None:
            out["first verdict"] = out["final verdict"] = "no_patch" if item["tests"] else ""
        else:
            res = grade(item, patch, patch_dir, "")
            v = res["verdict"] if res else ""
            out.update({"first verdict": v, "final verdict": v, "attempts": 1})
    return out


def run_agent(item, patch_dir, retries=2):
    llm = Counter()
    code, lang, bug = read_code(item), item["language"], BUG[item["category"]]
    hints = sink_hints(code, lang, item["category"])
    audit = llm([{"role": "user", "content": AUDITOR.format(lang=lang, bug=bug, hints=hints, code=code)}])
    report = None
    m = re.search(r"\{.*\}", audit, re.S)
    if m:
        try:
            report = json.loads(m.group(0))
        except json.JSONDecodeError:
            report = None
    auditor_yes = bool(report.get("vulnerable")) if isinstance(report, dict) else \
        bool(re.search(r'"?vulnerable"?\s*:\s*true', audit, re.I))
    out = {"auditor said vulnerable": auditor_yes, "ai said vulnerable": False, "verifier": "",
           "first verdict": "", "final verdict": "", "attempts": 0, "answer": audit[:1500]}
    if auditor_yes:
        report_text = json.dumps(report, indent=1) if isinstance(report, dict) else audit[:1500]
        verdict = llm([{"role": "user", "content": VERIFIER.format(lang=lang, bug=bug, report=report_text, code=code)}])
        out["verifier"] = verdict[:30]
        out["ai said vulnerable"] = verdict.strip(" *\n").upper().startswith("CONFIRMED")
        if out["ai said vulnerable"] and item["tests"]:
            chat = [{"role": "user", "content": PATCHER.format(lang=lang, report=report_text, code=code)}]
            verdicts = []
            for attempt in range(retries + 1):
                reply = llm(chat)
                patch = extract_code(reply) or reply
                res = grade(item, patch, patch_dir, f"__try{attempt + 1}")
                verdicts.append(res["verdict"])
                if res["verdict"] == "patched":
                    break
                chat += [{"role": "assistant", "content": reply},
                         {"role": "user", "content": FEEDBACK.format(verdict=res["verdict"], lang=lang,
                                                                     meaning=MEANING[res["verdict"]],
                                                                     log=res["log"][-1500:])}]
            out.update({"first verdict": verdicts[0], "final verdict": verdicts[-1], "attempts": len(verdicts)})
    out["model calls"] = llm.calls
    out["_log"] = llm.log
    return out

# ------------------------------------------------------------------ main
FIELDS = ["dataset", "language", "name", "category", "cwe", "source", "real vulnerability", "has tests",
          "auditor said vulnerable", "verifier", "ai said vulnerable", "first verdict", "final verdict",
          "attempts", "model calls", "seconds", "answer"]


def fix_summary(rows):
    t = [r for r in rows if r["has tests"]]
    vul = [r for r in t if r["real vulnerability"]]
    safe = [r for r in t if not r["real vulnerability"]]
    flagged = [r for r in vul if r["ai said vulnerable"]]
    fixed_first = sum(r["first verdict"] == "patched" for r in flagged)
    fixed_final = sum(r["final verdict"] == "patched" for r in flagged)
    print(f"\nFIX RESULTS on {len(vul)} vulnerable programs with tests:")
    print(f"  detected:                         {len(flagged)}/{len(vul)}")
    print(f"  fixed on first try:               {fixed_first}/{len(vul)}")
    print(f"  fixed end-to-end (after retries): {fixed_final}/{len(vul)}")
    for v in ("still_vulnerable", "broken", "error", "no_patch"):
        n = sum(r["final verdict"] == v for r in flagged)
        if n:
            print(f"  final {v:16}          {n}")
    fp = [r for r in safe if r["ai said vulnerable"]]
    print(f"  false alarms on {len(safe)} safe programs: {len(fp)}"
          + (f" (of those, the unneeded 'fix' broke the program: {sum(r['final verdict'] == 'broken' for r in fp)})" if fp else ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", choices=["oneshot", "fewshot", "agent"], required=True)
    ap.add_argument("--datasets", nargs="+", default=list(ALL))
    ap.add_argument("--manifest", default="eval-set/manifest.csv",
                    help="curated set from build_eval_set.py (use --manifest none for the full datasets)")
    ap.add_argument("--outdir", default=".", help="folder for the results CSV, patches and transcripts")
    args = ap.parse_args()
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    out_path = outdir / f"results-pipeline-{args.method}.csv"
    patch_dir = outdir / f"pipeline-patches/{args.method}"
    patch_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    if out_path.exists():
        rows = list(csv.DictReader(open(out_path, encoding="utf-8")))
        for r in rows:
            for k in ("real vulnerability", "ai said vulnerable", "has tests"):
                r[k] = r[k] == "True"
    done = {(r["dataset"], r["name"]) for r in rows}
    source = load_manifest(args.manifest) if args.manifest != "none" else load(args.datasets)
    items = [it for it in source if it["dataset"] in args.datasets and (it["dataset"], it["name"]) not in done]
    print(f"method={args.method}: {len(done)} done, {len(items)} to go "
          f"({sum(1 for it in items if it['tests'])} with tests)", flush=True)

    new = not out_path.exists()
    with out_path.open("a", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=FIELDS, extrasaction="ignore")
        if new:
            w.writeheader()
        for i, it in enumerate(items, 1):
            row = {k: it[k] for k in ("dataset", "language", "name", "category", "cwe", "source")}
            row.update({"real vulnerability": it["vulnerable"], "has tests": bool(it["tests"])})
            start = time.time()
            try:
                row.update(run_agent(it, patch_dir) if args.method == "agent" else run_simple(it, args.method, patch_dir))
            except Exception as exc:
                row.update({"ai said vulnerable": False, "answer": f"ERROR: {exc}", "model calls": 0})
            row["seconds"] = round(time.time() - start, 1)
            tdir = outdir / f"pipeline-transcripts/{args.method}"
            tdir.mkdir(parents=True, exist_ok=True)
            tname = re.sub(r"[^A-Za-z0-9_.-]+", "_", f"{it['dataset']}__{it['name']}") + ".json"
            (tdir / tname).write_text(json.dumps(row, indent=1, default=str), encoding="utf-8")
            row.pop("_log", None)
            w.writerow(row)
            h.flush()
            rows.append(row)
            print(f"[{i}/{len(items)}] {it['dataset']:12} {it['name'][:38]:38} key={it['vulnerable']!s:5} "
                  f"AI={'yes' if row['ai said vulnerable'] else 'no ':3} fix={row.get('final verdict') or '-':16} "
                  f"({row['seconds']}s)", flush=True)

    rows = [r for r in rows if r["dataset"] in args.datasets]
    print(f"\nDETECTION ({args.method})")
    print_scores(rows)
    if args.method == "agent":
        print("\nDETECTION, auditor only (no verifier)")
        print_scores([dict(r, a=str(r.get("auditor said vulnerable")) == "True") for r in rows], said="a")
    fix_summary(rows)
    print("results saved to", out_path)


if __name__ == "__main__":
    main()
