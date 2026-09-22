# ============================================================
# Start both backend and frontend in separate windows.
# ============================================================
$Root = Split-Path -Parent $PSScriptRoot
$Scripts = Join-Path $Root "scripts"
$BackendScript = Join-Path $Scripts "start_backend.ps1"
$FrontendScript = Join-Path $Scripts "start_frontend.ps1"

Write-Host "Starting backend (http://localhost:8000) ..."
Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "`"$BackendScript`""

Write-Host "Starting frontend (http://localhost:3000) ..."
Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "`"$FrontendScript`""

Write-Host "Both processes started. Run scripts\stop_all.ps1 to stop them."
