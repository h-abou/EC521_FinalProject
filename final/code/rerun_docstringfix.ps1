# Run after run_all.ps1 has finished ("ALL RUNS DONE" in logs\run_all.log).
# Re-runs only the two sqli_books files for any method that saw the old leaking docstring.
# Same settings as the main runs (pipeline.py: 240 s per call, no retry).
$host.UI.RawUI.WindowTitle = "EC521 docstring fix reruns"
Set-Location $PSScriptRoot
$env:Path = "$PSScriptRoot\.venv-eval\Scripts;C:\Program Files\Git\usr\bin;" + $env:Path
$env:PYTHONUTF8 = "1"
$py = "$PSScriptRoot\.venv-eval\Scripts\python.exe"
foreach ($method in "oneshot", "agent", "fewshot") {
    $log = "logs\$method-docstringfix.log"
    "=== $method docstringfix START $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ===" | Tee-Object -FilePath $log -Append
    $prep = & $py docstringfix_prepare.py $method 2>&1 | ForEach-Object { "$_" }
    $prep | Tee-Object -FilePath $log -Append
    if ("$prep" -match "removed") {
        & $py -u pipeline.py --method $method 2>&1 | ForEach-Object { "$_" } | Tee-Object -FilePath $log -Append
        "exit code: $LASTEXITCODE" | Tee-Object -FilePath $log -Append
    }
    "=== $method docstringfix END $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ===" | Tee-Object -FilePath $log -Append
}
"DOCSTRINGFIX DONE $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" | Tee-Object -FilePath logs\run_all.log -Append
