# Early work: the first project plan (not used for the final results)

> This is the original README of this repository. It describes the first plan: a 157-file detection set (OWASP Benchmark Python and CodeQL JavaScript) and the scripts at the top level of the repository. The final results do **not** come from these scripts. They come from the 68-file and real-world evaluations in [`final/`](final/README.md). This page is kept so the earlier work stays documented.

Can a team of AI helpers find and fix web security bugs better than asking an AI once?

Everything uses one local model, `qwen3.5:4b`, through Ollama. Three bug types: SQL injection, cross-site scripting (XSS) and command injection.

The project has two halves, and each one compares "ask once" against "the team":

| | Ask once | The team |
|---|---|---|
| **Find bugs** (157 files) | `baseline.py`, `fewshot.py` | `agent_detect.py` |
| **Fix bugs** (9 programs) | `patch-eval/patch_baseline.py` | `patch-eval/agent_loop.py` |

## The test files

**157 files for finding bugs.** 125 Python files from [OWASP Benchmark for Python](https://github.com/OWASP-Benchmark/BenchmarkPython) (`BenchmarkPython/`, a submodule) and 32 JavaScript files from GitHub's CodeQL examples (`js-examples/`). The answer keys are `BenchmarkPython/expectedresults-0.1.csv` and `javascript-answers.csv`. Many of the JavaScript files contain comments like `// BAD:` that give the answer away, so every script strips those comments before showing the code to the model (see `datasets.py`).

**9 programs for fixing bugs.** In `patch-eval/cases/`, three per bug type. Each folder has `vuln.py` (the bug), `fixed.py` (a known-good fix), `test_functional.py` (normal use still works) and `test_security.py` (the attack is blocked). The 157 files above can't run on their own, so fixes are scored on these 9 instead.

| Case | Bug | What varies |
|---|---|---|
| `sqli_books` | SQL injection | User text is pasted into a `DELETE` with `%` formatting |
| `sqli_login` | SQL injection | Username and password are concatenated into a `SELECT` |
| `sqli_search` | SQL injection | Search text is concatenated into a `LIKE` query |
| `xss_hello` | XSS | A username is concatenated into HTML |
| `xss_profile` | XSS | Name and bio are concatenated into a page |
| `xss_comment` | XSS | A list of comments is concatenated into `<li>` tags |
| `cmdi_ls` | Command injection | A path is concatenated into `ls` through the shell |
| `cmdi_echo` | Command injection | A host name is concatenated into `echo` through the shell |
| `cmdi_count` | Command injection | A path is concatenated into `wc -l` through the shell |

## How the team works

**Finding bugs** (`agent_detect.py`), for each file:

1. Code scan, no AI: Python's parser (AST) lists calls to risky functions such as `cursor.execute` or `subprocess.run`. For JavaScript, a pattern search does the same.
2. Auditor: the model reads the code and the risky lines and writes a JSON report (vulnerable or not, where the input comes from, the dangerous line, why).
3. Verifier: if the auditor says "vulnerable", a second call checks the claim and answers CONFIRMED or REJECTED. This is meant to cut false alarms.

The results file keeps the auditor's answer and the final answer, so you can show what the verifier adds.

**Fixing bugs** (`patch-eval/agent_loop.py`), for each program:

1. Auditor: writes a JSON report (function, line, dangerous call, how to fix it).
2. Patcher: rewrites the file from the report.
3. Sandbox: runs the functional and security tests on the new file in a temporary folder.
4. Retry loop: if the tests fail, the result and test output go back to the patcher, for up to 2 more tries.

## Setup

Use a Mac or Linux machine. On Windows, `cmdi_ls` fails even with a correct fix, because Windows has no `ls` command.

1. Install Python 3 and [Ollama](https://ollama.com), and keep the Ollama app open.
2. Get the model:

   ```bash
   ollama pull qwen3.5:4b
   ollama list        # qwen3.5:4b must be listed
   ```

3. Clone the repo with the Python benchmark:

   ```bash
   git clone --recurse-submodules https://github.com/h-abou/EC521_FinalProject.git
   cd EC521_FinalProject
   ls BenchmarkPython/testcode | head    # must not be empty
   ```

   If it's empty, run `git submodule update --init --recursive`.

## Run everything, in order

Run one script at a time, since the model can only do one job at a time. Keep the laptop plugged in and stop it from sleeping. Each script prints its scores at the end and saves a CSV.

| # | Command (from the project folder) | What it does | Output | Rough time |
|---|---|---|---|---|
| 0 | `python3 patch-eval/run_eval.py` | Checks the tests themselves, no AI. Every `vuln.py` must show `still_vulnerable` and every `fixed.py` `patched`. | `patch-eval/results-patch.csv` | 1 minute |
| 1 | `python3 baseline.py` | Find bugs, ask once | `results.csv` | hours |
| 2 | `python3 fewshot.py` | Find bugs, ask once with examples (skips the 6 example files) | `results-fewshot.csv` | hours |
| 3 | `python3 agent_detect.py` | Find bugs, the team | `results-agent-detect.csv` | longest (up to 2 calls per file) |
| 4 | `python3 baseline_nine.py` | Optional: find bugs, ask once, on the 9 programs (18 files) | `results-nine.csv` | minutes |
| 5 | `python3 fewshot_nine.py` | Optional: same with examples | `results-nine-fewshot.csv` | minutes |
| 6 | `cd patch-eval && python3 patch_baseline.py` | Fix bugs, ask once | `patch-eval/results-patch-baseline.csv`, fixes in `patch-eval/patches/` | ~30 minutes |
| 7 | `cd patch-eval && python3 agent_loop.py` | Fix bugs, the team with retries | `patch-eval/results-agent.csv`, fixes and full transcripts in `patch-eval/patches-agent/` | ~1 hour |

Tips:

- Add `2>&1 | tee <name>-log.txt` to any command to keep a copy of what it prints.
- `baseline.py` and `fewshot.py` start their CSV over on every run. `agent_detect.py` picks up where it stopped, so to start it from scratch, delete `results-agent-detect.csv` first.
- If the model times out on one file, the scripts note the error and move on. Check the "empty or error" count each script prints at the end.

## What goes in the report

| Proposal metric | Where it comes from |
|---|---|
| Detection precision and recall, ask once | `results.csv`, `results-fewshot.csv` |
| Precision and recall improvement from the team | `results-agent-detect.csv` (auditor only and full team) against step 1 |
| Patch failure rate, ask once | `patch-eval/results-patch-baseline.csv` (share not `patched`) |
| Patch pass rate, the team | `patch-eval/results-agent.csv`, `final_verdict` column |
| Closed-loop convergence | `patch-eval/results-agent.csv`, `saved_by_retry` column |
| Execution overhead | `model calls` / `model_calls` and `seconds` columns in the agent and patch CSVs |

To compare ask-once with the team fairly, compute both on the same 151 files: leave out the 6 JavaScript files `fewshot.py` uses as examples.

State these changes from the proposal plainly:

- The detection set is 157 files from OWASP Benchmark Python and CodeQL JavaScript, not 100 files from OWASP and Juliet. Juliet is mostly C, C++ and Java, which don't match the Python and JavaScript web bugs studied here.
- Fixes are scored on 9 runnable Python programs, not on the detection files, which can't run on their own.
- The sandbox is a temporary folder on the same machine, not an isolated container.
- Every prompt names the bug type to look for, for both ask-once and the team.

## If it errors

- `ollama: command not found`: install Ollama and open a new terminal.
- `Connection refused` or port `11434`: open the Ollama app.
- `FileNotFoundError` for `BenchmarkPython`: run the submodule step in Setup.
- A run looks frozen: the first file loads the model, which can take a few minutes. Stop with Ctrl+C only if nothing prints for about 10 minutes.
