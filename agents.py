"""Three-step fixer for the 9 programs.

1. Auditor: the model writes a short bug report.
2. Patcher: the model rewrites the file.
3. Sandbox: functional and security tests run.
If the tests fail, the error is sent back for up to two more tries.

Writes patch-eval/patches-agent/<case>.py and results-agents.csv.
"""
import csv
import json
import re
import sys
import urllib.request
from pathlib import Path

MODEL = "qwen3.5:4b"
BUG_NAMES = {"sqli": "SQL injection", "xss": "cross-site scripting", "cmdi": "OS command injection"}
MAX_REFINEMENTS = 2
ROOT = Path(__file__).resolve().parent
PATCH_DIR = ROOT / "patch-eval" / "patches-agent"
RESULTS_FILE = ROOT / "results-agents.csv"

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


def auditor_report(bug_name, code, chat):
    prompt = (
        f"Does this code contain {bug_name}? "
        f"Reply with one JSON object only, with keys vulnerable (true or false), where, and why.\n\n{code}"
    )
    return chat(prompt).split("</think>")[-1].strip()


def patch_prompt(bug_name, code, report, failure):
    prompt = (
        f"Rewrite this whole Python file so {bug_name} is fixed and normal use still works. "
        f"Keep the same function names. Reply with only one python code block.\n\n"
        f"Bug report:\n{report}\n\nCode:\n{code}"
    )
    if failure:
        prompt += f"\n\nThe previous fix failed tests.\nVerdict: {failure['verdict']}\n{failure['log'][-1500:]}\nTry again."
    return prompt


def run_case(case_dir, chat):
    meta = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    original = (case_dir / "vuln.py").read_text(encoding="utf-8")
    bug_name = BUG_NAMES[meta["category"]]
    report = auditor_report(bug_name, original, chat)
    failure = None
    PATCH_DIR.mkdir(parents=True, exist_ok=True)
    last = {
        "case": meta["id"],
        "category": meta["category"],
        "attempts": 0,
        "functional": False,
        "security": False,
        "verdict": "error",
    }
    out_path = PATCH_DIR / f"{meta['id']}.py"

    for attempt in range(1, MAX_REFINEMENTS + 2):
        answer = chat(patch_prompt(bug_name, original, report, failure))
        patched = extract_code(answer)
        last["attempts"] = attempt
        if patched is None:
            failure = {"verdict": "error", "log": "No Python code block in the answer."}
            last["verdict"] = "error"
            continue
        out_path.write_text(patched, encoding="utf-8")
        scored = run_eval.evaluate(case_dir, out_path)
        last.update({
            "functional": scored["functional"],
            "security": scored["security"],
            "verdict": scored["verdict"],
        })
        print(meta["id"], "attempt", attempt, scored["verdict"])
        if scored["verdict"] == "patched":
            break
        failure = scored
    return last


def main():
    PATCH_DIR.mkdir(parents=True, exist_ok=True)
    rows = [run_case(case_dir, ask) for case_dir in run_eval.case_dirs()]
    with RESULTS_FILE.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["case", "category", "attempts", "functional", "security", "verdict"])
        writer.writeheader()
        writer.writerows(rows)
    patched = sum(1 for row in rows if row["verdict"] == "patched")
    rescued = sum(1 for row in rows if row["verdict"] == "patched" and row["attempts"] > 1)
    print(f"patched: {patched}/{len(rows)}")
    print("fixed only after a retry:", rescued)
    print("results saved to", RESULTS_FILE)


if __name__ == "__main__":
    main()
