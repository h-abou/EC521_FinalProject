# Laptop v2 run (supplementary, not used in the report)

This is Sreeram's laptop run of the v2 real-world set, with the same model, prompts and settings as Fanyou's v2 run. It finished on 2026-12-10 (`logs/done.txt`).

It is kept for completeness only. The report's experiment 2 numbers come from `../fanyou-v2/`.

Why it is not used: the laptop GPU is much slower, so most agent calls hit the 4-minute cap. 24 of the agent's 33 model calls returned no answer (see `../../token-usage/token-usage-summary.csv`), and a call with no answer counts as "not vulnerable". The result therefore measures the laptop's speed more than the method.

| Method | Bugs fixed (of 7) | Calls with no answer |
|---|---|---|
| One-shot | 5 | 0 of 10 |
| Agent | 3 | 24 of 33 |

The first attempt stopped at the build check because Git's GNU tar was first on PATH (see `final/logs/laptop-v2-console.log`). It was restarted from plain PowerShell, and its build check passed.
