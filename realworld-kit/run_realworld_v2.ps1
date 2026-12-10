# v2 of the real-world run: same programs, model, prompts and 4-minute limit as run_realworld.ps1,
# but an empty AI reply (thinking only, nothing printed) is asked again up to 2 times, for BOTH methods.
# Everything is saved in results-v2\. Safe to re-run: it continues where it stopped.
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUNBUFFERED = "1"
$env:EC521_EMPTY_RETRIES = "2"
$py = ".\.venv\Scripts\python.exe"
$out = "results-v2"
New-Item -ItemType Directory -Force "$out\logs" | Out-Null

"BUILD START $(Get-Date)" | Tee-Object -FilePath "$out\logs\build.log"
& $py realworld\build_realworld.py 2>&1 | Tee-Object -FilePath "$out\logs\build.log" -Append
if (-not (Select-String -Path "$out\logs\build.log" -Pattern "ALL OK" -Quiet)) {
    Write-Host "STOP: the test check failed. Send $out\logs\build.log to Sreeram." -ForegroundColor Red
    exit 1
}

foreach ($m in "oneshot", "agent") {
    "START $m (empty-reply retries: $env:EC521_EMPTY_RETRIES) $(Get-Date)" | Tee-Object -FilePath "$out\logs\$m.log" -Append
    & $py pipeline.py --method $m --manifest realworld/manifest.csv --datasets realworld --outdir $out 2>&1 |
        Tee-Object -FilePath "$out\logs\$m.log" -Append
    "END $m $(Get-Date)" | Tee-Object -FilePath "$out\logs\$m.log" -Append
}
ollama ps | Out-File "$out\logs\ollama-ps.txt"
"ALL RUNS DONE $(Get-Date)" | Tee-Object -FilePath "$out\logs\done.txt"
