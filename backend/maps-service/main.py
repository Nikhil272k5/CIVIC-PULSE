from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import json
import asyncio
import aioredis
from typing import List
import random

app = FastAPI(title="Maps Service")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mock Redis (In-memory fallback for demo if Redis container not ready)
redis = None

@app.on_event("startup")
async def startup():
    global redis
    try:
        redis = await aioredis.create_redis_pool("redis://redis")
    except:
        print("Redis not available, using in-memory mock")

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            await connection.send_text(message)

manager = ConnectionManager()

# Background task to simulate incoming Kafka V2X messages
async def mock_v2x_stream():
    """Simulates real-time vehicle movement around Bangalore"""
    vehicles = [
        {"id": "BMTC-500A", "lat": 12.9716, "lng": 77.5946, "route": "500A", "driver": "Ramesh", "empathy": 850},
        {"id": "BMTC-335E", "lat": 12.9352, "lng": 77.6245, "route": "335E", "driver": "Suresh", "empathy": 720},
        {"id": "METRO-Purple", "lat": 12.9781, "lng": 77.5697, "route": "Purple", "driver": "AutoPilot", "empathy": 900},
    ]
    
    while True:
        updates = []
        for v in vehicles:
            # Simulate jitter/movement
            v["lat"] += random.uniform(-0.0005, 0.0005)
            v["lng"] += random.uniform(-0.0005, 0.0005)
            # 1% Chance of Ramp Event
            ramp = "DEPLOYED" if random.random() < 0.01 else "STOWED"
            
            update = {
                "vehicleId": v["id"],
                "lat": v["lat"],
                "lng": v["lng"],
                "heading": random.randint(0, 360),
                "speed": random.randint(10, 60),
                "route": v["route"],
                "driverName": v["driver"],
                "empathyScore": v["empathy"],
                "rampStatus": ramp,
                "wheelchairFlag": False,
                "timestamp": "now"
            }
            updates.append(update)
            
        await manager.broadcast(json.dumps(updates))
        await asyncio.sleep(1) # 1Hz update

@app.on_event("startup")
async def start_sim():
    asyncio.create_task(mock_v2x_stream())

@app.websocket("/ws/vehicles")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text() # Keep alive
    except WebSocketDisconnect:
        manager.disconnect(websocket)

@app.get("/maps/vehicles")
async def get_vehicles():
    # Snapshot endpoint
    return {"status": "Use WebSocket /ws/vehicles for live data"}
