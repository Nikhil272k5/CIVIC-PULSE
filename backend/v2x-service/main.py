"""
V2X Emergency Service - Green Corridor for Emergency Vehicles
MQTT-based emergency vehicle detection and bus coordination
"""

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Set, Any
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import json
import logging
import os
import random
import uuid
import math

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# Try to import MQTT
try:
    import paho.mqtt.client as mqtt
    MQTT_AVAILABLE = True
except ImportError:
    MQTT_AVAILABLE = False
    logger.warning("paho-mqtt not installed")

# FastAPI App
app = FastAPI(
    title="V2X Emergency Service",
    description="Green corridor coordination for emergency vehicles",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================
# Schemas
# ============================================

class EmergencyType(str, Enum):
    AMBULANCE = "ambulance"
    FIRE = "fire_truck"
    POLICE = "police"
    VIP = "vip_convoy"

class PriorityLevel(str, Enum):
    ROUTINE = "routine"
    URGENT = "urgent"
    CRITICAL = "critical"

class EmergencyBroadcast(BaseModel):
    vehicle_type: EmergencyType
    vehicle_id: str
    lat: float
    lon: float
    heading: float = 0.0
    speed: float = 0.0
    destination: str
    eta_minutes: float
    priority_level: PriorityLevel = PriorityLevel.CRITICAL

class AffectedBus(BaseModel):
    bus_id: str
    driver_id: Optional[str]
    route_id: str
    distance_to_emergency: float
    estimated_time_to_collision: float
    action_required: str
    action_sent_at: datetime
    acknowledged: bool = False
    acknowledged_at: Optional[datetime] = None

class EmergencyIncident(BaseModel):
    incident_id: str
    emergency_vehicle: EmergencyBroadcast
    status: str  # active, resolved
    affected_buses: List[AffectedBus]
    time_saved_seconds: float = 0.0
    created_at: datetime
    resolved_at: Optional[datetime] = None

class PriorityNudge(BaseModel):
    nudge_id: str
    bus_id: str
    urgency: str
    action: str
    reason: str
    visual_alert: str
    audio_alert: str


# ============================================
# In-Memory Storage
# ============================================

active_emergencies: Dict[str, EmergencyIncident] = {}
incident_history: List[EmergencyIncident] = []
bus_positions: Dict[str, Dict] = {}  # Mock bus positions
active_websockets: Set[WebSocket] = set()

# Performance stats
stats = {
    "total_emergencies": 0,
    "total_time_saved": 0.0,
    "buses_yielded": 0,
    "avg_response_time": 0.0
}


# ============================================
# Mock Bus Data
# ============================================

def init_mock_buses():
    """Initialize mock bus positions"""
    for i in range(30):
        bus_id = f"KA-01-F-{1000 + i:04d}"
        bus_positions[bus_id] = {
            "bus_id": bus_id,
            "driver_id": f"DRV{i+1:03d}",
            "route_id": ["500A", "500D", "401", "365"][i % 4],
            "lat": 12.9 + random.uniform(0, 0.15),
            "lon": 77.55 + random.uniform(0, 0.15),
            "speed": random.uniform(15, 45),
            "heading": random.uniform(0, 360)
        }


# ============================================
# Priority Algorithm
# ============================================

def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance in meters between two coordinates"""
    R = 6371000  # Earth's radius in meters
    
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)
    
    a = math.sin(delta_lat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    
    return R * c

def find_affected_buses(emergency: EmergencyBroadcast, impact_radius: float = 500) -> List[AffectedBus]:
    """Find buses within impact zone of emergency vehicle"""
    affected = []
    
    for bus_id, bus in bus_positions.items():
        distance = calculate_distance(
            emergency.lat, emergency.lon,
            bus["lat"], bus["lon"]
        )
        
        if distance <= impact_radius:
            # Calculate time to collision
            relative_speed = emergency.speed + bus["speed"]
            time_to_collision = distance / max(relative_speed, 1) * 3.6  # seconds
            
            # Determine required action
            if time_to_collision < 15:
                action = "PULL OVER IMMEDIATELY"
            elif time_to_collision < 30:
                action = "REDUCE SPEED - PREPARE TO YIELD"
            else:
                action = "MAINTAIN AWARENESS"
            
            affected_bus = AffectedBus(
                bus_id=bus_id,
                driver_id=bus.get("driver_id"),
                route_id=bus.get("route_id", "unknown"),
                distance_to_emergency=round(distance, 1),
                estimated_time_to_collision=round(time_to_collision, 1),
                action_required=action,
                action_sent_at=datetime.utcnow(),
                acknowledged=False
            )
            affected.append(affected_bus)
    
    return sorted(affected, key=lambda x: x.distance_to_emergency)

def generate_priority_nudge(bus: AffectedBus, emergency: EmergencyBroadcast) -> PriorityNudge:
    """Generate priority override nudge for bus driver"""
    
    urgency = "critical" if bus.estimated_time_to_collision < 20 else (
        "high" if bus.estimated_time_to_collision < 45 else "normal"
    )
    
    return PriorityNudge(
        nudge_id=str(uuid.uuid4()),
        bus_id=bus.bus_id,
        urgency=urgency,
        action=bus.action_required,
        reason=f"{emergency.vehicle_type.value.upper()} approaching in {int(bus.estimated_time_to_collision)}s - {emergency.destination}",
        visual_alert="RED_FLASHING" if urgency == "critical" else "AMBER_FLASHING",
        audio_alert="EMERGENCY_SIREN" if urgency == "critical" else "ALERT_CHIME"
    )


# ============================================
# WebSocket Broadcasting
# ============================================

async def broadcast_update(update: dict):
    """Broadcast update to all connected clients"""
    if not active_websockets:
        return
    
    message = json.dumps(update, default=str)
    disconnected = set()
    
    for ws in active_websockets:
        try:
            await ws.send_text(message)
        except:
            disconnected.add(ws)
    
    for ws in disconnected:
        active_websockets.discard(ws)


# ============================================
# Endpoints
# ============================================

@app.on_event("startup")
async def startup():
    init_mock_buses()
    # Start emergency simulator for demo
    asyncio.create_task(emergency_simulator())

@app.get("/")
async def root():
    return {
        "service": "V2X Emergency Service",
        "status": "active",
        "active_emergencies": len(active_emergencies),
        "monitored_buses": len(bus_positions)
    }

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "mqtt_connected": MQTT_AVAILABLE,
        "active_emergencies": len(active_emergencies),
        "total_processed": stats["total_emergencies"]
    }

@app.post("/v2x/emergency/broadcast")
async def receive_emergency_broadcast(emergency: EmergencyBroadcast):
    """Receive and process emergency vehicle broadcast"""
    incident_id = str(uuid.uuid4())
    
    # Find affected buses
    affected = find_affected_buses(emergency)
    
    # Create incident
    incident = EmergencyIncident(
        incident_id=incident_id,
        emergency_vehicle=emergency,
        status="active",
        affected_buses=affected,
        time_saved_seconds=0,
        created_at=datetime.utcnow()
    )
    
    active_emergencies[incident_id] = incident
    stats["total_emergencies"] += 1
    
    # Generate nudges for affected buses
    nudges = []
    for bus in affected:
        nudge = generate_priority_nudge(bus, emergency)
        nudges.append(nudge.dict())
        stats["buses_yielded"] += 1
    
    # Broadcast to WebSocket clients
    await broadcast_update({
        "type": "emergency_detected",
        "incident_id": incident_id,
        "emergency": emergency.dict(),
        "affected_buses": len(affected),
        "nudges_sent": len(nudges)
    })
    
    logger.info(f"Emergency broadcast received: {incident_id}, affected buses: {len(affected)}")
    
    return {
        "incident_id": incident_id,
        "status": "active",
        "affected_buses": len(affected),
        "nudges_generated": nudges,
        "response_time_ms": 50  # Simulated
    }

@app.get("/v2x/emergency/active")
async def get_active_emergencies():
    """List all active emergencies"""
    return {
        "emergencies": [e.dict() for e in active_emergencies.values()],
        "total": len(active_emergencies)
    }

@app.get("/v2x/emergency/{incident_id}")
async def get_emergency_incident(incident_id: str):
    """Get details of a specific emergency incident"""
    if incident_id not in active_emergencies:
        # Check history
        for incident in incident_history:
            if incident.incident_id == incident_id:
                return incident.dict()
        raise HTTPException(status_code=404, detail="Incident not found")
    
    return active_emergencies[incident_id].dict()

@app.get("/v2x/emergency/{incident_id}/impact")
async def get_emergency_impact(incident_id: str):
    """Get affected buses for an emergency"""
    if incident_id not in active_emergencies:
        raise HTTPException(status_code=404, detail="Incident not found")
    
    incident = active_emergencies[incident_id]
    
    return {
        "incident_id": incident_id,
        "affected_buses": [b.dict() for b in incident.affected_buses],
        "total_affected": len(incident.affected_buses),
        "acknowledged_count": sum(1 for b in incident.affected_buses if b.acknowledged),
        "pending_count": sum(1 for b in incident.affected_buses if not b.acknowledged)
    }

@app.post("/v2x/emergency/{incident_id}/complete")
async def complete_emergency(incident_id: str, time_saved_seconds: float = 0):
    """Mark emergency as resolved"""
    if incident_id not in active_emergencies:
        raise HTTPException(status_code=404, detail="Incident not found")
    
    incident = active_emergencies[incident_id]
    incident.status = "resolved"
    incident.resolved_at = datetime.utcnow()
    incident.time_saved_seconds = time_saved_seconds
    
    stats["total_time_saved"] += time_saved_seconds
    
    # Move to history
    incident_history.append(incident)
    del active_emergencies[incident_id]
    
    # Broadcast
    await broadcast_update({
        "type": "emergency_resolved",
        "incident_id": incident_id,
        "time_saved_seconds": time_saved_seconds
    })
    
    return {
        "incident_id": incident_id,
        "status": "resolved",
        "time_saved_seconds": time_saved_seconds
    }

@app.post("/v2x/bus/{bus_id}/acknowledge")
async def acknowledge_priority(bus_id: str, incident_id: Optional[str] = None):
    """Acknowledge priority nudge from bus driver"""
    # Find incident
    target_incident = None
    if incident_id and incident_id in active_emergencies:
        target_incident = active_emergencies[incident_id]
    else:
        # Find any active incident affecting this bus
        for inc in active_emergencies.values():
            for bus in inc.affected_buses:
                if bus.bus_id == bus_id:
                    target_incident = inc
                    break
    
    if not target_incident:
        raise HTTPException(status_code=404, detail="No active emergency for this bus")
    
    # Update acknowledgment
    for bus in target_incident.affected_buses:
        if bus.bus_id == bus_id:
            bus.acknowledged = True
            bus.acknowledged_at = datetime.utcnow()
            break
    
    await broadcast_update({
        "type": "bus_acknowledged",
        "bus_id": bus_id,
        "incident_id": target_incident.incident_id
    })
    
    return {"status": "acknowledged", "bus_id": bus_id}

@app.get("/v2x/stats")
async def get_stats():
    """Get V2X performance statistics"""
    return {
        "total_emergencies": stats["total_emergencies"],
        "total_time_saved_seconds": stats["total_time_saved"],
        "total_time_saved_formatted": f"{int(stats['total_time_saved'] // 60)}m {int(stats['total_time_saved'] % 60)}s",
        "buses_yielded": stats["buses_yielded"],
        "active_incidents": len(active_emergencies),
        "resolved_incidents": len(incident_history)
    }

@app.get("/v2x/history")
async def get_incident_history(limit: int = 20):
    """Get recent incident history"""
    return {
        "incidents": [i.dict() for i in incident_history[-limit:]],
        "total": len(incident_history)
    }

@app.websocket("/ws/v2x/live")
async def websocket_v2x(websocket: WebSocket):
    """WebSocket for real-time V2X updates"""
    await websocket.accept()
    active_websockets.add(websocket)
    
    try:
        # Send current state
        await websocket.send_text(json.dumps({
            "type": "state",
            "active_emergencies": [e.dict() for e in active_emergencies.values()],
            "stats": stats
        }, default=str))
        
        while True:
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=30)
                msg = json.loads(data)
                
                if msg.get("type") == "ping":
                    await websocket.send_text(json.dumps({"type": "pong"}))
                    
            except asyncio.TimeoutError:
                await websocket.send_text(json.dumps({"type": "ping"}))
                
    except WebSocketDisconnect:
        pass
    finally:
        active_websockets.discard(websocket)


# ============================================
# Emergency Simulator (Demo)
# ============================================

async def emergency_simulator():
    """Simulate emergency vehicles for demo purposes"""
    await asyncio.sleep(30)  # Wait before starting
    
    destinations = [
        "Victoria Hospital",
        "Bowring Hospital",
        "NIMHANS",
        "St. John's Hospital",
        "Manipal Hospital"
    ]
    
    while True:
        try:
            # Random chance of emergency
            if random.random() < 0.1:  # 10% chance every cycle
                emergency = EmergencyBroadcast(
                    vehicle_type=random.choice(list(EmergencyType)),
                    vehicle_id=f"EMR-{random.randint(1000, 9999)}",
                    lat=12.9 + random.uniform(0.05, 0.1),
                    lon=77.55 + random.uniform(0.05, 0.1),
                    heading=random.uniform(0, 360),
                    speed=random.uniform(50, 80),
                    destination=random.choice(destinations),
                    eta_minutes=random.uniform(3, 12),
                    priority_level=random.choice(list(PriorityLevel))
                )
                
                # Process emergency
                await receive_emergency_broadcast(emergency)
                
                # Auto-resolve after some time
                await asyncio.sleep(random.uniform(30, 90))
                
                for incident_id in list(active_emergencies.keys()):
                    time_saved = random.uniform(60, 300)
                    await complete_emergency(incident_id, time_saved)
            
            await asyncio.sleep(60)  # Check every minute
            
        except Exception as e:
            logger.error(f"Simulator error: {e}")
            await asyncio.sleep(60)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8013, log_level="info")
