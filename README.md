# EC521 Final Project — for the group

This repo is the **bug-finding baseline**. A script sends each labeled file to a local AI (Ollama) and asks yes/no: does this file have SQL injection, XSS, or command injection? It grades the answer and saves a spreadsheet.

If you can run `baseline.py` and get `results.csv`, your part of the baseline is done.

## Already done

- Python files + Python answer key (`BenchmarkPython/`)
- 32 JavaScript files (`js-examples/`) + JavaScript answer key (`javascript-answers.csv`)
- Script: `baseline.py` (model name: `qwen3.5:4b`)

## Your job with this repo

1. Get it running on your laptop.
2. Let it finish (takes hours).
3. Save `results.csv` and the printed precision/recall.
4. Put those in the shared folder and **rename the file with your name** so nobody overwrites it.

---

## How to run (do this in order)

### 1. Install Ollama

Download https://ollama.com and open the app so it stays running.

```bash
ollama pull qwen3.5:4b
ollama list

If it errors

ollama: command not found → install Ollama, open a new terminal
Connection refused / port 11434 → open the Ollama app
missing BenchmarkPython/testcode → do the clone/submodule steps above
missing js-examples/... → you didn’t fix code_path in step 3
What’s left for the rest of the project (not this script)
The proposal is not finished when this run completes. Next, in order:

A. Few-shot baseline
Same script, but the prompt includes 1–2 example files and answers first. Same results.csv format. Compare precision/recall to this run.

B. Tests for the vulnerable files
For files the answer key marks true, we need:

a test that the program still works (functional)
a test that an attack works before the fix and fails after (security)
Without these we cannot score patches.

C. Patch baseline
Ask the model to fix the vulnerable files. Run the tests from B. Record: did it compile, did function tests pass, is the bug gone? That’s “patch failure rate.”

D. The actual system (the agents)

Auditor: find the bug, write a JSON report (can use AST + the model)
Patch generator: write a small fix from that report
Sandbox: apply the patch, run the tests from B
Loop: if tests fail, send the error back, retry up to 2 times
E. Compare A/C vs D on the same files
Report:

precision / recall (agents vs single prompt)
% of patches that pass tests
how many failed patches the retry loop saved
time / how many model calls

F. Write the report
Use results-*.csv from this repo for the “ask once” numbers. Add tables from A–E. Mention data sources in one sentence: Python from OWASP Benchmark Python, JavaScript from CodeQL examples (we dropped NoSQL and useless-cat).




