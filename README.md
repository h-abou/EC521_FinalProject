# Can a small local LLM agent find and fix web injection bugs?

EC521 (Cybersecurity), Boston University, final project.

**Team:** Sreeram Maguluri, Fanyou Wu, Hala Aboushhiwa.

We test whether a small language model running locally (`qwen3.5:4b` through Ollama) can **find** and **fix** three classic injection bugs in Python code: SQL injection (CWE-89), cross-site scripting (CWE-79) and OS command injection (CWE-78). We compare a multi-step agent (AST hints, Auditor, Verifier, Patcher and sandbox tests with retries) against a single one-shot prompt and two classic scanners, Bandit and Semgrep. Every fix is executed: the program must still work and the attack must be blocked.

**Start here: [`final/README.md`](final/README.md).** It has the full method, every results table, the caveats, how to reproduce the runs, and a map of every file.

## Headline results

**Experiment 1: 68 labelled files** (37 vulnerable, 31 safe) from our 9 test programs and their fixed twins, SecLLMHolmes and OWASP Benchmark Python.

| Method | Precision | Recall | F1 |
|---|---|---|---|
| Bandit | 0.73 | 0.59 | 0.66 |
| Semgrep | 0.65 | 0.30 | 0.41 |
| One-shot prompt | 0.83 | 0.95 | 0.89 |
| **Agent (ours)** | **0.94** | 0.86 | **0.90** |

Fixing, on the 23 vulnerable programs that have runnable functional and attack tests:

| Method | Fixed | Broken (app no longer works) | Still vulnerable |
|---|---|---|---|
| One-shot prompt | 20 of 23 | 2 | 0 |
| **Agent (ours)** | 20 of 23 | **0** | 0 |

**Experiment 2: 10 realistic programs** of 50 to 90 lines (7 with a hidden bug, 3 safe decoys). The agent fixed **6 of 7** real bugs and one-shot fixed 5 of 7.

**Cost (measured visible tokens, thinking excluded):**

| Set | One-shot | Agent |
|---|---|---|
| Experiment 1 (68 files) | 33,660 | 61,354 |
| Experiment 2 (10 programs), v1 | 9,066 | 27,113 |
| Experiment 2 (10 programs), v2 | 9,066 | 25,463 |

In short: the agent matches one-shot on detection F1, raises far fewer false alarms (2 vs 7) and broke no program in experiment 1 (vs 2 for one-shot), at about 2 to 3 times the tokens. All 5 bugs the agent missed in experiment 1 were 4-minute timeouts on a laptop GPU, not wrong judgements. See the caveats in [`final/README.md`](final/README.md#4-honest-caveats).

## Repository layout

| Path | What it is |
|---|---|
| [`final/`](final/) | **The final project.** Code, data, results, transcripts, logs and token counts behind the report. |
| [`final/code/`](final/code/) | Scripts used for the final runs (`pipeline.py` is the one-shot and agent runner). |
| [`final/data/`](final/data/) | The 68-file set and the 10 real-world programs, exactly as the model saw them, with tests. |
| [`final/results/`](final/results/) | Every result CSV, patch, test log and model transcript, plus measured token counts. |
| [`EARLY_WORK.md`](EARLY_WORK.md) | The first project plan (157-file detection set). Describes the top-level scripts below. Not used for the final results. |
| `baseline.py`, `fewshot.py`, `agent_detect.py`, `*_nine.py`, `datasets.py` | Early detection scripts from the first plan. |
| `patch-eval/` | Our 9 runnable test programs (vulnerable version, fixed version, functional test, attack test) and the early patch scripts. |
| `js-examples/`, `javascript-answers.csv` | CodeQL JavaScript examples from the first plan. |
| `BenchmarkPython/` | OWASP Benchmark for Python (git submodule). |

Clone with the submodule:

```bash
git clone --recurse-submodules https://github.com/h-abou/EC521_FinalProject.git
```

## Other branches

`sreeram-results`, `realworld-kit`, `realworld-kit-v2`, `fanyou-collectdata`, `fanyou-realworld-results` and `fanyou-realworld-results-v2` hold the working branches the runs were made from. Everything used in the report is copied into `final/` on `main`.
