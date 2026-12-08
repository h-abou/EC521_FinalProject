# Patch tests (step B)

These tests check two things for each small program:

- **functional:** normal use still works
- **security:** the exploit is blocked

There are 9 programs (3 SQL injection, 3 XSS, 3 command injection). Each has a buggy `vuln.py` and a correct `fixed.py`.

This is a **subset** used to score patches. It is not the full OWASP/CodeQL quiz set.

## Run (sanity check)

From this folder:

```bash
cd patch-eval
python3 run_eval.py
```

You want:

- every `vuln.py` → `still_vulnerable` (program works, attack still works)
- every `fixed.py` → `patched` (program works, attack is blocked)

Results go to `results-patch.csv`.

## Score an AI patch later

Put the model’s rewritten files in a folder, named after the case:

```
patches/sqli_books.py
patches/xss_hello.py
...
```

Then:

```bash
python3 run_eval.py --patches patches --out results-ai-patches.csv
```

| verdict | meaning |
|---|---|
| still_vulnerable | fix did not close the bug |
| patched | fix works and tests pass |
| broken | fix compiled but broke normal behavior |
| error | tests crashed or timed out |

Patch failure rate for the report = share of AI files that are **not** `patched`.
