from pydantic import BaseModel
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

class V2XData(BaseModel):
    vehicle_id: str
    speed: float # km/h
    lat: float
    lng: float
    nearby_objects: List[str] # e.g. ["pedestrian", "wheelchair", "traffic_cone"]
    cognitive_load: str # "low", "medium", "high"

class NudgeAlert(BaseModel):
    alert_type: str # "visual", "audio", "haptic"
    priority: str # "info", "warning", "critical"
    message: str
    action_required: Optional[str]

class NudgeEngine:
    def __init__(self):
        # Define geofences (Mock)
        self.hospital_zone = {"lat": 12.97, "lng": 77.59, "radius_km": 0.5}

    def evaluate(self, data: V2XData) -> Optional[NudgeAlert]:
        """
        Safety-first HMI Logic:
        - Only send non-critical alerts if cognitive load is LOW.
        - Send critical alerts regardless of load.
        """
        alerts = []
        
        # Rule 1: Wheelchair Probability
        if "wheelchair" in data.nearby_objects:
            alert = NudgeAlert(
                alert_type="audio",
                priority="critical",
                message="Caution: Wheelchair user detected ahead. Prepare to deploy ramp.",
                action_required="Slow Down"
            )
            return alert # Critical, return immediately

        # Rule 2: Speeding
        if data.speed > 60:
            return NudgeAlert(
                alert_type="visual",
                priority="warning",
                message="Speed Limit Exceeded. Reduce Speed.",
                action_required="Brake"
            )

        # Rule 3: Contextual Empathy (Hospital Zone)
        # Simple distance check (omitted for brevity, assume "in zone")
        # Only if Load is Low
        if data.cognitive_load == "low":
            return NudgeAlert(
                alert_type="visual",
                priority="info",
                message="Hospital Zone: High Empathy Required. No Honking.",
                action_required="Silence Horn"
            )
            
        return None

nudge_engine = NudgeEngine()
