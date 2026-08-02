[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$venvDir = Join-Path $projectRoot ".venv"
$venvPython = Join-Path $venvDir "Scripts\python.exe"

function Test-AstroPython {
    param(
        [Parameter(Mandatory = $true)][string]$Executable,
        [string[]]$PrefixArguments = @()
    )

    try {
        & $Executable @PrefixArguments -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" 2>$null
        return $LASTEXITCODE -eq 0
    }
    catch {
        return $false
    }
}

function Find-AstroPython {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        if (Test-AstroPython -Executable "py" -PrefixArguments @("-3.11")) {
            return @{ Executable = "py"; Arguments = @("-3.11") }
        }
        if (Test-AstroPython -Executable "py" -PrefixArguments @("-3")) {
            return @{ Executable = "py"; Arguments = @("-3") }
        }
    }

    if ((Get-Command python -ErrorAction SilentlyContinue) -and
        (Test-AstroPython -Executable "python")) {
        return @{ Executable = "python"; Arguments = @() }
    }

    $knownPaths = @(
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python311\python.exe"),
        "C:\Program Files\Python311\python.exe"
    )
    foreach ($knownPath in $knownPaths) {
        if ((Test-Path -LiteralPath $knownPath) -and
            (Test-AstroPython -Executable $knownPath)) {
            return @{ Executable = $knownPath; Arguments = @() }
        }
    }

    return $null
}

Write-Host ""
Write-Host "AstroAccess setup" -ForegroundColor Cyan
Write-Host "=================" -ForegroundColor Cyan

$python = Find-AstroPython
if (-not $python) {
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        Write-Error "Python 3.11 or newer is required. Install it from https://www.python.org/downloads/ and run setup.bat again."
    }

    Write-Host "Python 3.11+ was not found. Installing the official Python 3.11 package..." -ForegroundColor Yellow
    & winget install -e --id Python.Python.3.11 --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Python installation failed. Install Python 3.11 manually, then run setup.bat again."
    }
    $python = Find-AstroPython
    if (-not $python) {
        Write-Error "Python was installed but is not available yet. Close this window, reopen Command Prompt, and run setup.bat again."
    }
}

$pythonExecutable = $python.Executable
$pythonArguments = @($python.Arguments)

if (-not (Test-Path -LiteralPath $venvPython)) {
    Write-Host "Creating an isolated environment..." -ForegroundColor Cyan
    & $pythonExecutable @pythonArguments -m venv $venvDir
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Could not create the AstroAccess environment."
    }
}

Write-Host "Installing AstroAccess and verified dependencies..." -ForegroundColor Cyan
& $venvPython -m ensurepip --upgrade
& $venvPython -m pip install --upgrade pip setuptools wheel
& $venvPython -m pip install --no-cache-dir --no-build-isolation -e $projectRoot
if ($LASTEXITCODE -ne 0) {
    Write-Error "AstroAccess dependency installation failed."
}

$env:ASTRO_TEXT_MODE = "1"
$env:ASTROACCESS_OUTPUT_DIR = Join-Path $projectRoot "outputs"
& $venvPython -m astroaccess.cli doctor
if ($LASTEXITCODE -ne 0) {
    Write-Error "AstroAccess installed, but its health check failed."
}

Write-Host ""
Write-Host "Setup complete. Run: astro" -ForegroundColor Green
