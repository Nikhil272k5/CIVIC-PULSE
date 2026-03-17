# stop-all.ps1 - Stop all Civic Pulse services

Write-Host "Stopping all Civic Pulse services..." -ForegroundColor Yellow

# Kill Python processes (backend services)
taskkill /f /im python.exe 2>$null
Write-Host "  - Python services stopped" -ForegroundColor Gray

# Kill Node processes (frontend)
taskkill /f /im node.exe 2>$null
Write-Host "  - Node processes stopped" -ForegroundColor Gray

Write-Host "`nAll services stopped!" -ForegroundColor Green
