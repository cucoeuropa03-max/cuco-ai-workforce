# ============================================================
# Check backend health. Exits 0 when healthy, 1 otherwise.
# ============================================================
param(
    [string]$Url = "http://localhost:8000/health"
)

try {
    $resp = Invoke-RestMethod -Uri $Url -Method Get -TimeoutSec 10
    Write-Host "Health check OK: status=$($resp.status) database=$($resp.database)"
    if ($resp.status -eq "ok" -and $resp.database -eq "ok") {
        exit 0
    } else {
        exit 1
    }
}
catch {
    Write-Host "Health check FAILED: $($_.Exception.Message)"
    exit 1
}
