#!/usr/bin/env python3
"""Agent pipeline, DETECTION mode: compare with the one-try baseline on every labeled file.

For each file:
  1. AST step   - (Python) parse the code and list calls to risky functions ("sinks"), e.g.
                  cursor.execute, subprocess.*, os.system, render_template_string, Markup.
                  (JavaScript) list lines that contain known sinks. No AI.
  2. Auditor    - AI gets the code + the risky lines and writes a JSON report:
                  vulnerable yes/no, where the untrusted input comes from, which sink, why.
  3. Verifier   - only if the auditor said "vulnerable": a second AI call checks the report
                  against the code and answers CONFIRMED or REJECTED (cuts false alarms).
  Final answer  = auditor said vulnerable AND verifier confirmed.

The CSV keeps both the auditor-only answer and the final answer, so the report can show
what the verifier adds (an ablation). Re-running resumes where it stopped.

Run from the EC521_FinalProject folder (needs datasets.py next to it):
    python agent_detect.py                       # all 241 files
    python agent_detect.py --datasets secllmholmes
Output: results-agent-detect.csv and precision/recall/F1 tables.
"""
import argparse
import ast
import csv
import json
import re
import time
import urllib.request
from pathlib import Path

from datasets import load, print_scores, read_code

MODEL = "qwen3.5:4b"
BUG_NAMES = {"sqli": "SQL injection", "xss": "cross-site scripting (XSS)", "cmdi": "OS command injection"}
OUT = Path("results-agent-detect.csv")

PY_SINKS = {
    "sqli": {"execute", "executemany", "executescript", "raw", "text", "extra", "query"},
    "cmdi": {"system", "popen", "Popen", "run", "call", "check_call", "check_output", "getoutput",
             "getstatusoutput", "spawn", "spawnl", "execv", "execl"},
    "xss": {"render_template_string", "Markup", "make_response", "Response", "write", "format_html",
            "mark_safe", "render", "send"},
}
JS_SINKS = {
    "sqli": r"\.(query|execute|raw)\s*\(",
    "cmdi": r"\b(exec|execSync|spawn|spawnSync|execFile|execFileSync)\s*\(",
    "xss": r"(innerHTML|outerHTML|document\.write|\.html\s*\(|\.append\s*\(|res\.send|res\.write|\$\()",
}

AUDITOR = """You are a security auditor. Decide whether this {lang} code contains {bug}.
Treat data from users (HTTP request parameters, headers, cookies, form fields, function arguments
that come from users, environment, files) as untrusted. A vulnerability exists only if untrusted
data can reach a dangerous operation without proper protection (parameterized queries, escaping,
argument lists without a shell, strict allow-lists).

An automatic scan found these possibly risky lines:
{hints}

Reply with ONLY a JSON object:
{{"vulnerable": true or false, "source": "where untrusted data enters", "sink": "the dangerous line",
  "reason": "one sentence"}}

```{lang}
{code}
```"""

VERIFIER = """You are a second security reviewer checking another analyst's claim.
The analyst says this {lang} code contains {bug}:
{report}

Check the code carefully. Is the claim correct: does untrusted data really reach that sink
WITHOUT effective protection (for example, is it actually parameterized, escaped, constant,
overwritten, or unreachable)? Reply with only one word: CONFIRMED or REJECTED.

```{lang}
{code}
```"""


def ask(prompt, timeout=600):
    body = json.dumps({"model": MODEL, "stream": False, "messages": [{"role": "user", "content": prompt}],
                       "options": {"temperature": 0, "num_ctx": 16384}}).encode()
    request = urllib.request.Request("http://localhost:11434/api/chat", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as reply:
        return json.load(reply)["message"]["content"].split("</think>")[-1].strip()


def ask_retry(prompt):
    """Ask; if the answer is empty, ask once more. Returns (answer, calls)."""
    answer = ask(prompt)
    if answer:
        return answer, 1
    return ask(prompt), 2


def sink_hints(code, language, category):
    lines = code.splitlines()
    found = []
    if language == "python":
        try:
            tree = ast.parse(code)
        except SyntaxError:
            tree = None
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    func = node.func
                    name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
                    if name in PY_SINKS[category]:
                        found.append(node.lineno)
                elif category == "xss" and isinstance(node, ast.Return) and node.value is not None \
                        and not isinstance(node.value, ast.Constant):
                    found.append(node.lineno)          # HTML returned to the browser
    else:
        pattern = re.compile(JS_SINKS[category])
        found = [i + 1 for i, line in enumerate(lines) if pattern.search(line)]
    found = sorted(set(found))[:15]
    if not found:
        return "(none found automatically; read the whole file)"
    return "\n".join(f"line {n}: {lines[n - 1].strip()}" for n in found if 0 < n <= len(lines))


def parse_report(text):
    match = re.search(r"\{.*\}", text, re.S)
    if match:
        try:
            report = json.loads(match.group(0))
            return bool(report.get("vulnerable")), report
        except (json.JSONDecodeError, AttributeError):
            pass
    said = bool(re.search(r'"?vulnerable"?\s*:\s*true', text, re.I)) or text.upper().startswith("YES")
    return said, None


def analyse(item):
    code = read_code(item)
    lang, bug = item["language"], BUG_NAMES[item["category"]]
    start, calls = time.time(), 0

    hints = sink_hints(code, lang, item["category"])
    audit, n = ask_retry(AUDITOR.format(lang=lang, bug=bug, hints=hints, code=code))
    calls += n
    auditor_yes, report = parse_report(audit)

    verdict = ""
    final = False
    if auditor_yes:
        report_text = json.dumps(report, indent=1) if report else audit[:1500]
        verdict, n = ask_retry(VERIFIER.format(lang=lang, bug=bug, report=report_text, code=code))
        calls += n
        final = verdict.strip(" *\n").upper().startswith("CONFIRMED")
    return {
        "auditor said vulnerable": auditor_yes,
        "ai said vulnerable": final,
        "auditor empty": not audit,
        "verifier answer": verdict[:40],
        "risky lines found": 0 if hints.startswith("(none") else hints.count("\n") + 1,
        "model calls": calls,
        "seconds": round(time.time() - start, 1),
        "auditor report": audit[:2000],
    }


FIELDS = ["dataset", "language", "name", "category", "cwe", "source", "real vulnerability",
          "auditor said vulnerable", "ai said vulnerable", "auditor empty", "verifier answer",
          "risky lines found", "model calls", "seconds", "auditor report"]


def read_done():
    if not OUT.exists():
        return []
    rows = list(csv.DictReader(open(OUT, encoding="utf-8")))
    for r in rows:
        for k in ("real vulnerability", "auditor said vulnerable", "ai said vulnerable"):
            r[k] = r[k] == "True"
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--datasets", nargs="+", default=["owasp-python", "codeql-js", "secllmholmes"])
    args = parser.parse_args()

    rows = read_done()
    done = {(r["dataset"], r["name"]) for r in rows}
    items = [it for it in load(args.datasets) if (it["dataset"], it["name"]) not in done]
    print(f"{len(done)} already done, {len(items)} to go", flush=True)

    new_file = not OUT.exists()
    with OUT.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        if new_file:
            writer.writeheader()
        for i, it in enumerate(items, 1):
            row = {k: it[k] for k in ("dataset", "language", "name", "category", "cwe", "source")}
            row["real vulnerability"] = it["vulnerable"]
            try:
                row.update(analyse(it))
            except Exception as exc:                       # timeout etc.: record and move on
                row.update({"auditor said vulnerable": False, "ai said vulnerable": False,
                            "auditor empty": True, "verifier answer": f"ERROR: {exc}"[:40],
                            "risky lines found": 0, "model calls": 0, "seconds": 0, "auditor report": ""})
            writer.writerow(row)
            handle.flush()
            rows.append(row)
            print(f"[{i}/{len(items)}] {it['dataset']:12} {it['name'][:40]:40} key={it['vulnerable']!s:5} "
                  f"auditor={'yes' if row['auditor said vulnerable'] else 'no ':3} "
                  f"final={'yes' if row['ai said vulnerable'] else 'no ':3} ({row['seconds']}s)", flush=True)

    rows = [r for r in rows if r["dataset"] in args.datasets]
    print("\n=== Auditor only (no verifier) ===")
    print_scores(rows, said="auditor said vulnerable")
    print("\n=== Full agent pipeline (auditor + verifier) ===")
    print_scores(rows, said="ai said vulnerable")
    print(f"\nempty/error auditor answers: {sum(str(r['auditor empty']) == 'True' for r in rows)}")
    print("results saved to", OUT)


if __name__ == "__main__":
    main()
