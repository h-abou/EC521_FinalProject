"""Build the real-world-style eval set: copies each case's eval file to realworld/files and writes
realworld/manifest.csv, then checks every case with the tests (vuln -> still_vulnerable, fixed -> patched).
Run from the project root:  python realworld/build_realworld.py"""
import csv
import json
import shutil
import sys
from pathlib import Path

ROOT = Path("realworld")
sys.path.insert(0, "patch-eval")
from run_eval import evaluate  # noqa: E402

rows, ok = [], True
(ROOT / "files").mkdir(parents=True, exist_ok=True)
for d in sorted((ROOT / "cases").iterdir()):
    if not (d / "case.json").exists():
        continue
    meta = json.loads((d / "case.json").read_text(encoding="utf-8"))
    for f, want in (("vuln.py", "still_vulnerable"), ("fixed.py", "patched")):
        v = evaluate(d, d / f)["verdict"]
        ok &= v == want
        print(f"{d.name:30} {f:9} {v:17} {'OK' if v == want else 'BAD'}")
    dst = ROOT / "files" / f"{meta['id']}.py"
    shutil.copy(d / meta["eval_file"], dst)
    rows.append({"id": f"R{len(rows) + 1:03d}", "dataset": "realworld", "source": "realworld", "name": meta["id"],
                 "language": "python", "category": meta["category"], "cwe": meta["cwe"], "label": meta["label"],
                 "has_tests": True, "tests_dir": d.as_posix(), "path": dst.as_posix(),
                 "original_path": (d / meta["eval_file"]).as_posix()})
with open(ROOT / "manifest.csv", "w", newline="", encoding="utf-8") as h:
    w = csv.DictWriter(h, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(f"{len(rows)} files, {sum(r['label'] == 'vulnerable' for r in rows)} vulnerable ->", ROOT / "manifest.csv")
print("ALL OK" if ok else "PROBLEMS: some tests do not separate vuln from fixed")
