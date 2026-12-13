$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

$Python = ".\.venv\Scripts\python.exe"
$DataDir = "benchmarks\data\sotab_sm_v100"

if (-not (Test-Path $Python)) {
    python -m venv .venv
}

& $Python -m pip install -q --disable-pip-version-check -e . pytest
if (-not (Test-Path ".venv\Lib\site-packages\valentine")) {
    & $Python -m pip install -q --disable-pip-version-check numpy pandas nltk anytree networkx chardet rapidfuzz "PuLP[cbc]" scipy python-dateutil
    & $Python -m pip install -q --disable-pip-version-check --no-deps valentine
}

if (-not (Test-Path "$DataDir\test\tables")) {
    $zip = "benchmarks\data\sotab_sm_v100.zip"
    New-Item -ItemType Directory -Force -Path "benchmarks\data" | Out-Null
    Invoke-WebRequest -UseBasicParsing -Uri "https://github.com/wbsg-uni-mannheim/wdc-smb/raw/main/data/sotab_sm/sotab_sm_v100.zip" -OutFile $zip
    Expand-Archive -Force -Path $zip -DestinationPath $DataDir
    Remove-Item -Recurse -Force "$DataDir\train", "$DataDir\valid", $zip -ErrorAction SilentlyContinue
}

& $Python -m pytest -q
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

New-Item -ItemType Directory -Force -Path "reports" | Out-Null
& $Python benchmarks\sotab_sm.py
exit $LASTEXITCODE
