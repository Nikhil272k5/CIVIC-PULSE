"""
Telemetry Service - Real-time Vehicle Tracking via MQTT
FastAPI service for ingesting and streaming vehicle telemetry data
"""

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Set
from datetime import datetime, timedelta
import asyncio
import json
import logging
import os
import random
import math

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
KAFKA_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")

# Try to import MQTT
try:
    import paho.mqtt.client as mqtt
    MQTT_AVAILABLE = True
except ImportError:
    MQTT_AVAILABLE = False
    logger.warning("paho-mqtt not installed, using mock MQTT")

# Try to import Redis
try:
    import redis.asyncio as aioredis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("redis not installed, using in-memory cache")

# FastAPI App
app = FastAPI(
    title="Telemetry Service",
    description="Real-time vehicle telemetry ingestion via MQTT",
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

class VehiclePosition(BaseModel):
    vehicle_id: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    lat: float
    lon: float
    speed: float = 0.0
    heading: float = 0.0
    passenger_count: int = 0
    route_id: Optional[str] = None
    driver_id: Optional[str] = None
    status: str = "active"


class TelemetryStats(BaseModel):
    active_vehicles: int
    total_updates: int
    avg_speed: float
    total_passengers: int
    last_update: datetime


# ============================================
# In-Memory Storage
# ============================================

vehicle_positions: Dict[str, VehiclePosition] = {}
telemetry_stats = {
    "total_updates": 0,
    "last_update": datetime.utcnow()
}
active_websockets: Set[WebSocket] = set()


# ============================================
# Redis Cache (with fallback)
# ============================================

redis_client = None

async def init_redis():
    global redis_client
    if REDIS_AVAILABLE:
        try:
            redis_client = aioredis.from_url(REDIS_URL)
            await redis_client.ping()
            logger.info("Redis connected")
        except Exception as e:
            logger.warning(f"Redis connection failed: {e}")
            redis_client = None

async def cache_vehicle_position(position: VehiclePosition):
    """Cache vehicle position with 30s TTL"""
    if redis_client:
        try:
            key = f"vehicle:position:{position.vehicle_id}"
            await redis_client.setex(key, 30, position.json())
        except Exception as e:
            logger.error(f"Redis cache error: {e}")
    
    # Always update in-memory
    vehicle_positions[position.vehicle_id] = position

async def get_cached_position(vehicle_id: str) -> Optional[VehiclePosition]:
    """Get cached position from Redis or memory"""
    if redis_client:
        try:
            key = f"vehicle:position:{vehicle_id}"
            data = await redis_client.get(key)
            if data:
                return VehiclePosition.parse_raw(data)
        except Exception as e:
            logger.error(f"Redis get error: {e}")
    
    return vehicle_positions.get(vehicle_id)


# ============================================
# MQTT Client
# ============================================

mqtt_client = None

def on_mqtt_connect(client, userdata, flags, rc):
    if rc == 0:
        logger.info("Connected to MQTT broker")
        client.subscribe("vehicles/+/position")
        client.subscribe("vehicles/+/speed")
        client.subscribe("vehicles/+/passengers")
    else:
        logger.error(f"MQTT connection failed: {rc}")

def on_mqtt_message(client, userdata, msg):
    """Process incoming MQTT messages"""
    try:
        topic_parts = msg.topic.split("/")
        vehicle_id = topic_parts[1]
        data_type = topic_parts[2]
        
        payload = json.loads(msg.payload.decode())
        
        # Get or create position
        position = vehicle_positions.get(vehicle_id, VehiclePosition(
            vehicle_id=vehicle_id,
            lat=0.0,
            lon=0.0
        ))
        
        # Update based on message type
        if data_type == "position":
            position.lat = payload.get("lat", position.lat)
            position.lon = payload.get("lon", position.lon)
            position.heading = payload.get("heading", position.heading)
        elif data_type == "speed":
            position.speed = payload.get("speed", position.speed)
        elif data_type == "passengers":
            position.passenger_count = payload.get("count", position.passenger_count)
        
        position.timestamp = datetime.utcnow()
        position.route_id = payload.get("route_id", position.route_id)
        position.driver_id = payload.get("driver_id", position.driver_id)
        
        # Store
        vehicle_positions[vehicle_id] = position
        telemetry_stats["total_updates"] += 1
        telemetry_stats["last_update"] = datetime.utcnow()
        
        # Broadcast to WebSocket clients
        asyncio.create_task(broadcast_position(position))
        
    except Exception as e:
        logger.error(f"MQTT message processing error: {e}")

async def start_mqtt():
    """Start MQTT client"""
    global mqtt_client
    if MQTT_AVAILABLE:
        try:
            mqtt_client = mqtt.Client()
            mqtt_client.on_connect = on_mqtt_connect
            mqtt_client.on_message = on_mqtt_message
            mqtt_client.connect_async(MQTT_BROKER, MQTT_PORT, 60)
            mqtt_client.loop_start()
            logger.info("MQTT client started")
        except Exception as e:
            logger.error(f"MQTT start error: {e}")


# ============================================
# WebSocket Broadcasting
# ============================================

async def broadcast_position(position: VehiclePosition):
    """Broadcast position update to all connected clients"""
    if not active_websockets:
        return
    
    message = json.dumps({
        "type": "position_update",
        "data": position.dict(),
        "timestamp": datetime.utcnow().isoformat()
    }, default=str)
    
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
    await init_redis()
    await start_mqtt()
    # Start simulator for demo
    asyncio.create_task(run_simulator())

@app.get("/")
async def root():
    return {
        "service": "Telemetry Service",
        "status": "active",
        "mqtt": "connected" if mqtt_client else "mock",
        "redis": "connected" if redis_client else "in-memory"
    }

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "active_vehicles": len(vehicle_positions),
        "mqtt_connected": mqtt_client is not None,
        "redis_connected": redis_client is not None
    }

@app.get("/telemetry/vehicle/{vehicle_id}/latest", response_model=Optional[VehiclePosition])
async def get_vehicle_position(vehicle_id: str):
    """Get latest position for a vehicle"""
    position = await get_cached_position(vehicle_id)
    if not position:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    return position

@app.get("/telemetry/vehicles/active", response_model=List[VehiclePosition])
async def get_active_vehicles(
    stale_seconds: int = Query(60, description="Max age of position data")
):
    """Get all active vehicles (updated within stale_seconds)"""
    cutoff = datetime.utcnow() - timedelta(seconds=stale_seconds)
    active = [
        pos for pos in vehicle_positions.values()
        if pos.timestamp >= cutoff
    ]
    return sorted(active, key=lambda x: x.vehicle_id)

@app.get("/telemetry/route/{route_id}/vehicles", response_model=List[VehiclePosition])
async def get_route_vehicles(route_id: str):
    """Get all vehicles on a specific route"""
    vehicles = [
        pos for pos in vehicle_positions.values()
        if pos.route_id == route_id
    ]
    return vehicles

@app.get("/telemetry/stats", response_model=TelemetryStats)
async def get_stats():
    """Get telemetry statistics"""
    active = [
        pos for pos in vehicle_positions.values()
        if pos.timestamp >= datetime.utcnow() - timedelta(seconds=60)
    ]
    
    avg_speed = sum(v.speed for v in active) / max(len(active), 1)
    total_passengers = sum(v.passenger_count for v in active)
    
    return TelemetryStats(
        active_vehicles=len(active),
        total_updates=telemetry_stats["total_updates"],
        avg_speed=round(avg_speed, 2),
        total_passengers=total_passengers,
        last_update=telemetry_stats["last_update"]
    )

@app.websocket("/ws/telemetry/live")
async def websocket_telemetry(websocket: WebSocket):
    """WebSocket for real-time telemetry streaming"""
    await websocket.accept()
    active_websockets.add(websocket)
    logger.info(f"WebSocket connected. Total: {len(active_websockets)}")
    
    try:
        # Send initial positions
        await websocket.send_text(json.dumps({
            "type": "initial_state",
            "data": [pos.dict() for pos in vehicle_positions.values()],
            "timestamp": datetime.utcnow().isoformat()
        }, default=str))
        
        # Keep connection alive and handle incoming messages
        while True:
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=30)
                msg = json.loads(data)
                
                # Handle subscription requests
                if msg.get("type") == "ping":
                    await websocket.send_text(json.dumps({"type": "pong"}))
                    
            except asyncio.TimeoutError:
                # Send ping to keep connection alive
                await websocket.send_text(json.dumps({"type": "ping"}))
                
    except WebSocketDisconnect:
        logger.info("WebSocket disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        active_websockets.discard(websocket)


# ============================================
# Vehicle Simulator
# ============================================

# BMTC Routes (Bangalore)
BMTC_ROUTES = {
    "500A": {
        "name": "Majestic - Electronic City",
        "stops": [
            {"name": "Majestic", "lat": 12.9766, "lon": 77.5713},
            {"name": "Lalbagh", "lat": 12.9507, "lon": 77.5848},
            {"name": "Jayanagar", "lat": 12.9308, "lon": 77.5838},
            {"name": "BTM Layout", "lat": 12.9165, "lon": 77.6101},
            {"name": "Silk Board", "lat": 12.9172, "lon": 77.6227},
            {"name": "Electronic City", "lat": 12.8458, "lon": 77.6608}
        ]
    },
    "500D": {
        "name": "Majestic - Whitefield",
        "stops": [
            {"name": "Majestic", "lat": 12.9766, "lon": 77.5713},
            {"name": "MG Road", "lat": 12.9756, "lon": 77.6066},
            {"name": "Indiranagar", "lat": 12.9719, "lon": 77.6412},
            {"name": "KR Puram", "lat": 12.9981, "lon": 77.6951},
            {"name": "Whitefield", "lat": 12.9698, "lon": 77.7500}
        ]
    },
    "401": {
        "name": "Shivajinagar - Yelahanka",
        "stops": [
            {"name": "Shivajinagar", "lat": 12.9857, "lon": 77.6056},
            {"name": "Hebbal", "lat": 13.0358, "lon": 77.5970},
            {"name": "Yelahanka", "lat": 13.1007, "lon": 77.5963}
        ]
    }
}

async def run_simulator():
    """Simulate vehicle movements along routes"""
    logger.info("Starting vehicle simulator...")
    
    # Initialize 50 vehicles
    vehicles = []
    route_ids = list(BMTC_ROUTES.keys())
    
    for i in range(50):
        route_id = route_ids[i % len(route_ids)]
        route = BMTC_ROUTES[route_id]
        
        vehicle = {
            "id": f"KA-01-F-{1000 + i:04d}",
            "route_id": route_id,
            "driver_id": f"DRV{i+1:03d}",
            "progress": random.random(),  # 0-1 along route
            "direction": 1,  # 1 = forward, -1 = backward
            "speed": random.uniform(15, 45),
            "passengers": random.randint(10, 60)
        }
        vehicles.append(vehicle)
    
    while True:
        try:
            for vehicle in vehicles:
                route = BMTC_ROUTES[vehicle["route_id"]]
                stops = route["stops"]
                
                # Calculate position along route
                total_segments = len(stops) - 1
                segment_progress = vehicle["progress"] * total_segments
                segment_idx = min(int(segment_progress), total_segments - 1)
                segment_frac = segment_progress - segment_idx
                
                start = stops[segment_idx]
                end = stops[min(segment_idx + 1, len(stops) - 1)]
                
                # Interpolate position
                lat = start["lat"] + (end["lat"] - start["lat"]) * segment_frac
                lon = start["lon"] + (end["lon"] - start["lon"]) * segment_frac
                
                # Calculate heading
                heading = math.degrees(math.atan2(
                    end["lon"] - start["lon"],
                    end["lat"] - start["lat"]
                ))
                if heading < 0:
                    heading += 360
                
                # Add some randomness
                lat += random.uniform(-0.0005, 0.0005)
                lon += random.uniform(-0.0005, 0.0005)
                vehicle["speed"] = max(5, min(55, vehicle["speed"] + random.uniform(-3, 3)))
                
                # Create position update
                position = VehiclePosition(
                    vehicle_id=vehicle["id"],
                    lat=lat,
                    lon=lon,
                    speed=vehicle["speed"],
                    heading=heading,
                    passenger_count=vehicle["passengers"],
                    route_id=vehicle["route_id"],
                    driver_id=vehicle["driver_id"],
                    status="active"
                )
                
                # Store and broadcast
                await cache_vehicle_position(position)
                await broadcast_position(position)
                
                # Update progress
                vehicle["progress"] += 0.002 * vehicle["direction"]
                
                # Reverse at ends
                if vehicle["progress"] >= 1.0:
                    vehicle["direction"] = -1
                    vehicle["progress"] = 1.0
                    vehicle["passengers"] = random.randint(10, 60)
                elif vehicle["progress"] <= 0.0:
                    vehicle["direction"] = 1
                    vehicle["progress"] = 0.0
                    vehicle["passengers"] = random.randint(10, 60)
            
            telemetry_stats["total_updates"] += len(vehicles)
            telemetry_stats["last_update"] = datetime.utcnow()
            
            await asyncio.sleep(5)  # Update every 5 seconds
            
        except Exception as e:
            logger.error(f"Simulator error: {e}")
            await asyncio.sleep(5)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8010, log_level="info")
