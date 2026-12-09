"""Ask the model once to fix each vulnerable program, then score the fix.

Writes patch-eval/patches/<case>.py and results-patches.csv.
"""
import csv
import json
import re
import sys
import urllib.request
from pathlib import Path

MODEL = "qwen3.5:4b"
BUG_NAMES = {"sqli": "SQL injection", "xss": "cross-site scripting", "cmdi": "OS command injection"}
ROOT = Path(__file__).resolve().parent
CASES_DIR = ROOT / "patch-eval" / "cases"
PATCH_DIR = ROOT / "patch-eval" / "patches"
RESULTS_FILE = ROOT / "results-patches.csv"

sys.path.insert(0, str(ROOT / "patch-eval"))
import run_eval  # noqa: E402


def ask(question):
    body = json.dumps(
        {"model": MODEL, "temperature": 0, "messages": [{"role": "user", "content": question}]}
    ).encode()
    request = urllib.request.Request(
        "http://localhost:11434/v1/chat/completions",
        body,
        {"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=600) as reply:
        return json.load(reply)["choices"][0]["message"]["content"]


def extract_code(text):
    text = text.split("</think>")[-1]
    blocks = re.findall(r"```(?:python)?[ \t]*\n(.*?)```", text, re.DOTALL | re.IGNORECASE)
    blocks = [block.strip() for block in blocks if block.strip()]
    if blocks:
        code = max(blocks, key=len)
        return code if code.endswith("\n") else code + "\n"
    if "def " in text:
        code = text.strip()
        return code if code.endswith("\n") else code + "\n"
    return None


def main():
    PATCH_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for case_dir in run_eval.case_dirs():
        meta = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
        code = (case_dir / "vuln.py").read_text(encoding="utf-8")
        name = BUG_NAMES[meta["category"]]
        prompt = (
            f"This Python file has {name}. Rewrite the whole file so the bug is gone "
            f"and normal use still works. Keep the same function names. "
            f"Reply with only one python code block.\n\n{code}"
        )
        answer = ask(prompt)
        patched = extract_code(answer)
        out_path = PATCH_DIR / f"{meta['id']}.py"
        if patched is None:
            print(meta["id"], "model did not return code")
            rows.append({
                "case": meta["id"],
                "category": meta["category"],
                "attempts": 1,
                "functional": False,
                "security": False,
                "verdict": "error",
            })
            continue
        out_path.write_text(patched, encoding="utf-8")
        scored = run_eval.evaluate(case_dir, out_path)
        print(meta["id"], scored["verdict"], "func=", scored["functional"], "sec=", scored["security"])
        rows.append({
            "case": meta["id"],
            "category": meta["category"],
            "attempts": 1,
            "functional": scored["functional"],
            "security": scored["security"],
            "verdict": scored["verdict"],
        })

    with RESULTS_FILE.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["case", "category", "attempts", "functional", "security", "verdict"])
        writer.writeheader()
        writer.writerows(rows)

    patched = sum(1 for row in rows if row["verdict"] == "patched")
    print(f"patched: {patched}/{len(rows)}")
    print("patch failure rate:", round(1 - patched / len(rows), 3) if rows else 0)
    print("fixes saved in", PATCH_DIR)
    print("results saved to", RESULTS_FILE)


if __name__ == "__main__":
    main()
