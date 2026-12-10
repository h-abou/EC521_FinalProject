"""One list of every labeled file we test on, with its ground truth.

Run scripts from the EC521_FinalProject folder. Each item is a dict:
  dataset   owasp-python | codeql-js
  language  python | javascript
  name      file id (the test name)
  category  sqli | xss | cmdi
  cwe       "89" | "79" | "78"
  vulnerable  True/False (the answer key)
  source    always "original"
  path      Path to the code file
"""
import csv
import re
from pathlib import Path

CATEGORY_CWE = {"sqli": "89", "xss": "79", "cmdi": "78"}
CWE_CATEGORY = {v: k for k, v in CATEGORY_CWE.items()}


def owasp_python():
    for row in csv.reader(open("BenchmarkPython/expectedresults-0.1.csv", encoding="utf-8")):
        if not row or row[0].startswith("#") or row[1] not in CATEGORY_CWE:
            continue
        yield dict(dataset="owasp-python", language="python", name=row[0], category=row[1],
                   cwe=row[3], vulnerable=row[2] == "true", source="original",
                   path=Path(f"BenchmarkPython/testcode/{row[0]}.py"))


def codeql_js():
    for row in csv.reader(open("javascript-answers.csv", encoding="utf-8")):
        if not row or row[0].startswith("#") or row[1] not in CATEGORY_CWE:
            continue
        yield dict(dataset="codeql-js", language="javascript", name=row[0], category=row[1],
                   cwe=row[3], vulnerable=row[2] == "true", source="original",
                   path=Path(f"js-examples/{row[0]}.js"))


DATASETS = {"owasp-python": owasp_python, "codeql-js": codeql_js}


def load(names=("owasp-python", "codeql-js")):
    items = []
    for name in names:
        items.extend(DATASETS[name]())
    return items


def score(rows, said="ai said vulnerable"):
    """rows: dicts with 'real vulnerability' and a predicted column (bools). Returns a metrics dict."""
    tp = sum(r["real vulnerability"] and r[said] for r in rows)
    fp = sum((not r["real vulnerability"]) and r[said] for r in rows)
    fn = sum(r["real vulnerability"] and not r[said] for r in rows)
    tn = len(rows) - tp - fp - fn
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    return dict(n=len(rows), tp=tp, fp=fp, fn=fn, tn=tn, precision=p, recall=r, f1=f1,
                accuracy=(tp + tn) / len(rows) if rows else 0.0)


def print_scores(rows, said="ai said vulnerable"):
    groups = {"ALL": rows}
    for key in ("dataset", "category"):
        for value in sorted({r[key] for r in rows}):
            groups[f"{key}={value}"] = [r for r in rows if r[key] == value]
    print(f"{'group':28} {'n':>4} {'TP':>4} {'FP':>4} {'FN':>4} {'TN':>4}  prec   rec    F1")
    for label, sub in groups.items():
        m = score(sub, said)
        print(f"{label:28} {m['n']:4} {m['tp']:4} {m['fp']:4} {m['fn']:4} {m['tn']:4}  "
              f"{m['precision']:.2f}  {m['recall']:.2f}  {m['f1']:.2f}")


# The CodeQL JavaScript examples contain comments like "// BAD: ..." and "// GOOD: ..." that
# give away the answer. Remove any comment that mentions BAD or GOOD before showing code to a model.
_LEAK = re.compile(r"(//[^\n]*\b(BAD|GOOD)\b[^\n]*)|(/\*.*?\b(BAD|GOOD)\b.*?\*/)", re.S)


def read_code(item):
    code = item["path"].read_text(encoding="utf-8")
    if item["language"] == "javascript":
        code = _LEAK.sub("", code)
    return code
