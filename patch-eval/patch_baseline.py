#!/usr/bin/env python3
"""Step C: patch baseline ("ask once").

For each case in cases/, show the model the buggy vuln.py, tell it the bug type,
and ask for a fixed version ONE time. Save it to patches/<case>.py and score it
with the same functional + security tests as run_eval.py.

Run from the patch-eval folder:
    python patch_baseline.py
Output: patches/<case>.py, results-patch-baseline.csv, and a summary.
"""
import argparse
import csv
import json
from pathlib import Path

from llm import BUG_NAMES, MODEL, ask, extract_code
from run_eval import case_dirs, evaluate

ROOT = Path(__file__).resolve().parent

PROMPT = """The following Python file contains a {bug} vulnerability (CWE-{cwe}).
Rewrite the file so the vulnerability is fixed.
Keep the same function names, arguments, and normal behavior.
Return the complete fixed file in one ```python code block and nothing else.

```python
{code}
```"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", type=Path, default=ROOT / "patches")
    parser.add_argument("--out", type=Path, default=ROOT / "results-patch-baseline.csv")
    args = parser.parse_args()
    args.out_dir.mkdir(exist_ok=True)

    rows = []
    for case_dir in case_dirs():
        meta = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
        code = (case_dir / "vuln.py").read_text(encoding="utf-8")
        prompt = PROMPT.format(bug=BUG_NAMES[meta["category"]], cwe=meta["cwe"], code=code)

        try:
            reply, seconds = ask([{"role": "user", "content": prompt}])
        except Exception as exc:  # model timed out or Ollama is not running
            reply, seconds = f"MODEL ERROR: {exc}", 0.0
        patch_path = args.out_dir / f"{meta['id']}.py"
        patch_path.write_text(extract_code(reply), encoding="utf-8")
        (args.out_dir / f"{meta['id']}.reply.txt").write_text(reply, encoding="utf-8")

        result = evaluate(case_dir, patch_path)
        result.update({"model": MODEL, "model_calls": 1, "seconds": round(seconds, 1)})
        rows.append(result)
        print(f"{meta['id']:14} {result['verdict']:16} ({seconds:.0f}s)", flush=True)

    fields = ["case", "category", "model", "functional", "security", "verdict", "model_calls", "seconds"]
    with args.out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row[k] for k in fields})

    patched = sum(r["verdict"] == "patched" for r in rows)
    print()
    for verdict in ["patched", "still_vulnerable", "broken", "error"]:
        print(f"{verdict:16} {sum(r['verdict'] == verdict for r in rows)}/{len(rows)}")
    print(f"patch failure rate: {1 - patched / len(rows):.0%}")
    print("results saved to", args.out)


if __name__ == "__main__":
    main()
