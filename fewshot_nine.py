"""Few-shot yes/no quiz on the 9 patch-eval programs (vuln.py and fixed.py).

Examples are written in this file. They are not the 9 programs being graded.
Results go to results-nine-fewshot.csv.
"""
import csv
import json
import urllib.request
from pathlib import Path

MODEL = "qwen3.5:4b"
BUG_NAMES = {"sqli": "SQL injection", "xss": "cross-site scripting", "cmdi": "OS command injection"}
CASES_DIR = Path("patch-eval/cases")
RESULTS_FILE = "results-nine-fewshot.csv"

EXAMPLES = {
    "sqli": (
        (
            "YES",
            "import sqlite3\n\ndef find_user(db, name):\n"
            "    return db.execute(\"SELECT id FROM users WHERE name = '%s'\" % name).fetchone()\n",
        ),
        (
            "NO",
            "import sqlite3\n\ndef find_user(db, name):\n"
            "    return db.execute(\"SELECT id FROM users WHERE name = ?\", (name,)).fetchone()\n",
        ),
    ),
    "xss": (
        (
            "YES",
            "def page(name):\n    return '<h1>' + name + '</h1>'\n",
        ),
        (
            "NO",
            "import html\n\ndef page(name):\n    return '<h1>' + html.escape(name) + '</h1>'\n",
        ),
    ),
    "cmdi": (
        (
            "YES",
            "import os\n\ndef show(path):\n    os.system('ls ' + path)\n",
        ),
        (
            "NO",
            "import os\n\ndef show(path):\n    print(os.listdir(path))\n",
        ),
    ),
}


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


def example_block(bug):
    parts = []
    for label, code in EXAMPLES[bug]:
        parts.append(f"Example ({label}):\n{code}\nAnswer: {label}")
    return "\n\n".join(parts)


def load_samples():
    samples = []
    for case_dir in sorted(p for p in CASES_DIR.iterdir() if (p / "case.json").is_file()):
        meta = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
        bug = meta["category"]
        samples.append((meta["id"], "vuln.py", bug, True, case_dir / "vuln.py"))
        samples.append((meta["id"], "fixed.py", bug, False, case_dir / "fixed.py"))
    return samples


def main():
    samples = load_samples()
    out = open(RESULTS_FILE, "w", newline="", encoding="utf-8")
    results = csv.writer(out)
    results.writerow(["case", "file", "category", "real vulnerability", "ai said vulnerable", "ai answer"])

    caught = false_alarms = missed = correctly_cleared = 0
    for case_id, filename, bug, is_vulnerable, path in samples:
        code = path.read_text(encoding="utf-8")
        question = (
            f"Here are examples of code with and without {BUG_NAMES[bug]}.\n\n"
            f"{example_block(bug)}\n\n"
            f"Does this code contain {BUG_NAMES[bug]}? Reply with only YES or NO.\n\n"
            f"{code}"
        )
        answer = ask(question)
        final = answer.split("</think>")[-1].strip(" \n\t*").upper()
        said_yes = final.startswith("YES")

        if said_yes and is_vulnerable:
            caught += 1
        elif said_yes:
            false_alarms += 1
        elif is_vulnerable:
            missed += 1
        else:
            correctly_cleared += 1
        print(case_id, filename, "| key:", is_vulnerable, "| AI:", "yes" if said_yes else "no")
        results.writerow([case_id, filename, bug, is_vulnerable, said_yes, answer.strip()])
        out.flush()

    precision = caught / (caught + false_alarms) if caught + false_alarms else 0
    recall = caught / (caught + missed) if caught + missed else 0
    print("caught:", caught, "| false alarms:", false_alarms, "| missed:", missed, "| correctly cleared:", correctly_cleared)
    print("precision:", precision)
    print("recall:", recall)
    print("results saved to", RESULTS_FILE)
    out.close()


if __name__ == "__main__":
    main()
