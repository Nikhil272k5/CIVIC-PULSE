"""
UPGRADED BEACON ENGINE v2.0
Dynamic trigger system, safety logic, multi-modal nudges, voice integration, and logging
"""

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List, Set
from datetime import datetime, timedelta
from enum import Enum
import uuid
import asyncio
import json
import os
import logging
import random
import math

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Beacon Nudge Engine v2.0",
    description="Upgraded nudge engine with dynamic triggers, safety logic, voice assistant, and logging",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================
# ENUMS & SCHEMAS
# ============================================

class NudgeType(str, Enum):
    ACCESSIBILITY = "accessibility"
    COURTESY = "courtesy"
    SAFETY = "safety"
    DE_ESCALATION = "de_escalation"
    CROWDING = "crowding"
    POSITIVE = "positive"

class NudgeChannel(str, Enum):
    VISUAL = "visual"
    AUDIO = "audio"
    HAPTIC = "haptic"

class TriggerType(str, Enum):
    WHEELCHAIR_PREDICTION = "wheelchair_prediction"
    HOTSPOT_ENTRY = "hotspot_entry"
    COMPLAINT_DENSITY = "complaint_density"
    CROWDING = "crowding"
    PEAK_HOURS = "peak_hours"
    APPROACHING_STOP = "approaching_stop"
    QR_VALIDATION = "qr_validation"
    SENTINEL_ALERT = "sentinel_alert"
    MANUAL = "manual"

class DriverResponse(str, Enum):
    ACKNOWLEDGED = "acknowledged"
    SKIPPED = "skipped"
    PENDING = "pending"


# ============================================
# CONFIGURATION
# ============================================

CONFIG = {
    "max_speed_for_nudge": 40,  # km/h
    "nudge_cooldown_seconds": 120,
    "wheelchair_probability_threshold": 0.6,
    "complaint_density_threshold": 0.7,
    "crowding_threshold": 0.8,
    "peak_hours": [(7, 10), (17, 20)],  # 7-10 AM, 5-8 PM
    "supported_languages": ["en", "hi", "kn"]
}


# ============================================
# SCHEMAS
# ============================================

class VehicleContext(BaseModel):
    vehicle_id: str
    driver_id: Optional[str] = None
    route_id: Optional[str] = None
    lat: float = 12.9716
    lon: float = 77.5946
    speed: float = 0.0
    heading: float = 0.0
    is_turning: bool = False
    passenger_count: int = 30
    capacity: int = 60
    next_stop: Optional[str] = None
    distance_to_stop: float = 500.0
    cognitive_load: str = "low"  # low, medium, high

class TriggerContext(BaseModel):
    wheelchair_probability: float = 0.0
    hotspot_score: float = 0.0
    complaint_density: float = 0.0
    crowding_level: float = 0.5
    is_peak_hour: bool = False
    approaching_stop: bool = False

class Nudge(BaseModel):
    nudge_id: str
    vehicle_id: str
    driver_id: Optional[str]
    nudge_type: NudgeType
    trigger_type: TriggerType
    priority: str = "normal"
    
    # Multi-modal content
    visual_message: str
    audio_message: str
    audio_message_hi: Optional[str] = None
    audio_message_kn: Optional[str] = None
    haptic_pattern: str = "none"  # none, soft, medium, urgent
    
    # Coaching
    coaching_tip: Optional[str] = None
    follow_up_instruction: Optional[str] = None
    
    # State
    delivered: bool = False
    delivered_at: Optional[datetime] = None
    driver_response: DriverResponse = DriverResponse.PENDING
    acknowledged_at: Optional[datetime] = None
    voice_played: bool = False
    
    # Metadata
    trigger_reason: str
    safety_check_passed: bool
    safety_delay_applied: bool = False
    created_at: datetime
    
    class Config:
        use_enum_values = True

class SafetyCheckResult(BaseModel):
    is_safe: bool
    reason: str
    delay_recommended: bool = False
    delay_seconds: int = 0

class NudgeLog(BaseModel):
    log_id: str
    nudge_id: str
    timestamp: datetime
    trigger_type: str
    nudge_type: str
    vehicle_id: str
    driver_id: Optional[str]
    voice_output_used: bool
    driver_response: str
    response_time_seconds: Optional[float]
    sent_to_impact_correlator: bool = False


# ============================================
# IN-MEMORY STORAGE
# ============================================

nudges: Dict[str, Nudge] = {}
nudge_logs: List[NudgeLog] = []
vehicle_contexts: Dict[str, VehicleContext] = {}
trigger_contexts: Dict[str, TriggerContext] = {}
last_nudge_time: Dict[str, datetime] = {}
active_ws: Set[WebSocket] = set()

# Hotspot zones (simulated - Bangalore areas with high complaint density)
HOTSPOT_ZONES = [
    {"name": "Majestic Bus Stand", "lat": 12.9766, "lon": 77.5713, "radius": 300, "score": 0.85},
    {"name": "KR Market", "lat": 12.9629, "lon": 77.5779, "radius": 200, "score": 0.75},
    {"name": "Silk Board Junction", "lat": 12.9172, "lon": 77.6227, "radius": 400, "score": 0.90},
    {"name": "Shivajinagar", "lat": 12.9857, "lon": 77.6056, "radius": 250, "score": 0.70}
]


# ============================================
# MODULE 1: TRIGGER SYSTEM
# ============================================

def check_wheelchair_prediction(context: TriggerContext, vehicle: VehicleContext) -> tuple[bool, str]:
    """Check if wheelchair user is predicted at next stop"""
    if context.wheelchair_probability >= CONFIG["wheelchair_probability_threshold"]:
        return True, f"Wheelchair user predicted at {vehicle.next_stop} ({context.wheelchair_probability*100:.0f}% probability)"
    return False, ""

def check_hotspot_entry(vehicle: VehicleContext) -> tuple[bool, str, float]:
    """Check if vehicle is entering a complaint hotspot zone"""
    for zone in HOTSPOT_ZONES:
        distance = calculate_distance(vehicle.lat, vehicle.lon, zone["lat"], zone["lon"])
        if distance <= zone["radius"]:
            return True, f"Entering hotspot: {zone['name']} (score: {zone['score']})", zone["score"]
    return False, "", 0.0

def check_complaint_density(context: TriggerContext) -> tuple[bool, str]:
    """Check if complaint density exceeds threshold"""
    if context.complaint_density >= CONFIG["complaint_density_threshold"]:
        return True, f"High complaint density on this route ({context.complaint_density*100:.0f}%)"
    return False, ""

def check_crowding(vehicle: VehicleContext) -> tuple[bool, str, float]:
    """Check if bus is crowded"""
    crowding_level = vehicle.passenger_count / max(vehicle.capacity, 1)
    if crowding_level >= CONFIG["crowding_threshold"]:
        return True, f"Bus at {crowding_level*100:.0f}% capacity", crowding_level
    return False, "", crowding_level

def check_peak_hours() -> bool:
    """Check if current time is peak hours"""
    current_hour = datetime.now().hour
    for start, end in CONFIG["peak_hours"]:
        if start <= current_hour < end:
            return True
    return False

def check_approaching_stop(vehicle: VehicleContext) -> bool:
    """Check if approaching next stop"""
    return vehicle.distance_to_stop <= 200  # Within 200 meters

def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance in meters"""
    R = 6371000
    lat1_rad, lat2_rad = math.radians(lat1), math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)
    a = math.sin(delta_lat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

def evaluate_triggers(vehicle: VehicleContext, trigger: TriggerContext) -> List[tuple]:
    """Evaluate all triggers and return list of (triggered, type, reason)"""
    triggers = []
    
    # Wheelchair prediction
    triggered, reason = check_wheelchair_prediction(trigger, vehicle)
    if triggered:
        triggers.append((TriggerType.WHEELCHAIR_PREDICTION, reason, NudgeType.ACCESSIBILITY))
    
    # Hotspot entry
    triggered, reason, score = check_hotspot_entry(vehicle)
    if triggered:
        triggers.append((TriggerType.HOTSPOT_ENTRY, reason, NudgeType.COURTESY))
    
    # Complaint density
    triggered, reason = check_complaint_density(trigger)
    if triggered:
        triggers.append((TriggerType.COMPLAINT_DENSITY, reason, NudgeType.DE_ESCALATION))
    
    # Crowding
    triggered, reason, level = check_crowding(vehicle)
    if triggered:
        triggers.append((TriggerType.CROWDING, reason, NudgeType.CROWDING))
    
    # Peak hours + approaching stop
    if check_peak_hours() and check_approaching_stop(vehicle):
        triggers.append((TriggerType.PEAK_HOURS, "Peak hour stop approach", NudgeType.COURTESY))
    
    return triggers


# ============================================
# MODULE 2: SAFETY SYSTEM
# ============================================

def check_safety(vehicle: VehicleContext) -> SafetyCheckResult:
    """Perform safety checks before nudge delivery"""
    
    # Speed check
    if vehicle.speed > CONFIG["max_speed_for_nudge"]:
        return SafetyCheckResult(
            is_safe=False,
            reason=f"Speed too high ({vehicle.speed} km/h > {CONFIG['max_speed_for_nudge']} km/h)",
            delay_recommended=True,
            delay_seconds=10
        )
    
    # Sharp turn check
    if vehicle.is_turning:
        return SafetyCheckResult(
            is_safe=False,
            reason="Driver is currently turning",
            delay_recommended=True,
            delay_seconds=5
        )
    
    # Cognitive load check
    if vehicle.cognitive_load == "high":
        return SafetyCheckResult(
            is_safe=False,
            reason="High cognitive load detected",
            delay_recommended=True,
            delay_seconds=15
        )
    
    # Cooldown check
    last_time = last_nudge_time.get(vehicle.vehicle_id)
    if last_time:
        elapsed = (datetime.utcnow() - last_time).total_seconds()
        if elapsed < CONFIG["nudge_cooldown_seconds"]:
            remaining = CONFIG["nudge_cooldown_seconds"] - elapsed
            return SafetyCheckResult(
                is_safe=False,
                reason=f"Cooldown active ({remaining:.0f}s remaining)",
                delay_recommended=False
            )
    
    return SafetyCheckResult(is_safe=True, reason="All safety checks passed")


# ============================================
# MODULE 3: NUDGE GENERATOR
# ============================================

NUDGE_TEMPLATES = {
    NudgeType.ACCESSIBILITY: {
        "visual": "🦽 Wheelchair user expected at {next_stop}. Please prepare ramp deployment.",
        "audio_en": "Attention driver. A wheelchair passenger is likely at the next stop. Please deploy the ramp safely.",
        "audio_hi": "ध्यान दें चालक। अगले स्टॉप पर व्हीलचेयर यात्री की संभावना है। कृपया रैंप तैनात करें।",
        "audio_kn": "ಗಮನಿಸಿ ಚಾಲಕ. ಮುಂದಿನ ನಿಲ್ದಾಣದಲ್ಲಿ ಗಾಲಿಕುರ್ಚಿ ಪ್ರಯಾಣಿಕರ ಸಾಧ್ಯತೆ ಇದೆ. ದಯವಿಟ್ಟು ರ್ಯಾಂಪ್ ಬಳಸಿ.",
        "coaching": "Remember: Deploying ramp proactively adds +5 to your empathy score!",
        "follow_up": "Ramp deployment confirmed. Great job!",
        "haptic": "medium"
    },
    NudgeType.COURTESY: {
        "visual": "😊 Approaching busy area. A friendly greeting makes every journey better!",
        "audio_en": "You are entering a high-traffic zone. Please announce stops clearly and greet passengers warmly.",
        "audio_hi": "आप व्यस्त क्षेत्र में प्रवेश कर रहे हैं। कृपया स्टॉप की घोषणा स्पष्ट रूप से करें।",
        "audio_kn": "ನೀವು ಜನನಿಬಿಡ ಪ್ರದೇಶಕ್ಕೆ ಪ್ರವೇಶಿಸುತ್ತಿದ್ದೀರಿ. ದಯವಿಟ್ಟು ನಿಲ್ದಾಣಗಳನ್ನು ಸ್ಪಷ್ಟವಾಗಿ ಘೋಷಿಸಿ.",
        "coaching": "Friendly drivers are rated 40% higher. A simple 'namaste' goes a long way!",
        "follow_up": None,
        "haptic": "soft"
    },
    NudgeType.SAFETY: {
        "visual": "🛡️ Safety reminder: Please maintain safe speed and watch for pedestrians.",
        "audio_en": "Safety reminder. Please reduce speed and watch for pedestrians in this area.",
        "audio_hi": "सुरक्षा अनुस्मारक। कृपया इस क्षेत्र में गति कम करें और पैदल यात्रियों का ध्यान रखें।",
        "audio_kn": "ಸುರಕ್ಷತಾ ಜ್ಞಾಪನೆ. ದಯವಿಟ್ಟು ವೇಗ ಕಡಿಮೆ ಮಾಡಿ ಮತ್ತು ಪಾದಚಾರಿಗಳನ್ನು ಗಮನಿಸಿ.",
        "coaching": "Smooth driving leads to better passenger ratings and fewer complaints!",
        "follow_up": None,
        "haptic": "urgent"
    },
    NudgeType.DE_ESCALATION: {
        "visual": "💬 High complaint area. Consider: 'I understand your concern. How can I help?'",
        "audio_en": "This route has recent complaints. If a passenger seems upset, try saying: I understand your frustration. Let me help resolve this.",
        "audio_hi": "इस रूट पर हाल में शिकायतें आई हैं। यदि कोई यात्री परेशान दिखे, कहें: मैं आपकी बात समझता हूं।",
        "audio_kn": "ಈ ಮಾರ್ಗದಲ್ಲಿ ಇತ್ತೀಚೆಗೆ ದೂರುಗಳು ಬಂದಿವೆ. ಪ್ರಯಾಣಿಕರು ಅಸಮಾಧಾನಗೊಂಡರೆ: ನಾನು ಅರ್ಥ ಮಾಡಿಕೊಳ್ಳುತ್ತೇನೆ ಎಂದು ಹೇಳಿ.",
        "coaching": "Stay calm, show empathy. Conflict resolution skills boost your driver score!",
        "follow_up": "Situation handled professionally. Well done!",
        "haptic": "soft"
    },
    NudgeType.CROWDING: {
        "visual": "🚌 Bus is crowded. Please announce boarding rules and manage space.",
        "audio_en": "Bus is getting crowded. Please announce that passengers should move to the rear and manage boarding carefully.",
        "audio_hi": "बस में भीड़ बढ़ रही है। कृपया घोषणा करें कि यात्री पीछे की ओर जाएं।",
        "audio_kn": "ಬಸ್ ನಲ್ಲಿ ಜನಸಂದಣಿ ಹೆಚ್ಚಾಗುತ್ತಿದೆ. ಪ್ರಯಾಣಿಕರು ಹಿಂದಕ್ಕೆ ಹೋಗಬೇಕೆಂದು ಘೋಷಿಸಿ.",
        "coaching": "Managing crowds well prevents complaints and ensures safety!",
        "follow_up": None,
        "haptic": "medium"
    },
    NudgeType.POSITIVE: {
        "visual": "⭐ Great job! A passenger just gave positive feedback!",
        "audio_en": "Congratulations! You just received positive feedback from a passenger. Keep up the great work!",
        "audio_hi": "बधाई हो! एक यात्री ने आपकी सराहना की। अच्छा काम जारी रखें!",
        "audio_kn": "ಅಭಿನಂದನೆಗಳು! ಪ್ರಯಾಣಿಕರಿಂದ ಸಕಾರಾತ್ಮಕ ಪ್ರತಿಕ್ರಿಯೆ ಬಂದಿದೆ. ಉತ್ತಮ ಕೆಲಸ ಮುಂದುವರಿಸಿ!",
        "coaching": "Your empathy score is improving. You're on track for the monthly bonus!",
        "follow_up": None,
        "haptic": "none"
    }
}

def create_nudge(
    vehicle: VehicleContext,
    trigger_type: TriggerType,
    nudge_type: NudgeType,
    trigger_reason: str,
    safety_result: SafetyCheckResult
) -> Nudge:
    """Generate a structured nudge with multi-modal content"""
    
    template = NUDGE_TEMPLATES.get(nudge_type, NUDGE_TEMPLATES[NudgeType.COURTESY])
    
    # Format visual message with context
    visual = template["visual"].format(
        next_stop=vehicle.next_stop or "next stop",
        speed=vehicle.speed,
        passenger_count=vehicle.passenger_count
    )
    
    nudge = Nudge(
        nudge_id=str(uuid.uuid4()),
        vehicle_id=vehicle.vehicle_id,
        driver_id=vehicle.driver_id,
        nudge_type=nudge_type,
        trigger_type=trigger_type,
        priority="high" if nudge_type in [NudgeType.SAFETY, NudgeType.ACCESSIBILITY] else "normal",
        visual_message=visual,
        audio_message=template["audio_en"],
        audio_message_hi=template.get("audio_hi"),
        audio_message_kn=template.get("audio_kn"),
        haptic_pattern=template.get("haptic", "none"),
        coaching_tip=template.get("coaching"),
        follow_up_instruction=template.get("follow_up"),
        trigger_reason=trigger_reason,
        safety_check_passed=safety_result.is_safe,
        safety_delay_applied=safety_result.delay_recommended,
        created_at=datetime.utcnow()
    )
    
    return nudge


# ============================================
# MODULE 4: VOICE ASSISTANT
# ============================================

async def play_voice_assistant(nudge: Nudge, language: str = "en") -> Dict:
    """Play nudge through voice assistant"""
    
    # Select language version
    if language == "hi" and nudge.audio_message_hi:
        message = nudge.audio_message_hi
    elif language == "kn" and nudge.audio_message_kn:
        message = nudge.audio_message_kn
    else:
        message = nudge.audio_message
    
    # Simulate voice output (in real system, this would call TTS API)
    voice_output = {
        "nudge_id": nudge.nudge_id,
        "message": message,
        "language": language,
        "played_at": datetime.utcnow().isoformat(),
        "follow_up": nudge.follow_up_instruction
    }
    
    # Mark nudge as voice-played
    nudge.voice_played = True
    
    logger.info(f"Voice assistant played for nudge {nudge.nudge_id} in {language}")
    
    return voice_output


# ============================================
# MODULE 5: LOGGING SYSTEM
# ============================================

def log_nudge(nudge: Nudge, response: DriverResponse = DriverResponse.PENDING, response_time: float = None) -> NudgeLog:
    """Log nudge delivery and driver response"""
    
    log = NudgeLog(
        log_id=str(uuid.uuid4()),
        nudge_id=nudge.nudge_id,
        timestamp=datetime.utcnow(),
        trigger_type=nudge.trigger_type,
        nudge_type=nudge.nudge_type,
        vehicle_id=nudge.vehicle_id,
        driver_id=nudge.driver_id,
        voice_output_used=nudge.voice_played,
        driver_response=response.value,
        response_time_seconds=response_time,
        sent_to_impact_correlator=True
    )
    
    nudge_logs.append(log)
    
    logger.info(f"Logged nudge {nudge.nudge_id}: {nudge.trigger_type} -> {response}")
    
    return log


# ============================================
# MAIN BEACON ENGINE
# ============================================

async def trigger_beacon(vehicle: VehicleContext, trigger: TriggerContext) -> List[Dict]:
    """Main beacon trigger function - evaluates and generates nudges"""
    
    results = []
    
    # Step 1: Evaluate all triggers
    active_triggers = evaluate_triggers(vehicle, trigger)
    
    if not active_triggers:
        return [{"status": "no_triggers", "message": "No triggers activated"}]
    
    # Step 2: Check safety for each potential nudge
    safety_result = check_safety(vehicle)
    
    for trigger_type, reason, nudge_type in active_triggers:
        if not safety_result.is_safe and not safety_result.delay_recommended:
            results.append({
                "status": "blocked",
                "trigger": trigger_type.value,
                "reason": safety_result.reason
            })
            continue
        
        # Step 3: Generate nudge
        nudge = create_nudge(vehicle, trigger_type, nudge_type, reason, safety_result)
        
        # Apply delay if recommended
        if safety_result.delay_recommended:
            await asyncio.sleep(min(safety_result.delay_seconds, 5))  # Cap at 5s for demo
        
        # Store nudge
        nudges[nudge.nudge_id] = nudge
        last_nudge_time[vehicle.vehicle_id] = datetime.utcnow()
        
        # Step 4: Play voice assistant
        voice_result = await play_voice_assistant(nudge, language="en")
        
        # Step 5: Log the nudge
        log = log_nudge(nudge)
        
        # Step 6: Broadcast to clients
        await broadcast_nudge(nudge)
        
        results.append({
            "status": "delivered",
            "nudge_id": nudge.nudge_id,
            "nudge_type": nudge.nudge_type,
            "trigger": trigger_type.value,
            "trigger_reason": reason,
            "voice_played": True,
            "log_id": log.log_id
        })
        
        # Only deliver first high-priority nudge to avoid overwhelming driver
        if nudge.priority == "high":
            break
    
    return results


# ============================================
# WEBSOCKET BROADCAST
# ============================================

async def broadcast_nudge(nudge: Nudge):
    """Broadcast nudge to all connected clients"""
    if not active_ws:
        return
    
    message = {
        "type": "nudge",
        "data": {
            "nudge_id": nudge.nudge_id,
            "vehicle_id": nudge.vehicle_id,
            "nudge_type": nudge.nudge_type,
            "priority": nudge.priority,
            "visual_message": nudge.visual_message,
            "audio_message": nudge.audio_message,
            "audio_message_hi": nudge.audio_message_hi,
            "audio_message_kn": nudge.audio_message_kn,
            "haptic_pattern": nudge.haptic_pattern,
            "coaching_tip": nudge.coaching_tip,
            "follow_up": nudge.follow_up_instruction,
            "trigger_reason": nudge.trigger_reason
        },
        "timestamp": datetime.utcnow().isoformat()
    }
    
    disconnected = set()
    for ws in active_ws:
        try:
            await ws.send_json(message)
        except Exception:
            disconnected.add(ws)
    
    for ws in disconnected:
        active_ws.discard(ws)


# ============================================
# API ENDPOINTS
# ============================================

@app.get("/")
async def root():
    return {
        "service": "Beacon Nudge Engine v2.0",
        "status": "active",
        "features": [
            "Dynamic triggers",
            "Safety logic",
            "Multi-modal nudges",
            "Voice assistant",
            "Logging system"
        ]
    }

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "nudges_count": len(nudges),
        "logs_count": len(nudge_logs),
        "ws_connections": len(active_ws),
        "config": CONFIG
    }

@app.post("/beacon/trigger")
async def api_trigger_beacon(vehicle: VehicleContext, trigger: TriggerContext):
    """Main trigger endpoint"""
    results = await trigger_beacon(vehicle, trigger)
    return {"results": results}

@app.post("/beacon/quick-trigger")
async def quick_trigger(vehicle_id: str, trigger_type: TriggerType):
    """Quick trigger for demo/testing"""
    
    # Create default contexts
    vehicle = VehicleContext(
        vehicle_id=vehicle_id,
        driver_id=f"DRV{random.randint(1, 100):03d}",
        route_id="500A",
        speed=25.0,
        next_stop="Jayanagar 4th Block",
        distance_to_stop=150.0
    )
    
    trigger = TriggerContext(
        wheelchair_probability=0.85 if trigger_type == TriggerType.WHEELCHAIR_PREDICTION else 0.2,
        hotspot_score=0.8 if trigger_type == TriggerType.HOTSPOT_ENTRY else 0.3,
        complaint_density=0.8 if trigger_type == TriggerType.COMPLAINT_DENSITY else 0.3,
        crowding_level=0.9 if trigger_type == TriggerType.CROWDING else 0.5
    )
    
    results = await trigger_beacon(vehicle, trigger)
    return {"vehicle_id": vehicle_id, "trigger_type": trigger_type, "results": results}

@app.get("/beacon/nudges")
async def get_nudges(vehicle_id: Optional[str] = None, limit: int = 50):
    """Get recent nudges"""
    filtered = list(nudges.values())
    
    if vehicle_id:
        filtered = [n for n in filtered if n.vehicle_id == vehicle_id]
    
    filtered = sorted(filtered, key=lambda x: x.created_at, reverse=True)[:limit]
    
    return {"nudges": [n.dict() for n in filtered], "total": len(filtered)}

@app.get("/beacon/logs")
async def get_logs(limit: int = 100):
    """Get nudge logs for Impact Correlator"""
    return {"logs": [l.dict() for l in nudge_logs[-limit:]], "total": len(nudge_logs)}

@app.post("/beacon/nudges/{nudge_id}/acknowledge")
async def acknowledge_nudge(nudge_id: str):
    """Driver acknowledges nudge"""
    if nudge_id not in nudges:
        raise HTTPException(status_code=404, detail="Nudge not found")
    
    nudge = nudges[nudge_id]
    nudge.driver_response = DriverResponse.ACKNOWLEDGED
    nudge.acknowledged_at = datetime.utcnow()
    
    # Calculate response time
    response_time = (nudge.acknowledged_at - nudge.created_at).total_seconds()
    
    # Update log
    log_nudge(nudge, DriverResponse.ACKNOWLEDGED, response_time)
    
    return {
        "status": "acknowledged",
        "nudge_id": nudge_id,
        "response_time_seconds": response_time
    }

@app.post("/beacon/voice-play/{nudge_id}")
async def play_nudge_voice(nudge_id: str, language: str = "en"):
    """Manually trigger voice playback"""
    if nudge_id not in nudges:
        raise HTTPException(status_code=404, detail="Nudge not found")
    
    result = await play_voice_assistant(nudges[nudge_id], language)
    return result

@app.get("/beacon/safety-check/{vehicle_id}")
async def api_safety_check(
    vehicle_id: str,
    speed: float = 0,
    is_turning: bool = False,
    cognitive_load: str = "low"
):
    """Check if it's safe to deliver a nudge"""
    vehicle = VehicleContext(
        vehicle_id=vehicle_id,
        speed=speed,
        is_turning=is_turning,
        cognitive_load=cognitive_load
    )
    result = check_safety(vehicle)
    return result.dict()

@app.get("/beacon/hotspots")
async def get_hotspots():
    """Get configured hotspot zones"""
    return {"hotspots": HOTSPOT_ZONES}

@app.post("/beacon/context/{vehicle_id}")
async def update_vehicle_context(vehicle_id: str, context: VehicleContext):
    """Update vehicle context for continuous triggering"""
    vehicle_contexts[vehicle_id] = context
    return {"status": "updated", "vehicle_id": vehicle_id}


# ============================================
# WEBSOCKET
# ============================================

@app.websocket("/ws/nudges")
async def websocket_nudges(websocket: WebSocket):
    """WebSocket for real-time nudge streaming"""
    await websocket.accept()
    active_ws.add(websocket)
    
    logger.info(f"Nudge WebSocket connected. Total: {len(active_ws)}")
    
    await websocket.send_json({
        "type": "connected",
        "message": "Connected to Beacon Nudge Engine v2.0",
        "features": ["dynamic_triggers", "safety_logic", "voice_assistant", "logging"],
        "timestamp": datetime.utcnow().isoformat()
    })
    
    try:
        while True:
            data = await websocket.receive_text()
            msg = json.loads(data)
            
            if msg.get("type") == "ping":
                await websocket.send_json({"type": "pong"})
            elif msg.get("type") == "acknowledge":
                nudge_id = msg.get("nudge_id")
                if nudge_id in nudges:
                    await acknowledge_nudge(nudge_id)
    
    except WebSocketDisconnect:
        active_ws.discard(websocket)
        logger.info(f"WebSocket disconnected. Remaining: {len(active_ws)}")


# ============================================
# DEMO SIMULATOR
# ============================================

@app.on_event("startup")
async def startup():
    """Start demo simulator"""
    asyncio.create_task(demo_simulator())

async def demo_simulator():
    """Simulate triggers for demo"""
    await asyncio.sleep(10)  # Wait for service to be ready
    
    while True:
        try:
            # Random trigger every 30-60 seconds
            if random.random() < 0.3:  # 30% chance
                trigger_types = list(TriggerType)[:5]  # First 5 types
                trigger_type = random.choice(trigger_types)
                
                vehicle = VehicleContext(
                    vehicle_id=f"KA-01-F-{random.randint(1000, 1050)}",
                    driver_id=f"DRV{random.randint(1, 100):03d}",
                    route_id=random.choice(["500A", "500D", "401", "365"]),
                    speed=random.uniform(0, 35),
                    next_stop=random.choice(["Majestic", "Jayanagar", "Koramangala", "BTM Layout"]),
                    distance_to_stop=random.uniform(50, 300),
                    passenger_count=random.randint(20, 55),
                    cognitive_load=random.choice(["low", "medium"])
                )
                
                trigger = TriggerContext(
                    wheelchair_probability=0.8 if trigger_type == TriggerType.WHEELCHAIR_PREDICTION else random.uniform(0, 0.5),
                    hotspot_score=0.8 if trigger_type == TriggerType.HOTSPOT_ENTRY else random.uniform(0, 0.5),
                    complaint_density=0.8 if trigger_type == TriggerType.COMPLAINT_DENSITY else random.uniform(0, 0.5),
                    crowding_level=0.9 if trigger_type == TriggerType.CROWDING else random.uniform(0.3, 0.7)
                )
                
                await trigger_beacon(vehicle, trigger)
            
            await asyncio.sleep(random.uniform(30, 60))
            
        except Exception as e:
            logger.error(f"Simulator error: {e}")
            await asyncio.sleep(30)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8004, log_level="info")
