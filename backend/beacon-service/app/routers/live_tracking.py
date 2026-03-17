from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import List, Dict
import random
import asyncio
import uuid

router = APIRouter(prefix="/maps", tags=["Live Fleet Map"])

class VehicleManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        # Simulate initial fleet state
        self.vehicles = self._generate_initial_fleet(30)

    def _generate_initial_fleet(self, count: int) -> List[Dict]:
        fleet = []
        base_lat = 12.9716
        base_lng = 77.5946
        
        for i in range(count):
            fleet.append({
                "vehicle_id": f"KA-01-F-{1000+i}",
                "driver_name": f"Driver {i+1}",
                "route_id": f"500-{chr(65 + (i%5))}", # 500-A, 500-B
                "lat": base_lat + (random.random() - 0.5) * 0.1,
                "lng": base_lng + (random.random() - 0.5) * 0.1,
                "empathy_score": random.randint(700, 990),
                "ramp_status": random.choice(["stowed", "deployed"]) if random.random() > 0.9 else "stowed",
                "wheelchair_onboard": random.random() > 0.85
            })
        return fleet

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast_updates(self):
        while True:
            # Update positions slightly
            for v in self.vehicles:
                v["lat"] += (random.random() - 0.5) * 0.001
                v["lng"] += (random.random() - 0.5) * 0.001
                # Randomly toggle ramp status for demo
                if random.random() > 0.98:
                     v["ramp_status"] = "deployed" if v["ramp_status"] == "stowed" else "stowed"
            
            payload = {"type": "fleet_update", "data": self.vehicles}
            
            for connection in self.active_connections:
                try:
                    await connection.send_json(payload)
                except:
                    self.disconnect(connection)
            
            await asyncio.sleep(2) # 2-second update interval

manager = VehicleManager()

@router.get("/vehicles")
async def get_active_vehicles():
    """Snapshot of current vehicle locations"""
    return manager.vehicles

@router.websocket("/ws/vehicles")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        # Start broadcasting loop if not already running (simplified for demo)
        # In prod, this loop is a background worker
        await manager.broadcast_updates()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
