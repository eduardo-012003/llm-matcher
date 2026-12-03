# Sample-size sweep for the local gpt-oss-20b model, queued behind the 10-run baseline.
#
#   powershell -ExecutionPolicy Bypass -File .\run_sample_sweep.ps1
#
# 1. Waits until the 10-run Ollama baseline (repeat_runs.py --providers ollama) is no longer running.
# 2. Reruns that baseline command so any pair it missed is filled in (finished calls are kept).
# 3. Runs one fresh 93-pair run at 5, 8, 11, 14 and 19 sample values per column, retrying each
#    setting until every pair has an answer.
# 4. Writes reports/sample_sweep/summary.md.
# Safe to rerun at any point; finished calls are never repeated.

param(
    [int[]]$Samples = @(5, 8, 11, 14, 19),
    [int]$MaxAttempts = 5
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$ollama = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
$env:PYTHONUNBUFFERED = "1"

function Write-Step([string]$message) {
    Write-Host ("[{0:yyyy-MM-dd HH:mm:ss}] {1}" -f (Get-Date), $message)
}

function Test-BaselineRunning {
    $found = Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object {
        $_.CommandLine -match "repeat_runs\.py" -and $_.CommandLine -match "--providers ollama" -and $_.CommandLine -notmatch "--samples"
    }
    return [bool]$found
}

function Confirm-Ollama {
    try {
        Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:11434/api/version" -TimeoutSec 5 | Out-Null
    } catch {
        Write-Step "Ollama is not answering; starting it"
        Start-Process -FilePath $ollama -ArgumentList "serve" -WindowStyle Hidden
        Start-Sleep -Seconds 15
    }
}

function Invoke-UntilComplete([string[]]$arguments, [string]$label) {
    for ($attempt = 1; $attempt -le $MaxAttempts; $attempt++) {
        Confirm-Ollama
        Write-Step "$label (attempt $attempt)"
        & $python @arguments | Out-Null
        if ($LASTEXITCODE -eq 0) {
            Write-Step "$label complete"
            return
        }
        Write-Step "$label exited with $LASTEXITCODE; resuming in 30 s"
        Start-Sleep -Seconds 30
    }
    throw "$label did not complete after $MaxAttempts attempts"
}

while (Test-BaselineRunning) {
    Write-Step "10-run baseline still running; checking again in 2 minutes"
    Start-Sleep -Seconds 120
}

Invoke-UntilComplete @("benchmarks\repeat_runs.py", "--runs", "10", "--providers", "ollama") "10-run baseline"

foreach ($n in $Samples) {
    $out = "reports\sample_sweep\samples_{0:D2}" -f $n
    Invoke-UntilComplete @(
        "benchmarks\repeat_runs.py", "--runs", "1", "--providers", "ollama", "--samples", "$n", "--out", $out
    ) "$n samples per column"
}

& $python benchmarks\sample_sweep.py
exit $LASTEXITCODE
