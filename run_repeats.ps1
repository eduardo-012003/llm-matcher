# Repeat the Gemini and Groq SOTAB-SM runs and write reports/repeats/summary.md.
# Run run_experiment.ps1 once first so the virtual environment and data exist.
# Safe to rerun: finished calls are kept, and a run stopped by a daily quota resumes.
# Groq's free tier allows 200K tokens per rolling day and one run needs about 280K, so the
# script sleeps through Groq's "try again in ..." waits; ten runs take roughly two weeks on it.
#
#   powershell -ExecutionPolicy Bypass -File .\run_repeats.ps1
#   powershell -ExecutionPolicy Bypass -File .\run_repeats.ps1 -Runs 10 -ReportOnly

param(
    [int]$Runs = 10,
    [switch]$ReportOnly
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "No .venv found. Run .\run_experiment.ps1 first."
}

$arguments = @("benchmarks\repeat_runs.py", "--runs", $Runs)
if ($ReportOnly) { $arguments += "--report-only" } else { $arguments += "--wait-for-quota" }
& $python @arguments
$code = $LASTEXITCODE
if ($code -eq 3) {
    Write-Host "Not all runs are complete yet (usually a daily quota). Run this script again later to continue." -ForegroundColor Yellow
}
exit $code
