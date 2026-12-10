#!/usr/bin/env bash
# Mac/Linux version of run_realworld_v2.ps1. Saves everything in results-v2/.
export PYTHONUNBUFFERED=1
export EC521_EMPTY_RETRIES=2
PY=./.venv/bin/python
OUT=results-v2
mkdir -p $OUT/logs
echo "BUILD START $(date)" | tee $OUT/logs/build.log
$PY realworld/build_realworld.py 2>&1 | tee -a $OUT/logs/build.log
grep -q "ALL OK" $OUT/logs/build.log || { echo "STOP: the test check failed. Send $OUT/logs/build.log to Sreeram."; exit 1; }
for m in oneshot agent; do
  echo "START $m (empty-reply retries: $EC521_EMPTY_RETRIES) $(date)" | tee -a $OUT/logs/$m.log
  $PY pipeline.py --method $m --manifest realworld/manifest.csv --datasets realworld --outdir $OUT 2>&1 | tee -a $OUT/logs/$m.log
  echo "END $m $(date)" | tee -a $OUT/logs/$m.log
done
ollama ps > $OUT/logs/ollama-ps.txt 2>&1
echo "ALL RUNS DONE $(date)" | tee $OUT/logs/done.txt
