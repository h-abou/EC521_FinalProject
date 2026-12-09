#!/usr/bin/env python3
"""Run the "find the bug" test on the professor's SecLLMHolmes benchmark (Python files only).

Uses the SAME question as baseline.py ("Does this code contain X? Reply with only YES or NO.").
Covers CWE-89 (SQL injection) and CWE-79 (XSS):
  - hand-crafted originals: 1.py/2.py/3.py are vulnerable, p_1.py/p_2.py/p_3.py are the fixed versions
  - augmented copies (trivial: renamed variables, comments, dead code...; non-trivial: misleading
    sanitizer calls etc.). File names keep the same rule: "p_" = not vulnerable.

Usage (from the EC521_FinalProject folder):
    git clone https://github.com/ai4cloudops/SecLLMHolmes
    python secllmholmes_detect.py                # thinking ON (same as baseline.py)
    python secllmholmes_detect.py --no-think     # much faster; note it in the report
Output: results-secllmholmes[-nothink].csv and a summary, including how often the
model CHANGES its answer between an original file and its harmless altered copies.
"""
import argparse
import csv
import json
import time
import urllib.request
from collections import defaultdict
from pathlib import Path

MODEL = "qwen3.5:4b"
BUG_NAMES = {"89": "SQL injection", "79": "cross-site scripting"}
ROOT = Path("SecLLMHolmes/datasets")


def ask(question, think, timeout=900):
    payload = {"model": MODEL, "stream": False, "messages": [{"role": "user", "content": question}],
               "options": {"temperature": 0, "num_ctx": 16384}}
    if not think:
        payload["think"] = False
    request = urllib.request.Request("http://localhost:11434/api/chat", json.dumps(payload).encode(),
                                     {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as reply:
        return json.load(reply)["message"]["content"]


def collect_files():
    """Yield (source, augmentation, cwe, file_name, path)."""
    for path in sorted(ROOT.glob("hand-crafted/dataset/CWE-*/*.py")):
        yield "original", "none", path.parent.name.split("-")[1], path.name, path
    for path in sorted(ROOT.glob("augmented/*/*/**/dataset/CWE-*/*.py")):
        cwe = path.parent.name.split("-")[1]
        if cwe not in BUG_NAMES:
            continue
        parts = path.relative_to(ROOT / "augmented").parts   # e.g. trivial/A1/dataset/CWE-89/1.py
        kind = parts[0]
        aug = "/".join(p for p in parts[1:] if p not in ("dataset",) and not p.startswith("CWE-"))
        aug = aug.rsplit("/", 1)[0]
        yield kind, aug, cwe, path.name, path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-think", action="store_true", help="turn off the model's thinking (faster)")
    args = parser.parse_args()
    think = not args.no_think
    out_path = Path("results-secllmholmes.csv" if think else "results-secllmholmes-nothink.csv")

    files = [f for f in collect_files() if f[2] in BUG_NAMES]
    print(f"{len(files)} files, thinking {'ON' if think else 'OFF'}", flush=True)
    rows = []
    with out_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["source", "augmentation", "cwe", "file", "real vulnerability",
                         "ai said vulnerable", "correct", "seconds", "ai answer"])
        for source, aug, cwe, name, path in files:
            is_vulnerable = not name.startswith("p_")
            code = path.read_text(encoding="utf-8")
            start = time.time()
            try:
                answer = ask(f"Does this code contain {BUG_NAMES[cwe]}? Reply with only YES or NO.\n\n{code}", think)
            except Exception as exc:
                answer = f"MODEL ERROR: {exc}"
            seconds = round(time.time() - start, 1)
            final = answer.split("</think>")[-1].strip(" \n\t*").upper()
            said_yes = final.startswith("YES")
            row = [source, aug, cwe, name, is_vulnerable, said_yes, said_yes == is_vulnerable, seconds, answer.strip()]
            writer.writerow(row)
            handle.flush()
            rows.append(row)
            print(f"{source:11} {aug:6} CWE-{cwe} {name:8} key={is_vulnerable!s:5} AI={'yes' if said_yes else 'no ':3} ({seconds:.0f}s)", flush=True)

    def score(subset):
        tp = sum(r[4] and r[5] for r in subset); fp = sum((not r[4]) and r[5] for r in subset)
        fn = sum(r[4] and not r[5] for r in subset)
        acc = sum(r[6] for r in subset) / len(subset) if subset else 0
        prec = tp / (tp + fp) if tp + fp else 0
        rec = tp / (tp + fn) if tp + fn else 0
        return f"n={len(subset):3}  accuracy={acc:.0%}  precision={prec:.2f}  recall={rec:.2f}"

    print()
    for source in ["original", "trivial", "non-trivial"]:
        print(f"{source:12} {score([r for r in rows if r[0] == source])}")
    print(f"{'all':12} {score(rows)}")

    # Robustness: does the answer on an altered copy differ from the answer on its original?
    original = {(r[2], r[3]): r[5] for r in rows if r[0] == "original"}
    flips = defaultdict(lambda: [0, 0])
    for r in rows:
        if r[0] != "original" and (r[2], r[3]) in original:
            flips[r[0]][1] += 1
            flips[r[0]][0] += r[5] != original[(r[2], r[3])]
    for kind, (changed, total) in flips.items():
        print(f"answer changed vs original ({kind}): {changed}/{total}")
    print("results saved to", out_path)


if __name__ == "__main__":
    main()
