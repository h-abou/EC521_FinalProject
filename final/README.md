# EC521 final project: LLM vulnerability detection and repair

Team: Sreeram Maguluri, Fanyou Wu, Hala Aboushhiwa.

**How to review:** read this README next to the final report. Every number in the report and on the slides comes from the CSVs in `results/`. `code/build_deck.py` computes the detection, fixing and cost numbers, and `code/count_tokens.py` computes the token counts.

This folder holds everything behind the final report and presentation: the code that was actually run, the data exactly as the model saw it, every result file, every prompt and answer, the run logs and the trials we did not use. The numbers in the results section below are computed from the CSVs in `results/`. They were not typed by hand.

## 1. What the project is

We test whether a small language model, run locally, can **find** and **fix** three classic injection bugs in Python code:

- SQL injection (CWE-89)
- cross-site scripting (CWE-79)
- OS command injection (CWE-78)

The model is `qwen3.5:4b`, served by Ollama on a laptop GPU.

We compare four methods on the same files:

| Method | What it does |
|---|---|
| Bandit | Rule-based Python security scanner. It flags problems but does not fix them. |
| Semgrep | Pattern-based scanner with community rules. It also only flags. |
| One-shot | One prompt: "Does this code contain <bug type>? If yes, return the fixed file." |
| Agent (ours) | Several steps (below). |

The agent works in five steps:

1. **AST hints:** a quick syntax-tree pass lists risky calls.
2. **Auditor:** decides whether the file is vulnerable and names the source, the sink and the reason.
3. **Verifier:** a second opinion that must answer CONFIRMED or REJECTED.
4. **Patcher:** writes the complete fixed file.
5. **Sandbox tests:** a functional test and an attack test run on the patch. If either fails, the test result goes back to the Patcher, up to 2 retries.

Research questions:

1. **Detection:** do LLMs beat the classic scanners at finding these bugs?
2. **Repair:** are the fixes real? Every patch is run: the program must still work (functional test) and the exploit must be blocked (attack test).
3. **Agent vs one prompt:** does the multi-step agent do better than a single prompt?

## 2. Why we made each choice

**Python only.** All three bug types are common in Python web code. Python also has the benchmarks we needed (SecLLMHolmes, OWASP Benchmark for Python), and one language keeps the tests and scanners consistent.

**The 68-file evaluation set (experiment 1).** It has 37 vulnerable and 31 safe files, from three sources:

| Source | Files | SQLi vuln + safe | XSS vuln + safe | CMDi vuln + safe |
|---|---|---|---|---|
| Our 9 standalone programs, each with its fixed twin | 18 | 3 + 3 | 3 + 3 | 3 + 3 |
| SecLLMHolmes (Ullah et al., IEEE S&P 2024): originals, trivial and non-trivial variants | 26 | 9 + 7 | 7 + 3 | none |
| OWASP Benchmark, Python edition | 24 | 4 + 4 | 4 + 4 | 4 + 4 |
| **Total** | **68** | **16 + 14** | **14 + 10** | **7 + 7** |

- **Tests:** 40 of the 68 files have runnable functional and attack tests (23 vulnerable, 17 safe). Fixing is scored on those. The OWASP files have labels but no runnable tests, so they count for detection only.
- **Why fixed twins:** a safe version of the same program measures false alarms on code that looks almost the same. Without them, a method that says "vulnerable" every time would look perfect.
- **How the groups vary:** the 9 programs use different queries, HTML sinks and shell commands. In SecLLMHolmes:
  - the trivial variants only rename variables (A1) or add dead code (A6);
  - the A3 files and one A5 file are byte-identical to the originals, so they act as a consistency re-test;
  - the other A5 file adds a second unescaped output.

  The OWASP handlers pass the input through maps, lists or configparser. Their safe twins look the same but overwrite the value with a constant, or use ? placeholders or html.escape.

**Answer-leak checks.**
- The prompt never shows a file name. We checked every saved prompt: none contains `vuln.py`, `fixed.py`, `_vuln` or `_fixed`.
- A search of all 68 files for words like vulnerable, fixed, safe, sanitize, inject and CWE in comments found one leak. The `sqli_books` docstring said "Vulnerable: ..." in one file and "Fixed: ..." in the other. We changed line 1 of both to a neutral `"""Delete a book by title."""`. The originals are in `old-tests/before-docstring-fix/`.
- One-shot had already seen the leaking versions, so we re-ran those 2 files. The result did not change: vuln.py was patched, fixed.py was not flagged. The agent read the neutral version from the start.
- When a patch fails, the agent's feedback is only the test verdict and the last part of the test output. It never sees the reference fix.

**Model settings.**
- Temperature 0, so the runs are repeatable.
- 16k context.
- Thinking mode on. The `<think>` part is removed before grading.
- **Each model call is capped at 4 minutes (240 s).** The model sometimes gets stuck in a thinking loop and never answers. In the final runs, no answered call took longer than about 233 s. A call that hits the cap counts as "no answer", which means "not vulnerable".
- The cap was added during the one-shot run. One-shot rows 1-28 ran with a 15-minute limit and 1 retry. The saved transcripts show that no call longer than 4 minutes produced an answer, so the 4-minute rule gives the same result for those rows. See `logs/notes.txt`.

**Few-shot prompting was dropped** for lack of time. Its partial run is kept in `old-tests/fewshot-skipped/` and is not used.

**Why we built the 10 real-world programs (experiment 2).**
- One-shot looked almost perfect on short textbook files, so we needed harder code.
- The TA also asked for coverage of the three types with variation within each.
- We wrote 10 programs of 50-90 lines: 7 have a real bug hidden among safe code, and 3 are decoys that look dangerous but are safe.
- Fanyou ran them on a separate GPU machine with the same model and settings (v1).
- v1 lost several agent answers to empty model replies. So v2 changes one thing for both methods: if the model returns an empty reply, ask again, up to 2 times (`EC521_EMPTY_RETRIES=2`).

## 3. Results

### Experiment 1: detection on all 68 files

| Method | n | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|---|
| Bandit | 68 | 22 | 8 | 15 | 23 | 0.73 | 0.59 | 0.66 |
| Semgrep | 68 | 11 | 6 | 26 | 25 | 0.65 | 0.30 | 0.41 |
| One-shot | 68 | 35 | 7 | 2 | 24 | 0.83 | 0.95 | 0.89 |
| Agent | 68 | 32 | 2 | 5 | 29 | 0.94 | 0.86 | 0.90 |
| Agent, Auditor only (no Verifier) | 68 | 33 | 5 | 4 | 26 | 0.87 | 0.89 | 0.88 |

### Experiment 1: detection F1 by dataset (precision / recall / F1)

| Method | patch-eval | secllmholmes | owasp-python |
|---|---|---|---|
| Bandit | 1.00 / 0.67 / **0.80** (TP 6, FP 0, FN 3) | 1.00 / 0.50 / **0.67** (TP 8, FP 0, FN 8) | 0.50 / 0.67 / **0.57** (TP 8, FP 8, FN 4) |
| Semgrep | 1.00 / 0.33 / **0.50** (TP 3, FP 0, FN 6) | 0.75 / 0.38 / **0.50** (TP 6, FP 2, FN 10) | 0.33 / 0.17 / **0.22** (TP 2, FP 4, FN 10) |
| One-shot | 1.00 / 1.00 / **1.00** (TP 9, FP 0, FN 0) | 0.93 / 0.88 / **0.90** (TP 14, FP 1, FN 2) | 0.67 / 1.00 / **0.80** (TP 12, FP 6, FN 0) |
| Agent | 1.00 / 0.89 / **0.94** (TP 8, FP 0, FN 1) | 0.93 / 0.88 / **0.90** (TP 14, FP 1, FN 2) | 0.91 / 0.83 / **0.87** (TP 10, FP 1, FN 2) |
| Agent, Auditor only (no Verifier) | 1.00 / 0.89 / **0.94** (TP 8, FP 0, FN 1) | 0.93 / 0.88 / **0.90** (TP 14, FP 1, FN 2) | 0.73 / 0.92 / **0.81** (TP 11, FP 4, FN 1) |

### Experiment 1: detection F1 by bug type (precision / recall / F1)

| Method | sqli | xss | cmdi |
|---|---|---|---|
| Bandit | 0.79 / 0.94 / **0.86** (TP 15, FP 4, FN 1) | 0.00 / 0.00 / **0.00** (TP 0, FP 0, FN 14) | 0.64 / 1.00 / **0.78** (TP 7, FP 4, FN 0) |
| Semgrep | 0.00 / 0.00 / **0.00** (TP 0, FP 0, FN 16) | 0.75 / 0.43 / **0.55** (TP 6, FP 2, FN 8) | 0.56 / 0.71 / **0.63** (TP 5, FP 4, FN 2) |
| One-shot | 1.00 / 0.88 / **0.93** (TP 14, FP 0, FN 2) | 0.82 / 1.00 / **0.90** (TP 14, FP 3, FN 0) | 0.64 / 1.00 / **0.78** (TP 7, FP 4, FN 0) |
| Agent | 1.00 / 0.75 / **0.86** (TP 12, FP 0, FN 4) | 0.93 / 0.93 / **0.93** (TP 13, FP 1, FN 1) | 0.88 / 1.00 / **0.93** (TP 7, FP 1, FN 0) |
| Agent, Auditor only (no Verifier) | 1.00 / 0.81 / **0.90** (TP 13, FP 0, FN 3) | 0.87 / 0.93 / **0.90** (TP 13, FP 2, FN 1) | 0.70 / 1.00 / **0.82** (TP 7, FP 3, FN 0) |

### Experiment 1: fixing (vulnerable programs that have functional + attack tests)

| Method | Vulnerable with tests | Detected | Patched on first try | Patched in the end | Broken | Still vulnerable | Safe programs with tests flagged |
|---|---|---|---|---|---|---|---|
| One-shot | 23 | 22 | 20 | 20 | 2 | 0 | 0 of 17 |
| Agent | 23 | 20 | 18 | 20 | 0 | 0 | 0 of 17 |

### Experiment 1: cost and reliability

| Method | Model calls (logged) | Calls per file | Timed-out calls (4-min cap) | Empty replies | Total wall time | Average per file |
|---|---|---|---|---|---|---|
| One-shot | 68 | 1.03 | 5 | 2 | 2.41 h | 128 s |
| Agent | 129 | 1.90 | 16 | 0 | 4.14 h | 219 s |

Bandit and Semgrep scan all 68 files in seconds.

### Token usage (measured)

Tokens were counted after the runs from the saved transcripts with the real Qwen3.5 tokenizer (`code/count_tokens.py`). Input tokens are each call's messages passed through the model's chat template, which is what Ollama feeds the model. Output tokens are the visible reply only: the `<think>` text was not saved, so thinking tokens are **not** included, and the true totals are higher.

| Run | Method | Files | Model calls | Input tokens | Visible output tokens | Total | Total per file |
|---|---|---|---|---|---|---|---|
| Experiment 1 (68 files) | One-shot | 68 | 68 | 21,534 | 12,126 | **33,660** | 495 |
| Experiment 1 (68 files) | Agent | 68 | 129 | 53,828 | 7,526 | **61,354** | 902 |
| Experiment 2, Fanyou v1 | One-shot | 10 | 10 | 5,199 | 3,867 | **9,066** | 907 |
| Experiment 2, Fanyou v1 | Agent | 10 | 29 | 22,622 | 4,491 | **27,113** | 2,711 |
| Experiment 2, Fanyou v2 | One-shot | 10 | 10 | 5,199 | 3,867 | **9,066** | 907 |
| Experiment 2, Fanyou v2 | Agent | 10 | 29 | 20,676 | 4,787 | **25,463** | 2,546 |

The agent uses about 1.8 times the visible tokens of one-shot on experiment 1 and about 3 times on the real-world set. Per-call counts are in `results/token-usage/token-usage-per-call.csv`, and the summary, including the supplementary laptop run, is in `results/token-usage/token-usage-summary.csv`.

### Experiment 2: the 10 real-world programs (final verdict per program)

| Program | Real bug? | Fanyou v1 one-shot | Fanyou v1 agent | Fanyou v2 (empty-reply retry) one-shot | Fanyou v2 (empty-reply retry) agent |
|---|---|---|---|---|---|
| rw_cmdi_archive_inspect_safe | no (decoy) | correctly safe | correctly safe | correctly safe | correctly safe |
| rw_cmdi_git_history | yes | patched | patched | patched | patched |
| rw_cmdi_log_archive | yes | patched | patched | patched | patched |
| rw_sqli_bulk_lookup_safe | no (decoy) | correctly safe | correctly safe | correctly safe | correctly safe |
| rw_sqli_orderby | yes | patched | broken | patched | patched |
| rw_sqli_orm_text | yes | broken | patched | broken | patched |
| rw_sqli_report_filters | yes | patched | missed | patched | missed |
| rw_xss_bio_sanitizer | yes | patched | patched | patched | patched |
| rw_xss_comment_markup | yes | still vulnerable | patched | still vulnerable | patched |
| rw_xss_tojson_safe | no (decoy) | false alarm, app still works | false alarm, app broken | false alarm, app still works | false alarm, app still works |

| Run | Method | Bugs fixed (of 7) | Detection P / R / F1 | False alarms (of 3 decoys) |
|---|---|---|---|---|
| Fanyou v1 | One-shot | 5 | 0.88 / 1.00 / 0.93 | 1 |
| Fanyou v1 | Agent | 5 | 0.86 / 0.86 / 0.86 | 1 |
| Fanyou v1 | Agent, Auditor only | - | 0.88 / 1.00 / 0.93 | 1 |
| Fanyou v2 (empty-reply retry) | One-shot | 5 | 0.88 / 1.00 / 0.93 | 1 |
| Fanyou v2 (empty-reply retry) | Agent | 6 | 0.86 / 0.86 / 0.86 | 1 |
| Fanyou v2 (empty-reply retry) | Agent, Auditor only | - | 0.88 / 1.00 / 0.93 | 1 |

**The report uses Fanyou v2 for experiment 2:** the agent fixed 6 of 7 real bugs and one-shot fixed 5 of 7.

Laptop v2 (the same v2 set run again on Sreeram's slower laptop GPU) finished and is kept in `results/experiment2/laptop-v2/`, but it is not used in the report. 24 of the agent's 33 calls hit the 4-minute cap there, so it measures the laptop's speed more than the method. See its `NOTE.md`.

## 4. Honest caveats

- **All 5 bugs the agent missed in experiment 1 are 4-minute timeouts, not wrong judgements.** Four were Auditor timeouts (sqli_login, SecLLMHolmes original CWE-89/2.py, A3 CWE-89/2.py, BenchmarkTest00169) and one was a Verifier timeout (BenchmarkTest00283). One-shot's 2 misses are also timeouts. A faster GPU or a longer limit would probably recover some of them.
- **The Verifier:** the Auditor alone raised 5 false alarms. The Verifier rejected 2 of them (BenchmarkTest00191 and 00900). A third (00350) disappeared only because the Verifier call timed out, and a timeout also dropped one real bug (00283).
- **Timeouts flatter precision a little.** A timeout counts as "not vulnerable", so on a safe file it is a correct answer by default. One-shot had 4 such files and the agent about 10.
- **Two early one-shot rows ran under the old 15-minute limit:** SecLLMHolmes CWE-79/p_1.py and CWE-89/3.py. Their seconds column shows about 1,450 s and 2 calls.
- **The real-world set is small.** It has only 10 programs, so one program moves a score a lot. v2 was designed after we saw v1, so it diagnoses a problem rather than proving a fix.
- **Other limits:**
  - There is one small local model.
  - The prompt names the bug type, which is easier than open-ended review.
  - SecLLMHolmes and OWASP are public, so the model may have seen them in training.
  - Each attack test checks one exploit.

## 5. How to reproduce

**Requirements**
- Windows with PowerShell, Python 3.11, Git for Windows, and Ollama 0.40 or newer.
- For an Intel Arc / iGPU, set Ollama to use Vulkan. Set the user environment variable `OLLAMA_VULKAN=1`, then restart Ollama.

```powershell
ollama pull qwen3.5:4b
python -m venv .venv-eval
.venv-eval\Scripts\pip install -r final\code\requirements.txt bandit semgrep
```

**Experiment 1.** The scripts expect the repository-root layout of branch `sreeram-results`: `pipeline.py`, `datasets.py`, `eval-set/`, `patch-eval/` and `patch-eval-secllmholmes/` side by side. `final/code` and `final/data` hold the same files, grouped for reading. From that root:

```powershell
.venv-eval\Scripts\python sast_baseline.py
.venv-eval\Scripts\python -u pipeline.py --method oneshot
.venv-eval\Scripts\python -u pipeline.py --method agent
.venv-eval\Scripts\python summarize_results.py
```

**Token counts** (needs `pip install transformers`, which downloads the `Qwen/Qwen3.5-4B` tokenizer from Hugging Face). Point it at a folder holding the `results-pipeline-*.csv` files and `pipeline-transcripts/` of each run, such as `final/results`:

```powershell
python final\code\count_tokens.py final\results
```

It writes `token-usage-per-call.csv` and `token-usage-summary.csv` into that folder.

`run_all.ps1` runs the LLM methods one after another and resumes where it stopped. Its few-shot step was not used. **The patch-eval command-injection tests need Git's `usr\bin` on PATH** (they call `ls` and `wc`). `run_all.ps1` adds it.

**Experiment 2.** Use branch `realworld-kit-v2` (also copied into `final/code/realworld-kit`), and follow `RUN_REALWORLD_V2.md`:

```powershell
powershell -ExecutionPolicy Bypass -File run_realworld_v2.ps1
```

**Windows tar caveat:** the real-world command-injection tests call `tar`. They must use Windows' own `C:\Windows\System32\tar.exe`, which is the default PATH in a normal PowerShell window. If Git's GNU tar comes first on PATH, it misreads `C:` paths: the build check reports "PROBLEMS" and the vulnerable versions come out "broken". So run this from plain PowerShell, not from Git Bash.

## 6. Folder map

```
final/
  README.md                      this file
  code/                          scripts used for the final runs
    pipeline.py                  one-shot and agent runner (prompts, 240 s cap, grading)
    datasets.py                  loads the manifest, scoring helpers
    sast_baseline.py             Bandit + Semgrep baseline
    build_eval_set.py            builds the 68-file eval set
    summarize_results.py         per-file summary CSVs, timeouts, timing
    build_deck.py                computes every number in the slides from the CSVs
    count_tokens.py              measured token counts from the saved transcripts (Qwen3.5 tokenizer)
    run_all.ps1, rerun_docstringfix.ps1, docstringfix_prepare.py, collect_results.ps1
    requirements.txt
    patch-eval/run_eval.py       test runner (functional + attack test) for our 9 programs
    patch-eval-secllmholmes/     test runner and case builder for SecLLMHolmes
    realworld-kit/               experiment 2 kit (pipeline with --outdir and empty-reply retry, run scripts, instructions)
  data/
    experiment1-68files/
      files/                     the 68 files exactly as the model saw them
      manifest.csv               labels, bug type, dataset, test folder per file
      tests/                     functional + attack tests (our 9 programs and the SecLLMHolmes cases)
    experiment2-realworld/       the 10 programs (vuln.py, fixed.py, tests, case.json), manifest, build_realworld.py, README
  results/
    experiment1/
      results-sast.csv           Bandit and Semgrep per file
      results-pipeline-oneshot.csv, results-pipeline-agent.csv   full per-file results
      summary-oneshot.csv, summary-agent.csv                     compact per-file view
      patches/                   every patch and its test log
      transcripts/               every prompt and every model answer, per file
    experiment2/
      fanyou-v1/, fanyou-v2/     Fanyou's runs
      laptop-v2/                 Sreeram's laptop run (finished, supplementary, not used in the report)
    token-usage/                 measured token counts: per call and summary
  logs/                          notes.txt (settings change log) and per-method run logs
  old-tests/                     NOT USED in the results: few-shot partial run, files before the docstring fix, earlier trial runs
```
