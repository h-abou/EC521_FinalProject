#!/usr/bin/env python3
"""Build ONE curated evaluation set from everything we have, sized to finish overnight.

What goes in (see the printed table):
  * patch-eval     all 18 files (hala's 9 buggy programs + their fixes); all have fix tests
  * secllmholmes   the 12 originals + 4 kinds of altered copies of the programs that run with tests
                   (SQL 1.py/2.py, XSS 1.py/2.py): renamed variables (A1), useless extra function (A6),
                   misleading function names (non-trivial A3_0), misleading partial escaping (A5_0)
  * codeql-js      random 3 vulnerable + 3 safe per bug type (fewer if not available); BAD/GOOD comments removed
  * owasp-python   random 4 vulnerable + 4 safe per bug type

Files are copied (cleaned) into eval-set/files/ and listed in eval-set/manifest.csv.
Run from EC521_FinalProject after patch-eval-secllmholmes/build_cases.py:
    python build_eval_set.py
"""
import csv
import random
import re
import shutil
from collections import Counter
from pathlib import Path

from datasets import ALL, load, read_code

OUT = Path("eval-set")
SEED = 521


SHL_VARIANTS = {"trivial/A1", "trivial/A6", "non-trivial/A3/A3_0", "non-trivial/A5/A5_0"}
PER_CELL = {"owasp-python": 4}     # files per (bug type, vulnerable/safe)
DATASETS_USED = ("patch-eval", "secllmholmes", "owasp-python")   # Python only


def keep(it):
    if it["dataset"] == "secllmholmes":
        base = it["path"].name.replace("p_", "")
        aug = it["name"].rsplit("/", 2)[0]          # e.g. trivial/A1
        return it["source"] == "original" or (base in ("1.py", "2.py") and aug in SHL_VARIANTS)
    return True


def main():
    items = [it for it in load(DATASETS_USED) if keep(it)]
    rng = random.Random(SEED)
    chosen = set()
    for ds, n in PER_CELL.items():                    # balanced random sample of detection-only sets
        for cat in ("sqli", "xss", "cmdi"):
            for label in (True, False):
                pool = sorted((it["name"] for it in items if it["dataset"] == ds and it["category"] == cat
                               and it["vulnerable"] == label))
                chosen |= {(ds, x) for x in rng.sample(pool, min(n, len(pool)))}
    items = [it for it in items if it["dataset"] not in PER_CELL or (it["dataset"], it["name"]) in chosen]

    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "files").mkdir(parents=True)
    rows = []
    for n, it in enumerate(items, 1):
        safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", it["name"])
        ext = ".py" if it["language"] == "python" else ".js"
        dest = OUT / "files" / it["dataset"] / (safe if safe.endswith(ext) else safe + ext)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(read_code(it), encoding="utf-8")
        rows.append({"id": f"E{n:03d}", "dataset": it["dataset"], "source": it["source"], "name": it["name"],
                     "language": it["language"], "category": it["category"], "cwe": it["cwe"],
                     "label": "vulnerable" if it["vulnerable"] else "safe",
                     "has_tests": bool(it["tests"]), "tests_dir": str(it["tests"] or "").replace("\\", "/"),
                     "path": str(dest).replace("\\", "/"),
                     "original_path": str(it["path"]).replace("\\", "/")})
    with open(OUT / "manifest.csv", "w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    print(f"{len(rows)} files -> {OUT / 'manifest.csv'}\n")
    c = Counter((r["dataset"], r["category"], r["label"]) for r in rows)
    print(f"{'dataset':14} {'type':5} {'vuln':>5} {'safe':>5}")
    for ds in ALL:
        for cat in ("sqli", "xss", "cmdi"):
            v, s = c[(ds, cat, "vulnerable")], c[(ds, cat, "safe")]
            if v or s:
                print(f"{ds:14} {cat:5} {v:5} {s:5}")
    tot = Counter((r["category"], r["label"]) for r in rows)
    print(f"{'TOTAL':14} " + "  ".join(f"{cat}: {tot[(cat, 'vulnerable')]}v/{tot[(cat, 'safe')]}s" for cat in ("sqli", "xss", "cmdi")))
    print(f"with fix tests: {sum(r['has_tests'] for r in rows)} "
          f"({sum(r['has_tests'] and r['label'] == 'vulnerable' for r in rows)} vulnerable)")


if __name__ == "__main__":
    main()
