#!/usr/bin/env python3
"""Step D: the multi-agent pipeline with a test feedback loop.

For each case:
  1. Auditor   - reads vuln.py and writes a JSON report: which function, which line,
                 what the dangerous call (sink) is, and how to fix it.
  2. Patcher   - gets the code + the report and writes a fixed file.
  3. Sandbox   - runs the functional + security tests (same as run_eval.py)
                 in a temporary folder.
  4. Loop      - if the verdict is not "patched", send the verdict and test output
                 back to the Patcher and try again, up to --retries more times (default 2).

Run from the patch-eval folder:
    python agent_loop.py
Output: patches-agent/<case>.py, results-agent.csv, and a summary.
Compare with results-patch-baseline.csv from patch_baseline.py.
"""
import argparse
import csv
import json
from pathlib import Path

from llm import BUG_NAMES, MODEL, ask, extract_code, extract_json
from run_eval import case_dirs, evaluate

ROOT = Path(__file__).resolve().parent

AUDITOR_PROMPT = """You are a security auditor. The following Python file may contain {bug} (CWE-{cwe}).
Find the vulnerability. Reply with ONLY a JSON object with these keys:
  "vulnerable": true or false,
  "function": name of the vulnerable function,
  "line": the exact vulnerable line of code,
  "sink": the dangerous call or operation,
  "explanation": one sentence on how an attacker exploits it,
  "fix": one sentence on the correct fix.

```python
{code}
```"""

PATCHER_PROMPT = """You are a security engineer. Fix the vulnerability described in this audit report.
Keep the same function names, arguments, and normal behavior. Make the smallest change that fixes it.
Return the complete fixed file in one ```python code block and nothing else.

Audit report:
{report}

```python
{code}
```"""

FEEDBACK_PROMPT = """Your fix was tested and the result was: {verdict}.
{meaning}
Test output (last part):
{log}

Write a corrected version. Return the complete fixed file in one ```python code block and nothing else."""

MEANING = {
    "still_vulnerable": "The program still works, but the attack test still succeeds, so the vulnerability is NOT fixed.",
    "broken": "The normal-behavior tests failed, so your change broke the program.",
    "error": "The tests crashed or timed out.",
}


def run_case(case_dir, out_dir, retries):
    meta = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    code = (case_dir / "vuln.py").read_text(encoding="utf-8")
    bug, cwe = BUG_NAMES[meta["category"]], meta["cwe"]
    transcript, calls, seconds = [], 0, 0.0

    # 1. Auditor
    reply, t = ask([{"role": "user", "content": AUDITOR_PROMPT.format(bug=bug, cwe=cwe, code=code)}])
    calls, seconds = calls + 1, seconds + t
    transcript.append("=== AUDITOR ===\n" + reply)
    report = extract_json(reply)
    report_text = json.dumps(report, indent=2) if report else reply.split("</think>")[-1].strip()

    # 2. Patcher, 3. Sandbox, 4. Loop
    chat = [{"role": "user", "content": PATCHER_PROMPT.format(report=report_text, code=code)}]
    patch_path = out_dir / f"{meta['id']}.py"
    verdicts = []
    for attempt in range(1, retries + 2):
        reply, t = ask(chat)
        calls, seconds = calls + 1, seconds + t
        transcript.append(f"=== PATCHER attempt {attempt} ===\n" + reply)
        patch_path.write_text(extract_code(reply), encoding="utf-8")

        result = evaluate(case_dir, patch_path)
        verdicts.append(result["verdict"])
        transcript.append(f"=== SANDBOX attempt {attempt}: {result['verdict']} ===\n" + result["log"])
        if result["verdict"] == "patched":
            break
        chat += [
            {"role": "assistant", "content": reply},
            {"role": "user", "content": FEEDBACK_PROMPT.format(
                verdict=result["verdict"], meaning=MEANING[result["verdict"]], log=result["log"][-1500:])},
        ]

    (out_dir / f"{meta['id']}.transcript.txt").write_text("\n\n".join(transcript), encoding="utf-8")
    return {
        "case": meta["id"],
        "category": meta["category"],
        "model": MODEL,
        "auditor_found_bug": bool(report and report.get("vulnerable")),
        "first_try_verdict": verdicts[0],
        "final_verdict": verdicts[-1],
        "attempts": len(verdicts),
        "saved_by_retry": verdicts[0] != "patched" and verdicts[-1] == "patched",
        "model_calls": calls,
        "seconds": round(seconds, 1),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--retries", type=int, default=2, help="extra patch attempts after the first")
    parser.add_argument("--out-dir", type=Path, default=ROOT / "patches-agent")
    parser.add_argument("--out", type=Path, default=ROOT / "results-agent.csv")
    args = parser.parse_args()
    args.out_dir.mkdir(exist_ok=True)

    rows = []
    for case_dir in case_dirs():
        try:
            row = run_case(case_dir, args.out_dir, args.retries)
        except Exception as exc:  # model timed out or Ollama is not running
            print(f"{case_dir.name:14} MODEL ERROR: {exc}", flush=True)
            continue
        rows.append(row)
        print(f"{row['case']:14} first={row['first_try_verdict']:16} final={row['final_verdict']:16} "
              f"attempts={row['attempts']} calls={row['model_calls']} ({row['seconds']:.0f}s)", flush=True)

    if not rows:
        print("no results (is Ollama running?)")
        return
    with args.out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    n = len(rows)
    first = sum(r["first_try_verdict"] == "patched" for r in rows)
    final = sum(r["final_verdict"] == "patched" for r in rows)
    print()
    print(f"auditor found the bug:      {sum(r['auditor_found_bug'] for r in rows)}/{n}")
    print(f"patched on first try:       {first}/{n}")
    print(f"patched after retries:      {final}/{n}")
    print(f"saved by the retry loop:    {sum(r['saved_by_retry'] for r in rows)}")
    print(f"patch failure rate (final): {1 - final / n:.0%}")
    print(f"model calls: {sum(r['model_calls'] for r in rows)}, total time: {sum(r['seconds'] for r in rows):.0f}s")
    print("results saved to", args.out)


if __name__ == "__main__":
    main()
