# ============================================================
# Stop all CUCO AI Workforce dev processes (backend + frontend).
# ============================================================
Write-Host "Stopping CUCO AI Workforce processes..."

$procs = Get-CimInstance Win32_Process | Where-Object {
    $_.CommandLine -and (
        $_.CommandLine -match "uvicorn app\.main:app" -or
        $_.CommandLine -match "next dev" -or
        $_.CommandLine -match "next start"
    )
}

if ($procs) {
    foreach ($p in $procs) {
        Write-Host "Stopping PID $($p.ProcessId): $($p.Name)"
        Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue
    }
} else {
    Write-Host "No CUCO AI Workforce processes found."
}

Write-Host "Done."
