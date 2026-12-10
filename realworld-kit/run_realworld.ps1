# Runs the real-world test set: build + check, then one-shot, then the agent.
# Everything is saved in the results\ folder. Safe to re-run: it continues where it stopped.
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUNBUFFERED = "1"
$py = ".\.venv\Scripts\python.exe"
New-Item -ItemType Directory -Force results\logs | Out-Null

"BUILD START $(Get-Date)" | Tee-Object -FilePath results\logs\build.log
& $py realworld\build_realworld.py 2>&1 | Tee-Object -FilePath results\logs\build.log -Append
if (-not (Select-String -Path results\logs\build.log -Pattern "ALL OK" -Quiet)) {
    Write-Host "STOP: the test check failed. Send results\logs\build.log to Sreeram." -ForegroundColor Red
    exit 1
}

foreach ($m in "oneshot", "agent") {
    "START $m $(Get-Date)" | Tee-Object -FilePath "results\logs\$m.log" -Append
    & $py pipeline.py --method $m --manifest realworld/manifest.csv --datasets realworld --outdir results 2>&1 |
        Tee-Object -FilePath "results\logs\$m.log" -Append
    "END $m $(Get-Date)" | Tee-Object -FilePath "results\logs\$m.log" -Append
}
ollama ps | Out-File results\logs\ollama-ps.txt
"ALL RUNS DONE $(Get-Date)" | Tee-Object -FilePath results\logs\done.txt
