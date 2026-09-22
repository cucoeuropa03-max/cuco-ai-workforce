# ============================================================
# CUCO AI Workforce — Windows setup
# Creates the backend venv, installs dependencies, initializes
# the SQLite database and runs Alembic migrations.
# ============================================================
$ErrorActionPreference = "Stop"

# Refresh PATH so freshly-installed tools (Python, Git) are found.
$env:Path = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "User")

$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"
$Venv = Join-Path $Backend ".venv"
$Python = Join-Path $Venv "Scripts\python.exe"

# --- 1. Python virtual environment ---
if (-not (Test-Path $Python)) {
    Write-Host "[setup] creating backend virtualenv..."
    python -m venv $Venv
}

# --- 2. Backend dependencies ---
Write-Host "[setup] installing backend requirements..."
& $Python -m pip install --upgrade pip --quiet
& $Python -m pip install -r (Join-Path $Backend "requirements.txt")

# --- 3. Frontend dependencies ---
Write-Host "[setup] installing frontend packages..."
Push-Location $Frontend
try { npm install } finally { Pop-Location }

# --- 4. Environment file ---
$EnvFile = Join-Path $Root ".env"
if (-not (Test-Path $EnvFile)) {
    Copy-Item (Join-Path $Root ".env.example") $EnvFile
    Write-Host "[setup] created .env from .env.example"
}

# --- 5. Runtime directories ---
New-Item -ItemType Directory -Force (Join-Path $Root "data") | Out-Null
New-Item -ItemType Directory -Force (Join-Path $Root "logs") | Out-Null

# --- 6. Database migrations ---
Write-Host "[setup] running database migrations..."
Push-Location $Backend
try { & $Python -m alembic upgrade head } finally { Pop-Location }

Write-Host "[setup] complete."
