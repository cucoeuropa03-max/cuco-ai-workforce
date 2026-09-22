# ============================================================
# Start the FastAPI backend (http://localhost:8000)
# ============================================================
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $Root "backend\.venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    Write-Error "Backend venv not found. Run scripts\setup_windows.ps1 first."
    exit 1
}

Set-Location $Root
& $Python -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000 --reload
