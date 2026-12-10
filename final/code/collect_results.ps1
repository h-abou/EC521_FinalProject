# Copies every result, log, transcript and script for the presentation/report into one folder: final-results\
# Safe to run again: it refreshes the copies. The originals stay where they are.
Set-Location $PSScriptRoot
$out = "final-results"
New-Item -ItemType Directory -Force $out | Out-Null
$items = @(
    "results-sast.csv", "results-pipeline-oneshot.csv", "results-pipeline-agent.csv",
    "logs", "pipeline-patches", "pipeline-transcripts", "eval-set", "old-tests",
    "patch-eval-secllmholmes", "pipeline.py", "datasets.py", "build_eval_set.py", "sast_baseline.py",
    "run_all.ps1", "rerun_docstringfix.ps1", "docstringfix_prepare.py", "collect_results.ps1",
    "results-patch-baseline.csv", "results-agent.csv", "results-secllmholmes-partial.csv", "realworld"
)
foreach ($i in $items) {
    foreach ($p in @($i, "patch-eval\$i")) {
        $dst = Join-Path $out (Split-Path $p -Leaf)
        if ((Test-Path $p) -and (Test-Path $dst -PathType Container)) { Remove-Item $dst -Recurse -Force }  # our own earlier copy
        if (Test-Path $p) { Copy-Item $p -Destination (Join-Path $out (Split-Path $p -Leaf)) -Recurse -Force; "copied $p"; break }
    }
}
"done: $((Get-ChildItem $out -Recurse -File).Count) files in $PSScriptRoot\$out"
