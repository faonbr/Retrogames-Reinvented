# build-slipstream-exe.ps1
# Packs SLIPSTREAM into a single Windows executable: dist\SLIPSTREAM.exe
# The exe includes Python and pygame, so it runs on Windows 10 and later (64-bit)
# without installing anything.
#
# Usage (from the folder containing slipstream.py):
#   powershell -ExecutionPolicy Bypass -File .\build-slipstream-exe.ps1
#
# Run run-slipstream.ps1 once first so the 'venv' folder exists.

$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

$gameFile = Join-Path $PSScriptRoot "slipstream.py"
$venvPython = Join-Path $PSScriptRoot "venv\Scripts\python.exe"

if (-not (Test-Path $gameFile)) {
    Write-Error "slipstream.py was not found in $PSScriptRoot."
    exit 1
}
if (-not (Test-Path $venvPython)) {
    Write-Error "The 'venv' folder is missing. Run run-slipstream.ps1 once first."
    exit 1
}

# Use the launcher that exists on this machine to drive uv
$bootPy = if (Get-Command py -ErrorAction SilentlyContinue) { "py" } else { "python" }

# Install the packaging tool into the same venv that has pygame
Write-Host "Installing PyInstaller..." -ForegroundColor Cyan
& $bootPy -m uv pip install --python $venvPython pyinstaller
if ($LASTEXITCODE -ne 0) { Write-Error "Could not install PyInstaller."; exit 1 }

# Build a single-file, windowed executable
Write-Host "Building SLIPSTREAM.exe (this takes a minute or two)..." -ForegroundColor Cyan
& $venvPython -m PyInstaller --onefile --windowed --clean --noconfirm --name SLIPSTREAM $gameFile
if ($LASTEXITCODE -ne 0) { Write-Error "PyInstaller failed. Scroll up to see the error."; exit 1 }

$exe = Join-Path $PSScriptRoot "dist\SLIPSTREAM.exe"
Write-Host ""
Write-Host "Done: $exe" -ForegroundColor Green
Write-Host "You can copy SLIPSTREAM.exe anywhere and double-click it." -ForegroundColor Green
