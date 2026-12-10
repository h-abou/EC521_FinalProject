#!/usr/bin/env bash
# Mac/Linux version of run_realworld.ps1. Saves everything in results/.
export PYTHONUNBUFFERED=1
PY=./.venv/bin/python
mkdir -p results/logs
echo "BUILD START $(date)" | tee results/logs/build.log
$PY realworld/build_realworld.py 2>&1 | tee -a results/logs/build.log
grep -q "ALL OK" results/logs/build.log || { echo "STOP: the test check failed. Send results/logs/build.log to Sreeram."; exit 1; }
for m in oneshot agent; do
  echo "START $m $(date)" | tee -a results/logs/$m.log
  $PY pipeline.py --method $m --manifest realworld/manifest.csv --datasets realworld --outdir results 2>&1 | tee -a results/logs/$m.log
  echo "END $m $(date)" | tee -a results/logs/$m.log
done
ollama ps > results/logs/ollama-ps.txt 2>&1
echo "ALL RUNS DONE $(date)" | tee results/logs/done.txt
