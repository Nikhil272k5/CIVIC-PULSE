# Civic Pulse - Quick Start Guide

## Overview
This guide contains all commands needed to start the Civic Pulse platform.

---

## Prerequisites
- **Node.js** (v18+)
- **Python** (3.10+)
- **VS Code** with integrated terminal

---

## Step 1: Open Terminal in VS Code

Press `` Ctrl + ` `` (backtick) to open the integrated terminal.

---

## Step 2: Start Frontend (React)

```powershell
# Terminal 1 - Frontend
cd c:\Users\Nikhil\Desktop\Apticv\CIVIC-PULSE\frontend
npm run dev -- --port 5173
```

📍 Frontend will be available at: **http://localhost:5173**

---

## Step 3: Start Backend Services

Open 4 more terminals (click the `+` button in VS Code terminal panel)

### Terminal 2 - Sentinel AI (Port 8001)
```powershell
cd c:\Users\Nikhil\Desktop\Apticv\CIVIC-PULSE\backend\sentinel-service
python main.py
```

### Terminal 3 - QR Service (Port 8002)
```powershell
cd c:\Users\Nikhil\Desktop\Apticv\CIVIC-PULSE\backend\qr-service
python main.py
```

### Terminal 4 - Driver Score Service (Port 8003)
```powershell
cd c:\Users\Nikhil\Desktop\Apticv\CIVIC-PULSE\backend\driver-score-service
python main.py
```

### Terminal 5 - Beacon Nudge Service (Port 8004)
```powershell
cd c:\Users\Nikhil\Desktop\Apticv\CIVIC-PULSE\backend\beacon-service
python main.py
```

---

## Step 4: Access the Application

Open your browser and go to:

| URL | Description |
|-----|-------------|
| http://localhost:5173 | **Frontend** (React App) |
| http://localhost:8001/docs | Sentinel API (Swagger) |
| http://localhost:8002/docs | QR Service API |
| http://localhost:8003/docs | Driver Score API |
| http://localhost:8004/docs | Beacon Nudge API |

---

## Step 5: Login Credentials

```
Username: admin
Password: admin
```

---

## Quick Start Script (All in One)

Create a file `start-all.ps1` in the CIVIC-PULSE folder and paste:

```powershell
# start-all.ps1 - Run this to start all services

Write-Host "Starting Civic Pulse Platform..." -ForegroundColor Cyan

# Start Frontend
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'c:\Users\Nikhil\Desktop\Apticv\CIVIC-PULSE\frontend'; npm run dev -- --port 5173"

# Wait a bit
Start-Sleep 2

# Start Sentinel
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'c:\Users\Nikhil\Desktop\Apticv\CIVIC-PULSE\backend\sentinel-service'; python main.py"

# Start QR Service
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'c:\Users\Nikhil\Desktop\Apticv\CIVIC-PULSE\backend\qr-service'; python main.py"

# Start Driver Score
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'c:\Users\Nikhil\Desktop\Apticv\CIVIC-PULSE\backend\driver-score-service'; python main.py"

# Start Beacon
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'c:\Users\Nikhil\Desktop\Apticv\CIVIC-PULSE\backend\beacon-service'; python main.py"

Write-Host "All services started!" -ForegroundColor Green
Write-Host "Frontend: http://localhost:5173" -ForegroundColor Yellow
```

Then run with:
```powershell
cd c:\Users\Nikhil\Desktop\Apticv\CIVIC-PULSE
.\start-all.ps1
```

---

## Stop All Services

To stop all running services:

```powershell
taskkill /f /im python.exe
taskkill /f /im node.exe
```

---

## Service Ports Reference

| Service | Port | Purpose |
|---------|------|---------|
| Frontend (React) | 5173 | Main UI |
| Sentinel AI | 8001 | NLP Sentiment Analysis |
| QR Service | 8002 | QR Generation & Validation |
| Driver Score | 8003 | Empathy Score Management |
| Beacon Nudge | 8004 | Driver Coaching Nudges |

---

## Troubleshooting

### Port Already in Use
```powershell
# Find what's using the port (e.g., 8001)
netstat -ano | findstr :8001

# Kill by PID
taskkill /f /pid <PID>
```

### Python Module Not Found
```powershell
cd c:\Users\Nikhil\Desktop\Apticv\CIVIC-PULSE\backend\sentinel-service
pip install -r requirements.txt
```

### Node Modules Missing
```powershell
cd c:\Users\Nikhil\Desktop\Apticv\CIVIC-PULSE\frontend
npm install
```

---

## Daily Usage Summary

1. Open VS Code
2. Open terminal (Ctrl + `)
3. Run: `.\start-all.ps1`
4. Open: http://localhost:5173
5. Login: admin / admin
