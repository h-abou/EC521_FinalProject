# Real-world set, v2 run (for Fanyou)

The first run showed that some agent steps failed only because the model sometimes returns an **empty reply**:
it spends all its effort thinking and prints nothing. The pipeline then counted that as "no". For example, the
Verifier's empty reply threw away a correct detection.

v2 changes **one thing**: an empty reply is asked again, up to 2 more times (`EC521_EMPTY_RETRIES=2`). This applies to
**both** one-shot and the agent, so the comparison stays fair. Everything else stays the same: the 10 programs, the
model (`qwen3.5:4b`), the prompts, temperature 0, the 16k context and the 4-minute limit per call.
The results go in `results-v2\`, so the first run's `results\` folder is untouched.

## Steps

In PowerShell, in your clone:

```powershell
git fetch origin
git checkout realworld-kit-v2
cd realworld-kit
.\run_realworld_v2.ps1
```

Your `.venv` from the first run is still there, because git doesn't touch it. If it's missing, redo setup step 2 from
RUN_REALWORLD.md. On Mac or Linux, run `./run_realworld_v2.sh`.

You should see the same steps as last time: the test check (20 OK, ALL OK), then one-shot, then the agent, then
`ALL RUNS DONE`. It takes about 30 minutes on your GPU.

## Push the results (only the results-v2 folder)

```powershell
git checkout -b fanyou-realworld-results-v2
git add results-v2
git commit -m "Real-world set v2 (empty-reply retries): one-shot + agent results"
git push -u origin fanyou-realworld-results-v2
```

Then tell Sreeram "v2 pushed". Don't commit `.venv`, and don't push to `main`.
