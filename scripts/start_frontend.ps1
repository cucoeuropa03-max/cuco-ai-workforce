# ============================================================
# Start the Next.js frontend (http://localhost:3000)
# ============================================================
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
Set-Location (Join-Path $Root "frontend")

if (-not (Test-Path (Join-Path $Root "frontend\node_modules"))) {
    Write-Warning "node_modules not found. Run scripts\setup_windows.ps1 first."
    exit 1
}

npm run dev
