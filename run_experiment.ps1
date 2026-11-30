# Runs the SOTAB-SM experiment end to end: environment, data, matchers, results table.
#
#   powershell -ExecutionPolicy Bypass -File .\run_experiment.ps1
#
# Safe to rerun. Setup steps are skipped when already done, and LLM answers are cached in
# reports\sotab_sm_predictions\, so a rerun after a quota stop only asks for the missing pairs.

$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

$DataDir = "benchmarks\data\sotab_sm_v100"
$DataZip = "benchmarks\data\sotab_sm_v100.zip"
$DataUrl = "https://github.com/wbsg-uni-mannheim/wdc-smb/raw/main/data/sotab_sm/sotab_sm_v100.zip"
$Python = ".\.venv\Scripts\python.exe"

function Step($message) { Write-Host "`n== $message" -ForegroundColor Cyan }

function Invoke-Native {
    param([string]$Exe, [string[]]$Arguments)
    $ErrorActionPreference = "Continue"
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Command failed ($LASTEXITCODE): $Exe $($Arguments -join ' ')" }
}

function Test-Native {
    param([string]$Exe, [string[]]$Arguments)
    $ErrorActionPreference = "Continue"
    & $Exe @Arguments *> $null
    return $LASTEXITCODE -eq 0
}

Step "Python environment"
if (-not (Test-Path $Python)) {
    if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
        throw "Python 3.12+ is required. Install it from https://www.python.org/downloads/ and rerun."
    }
    Invoke-Native python @("-m", "venv", ".venv")
}
$pipArgs = @("-m", "pip", "install", "-q", "--disable-pip-version-check")
Invoke-Native $Python ($pipArgs + @("-e", ".", "pytest"))

if (-not (Test-Native $Python @("-m", "pip", "show", "-q", "valentine", "pandas"))) {
    # Valentine's POT dependency has no wheel for every Python version and is not used here.
    Invoke-Native $Python ($pipArgs + @(
        "numpy>=2,<3", "pandas>=2,<4", "nltk>=3.10.4,<4", "anytree>=2.9,<3", "networkx>=2.8,<4",
        "chardet>=7,<8", "rapidfuzz>=3,<4", "PuLP[cbc]>=4.2,<5", "scipy>=1.12,<2", "python-dateutil>=2.8,<5"
    ))
    Invoke-Native $Python ($pipArgs + @("--no-deps", "valentine"))
}

Step "SOTAB-SM data"
if (-not (Test-Path "$DataDir\test\tables")) {
    New-Item -ItemType Directory -Force -Path "benchmarks\data" | Out-Null
    if (-not (Test-Path $DataZip)) {
        Write-Host "Downloading $DataUrl"
        Invoke-WebRequest -UseBasicParsing -Uri $DataUrl -OutFile $DataZip
    }
    Expand-Archive -Force -Path $DataZip -DestinationPath $DataDir
}
Write-Host "Data ready in $DataDir"

Step "Tests"
Invoke-Native $Python @("-m", "pytest", "-q")

Step "API keys (.env)"
& $Python -m schema_matching_tool providers | Where-Object { $_ -match "^(gemini|groq)\b" }

Step "Running the benchmark (Groq and Gemini free tiers are rate limited; this can take 30+ minutes)"
New-Item -ItemType Directory -Force -Path "reports" | Out-Null
$ErrorActionPreference = "Continue"
& $Python benchmarks\sotab_sm.py `
    --methods "same_index,coma,coma_schema_instances,cupid,jaccard_levenshtein,baseline,gemini,groq" `
    --output reports\sotab_sm.json `
    --markdown reports\sotab_sm.md
$code = $LASTEXITCODE

Step "Done"
Write-Host "Results table: reports\sotab_sm.md"
Write-Host "Full results:  reports\sotab_sm.json"
if ($code -eq 3) {
    Write-Host "Some LLM pairs are missing (daily quota or errors). Rerun this script later to fill them in." -ForegroundColor Yellow
} elseif ($code -ne 0) {
    Write-Host "The benchmark exited with code $code." -ForegroundColor Red
}
exit $code
