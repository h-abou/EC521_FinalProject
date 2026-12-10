# How to run the real-world test set (for Fanyou)

This runs **one-shot** and **the agent** on 10 realistic Python programs (7 vulnerable, 3 safe-looking but safe), then grades every fix with real attack tests. It needs about **1 to 1.5 hours on a GPU**. Everything is saved in `realworld-kit/results/`.

Use the **same model and settings as before**: Ollama with `qwen3.5:4b`, thinking on, temperature 0, a 16k context and a 4-minute limit per AI call. The scripts set all of these, so don't change anything.

## 1. Get the files

In PowerShell, in your clone of the team repo:

```powershell
git fetch origin
git checkout realworld-kit
cd realworld-kit
```

## 2. One-time setup

You need Python 3.10 or newer, Git, and Ollama running with the model on your GPU.

```powershell
ollama pull qwen3.5:4b
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
git --version
tar --version
```

- `git --version` and `tar --version` must both print a version, because the command-injection tests use them. Windows 10 and 11 have `tar` built in.
- **Don't** put Git's `usr\bin` folder on your PATH. Its `tar` can't handle `C:\` paths.
- If PowerShell refuses to run scripts, first run: `Set-ExecutionPolicy -Scope Process Bypass`

## 3. Run it

Keep the laptop plugged in, with sleep off and the lid open.

```powershell
.\run_realworld.ps1
```

(On Mac or Linux, run `./run_realworld.sh` instead. Use `./.venv/bin/python -m pip install -r requirements.txt` for setup.)

What you should see:
1. **First, the test check:** 20 lines ending in `OK`, then `10 files, 7 vulnerable` and `ALL OK`. If it says `STOP` instead, send Sreeram `results\logs\build.log` and stop there.
2. **Then one-shot:** lines like `[3/10] realworld rw_sqli_orderby ... (95s)`. This takes about 20 to 30 minutes.
3. **Then the agent:** the same kind of lines. This takes about 40 to 60 minutes.
4. **At the end:** `ALL RUNS DONE`.

- If anything stops it, for example the laptop sleeps, just run `.\run_realworld.ps1` again. It continues where it stopped and doesn't redo finished files.
- Don't edit any files in `realworld\` or `pipeline.py`.

## 4. Check the results are there

`results\` must contain:
- `results-pipeline-oneshot.csv` and `results-pipeline-agent.csv`, with 10 rows each
- `pipeline-patches\oneshot\` and `pipeline-patches\agent\`: every fix the AI wrote, plus `.testlog.txt` test logs
- `pipeline-transcripts\oneshot\` and `pipeline-transcripts\agent\`: every prompt and AI reply, one `.json` per program
- `logs\build.log`, `logs\oneshot.log`, `logs\agent.log`, `logs\ollama-ps.txt` and `logs\done.txt`

## 5. Push the results (only the results folder)

```powershell
git checkout -b fanyou-realworld-results
git add results
git commit -m "Real-world set: one-shot + agent results (qwen3.5:4b)"
git push -u origin fanyou-realworld-results
```

Then tell Sreeram it's pushed, and **paste the last 25 lines of `results\logs\oneshot.log` and of `results\logs\agent.log`** in the chat. Those lines are the summary tables. Also say what GPU you ran it on.

Don't commit `.venv`, and don't push to `main`.
