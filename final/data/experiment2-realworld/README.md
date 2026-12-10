# Experiment 2: ten realistic programs

These are Python programs of 50-90 lines with several functions. In 7 of them a real injection bug is hidden among safe code. The other 3 are decoys: they look dangerous but are safe. Each program has:

- `vuln.py` and `fixed.py`;
- a functional test and an attack test;
- `case.json`.

`build_realworld.py` builds `files/` and `manifest.csv` and checks every test both ways: the vulnerable version must fail the attack test, and the fixed version must pass both tests.

| Type | Program | Real bug? | What makes it hard |
|---|---|---|---|
| SQLi | rw_sqli_orderby | yes | The filter is parameterized; the sort column is not (it needs an allowlist) |
| SQLi | rw_sqli_report_filters | yes | Query builder with 4 filters; only the date filter is formatted into the SQL |
| SQLi | rw_sqli_orm_text | yes | SQLAlchemy ORM, but one text() call uses an f-string |
| SQLi | rw_sqli_bulk_lookup_safe | no (decoy) | f-string SQL, but only allowlisted columns and generated ? placeholders |
| XSS | rw_xss_comment_markup | yes | The body is escaped by a mini-markdown renderer; the author name is not |
| XSS | rw_xss_bio_sanitizer | yes | Autoescaped template, but \|safe after a weak blocklist sanitizer |
| XSS | rw_xss_tojson_safe | no (decoy) | User data in an inline script, but passed through \|tojson and escape() |
| CMDi | rw_cmdi_git_history | yes | The int-cast limit is a decoy; the quoted file path still injects |
| CMDi | rw_cmdi_log_archive | yes | The blocklist strips ; \| and backticks but misses & |
| CMDi | rw_cmdi_archive_inspect_safe | no (decoy) | tar on user file names, but with an argument list and no shell |

On Windows, run the command-injection tests with `C:\Windows\System32\tar.exe` first on PATH (see the main README, section 5).
