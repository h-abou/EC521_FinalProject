# Runs the three AI pipelines on the 68-file eval set, one after another.
# Each run resumes where it stopped if this script is started again.
# Output: logs\<method>.log, results-pipeline-<method>.csv, pipeline-patches\, pipeline-transcripts\
$host.UI.RawUI.WindowTitle = "EC521 Final Runs"
Set-Location $PSScriptRoot
$env:Path = "$PSScriptRoot\.venv-eval\Scripts;C:\Program Files\Git\usr\bin;" + $env:Path
$env:PYTHONUTF8 = "1"
$py = "$PSScriptRoot\.venv-eval\Scripts\python.exe"
New-Item -ItemType Directory -Force logs | Out-Null

foreach ($method in "oneshot", "agent", "fewshot") {
    $log = "logs\$method.log"
    "=== $method START $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ===" | Tee-Object -FilePath $log -Append
    try {
        & $py -u pipeline.py --method $method 2>&1 | ForEach-Object { "$_" } | Tee-Object -FilePath $log -Append
        "exit code: $LASTEXITCODE" | Tee-Object -FilePath $log -Append
    } catch {
        "CRASHED: $_" | Tee-Object -FilePath $log -Append
    }
    "=== $method END $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ===" | Tee-Object -FilePath $log -Append
}
"ALL RUNS DONE $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" | Tee-Object -FilePath logs\run_all.log -Append
