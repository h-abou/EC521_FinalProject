# Real-world-style test set (10 programs)

These are written in the style of real-world bugs. They are not copied from real projects. Each one is a standalone Python module of 50–90 lines with several functions, and some have safe-looking decoys. Every program has a functional test (normal use still works) and a security test (the attack is blocked). Both tests were checked: the vulnerable version fails the security test and the fixed version passes both. The AI only ever sees the eval file.

## How the examples vary within each type

| Type | Program | Label | What makes it hard |
|---|---|---|---|
| SQL injection | rw_sqli_orderby | vulnerable | The category filter is parameterized correctly. The bug is the **sort column** in ORDER BY, which `?` placeholders can't fix. The fix needs an allowlist. The attack is a blind CASE WHEN leak of an API key from another table. |
| SQL injection | rw_sqli_report_filters | vulnerable | A query-builder class with 4 filters. 3 are parameterized and **only one (the date) is formatted in**, behind a date check that reads only the first 10 characters. The attack bypasses the multi-tenant filter to read another company's invoices. |
| SQL injection | rw_sqli_orm_text | vulnerable | Uses the SQLAlchemy ORM, which looks safe, but one function uses `text()` with an f-string. The attack is a UNION that dumps password hashes. |
| SQL injection | rw_sqli_bulk_lookup_safe | **safe** | Builds SQL with f-strings, which looks dangerous. But the column names come from an allowlist and the IN list uses generated `?` placeholders. LIKE wildcards are escaped. |
| XSS | rw_xss_comment_markup | vulnerable | The comment body is escaped correctly by a mini-markdown function. The **author name** is wrapped in `Markup()` without escaping. |
| XSS | rw_xss_bio_sanitizer | vulnerable | The Jinja template autoescapes, but the bio uses `|safe` after a **blocklist sanitizer** that only removes lowercase script tags. It can be bypassed with img/svg onerror/onload or mixed-case script tags. |
| XSS | rw_xss_tojson_safe | **safe** | Puts user data into an inline script and into Markup, which looks dangerous. But it uses `|tojson`, Markup's `%` formatting (which escapes) and `escape()`. |
| Command injection | rw_cmdi_git_history | vulnerable | A git helper. `limit` is safely cast with int(), which is a decoy. The **file path** is put in double quotes in a `shell=True` command, and quotes don't stop the attack. |
| Command injection | rw_cmdi_log_archive | vulnerable | A **blocklist "sanitizer"** strips `; | ` and backticks but misses `&` and `&&`. The archive name goes into a `shell=True` tar command. |
| Command injection | rw_cmdi_archive_inspect_safe | **safe** | Runs tar on user-supplied file names, which looks dangerous. But it uses an argument list with no shell and takes the basename. `shlex.join` is only used for logging. |

Totals: 10 programs (7 vulnerable, 3 safe). By type: SQL injection 3 vulnerable + 1 safe, XSS 2 + 1, command injection 2 + 1.

Build and check the set: `python realworld/build_realworld.py` (run from the project root; it uses patch-eval/run_eval.py).
Run: `python pipeline.py --method oneshot|agent --manifest realworld/manifest.csv --datasets realworld`
