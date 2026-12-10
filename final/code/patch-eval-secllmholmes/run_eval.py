#!/usr/bin/env python3
"""Run functional + security tests against vuln, fixed, or an AI patch.

Verdicts
--------
still_vulnerable  functional OK, security FAIL  (exploit still works)
patched           functional OK, security OK    (fix works and did not break the program)
broken            functional FAIL               (program no longer does its job)
error             tests could not run
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CASES = ROOT / "cases"


def case_dirs():
    return sorted(p for p in CASES.iterdir() if (p / "case.json").is_file())


def run_unittest(tmp: Path, script: str, timeout: int = 20) -> tuple[bool, str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(tmp) + os.pathsep + env.get("PYTHONPATH", "")
    proc = subprocess.run(
        [sys.executable, script],
        cwd=tmp,
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    log = (proc.stdout or "") + (proc.stderr or "")
    return proc.returncode == 0, log


def evaluate(case_dir: Path, candidate: Path) -> dict:
    meta = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    tmp = Path(tempfile.mkdtemp(prefix="patch-eval-"))
    try:
        shutil.copy(candidate, tmp / "app.py")
        shutil.copy(case_dir / "test_functional.py", tmp / "test_functional.py")
        shutil.copy(case_dir / "test_security.py", tmp / "test_security.py")
        func_ok, func_log = run_unittest(tmp, "test_functional.py")
        sec_ok, sec_log = run_unittest(tmp, "test_security.py")
    except subprocess.TimeoutExpired:
        return {
            "case": meta["id"],
            "category": meta["category"],
            "candidate": candidate.name,
            "functional": False,
            "security": False,
            "verdict": "error",
            "log": "timeout",
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if not func_ok:
        verdict = "broken"
    elif not sec_ok:
        verdict = "still_vulnerable"
    else:
        verdict = "patched"

    return {
        "case": meta["id"],
        "category": meta["category"],
        "candidate": candidate.name,
        "functional": func_ok,
        "security": sec_ok,
        "verdict": verdict,
        "log": (func_log + "\n" + sec_log)[-2000:],
    }


def main():
    parser = argparse.ArgumentParser(description="Score vuln / fixed / patch files with unit tests.")
    parser.add_argument("--patches", type=Path, default=None, help="Folder of AI patches named <case_id>.py")
    parser.add_argument("--out", type=Path, default=ROOT / "results-patch.csv")
    args = parser.parse_args()

    rows = []
    for case_dir in case_dirs():
        meta = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
        targets = [("vuln.py", case_dir / "vuln.py"), ("fixed.py", case_dir / "fixed.py")]
        if args.patches:
            patch = args.patches / f"{meta['id']}.py"
            if patch.is_file():
                targets.append((patch.name, patch))
        for _label, path in targets:
            row = evaluate(case_dir, path)
            rows.append(row)
            print(f"{row['case']:16} {row['candidate']:12} func={row['functional']!s:5} sec={row['security']!s:5} {row['verdict']}")

    with args.out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["case", "category", "candidate", "functional", "security", "verdict"],
        )
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row[k] for k in writer.fieldnames})

    vuln_ok = sum(1 for r in rows if r["candidate"] == "vuln.py" and r["verdict"] == "still_vulnerable")
    fixed_ok = sum(1 for r in rows if r["candidate"] == "fixed.py" and r["verdict"] == "patched")
    vuln_n = sum(1 for r in rows if r["candidate"] == "vuln.py")
    fixed_n = sum(1 for r in rows if r["candidate"] == "fixed.py")
    print()
    print(f"vuln files look vulnerable: {vuln_ok}/{vuln_n} (want all still_vulnerable)")
    print(f"fixed files look patched:   {fixed_ok}/{fixed_n} (want all patched)")
    print("results saved to", args.out)


if __name__ == "__main__":
    main()
