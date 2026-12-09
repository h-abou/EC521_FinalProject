# EC521 Final Project

This repo measures one local model (`qwen3.5:4b` through Ollama) on three web bugs: SQL injection, XSS, and command injection.

There are two jobs:

1. **Quiz.** The model only reads code and answers YES or NO. It does not run the code.
2. **Fix.** The model rewrites a small program. Tests then check that normal use still works and the attack is blocked.

Everyone must use the same model: `qwen3.5:4b`.

## The two sets of files

**Original snippets (quiz only).** About 125 Python files from OWASP Benchmark for Python, and 32 JavaScript files from CodeQL. These are Flask routes and incomplete examples. They cannot be executed by themselves, so they are not used for patches. Scripts: `baseline.py` (ask once) and `fewshot.py` (ask with examples).

**Nine runnable programs (quiz and fixes).** In `patch-eval/cases/`. Each folder has `vuln.py` (bug), `fixed.py` (a known-good repair), `test_functional.py`, and `test_security.py`. The TA approved using these nine for patch scores. Detection on these same nine is what we compare against the fixer.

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

Three bug types, three different shapes of each.

## Install

Python 3, and [Ollama](https://ollama.com) open in the background.

```bash
ollama pull qwen3.5:4b
ollama list
```

Clone this repo (the Python benchmark is a submodule):

```bash
git clone --recurse-submodules https://github.com/h-abou/EC521_FinalProject.git
cd EC521_FinalProject
```

If `BenchmarkPython` is empty:

```bash
git submodule update --init --recursive
```

If that still fails:

```bash
rm -rf BenchmarkPython
git clone https://github.com/OWASP-Benchmark/BenchmarkPython
```

## What to run, in order

Run one script at a time. Do not run two while Ollama is busy. Plug the laptop in.

### 1. Quiz on the original snippets (optional extra table)

Ask once. This is the long run (about 157 files):

```bash
python3 baseline.py 2>&1 | tee run-log.txt
```

Ask with examples. Skips the 6 JavaScript files used as examples:

```bash
python3 fewshot.py 2>&1 | tee fewshot-log.txt
```

Keep `results.csv` and `results-fewshot.csv`. Rename them with your name before another run, because a new run overwrites the file.

### 2. Quiz on the same 9 programs used for fixes

18 files: each program's `vuln.py` (vulnerable) and `fixed.py` (safe).

```bash
python3 baseline_nine.py 2>&1 | tee nine-log.txt
python3 fewshot_nine.py 2>&1 | tee nine-fewshot-log.txt
```

Writes `results-nine.csv` and `results-nine-fewshot.csv`.

`fewshot_nine.py` shows tiny examples written inside the script. It does not show the 9 programs as examples.

### 3. Check that the tests themselves are right

This does not call the model. It should print `still_vulnerable` for every `vuln.py` and `patched` for every `fixed.py`.

```bash
python3 patch-eval/run_eval.py
```

### 4. One-shot patch

The model rewrites each `vuln.py` once. Tests score the rewrite.

```bash
python3 patch_nine.py 2>&1 | tee patch-log.txt
```

Fixes land in `patch-eval/patches/`. Scores land in `results-patches.csv`.

| verdict | meaning |
|---|---|
| patched | normal use works and the attack is blocked |
| still_vulnerable | normal use works, attack still works |
| broken | normal use broke |
| error | no code came back, or the tests crashed |

Patch failure rate is printed at the end. It is the share of the 9 that are not `patched`.

### 5. Three-step fixer (the system in the proposal)

For each `vuln.py`:

1. Auditor: the model writes a short bug note.
2. Patcher: the model rewrites the file.
3. Sandbox: the same functional and security tests run.

If the tests fail, the error goes back to the patcher. It may try again up to two more times.

```bash
python3 agents.py 2>&1 | tee agents-log.txt
```

Final files: `patch-eval/patches-agent/`. Scores: `results-agents.csv`. The `attempts` column is how many rewrites it took (1 means the first try passed).

## What to put in the report

- Original-snippet quiz: precision and recall from `results.csv` and `results-fewshot.csv`, labeled as a separate table.
- Nine-program quiz: precision and recall from `results-nine.csv` and `results-nine-fewshot.csv`.
- One-shot patches: `results-patches.csv`.
- Three-step fixer: `results-agents.csv`, including how many files passed only after a retry.
- One paragraph on the table above: three bug types, three variants each.
- Say plainly that patch scores are on these 9 programs, not on the OWASP or CodeQL files.

## If it errors

- `ollama: command not found` — install Ollama, open a new terminal.
- `Connection refused` or port `11434` — open the Ollama app.
- `FileNotFoundError` for `BenchmarkPython` — clone step above. Only `baseline.py` and `fewshot.py` need that folder.
- `FileNotFoundError` for `js-examples` — `code_path` in `baseline.py` must be:

```python
def code_path(language, name, cwe):
    if language == "python":
        return f"BenchmarkPython/testcode/{name}.py"
    return f"js-examples/{name}.js"
```

- A run looks frozen — the first file loads the model. Wait a few minutes. Stop with Ctrl+C only if nothing prints for about 10 minutes. Rows already written stay in the CSV until you start that script again.
