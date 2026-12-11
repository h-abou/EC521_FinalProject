"""Count tokens in saved EC521 transcripts with the real Qwen3.5 tokenizer.
Usage: python count_tokens.py <results_root> [hf_model_id]
Input tokens = each call's messages run through the model's chat template (what Ollama feeds the model).
Output tokens = the saved visible reply. Thinking text was not saved by pipeline.py, so it is NOT included.
"""
import csv, json, sys
from pathlib import Path
from transformers import AutoTokenizer

root = Path(sys.argv[1])
model_id = sys.argv[2] if len(sys.argv) > 2 else "Qwen/Qwen3.5-4B"
tok = AutoTokenizer.from_pretrained(model_id)

def n_in(msgs):
    try:
        ids = tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=True)
        if isinstance(ids, dict) or hasattr(ids, "input_ids"):
            ids = ids["input_ids"]
        return len(ids), True
    except Exception:
        return sum(len(tok.encode(m["content"])) for m in msgs), False

rows, used_template = [], True
for f in sorted(root.rglob("*.json")):
    if f.parent.name not in ("agent", "oneshot") or "transcripts" not in f.parent.parent.name:
        continue
    d = json.loads(f.read_text(encoding="utf-8"))
    log = d.get("_log")
    if log is None:
        continue
    run = str(f.parent.parent.parent.relative_to(root)) or "."
    for c in log:
        i, ok = n_in(c["prompt"])
        used_template &= ok
        rows.append({"run": run, "method": f.parent.name, "file": f.stem, "input": i,
                     "output": len(tok.encode(c["reply"] or "")), "timed_out": int(bool(c.get("note"))),
                     "seconds": c.get("seconds", 0)})

out = root / "token-usage-per-call.csv"
with open(out, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader(); w.writerows(rows)

summ = {}
for r in rows:
    k = (r["run"], r["method"])
    s = summ.setdefault(k, {"files": set(), "calls": 0, "no_answer": 0, "input": 0, "output": 0, "seconds": 0.0})
    s["files"].add(r["file"]); s["calls"] += 1; s["no_answer"] += r["timed_out"]
    s["input"] += r["input"]; s["output"] += r["output"]; s["seconds"] += r["seconds"]
with open(root / "token-usage-summary.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["run", "method", "files", "model_calls", "calls_no_answer", "input_tokens", "visible_output_tokens",
                "total_tokens", "input_per_file", "output_per_file", "total_per_file", "calls_per_file", "model_hours"])
    for (run, m), s in sorted(summ.items()):
        n = len(s["files"]); t = s["input"] + s["output"]
        w.writerow([run, m, n, s["calls"], s["no_answer"], s["input"], s["output"], t,
                    round(s["input"] / n), round(s["output"] / n), round(t / n), round(s["calls"] / n, 2),
                    round(s["seconds"] / 3600, 2)])
print("tokenizer:", model_id, "| chat template used:", used_template)
print(open(root / "token-usage-summary.csv", encoding="utf-8").read())
