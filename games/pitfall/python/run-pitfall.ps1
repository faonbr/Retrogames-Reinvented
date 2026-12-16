# run-pitfall.ps1
# Creates a Python 3.12 virtual environment (downloading Python 3.12 if needed
# via uv), installs dependencies, and lets you choose which PITFALL REINVENTED version to run.
# Usage (from the folder containing this script):
#   powershell -ExecutionPolicy Bypass -File .\run-pitfall.ps1

$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

$venvPath = Join-Path $PSScriptRoot "venv"
$venvPython = Join-Path $venvPath "Scripts\python.exe"
$reqFile = Join-Path $PSScriptRoot "requirements.txt"

# ---- Choose the game version -------------------------------------------------
# Every pitfall*.py file in this folder is offered as a version.
$versions = @(Get-ChildItem -Path $PSScriptRoot -Filter "pitfall*.py" |
              Sort-Object Name | Select-Object -ExpandProperty Name)
if ($versions.Count -eq 0) {
    Write-Error "No pitfall*.py files were found in $PSScriptRoot."
    exit 1
}

if ($versions.Count -eq 1) {
    $gameFile = Join-Path $PSScriptRoot $versions[0]
    Write-Host "Only one version found: $($versions[0])" -ForegroundColor Cyan
} else {
    Write-Host "Available versions:" -ForegroundColor Cyan
    for ($i = 0; $i -lt $versions.Count; $i++) {
        Write-Host ("  [{0}] {1}" -f ($i + 1), $versions[$i])
    }
    do {
        $choice = Read-Host "Choose a version (1-$($versions.Count))"
        $index = 0
        $valid = [int]::TryParse($choice, [ref]$index) -and $index -ge 1 -and $index -le $versions.Count
        if (-not $valid) { Write-Host "Please enter a number from 1 to $($versions.Count)." -ForegroundColor Yellow }
    } while (-not $valid)
    $gameFile = Join-Path $PSScriptRoot $versions[$index - 1]
}
Write-Host "Selected: $(Split-Path $gameFile -Leaf)" -ForegroundColor Green

# ---- Environment setup -------------------------------------------------------
# Pick a Python launcher to bootstrap uv with
$bootPy = if (Get-Command py -ErrorAction SilentlyContinue) { "py" }
          elseif (Get-Command python -ErrorAction SilentlyContinue) { "python" }
          else { $null }
if (-not $bootPy) {
    Write-Error "Python was not found. Install Python from https://www.python.org/downloads/ and tick 'Add to PATH'."
    exit 1
}

# Make sure uv is installed, then run it as 'python -m uv' so PATH does not matter
& $bootPy -m uv --version *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Installing uv..." -ForegroundColor Cyan
    & $bootPy -m pip install --user --upgrade uv
    & $bootPy -m uv --version *> $null
    if ($LASTEXITCODE -ne 0) {
        Write-Error "uv could not be installed. Try: $bootPy -m pip install uv"
        exit 1
    }
}

# Create the Python 3.12 venv if it doesn't exist or is not 3.12
$needsVenv = $true
if (Test-Path $venvPython) {
    $version = (& $venvPython -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')").Trim()
    if ($version -eq "3.12") { $needsVenv = $false }
    else {
        Write-Host "Existing venv uses Python $version. Recreating it with 3.12..." -ForegroundColor Yellow
        Remove-Item -Recurse -Force $venvPath
    }
}
if ($needsVenv) {
    Write-Host "Creating Python 3.12 virtual environment (downloads Python 3.12 if needed)..." -ForegroundColor Cyan
    & $bootPy -m uv venv --python 3.12 $venvPath
    if ($LASTEXITCODE -ne 0) { Write-Error "Failed to create the Python 3.12 venv."; exit 1 }
}

# Install dependencies using only prebuilt wheels
Write-Host "Installing requirements..." -ForegroundColor Cyan
& $bootPy -m uv pip install --python $venvPython --only-binary=:all: -r $reqFile
if ($LASTEXITCODE -ne 0) { Write-Error "Dependency installation failed."; exit 1 }

# ---- Launch --------------------------------------------------------------------
Write-Host "Starting PITFALL REINVENTED..." -ForegroundColor Green
& $venvPython $gameFile
