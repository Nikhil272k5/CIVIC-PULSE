"""
Beacon Connector - Forwards Sentinel alerts to Beacon Engine v2.0
"""

import httpx
import logging
from datetime import datetime
from typing import Dict, Any, Optional
import asyncio

logger = logging.getLogger(__name__)

BEACON_URL = "http://localhost:8004"


class BeaconConnector:
    """Connector to forward Sentinel alerts to Beacon Engine"""
    
    def __init__(self):
        self.client: Optional[httpx.AsyncClient] = None
        self.beacon_url = BEACON_URL
        self.connected = False
        
    async def start(self):
        """Initialize HTTP client"""
        self.client = httpx.AsyncClient(timeout=10.0)
        self.connected = True
        logger.info(f"Beacon Connector initialized: {self.beacon_url}")
        
    async def stop(self):
        """Close HTTP client"""
        if self.client:
            await self.client.aclose()
        self.connected = False
        
    async def forward_alert_to_beacon(self, alert: Dict[str, Any]) -> Dict:
        """
        Forward a Sentinel alert to Beacon Engine.
        Beacon will evaluate triggers and generate nudges.
        """
        if not self.client:
            await self.start()
            
        # Map Sentinel alert to Beacon trigger format
        vehicle_context = {
            "vehicle_id": alert.get("vehicle_id") or f"KA-01-F-{alert.get('route_id', '0000')}",
            "driver_id": alert.get("driver_id"),
            "route_id": alert.get("route_id"),
            "lat": alert.get("lat", 12.9716),
            "lon": alert.get("lng", 77.5946),
            "speed": 25.0,  # Assume safe speed
            "heading": 0.0,
            "is_turning": False,
            "passenger_count": 35,
            "capacity": 60,
            "next_stop": alert.get("stop_name", "Unknown Stop"),
            "distance_to_stop": 150.0,
            "cognitive_load": "low"
        }
        
        # Determine trigger probabilities based on alert aspects
        aspects = alert.get("aspects", [])
        severity = alert.get("severity", {}).get("level", "low")
        
        trigger_context = {
            "wheelchair_probability": 0.85 if "ramp" in str(aspects).lower() or "wheelchair" in str(aspects).lower() else 0.3,
            "hotspot_score": 0.8 if severity == "high" else 0.4,
            "complaint_density": 0.8 if severity in ["high", "medium"] else 0.3,
            "crowding_level": 0.5,
            "is_peak_hour": False,
            "approaching_stop": True
        }
        
        try:
            response = await self.client.post(
                f"{self.beacon_url}/beacon/trigger",
                json={
                    "vehicle": vehicle_context,
                    "trigger": trigger_context
                }
            )
            
            if response.status_code == 200:
                result = response.json()
                logger.info(f"Alert forwarded to Beacon: {result}")
                return {"status": "forwarded", "beacon_response": result}
            else:
                logger.warning(f"Beacon returned {response.status_code}: {response.text}")
                return {"status": "error", "code": response.status_code}
                
        except Exception as e:
            logger.error(f"Failed to forward to Beacon: {e}")
            return {"status": "failed", "error": str(e)}
    
    async def quick_nudge(self, vehicle_id: str, nudge_type: str) -> Dict:
        """Send a quick trigger directly to Beacon"""
        if not self.client:
            await self.start()
            
        try:
            response = await self.client.post(
                f"{self.beacon_url}/beacon/quick-trigger",
                params={"vehicle_id": vehicle_id, "trigger_type": nudge_type}
            )
            return response.json()
        except Exception as e:
            logger.error(f"Quick nudge failed: {e}")
            return {"status": "failed", "error": str(e)}


# Singleton instance
beacon_connector = BeaconConnector()
