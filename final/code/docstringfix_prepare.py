"""Undo the sqli_books answer leak for one method's results.

Until 10:45 pm Dec 9, eval-set/files/patch-eval/sqli_books_{vuln,fixed}.py began with a docstring saying
"Vulnerable: ..." / "Fixed: ...". If a method's transcript for those two files shows the old docstring,
this moves the two rows, transcripts and patches to old-tests/before-docstring-fix/<method>/ so that
pipeline.py (which resumes) runs them again on the neutral files. Prints what it did.
Usage: python docstringfix_prepare.py <method>
"""
import csv
import shutil
import sys
from pathlib import Path

LEAK = ("Vulnerable: user input", "Fixed: parameterized")
NAMES = {"sqli_books/vuln.py", "sqli_books/fixed.py"}

method = sys.argv[1]
backup = Path("old-tests/before-docstring-fix") / method
csv_path = Path(f"results-pipeline-{method}.csv")
tdir = Path(f"pipeline-transcripts/{method}")
pdir = Path(f"pipeline-patches/{method}")

leaked = [t for t in tdir.glob("patch-eval__sqli_books_*.json") if any(s in t.read_text(encoding="utf-8") for s in LEAK)]
if not leaked:
    print(f"{method}: sqli_books transcripts have no old docstring, nothing to redo")
    sys.exit(0)

backup.mkdir(parents=True, exist_ok=True)
shutil.copy2(csv_path, backup / csv_path.name)
with open(csv_path, encoding="utf-8", newline="") as h:
    reader = csv.DictReader(h)
    fields, rows = reader.fieldnames, list(reader)
keep = [r for r in rows if not (r["dataset"] == "patch-eval" and r["name"] in NAMES)]
with open(csv_path, "w", encoding="utf-8", newline="") as h:
    w = csv.DictWriter(h, fieldnames=fields)
    w.writeheader()
    w.writerows(keep)
moved = []
for f in list(tdir.glob("patch-eval__sqli_books_*")) + list(pdir.glob("patch-eval__sqli_books_*")):
    dst = backup / f.parent.parent.name / f.name
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(f), dst)
    moved.append(str(f))
print(f"{method}: removed {len(rows) - len(keep)} rows (backup {backup / csv_path.name}); moved {len(moved)} files")
