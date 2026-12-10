#!/usr/bin/env python3
"""Traditional scanner baseline: Bandit (Python only) and Semgrep (Python + JavaScript).

A file counts as "flagged" if the tool reports a finding whose CWE matches the file's
bug type (89 SQL injection, 79 XSS, 78 command injection). No AI involved; takes minutes.

    pip install bandit semgrep
    python sast_baseline.py            # runs whichever tools are installed
Output: results-sast.csv and a precision/recall/F1 table per tool.
"""
import csv
import json
import re
import shutil
import subprocess
from collections import defaultdict
from pathlib import Path

from pathlib import Path as _P
from datasets import load, load_manifest, print_scores

CWE_RE = re.compile(r"CWE-(\d+)")


def bandit_findings(files):
    """Return {resolved path: set of CWE ids} from Bandit runs over all Python files."""
    found = defaultdict(set)
    py = [str(f) for f in files if f.suffix == ".py"]
    for start in range(0, len(py), 200):                       # keep the command line short on Windows
        proc = subprocess.run(["bandit", "-q", "-f", "json", *py[start:start + 200]],
                              capture_output=True, text=True, encoding="utf-8")
        for issue in json.loads(proc.stdout or "{}").get("results", []):
            cwe = str((issue.get("issue_cwe") or {}).get("id", ""))
            found[str(Path(issue["filename"]).resolve())].add(cwe)
    return found


def semgrep_findings(files):
    """Return {resolved path: set of CWE ids} from Semgrep's public Python + JavaScript rules."""
    found = defaultdict(set)
    names = [str(f) for f in files]
    for start in range(0, len(names), 200):
        proc = subprocess.run(["semgrep", "scan", "--config", "p/python", "--config", "p/javascript",
                               "--json", "--quiet", "--metrics", "off", *names[start:start + 200]],
                              capture_output=True, text=True, encoding="utf-8")
        for result in json.loads(proc.stdout or "{}").get("results", []):
            meta = result.get("extra", {}).get("metadata", {})
            cwes = meta.get("cwe", [])
            cwes = cwes if isinstance(cwes, list) else [cwes]
            for text in cwes:
                found[str(Path(result["path"]).resolve())].update(CWE_RE.findall(str(text)))
    return found


def main():
    items = load_manifest() if _P("eval-set/manifest.csv").exists() else load()
    files = [it["path"] for it in items]
    tools = {}
    if shutil.which("bandit"):
        tools["bandit"] = bandit_findings(files)
    if shutil.which("semgrep"):
        tools["semgrep"] = semgrep_findings(files)
    if not tools:
        print("Install a tool first: pip install bandit semgrep")
        return

    rows = []
    for it in items:
        row = {k: it[k] for k in ("dataset", "language", "name", "category", "cwe", "source")}
        row["real vulnerability"] = it["vulnerable"]
        for tool, found in tools.items():
            supported = not (tool == "bandit" and it["language"] != "python")
            row[f"{tool} flagged"] = supported and it["cwe"] in found.get(str(it["path"].resolve()), set())
            row[f"{tool} supported"] = supported
        rows.append(row)

    with open("results-sast.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    for tool in tools:
        print(f"\n=== {tool} ===")
        print_scores([r for r in rows if r[f"{tool} supported"]], said=f"{tool} flagged")
    print("\nresults saved to results-sast.csv")


if __name__ == "__main__":
    main()
