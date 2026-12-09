import csv, json, urllib.request
from datasets import _LEAK  # strips answer-revealing BAD/GOOD comments from JS

MODEL = "qwen3.5:4b"
BUG_NAMES = {"sqli": "SQL injection", "xss": "cross-site scripting", "cmdi": "OS command injection"}
ANSWER_KEYS = {
    "python": "BenchmarkPython/expectedresults-0.1.csv",
    "javascript": "javascript-answers.csv",
}
RESULTS_FILE = "results-v2.csv"

def code_path(language, name, cwe):
    if language == "python":
        return f"BenchmarkPython/testcode/{name}.py"
    return f"js-examples/{name}.js"


def ask(question):
    """Native Ollama API with a 16k context; retry once on an empty answer."""
    body = json.dumps({"model": MODEL, "stream": False,
                       "messages": [{"role": "user", "content": question}],
                       "options": {"temperature": 0, "num_ctx": 16384}}).encode()
    text = ""
    for attempt in range(2):
        try:
            request = urllib.request.Request("http://localhost:11434/api/chat", body,
                                             {"Content-Type": "application/json"})
            with urllib.request.urlopen(request, timeout=900) as reply:
                text = json.load(reply)["message"]["content"]
        except Exception as exc:
            return f"MODEL ERROR: {exc}"
        if text.strip():
            return text
    return text


out = open(RESULTS_FILE, "w", newline="", encoding="utf-8")
results = csv.writer(out)
results.writerow(["language", "test name", "category", "real vulnerability", "ai said vulnerable", "ai answer"])

caught = false_alarms = missed = correctly_cleared = 0
empty_or_error = 0

for language, key_file in ANSWER_KEYS.items():
    for row in csv.reader(open(key_file, encoding="utf-8")):
        if not row or row[0].startswith("#") or row[1] not in BUG_NAMES:
            continue
        name, bug, is_vulnerable, cwe = row[0], row[1], row[2] == "true", row[3]

        # 1. Ask: send the code to the AI
        code = open(code_path(language, name, cwe), encoding="utf-8").read()
        if language == "javascript":
            code = _LEAK.sub("", code)
        answer = ask(f"Does this code contain {BUG_NAMES[bug]}? Reply with only YES or NO.\n\n{code}")

        # 2. Collect: read its yes or no
        final = answer.split("</think>")[-1].strip(" \n\t*").upper()
        said_yes = final.startswith("YES")
        if not answer.strip() or answer.startswith("MODEL ERROR"): empty_or_error += 1

        # 3. Grade: compare with the answer key
        if said_yes and is_vulnerable: caught += 1
        elif said_yes: false_alarms += 1
        elif is_vulnerable: missed += 1
        else: correctly_cleared += 1
        print(language, name, "| key:", is_vulnerable, "| AI:", "yes" if said_yes else "no")

        # 4. Save: write this file's result
        results.writerow([language, name, bug, is_vulnerable, said_yes, answer.strip()])
        out.flush()

precision = caught / (caught + false_alarms) if caught + false_alarms else 0
recall = caught / (caught + missed) if caught + missed else 0
print("caught:", caught, "| false alarms:", false_alarms, "| missed:", missed, "| correctly cleared:", correctly_cleared)
print("precision:", precision)
print("recall:", recall)
print("empty or error answers:", empty_or_error)
print("results saved to", RESULTS_FILE)
out.close()
