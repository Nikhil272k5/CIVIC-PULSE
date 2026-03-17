Write-Host "Starting Civic Pulse Platform..." -ForegroundColor Green

# 1. Start Infrastructure
Write-Host "Step 1: Launching Infrastructure (Postgres, Redis, Kafka)..."
docker-compose -f infrastructure/docker-compose.yml up -d

# 2. Setup Backend Virtual Envs (User would ideally do this, but we print instructions)
Write-Host "
[IMPORTANT]
To run the services, open 5 separate terminals and run:

1. Sentinel Service:
   cd backend/sentinel-service
   pip install -r requirements.txt
   python main.py

2. Beacon Service:
   cd backend/beacon-service
   pip install -r requirements.txt
   python main.py

3. Impact Service:
   cd backend/impact-service
   python main.py

4. Flywheel Service:
   cd backend/flywheel-service
   python main.py

5. Frontend:
   cd frontend
   npm install
   npm run dev

Then open http://localhost:5173
" -ForegroundColor Cyan
