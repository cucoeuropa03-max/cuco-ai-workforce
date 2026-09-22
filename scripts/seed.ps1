# ============================================================
# Seed demo data (20 cases, 40 tasks, 100 audit logs).
# Requires the backend venv and applied migrations.
# ============================================================
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $Root "backend\.venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    Write-Error "Backend venv not found. Run scripts\setup_windows.ps1 first."
    exit 1
}

Set-Location (Join-Path $Root "backend")
& $Python -m app.seed
