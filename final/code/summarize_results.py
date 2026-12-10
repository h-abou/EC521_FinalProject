"""Compact per-file tables and run statistics for the slides/report.
Writes final-results/summary-<method>.csv and prints counts. Run from the project root."""
import csv
import json
import re
from pathlib import Path

COLS = {
    "oneshot": ["dataset", "name", "category", "real vulnerability", "ai said vulnerable", "first verdict",
                "final verdict", "attempts", "model calls", "seconds"],
    "agent": ["dataset", "name", "category", "real vulnerability", "ai said vulnerable", "auditor said vulnerable",
              "verifier", "first verdict", "final verdict", "attempts", "model calls", "seconds"],
}
out = Path("final-results")
for method, cols in COLS.items():
    rows = list(csv.DictReader(open(f"results-pipeline-{method}.csv", encoding="utf-8")))
    errors = [r["name"] for r in rows if str(r.get("answer", "")).startswith("ERROR")]
    timeouts = empties = calls = 0
    leaks = []
    for r in rows:
        tn = re.sub(r"[^A-Za-z0-9_.-]+", "_", f"{r['dataset']}__{r['name']}") + ".json"
        log = json.loads((Path("pipeline-transcripts") / method / tn).read_text(encoding="utf-8")).get("_log", [])
        calls += len(log)
        timeouts += sum("timed out" in c.get("note", "") for c in log)
        empties += sum(not c["reply"].strip() and "timed out" not in c.get("note", "") for c in log)
        if "sqli_books" in r["name"] and any(s in json.dumps(log) for s in ("Vulnerable: user input", "Fixed: parameterized")):
            leaks.append(r["name"])
    secs = sum(float(r["seconds"]) for r in rows)
    with open(out / f"summary-{method}.csv", "w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"{method}: rows={len(rows)} errors={errors} logged_calls={calls} timeouts={timeouts} "
          f"empty_replies={empties} total_hours={secs / 3600:.2f} avg_s_per_file={secs / len(rows):.0f} "
          f"sqli_books_with_old_docstring={leaks}")
