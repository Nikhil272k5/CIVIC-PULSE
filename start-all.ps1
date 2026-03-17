# start-all.ps1 - Run this to start all Civic Pulse services

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "   Starting Civic Pulse Platform       " -ForegroundColor Cyan
Write-Host "   (Round 2 Enhanced Edition)          " -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Start Frontend
Write-Host "`n[1/10] Starting Frontend (React)..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'c:\Users\Nikhil\Desktop\Apticv\CIVIC-PULSE\frontend'; npm run dev -- --port 5173"

Start-Sleep 2

# Start Sentinel AI
Write-Host "[2/10] Starting Sentinel AI (Port 8001)..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'c:\Users\Nikhil\Desktop\Apticv\CIVIC-PULSE\backend\sentinel-service'; python main.py"

Start-Sleep 1

# Start QR Service
Write-Host "[3/10] Starting QR Service (Port 8002)..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'c:\Users\Nikhil\Desktop\Apticv\CIVIC-PULSE\backend\qr-service'; python main.py"

Start-Sleep 1

# Start Driver Score Service
Write-Host "[4/10] Starting Driver Score Service (Port 8003)..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'c:\Users\Nikhil\Desktop\Apticv\CIVIC-PULSE\backend\driver-score-service'; python main.py"

Start-Sleep 1

# Start Beacon Nudge Service
Write-Host "[5/10] Starting Beacon Nudge Service (Port 8004)..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'c:\Users\Nikhil\Desktop\Apticv\CIVIC-PULSE\backend\beacon-service'; python main.py"

Start-Sleep 1

# ============================================
# Round 2 New Services
# ============================================

# Start Telemetry Service
Write-Host "[6/10] Starting Telemetry Service (Port 8010)..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'c:\Users\Nikhil\Desktop\Apticv\CIVIC-PULSE\backend\telemetry-service'; python main.py"

Start-Sleep 1

# Start Digital Twin Service
Write-Host "[7/10] Starting Digital Twin Service (Port 8011)..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'c:\Users\Nikhil\Desktop\Apticv\CIVIC-PULSE\backend\digital-twin-service'; python main.py"

Start-Sleep 1

# Start Prediction Service
Write-Host "[8/10] Starting Prediction Service (Port 8012)..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'c:\Users\Nikhil\Desktop\Apticv\CIVIC-PULSE\backend\prediction-service'; python main.py"

Start-Sleep 1

# Start V2X Service
Write-Host "[9/10] Starting V2X Emergency Service (Port 8013)..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'c:\Users\Nikhil\Desktop\Apticv\CIVIC-PULSE\backend\v2x-service'; python main.py"

Start-Sleep 1

# Start CoPilot Service
Write-Host "[10/10] Starting CoPilot Service (Port 8014)..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'c:\Users\Nikhil\Desktop\Apticv\CIVIC-PULSE\backend\copilot-service'; python main.py"

Write-Host "`n========================================" -ForegroundColor Green
Write-Host "   All Services Started Successfully!  " -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green

Write-Host "`nAccess Points:" -ForegroundColor Cyan
Write-Host "  Frontend:          http://localhost:5173" -ForegroundColor White
Write-Host ""
Write-Host "  Core Services:" -ForegroundColor Magenta
Write-Host "    Sentinel API:    http://localhost:8001/docs" -ForegroundColor White
Write-Host "    QR API:          http://localhost:8002/docs" -ForegroundColor White
Write-Host "    Score API:       http://localhost:8003/docs" -ForegroundColor White
Write-Host "    Beacon API:      http://localhost:8004/docs" -ForegroundColor White
Write-Host ""
Write-Host "  Round 2 Services:" -ForegroundColor Magenta
Write-Host "    Telemetry API:   http://localhost:8010/docs" -ForegroundColor White
Write-Host "    Digital Twin:    http://localhost:8011/docs" -ForegroundColor White
Write-Host "    Prediction:      http://localhost:8012/docs" -ForegroundColor White
Write-Host "    V2X Emergency:   http://localhost:8013/docs" -ForegroundColor White
Write-Host "    CoPilot:         http://localhost:8014/docs" -ForegroundColor White

Write-Host "`nNew Pages:" -ForegroundColor Cyan
Write-Host "  Digital Twin:      http://localhost:5173/digital-twin" -ForegroundColor White
Write-Host "  Crisis Prediction: http://localhost:5173/crisis" -ForegroundColor White
Write-Host "  V2X Emergency:     http://localhost:5173/v2x" -ForegroundColor White

Write-Host "`nLogin Credentials:" -ForegroundColor Cyan
Write-Host "  Username: admin" -ForegroundColor White
Write-Host "  Password: admin" -ForegroundColor White

Write-Host "`nPress any key to exit this window..." -ForegroundColor Gray
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
