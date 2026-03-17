"""
CoPilot Service - Voice AI Assistant for Drivers
Speech processing pipeline with intent classification
"""

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Set, Any
from datetime import datetime
from enum import Enum
import asyncio
import json
import logging
import os
import random
import uuid
import base64

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# FastAPI App
app = FastAPI(
    title="CoPilot Service",
    description="Voice AI assistant for hands-free driver interaction",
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

class Intent(str, Enum):
    ACCESSIBILITY_HELP = "accessibility_help"
    CONFLICT_RESOLUTION = "conflict_resolution"
    ROUTE_QUERY = "route_query"
    EMERGENCY = "emergency"
    SCHEDULE_CHECK = "schedule_check"
    PASSENGER_COUNT = "passenger_count"
    MAINTENANCE = "maintenance"
    GREETING = "greeting"
    UNKNOWN = "unknown"

class VoiceRequest(BaseModel):
    audio_base64: Optional[str] = None
    text: Optional[str] = None  # For text fallback
    driver_id: str
    context: Optional[Dict[str, Any]] = None

class CoPilotResponse(BaseModel):
    request_id: str
    transcription: str
    intent: Intent
    confidence: float
    response_text: str
    response_audio_base64: Optional[str] = None
    actions: List[Dict[str, Any]] = []
    suggestions: List[str] = []
    processing_time_ms: float

class ConversationEntry(BaseModel):
    timestamp: datetime
    role: str  # "driver" or "copilot"
    text: str
    intent: Optional[Intent] = None


# ============================================
# Intent Patterns and Responses
# ============================================

INTENT_PATTERNS = {
    Intent.ACCESSIBILITY_HELP: [
        "wheelchair", "ramp", "deploy ramp", "disabled", "blind", "visually impaired",
        "accessibility", "help passenger", "need ramp", "wheel chair"
    ],
    Intent.CONFLICT_RESOLUTION: [
        "yelling", "angry", "fight", "argument", "conflict", "passenger upset",
        "shouting", "complaint", "frustrated", "rude passenger"
    ],
    Intent.ROUTE_QUERY: [
        "next stop", "eta", "how far", "which route", "where am i", "destination",
        "how long", "arrival", "distance", "diversion", "traffic"
    ],
    Intent.EMERGENCY: [
        "emergency", "accident", "medical", "sick passenger", "unconscious",
        "fire", "police", "help", "urgent", "critical"
    ],
    Intent.SCHEDULE_CHECK: [
        "on time", "schedule", "late", "delay", "behind schedule", "ahead",
        "running late", "on schedule", "timing"
    ],
    Intent.PASSENGER_COUNT: [
        "how many passengers", "occupancy", "passenger count", "full",
        "empty", "capacity", "crowded"
    ],
    Intent.MAINTENANCE: [
        "breakdown", "mechanical", "engine", "brakes", "ac not working",
        "maintenance", "repair", "fault", "issue with bus"
    ],
    Intent.GREETING: [
        "hello", "hi", "good morning", "good afternoon", "hey civic", "civic"
    ]
}

RESPONSE_TEMPLATES = {
    Intent.ACCESSIBILITY_HELP: {
        "responses": [
            "Deploying ramp now. I've also announced the next stop for the passenger. Ramp is ready.",
            "Ramp deployment initiated. Audio announcement playing for the stop.",
            "Understood. Activating wheelchair ramp and making announcement."
        ],
        "actions": [
            {"type": "deploy_ramp", "status": "initiated"},
            {"type": "announce_stop", "status": "playing"}
        ],
        "suggestions": [
            "Ask if passenger needs additional assistance",
            "Ensure designated seat is available"
        ]
    },
    Intent.CONFLICT_RESOLUTION: {
        "responses": [
            "Try this: 'I understand your frustration. The next bus is 5 minutes behind us with more space. I can radio them to wait for you at the next stop.'",
            "Here's a suggestion: 'I apologize for the inconvenience. Let me see how I can help make this better for you.'",
            "Remain calm and say: 'Your feedback is important. Please let me help resolve this situation.'"
        ],
        "actions": [
            {"type": "display_script", "status": "shown"}
        ],
        "suggestions": [
            "Stay calm and avoid escalation",
            "Offer concrete solutions",
            "Log incident after resolution"
        ]
    },
    Intent.ROUTE_QUERY: {
        "responses": [
            "Next stop is {next_stop} in approximately {eta} minutes. You're on Route {route_id}.",
            "Coming up: {next_stop}. ETA: {eta} minutes. Current route: {route_id}.",
            "You're heading to {next_stop}, about {eta} minutes away on Route {route_id}."
        ],
        "actions": [],
        "suggestions": []
    },
    Intent.EMERGENCY: {
        "responses": [
            "Emergency acknowledged. I'm alerting the control center now. What is the nature of the emergency?",
            "Emergency protocol activated. Control center notified. Please describe the situation.",
            "I've sent an alert to operations. Help is on the way. What do you need?"
        ],
        "actions": [
            {"type": "alert_control_center", "status": "sent"},
            {"type": "log_emergency", "status": "recorded"}
        ],
        "suggestions": [
            "Stay safe first",
            "If medical: Check if passenger is conscious",
            "If accident: Stop bus safely, activate hazards"
        ]
    },
    Intent.SCHEDULE_CHECK: {
        "responses": [
            "You're {schedule_status} by {minutes} minutes. Next scheduled stop at {next_time}.",
            "Schedule check: Currently {schedule_status}. {minutes} minutes from target.",
            "You're running {schedule_status}. Estimated arrival at next stop: {next_time}."
        ],
        "actions": [],
        "suggestions": []
    },
    Intent.PASSENGER_COUNT: {
        "responses": [
            "Current passenger count is approximately {count}. That's {occupancy}% capacity.",
            "You have around {count} passengers on board. Bus is at {occupancy}% occupancy.",
            "Estimated {count} passengers. Capacity utilization: {occupancy}%."
        ],
        "actions": [],
        "suggestions": []
    },
    Intent.MAINTENANCE: {
        "responses": [
            "I've logged this maintenance issue and notified the depot. Can you provide more details?",
            "Maintenance report filed. Control center is aware. Is the issue affecting safety?",
            "Issue recorded. I'll alert the maintenance team. Please describe the problem briefly."
        ],
        "actions": [
            {"type": "log_maintenance", "status": "recorded"},
            {"type": "notify_depot", "status": "sent"}
        ],
        "suggestions": [
            "If safety critical, stop at next safe location",
            "Document issue for handover"
        ]
    },
    Intent.GREETING: {
        "responses": [
            "Hello! I'm CoPilot, your driving assistant. How can I help you today?",
            "Hi there! What do you need assistance with?",
            "Good to hear from you! What can I help with?"
        ],
        "actions": [],
        "suggestions": []
    },
    Intent.UNKNOWN: {
        "responses": [
            "I'm not sure I understood. Could you please repeat or rephrase?",
            "Sorry, I didn't catch that. Can you say that again?",
            "I didn't understand. Try asking about routes, accessibility, or schedule."
        ],
        "actions": [],
        "suggestions": [
            "Say 'Hey Civic, deploy ramp' for accessibility help",
            "Ask 'What's my schedule?' for timing info"
        ]
    }
}


# ============================================
# In-Memory Storage
# ============================================

conversation_history: Dict[str, List[ConversationEntry]] = {}
active_websockets: Set[WebSocket] = set()

# Mock context data
driver_contexts: Dict[str, Dict] = {
    "DRV001": {
        "route_id": "500A",
        "next_stop": "Jayanagar 4th Block",
        "eta": 3,
        "schedule_status": "ahead",
        "minutes": 2,
        "next_time": "10:45 AM",
        "passenger_count": 42,
        "occupancy": 70
    }
}


# ============================================
# Intent Classifier (Simulated)
# ============================================

def classify_intent(text: str) -> tuple[Intent, float]:
    """Classify text into intent with confidence score"""
    text_lower = text.lower()
    
    best_intent = Intent.UNKNOWN
    best_score = 0.0
    
    for intent, patterns in INTENT_PATTERNS.items():
        matches = sum(1 for pattern in patterns if pattern in text_lower)
        if matches > 0:
            score = min(0.95, 0.5 + (matches * 0.15))
            if score > best_score:
                best_score = score
                best_intent = intent
    
    if best_score == 0.0:
        best_score = 0.3
    
    return best_intent, best_score


def generate_response(intent: Intent, driver_id: str) -> tuple[str, List[Dict], List[str]]:
    """Generate response for classified intent"""
    template = RESPONSE_TEMPLATES.get(intent, RESPONSE_TEMPLATES[Intent.UNKNOWN])
    
    response = random.choice(template["responses"])
    
    # Fill in context placeholders
    context = driver_contexts.get(driver_id, driver_contexts["DRV001"])
    
    response = response.format(
        next_stop=context.get("next_stop", "next stop"),
        eta=context.get("eta", 5),
        route_id=context.get("route_id", "500A"),
        schedule_status=context.get("schedule_status", "on time"),
        minutes=context.get("minutes", 0),
        next_time=context.get("next_time", "soon"),
        count=context.get("passenger_count", 30),
        occupancy=context.get("occupancy", 50)
    )
    
    return response, template["actions"], template["suggestions"]


# ============================================
# Speech Processing (Simulated)
# ============================================

async def transcribe_audio(audio_base64: str) -> str:
    """Simulated transcription (would use Whisper in production)"""
    # In production, this would call OpenAI Whisper API or run locally
    await asyncio.sleep(0.3)  # Simulate processing time
    
    # Return mock transcription for demo
    sample_transcriptions = [
        "Hey Civic, I need the wheelchair ramp",
        "What's my next stop?",
        "Am I on schedule?",
        "A passenger is complaining about overcrowding",
        "Hello Civic",
        "How many passengers do I have?"
    ]
    
    return random.choice(sample_transcriptions)


async def generate_audio_response(text: str) -> Optional[str]:
    """Generate TTS audio (would use Google TTS or ElevenLabs in production)"""
    # In production, this would generate actual audio
    await asyncio.sleep(0.2)
    return None  # Return None for now, frontend will use browser TTS


# ============================================
# Endpoints
# ============================================

@app.get("/")
async def root():
    return {
        "service": "CoPilot Service",
        "status": "active",
        "supported_intents": [i.value for i in Intent],
        "wake_word": "Hey Civic"
    }

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "model_loaded": True,
        "active_sessions": len(conversation_history)
    }

@app.post("/copilot/voice", response_model=CoPilotResponse)
async def process_voice(request: VoiceRequest):
    """Process voice command from driver"""
    start_time = datetime.utcnow()
    request_id = str(uuid.uuid4())
    
    # Transcribe audio or use text input
    if request.audio_base64:
        transcription = await transcribe_audio(request.audio_base64)
    elif request.text:
        transcription = request.text
    else:
        raise HTTPException(status_code=400, detail="Either audio_base64 or text required")
    
    # Classify intent
    intent, confidence = classify_intent(transcription)
    
    # Generate response
    response_text, actions, suggestions = generate_response(intent, request.driver_id)
    
    # Generate audio (optional)
    audio_base64 = await generate_audio_response(response_text)
    
    # Log to conversation history
    if request.driver_id not in conversation_history:
        conversation_history[request.driver_id] = []
    
    conversation_history[request.driver_id].append(ConversationEntry(
        timestamp=datetime.utcnow(),
        role="driver",
        text=transcription,
        intent=intent
    ))
    conversation_history[request.driver_id].append(ConversationEntry(
        timestamp=datetime.utcnow(),
        role="copilot",
        text=response_text
    ))
    
    # Calculate processing time
    processing_time = (datetime.utcnow() - start_time).total_seconds() * 1000
    
    return CoPilotResponse(
        request_id=request_id,
        transcription=transcription,
        intent=intent,
        confidence=confidence,
        response_text=response_text,
        response_audio_base64=audio_base64,
        actions=actions,
        suggestions=suggestions,
        processing_time_ms=round(processing_time, 2)
    )

@app.get("/copilot/history/{driver_id}")
async def get_conversation_history(driver_id: str, limit: int = 20):
    """Get conversation history for a driver (anonymized)"""
    history = conversation_history.get(driver_id, [])
    return {
        "driver_id": driver_id,
        "conversations": [c.dict() for c in history[-limit:]],
        "total": len(history)
    }

@app.post("/copilot/feedback")
async def submit_feedback(request_id: str, helpful: bool, comment: Optional[str] = None):
    """Submit feedback on CoPilot response quality"""
    # Log feedback for model improvement
    logger.info(f"Feedback: {request_id} - helpful={helpful} - {comment}")
    return {"status": "feedback_recorded", "request_id": request_id}

@app.get("/copilot/intents")
async def list_intents():
    """List all supported intents with examples"""
    return {
        "intents": [
            {
                "intent": intent.value,
                "description": intent.name.replace("_", " ").title(),
                "example_phrases": INTENT_PATTERNS.get(intent, [])[:3]
            }
            for intent in Intent
        ]
    }

@app.put("/copilot/context/{driver_id}")
async def update_driver_context(driver_id: str, context: Dict[str, Any]):
    """Update driver context for personalized responses"""
    driver_contexts[driver_id] = context
    return {"status": "context_updated", "driver_id": driver_id}

@app.websocket("/ws/copilot/{driver_id}")
async def websocket_copilot(websocket: WebSocket, driver_id: str):
    """WebSocket for bidirectional voice streaming"""
    await websocket.accept()
    active_websockets.add(websocket)
    
    try:
        await websocket.send_text(json.dumps({
            "type": "connected",
            "message": "CoPilot ready. Say 'Hey Civic' to start.",
            "driver_id": driver_id
        }))
        
        while True:
            try:
                data = await websocket.receive_text()
                msg = json.loads(data)
                
                if msg.get("type") == "voice":
                    # Process voice command
                    request = VoiceRequest(
                        audio_base64=msg.get("audio"),
                        text=msg.get("text"),
                        driver_id=driver_id
                    )
                    response = await process_voice(request)
                    
                    await websocket.send_text(json.dumps({
                        "type": "response",
                        "data": response.dict()
                    }, default=str))
                    
                elif msg.get("type") == "ping":
                    await websocket.send_text(json.dumps({"type": "pong"}))
                    
            except asyncio.TimeoutError:
                await websocket.send_text(json.dumps({"type": "ping"}))
                
    except WebSocketDisconnect:
        pass
    finally:
        active_websockets.discard(websocket)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8014, log_level="info")
