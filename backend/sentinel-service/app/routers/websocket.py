"""
WebSocket Router for Sentinel AI
Real-time alert streaming with Beacon Engine integration
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from typing import List, Dict, Set
import asyncio
import json
import logging
from datetime import datetime
import uuid
import random

from app.config import settings
from app.models.schemas import AlertMessage, WSMessage
from app.services.beacon_connector import beacon_connector

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Sentinel WebSocket"])


class ConnectionManager:
    """Manages WebSocket connections for real-time alerts"""
    
    def __init__(self):
        self.active_connections: Set[WebSocket] = set()
        self._alert_queue: asyncio.Queue = asyncio.Queue()
        self._running = False
    
    async def connect(self, websocket: WebSocket):
        """Accept and register a new connection"""
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info(f"WebSocket connected. Total connections: {len(self.active_connections)}")
        
        # Send welcome message
        await self.send_personal(websocket, {
            "type": "connected",
            "data": {
                "message": "Connected to Sentinel Alert Stream",
                "connections": len(self.active_connections)
            },
            "timestamp": datetime.utcnow().isoformat()
        })
    
    def disconnect(self, websocket: WebSocket):
        """Remove a connection"""
        self.active_connections.discard(websocket)
        logger.info(f"WebSocket disconnected. Remaining: {len(self.active_connections)}")
    
    async def send_personal(self, websocket: WebSocket, message: dict):
        """Send message to a specific connection"""
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.error(f"Error sending to WebSocket: {e}")
            self.disconnect(websocket)
    
    async def broadcast(self, message: dict):
        """Broadcast message to all connections"""
        if not self.active_connections:
            return
        
        disconnected = set()
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"Broadcast error: {e}")
                disconnected.add(connection)
        
        # Remove failed connections
        for conn in disconnected:
            self.disconnect(conn)
    
    async def broadcast_alert(self, alert: dict):
        """Broadcast an alert to all connections"""
        message = {
            "type": "alert",
            "data": alert,
            "timestamp": datetime.utcnow().isoformat()
        }
        await self.broadcast(message)
    
    async def queue_alert(self, alert: dict):
        """Queue an alert for broadcast"""
        await self._alert_queue.put(alert)
    
    async def start_alert_broadcaster(self):
        """Background task to broadcast queued alerts"""
        self._running = True
        while self._running:
            try:
                # Wait for alert with timeout for heartbeat
                try:
                    alert = await asyncio.wait_for(self._alert_queue.get(), timeout=30.0)
                    await self.broadcast_alert(alert)
                except asyncio.TimeoutError:
                    # Send heartbeat
                    await self.broadcast({
                        "type": "heartbeat",
                        "data": {"connections": len(self.active_connections)},
                        "timestamp": datetime.utcnow().isoformat()
                    })
            except Exception as e:
                logger.error(f"Alert broadcaster error: {e}")
                await asyncio.sleep(1)
    
    def stop(self):
        """Stop the alert broadcaster"""
        self._running = False


# Global connection manager
manager = ConnectionManager()


@router.websocket("/ws/sentinel/alerts")
async def websocket_alerts(websocket: WebSocket):
    """
    WebSocket endpoint for real-time Sentinel alerts.
    
    Streams high-severity alerts as they are detected.
    Includes periodic heartbeat messages.
    """
    await manager.connect(websocket)
    
    try:
        # Start demo alert generator for testing
        demo_task = asyncio.create_task(demo_alert_generator(websocket))
        
        while True:
            try:
                # Wait for any client message (ping, subscribe filters, etc.)
                data = await asyncio.wait_for(websocket.receive_text(), timeout=60.0)
                
                try:
                    message = json.loads(data)
                    msg_type = message.get('type', '')
                    
                    if msg_type == 'ping':
                        await manager.send_personal(websocket, {
                            "type": "pong",
                            "data": {},
                            "timestamp": datetime.utcnow().isoformat()
                        })
                    elif msg_type == 'subscribe':
                        # Handle subscription filters (route, severity, etc.)
                        filters = message.get('filters', {})
                        await manager.send_personal(websocket, {
                            "type": "subscribed",
                            "data": filters,
                            "timestamp": datetime.utcnow().isoformat()
                        })
                    else:
                        logger.debug(f"Unknown WS message type: {msg_type}")
                
                except json.JSONDecodeError:
                    logger.warning(f"Invalid JSON from WebSocket: {data}")
            
            except asyncio.TimeoutError:
                # Send heartbeat on timeout
                await manager.send_personal(websocket, {
                    "type": "heartbeat",
                    "data": {"message": "Connection alive"},
                    "timestamp": datetime.utcnow().isoformat()
                })
    
    except WebSocketDisconnect:
        demo_task.cancel()
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        demo_task.cancel()
        manager.disconnect(websocket)


async def demo_alert_generator(websocket: WebSocket):
    """Generate demo alerts for testing the WebSocket stream with Beacon integration"""
    
    # Initialize beacon connector
    await beacon_connector.start()
    
    demo_alerts = [
        {
            "text": "Wheelchair ramp not working on bus KA-01-F-1234. Driver ignored repeated requests.",
            "severity": "high",
            "aspects": ["ramp_deployment", "accessibility"],
            "route_id": "500A",
            "stop_name": "Majestic Bus Stand"
        },
        {
            "text": "Driver bahut rude tha, wheelchair ke liye ramp deploy nahi kiya. Very disappointed!",
            "severity": "high",
            "aspects": ["driver_attitude", "ramp_deployment"],
            "route_id": "335E",
            "stop_name": "Jayanagar 4th Block"
        },
        {
            "text": "Bus overcrowded at Silk Board, wheelchair user couldn't board. Waited 3 buses!",
            "severity": "high",
            "aspects": ["crowding", "accessibility"],
            "route_id": "401K",
            "stop_name": "Silk Board Junction"
        },
        {
            "text": "No announcement system working, blind passenger missed their stop",
            "severity": "medium",
            "aspects": ["announcement", "accessibility"],
            "route_id": "201D",
            "stop_name": "Koramangala"
        },
        {
            "text": "Driver over-speeding near school zone, very dangerous!",
            "severity": "high",
            "aspects": ["safety", "driver_attitude"],
            "route_id": "500D",
            "stop_name": "BTM Layout"
        }
    ]
    
    # Send a demo alert every 12-25 seconds
    while True:
        await asyncio.sleep(random.randint(12, 25))
        
        demo = random.choice(demo_alerts)
        vehicle_id = f"KA-01-F-{random.randint(1000, 1050)}"
        
        alert = {
            "alert_id": str(uuid.uuid4()),
            "message_id": str(uuid.uuid4()),
            "text": demo["text"],
            "severity": demo["severity"],
            "confidence": round(random.uniform(0.85, 0.98), 2),
            "lat": 12.9716 + random.uniform(-0.05, 0.05),
            "lng": 77.5946 + random.uniform(-0.05, 0.05),
            "route_id": demo["route_id"],
            "vehicle_id": vehicle_id,
            "aspects": demo["aspects"],
            "stop_name": demo.get("stop_name"),
            "created_at": datetime.utcnow().isoformat()
        }
        
        try:
            # Send to Sentinel WebSocket clients
            await manager.send_personal(websocket, {
                "type": "alert",
                "data": alert,
                "timestamp": datetime.utcnow().isoformat()
            })
            
            # IMPORTANT: Forward to Beacon Engine for nudge generation
            if demo["severity"] == "high":
                beacon_result = await beacon_connector.forward_alert_to_beacon(alert)
                logger.info(f"Alert forwarded to Beacon: {beacon_result}")
                
        except Exception as e:
            logger.error(f"Demo alert error: {e}")
            break  # Connection closed


# Function to push alerts from the inference service
async def push_alert(alert: dict):
    """Push an alert to all connected WebSocket clients and forward to Beacon"""
    await manager.queue_alert(alert)
    
    # Forward high-severity alerts to Beacon
    if alert.get("severity") == "high":
        await beacon_connector.forward_alert_to_beacon(alert)

