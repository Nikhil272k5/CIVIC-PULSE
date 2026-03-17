"""
Driver Score Service - Score Computation and Real-time Updates
FastAPI service for driver empathy score management
"""

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List, Set
from datetime import datetime, timedelta
import uuid
import asyncio
import json
import os
import logging
import random

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Driver Score Service",
    description="Driver Empathy Score Computation and Real-time Updates",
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
# Configuration
# ============================================

DEFAULT_WEIGHTS = {
    "earnings": 0.25,
    "savings": 0.15,
    "behavior": 0.30,
    "reliability": 0.15,
    "accessibility": 0.15
}

DEFAULT_BOUNDS = {
    "earnings": {"min": 0, "max": 100},
    "savings": {"min": 0, "max": 100},
    "behavior": {"min": 0, "max": 100},
    "reliability": {"min": 0, "max": 100},
    "accessibility": {"min": 0, "max": 100}
}

QR_BASE_VALUE = float(os.getenv("QR_BASE_VALUE", "2.0"))
PASSENGER_WEIGHT = float(os.getenv("PASSENGER_WEIGHT", "1.0"))
SCALE = 1000.0


# ============================================
# In-memory stores (replace with DB in production)
# ============================================

driver_scores: Dict[str, Dict] = {
    "DRV001": {
        "driver_id": "DRV001",
        "total_score": 782,
        "earnings_score": 85,
        "savings_score": 72,
        "behavior_score": 88,
        "reliability_score": 91,
        "accessibility_score": 78,
        "qr_validations_count": 45,
        "positive_reviews_count": 12,
        "rank": 1,
        "monthly_target": 800,
        "last_updated": datetime.utcnow()
    },
    "DRV002": {
        "driver_id": "DRV002",
        "total_score": 745,
        "earnings_score": 78,
        "savings_score": 68,
        "behavior_score": 82,
        "reliability_score": 85,
        "accessibility_score": 72,
        "qr_validations_count": 38,
        "positive_reviews_count": 9,
        "rank": 2,
        "monthly_target": 800,
        "last_updated": datetime.utcnow()
    },
    "DRV003": {
        "driver_id": "DRV003",
        "total_score": 698,
        "earnings_score": 72,
        "savings_score": 65,
        "behavior_score": 75,
        "reliability_score": 78,
        "accessibility_score": 68,
        "qr_validations_count": 32,
        "positive_reviews_count": 7,
        "rank": 3,
        "monthly_target": 800,
        "last_updated": datetime.utcnow()
    },
    "DRV004": {
        "driver_id": "DRV004",
        "total_score": 654,
        "earnings_score": 68,
        "savings_score": 58,
        "behavior_score": 70,
        "reliability_score": 72,
        "accessibility_score": 62,
        "qr_validations_count": 28,
        "positive_reviews_count": 5,
        "rank": 4,
        "monthly_target": 800,
        "last_updated": datetime.utcnow()
    },
    "DRV005": {
        "driver_id": "DRV005",
        "total_score": 612,
        "earnings_score": 62,
        "savings_score": 52,
        "behavior_score": 65,
        "reliability_score": 68,
        "accessibility_score": 55,
        "qr_validations_count": 22,
        "positive_reviews_count": 3,
        "rank": 5,
        "monthly_target": 800,
        "last_updated": datetime.utcnow()
    }
}

score_history: Dict[str, List[Dict]] = {}
audit_log: List[Dict] = []

# WebSocket connections
active_connections: Set[WebSocket] = set()


# ============================================
# Schemas
# ============================================

class DriverScore(BaseModel):
    driver_id: str
    total_score: float
    earnings_score: float
    savings_score: float
    behavior_score: float
    reliability_score: float
    accessibility_score: float
    qr_validations_count: int = 0
    positive_reviews_count: int = 0
    rank: Optional[int] = None
    monthly_target: float = 800
    last_updated: datetime

class ScoreSimulateRequest(BaseModel):
    deltas: Dict[str, float]

class QRValidationEvent(BaseModel):
    validation_id: str
    driver_id: str
    vehicle_id: str
    trip_id: str
    passenger_hash: str
    verified: bool
    timestamp: datetime

class AuditEntry(BaseModel):
    id: str
    driver_id: str
    change_source: str
    previous_score: float
    new_score: float
    delta: float
    component_affected: str
    details: Dict[str, Any]
    created_at: datetime


# ============================================
# Score Engine Functions
# ============================================

def normalize(value: float, min_val: float, max_val: float) -> float:
    """Normalize value to 0-1 range"""
    if max_val <= min_val:
        return 0.0
    v = (value - min_val) / (max_val - min_val)
    return max(0.0, min(1.0, v))

def compute_total_score(
    metrics: Dict[str, float],
    weights: Dict[str, float] = None,
    bounds: Dict[str, Dict[str, float]] = None,
    scale: float = SCALE
) -> Dict[str, Any]:
    """
    Compute driver total score from component metrics.
    
    Formula:
    total_score = scale * sum(weight[i] * normalized(component[i]))
    """
    weights = weights or DEFAULT_WEIGHTS
    bounds = bounds or DEFAULT_BOUNDS
    
    components = {}
    total = 0.0
    
    for key in ["earnings", "savings", "behavior", "reliability", "accessibility"]:
        raw = float(metrics.get(f"{key}_score", metrics.get(key, 0)))
        b = bounds.get(key, {"min": 0, "max": 100})
        norm = normalize(raw, b["min"], b["max"])
        w = weights.get(key, 0.2)
        contrib = norm * w
        
        components[key] = {
            "raw": raw,
            "normalized": round(norm, 4),
            "weight": w,
            "contribution": round(contrib, 4)
        }
        total += contrib
    
    return {
        "total_score": round(total * scale, 2),
        "components": components,
        "computed_at": datetime.utcnow().isoformat()
    }

def apply_qr_validation_delta(driver_id: str) -> Dict[str, Any]:
    """
    Apply QR validation bonus to driver accessibility score.
    Returns delta and new score.
    """
    if driver_id not in driver_scores:
        raise ValueError(f"Driver {driver_id} not found")
    
    driver = driver_scores[driver_id]
    previous_score = driver["total_score"]
    previous_accessibility = driver["accessibility_score"]
    
    # Calculate delta
    delta = QR_BASE_VALUE * PASSENGER_WEIGHT
    
    # Update accessibility score (capped at 100)
    new_accessibility = min(100, previous_accessibility + delta)
    driver["accessibility_score"] = new_accessibility
    driver["qr_validations_count"] = driver.get("qr_validations_count", 0) + 1
    
    # Recompute total score
    result = compute_total_score(driver)
    driver["total_score"] = result["total_score"]
    driver["last_updated"] = datetime.utcnow()
    
    # Update ranks
    update_ranks()
    
    return {
        "driver_id": driver_id,
        "previous_score": previous_score,
        "new_score": driver["total_score"],
        "delta": driver["total_score"] - previous_score,
        "accessibility_delta": new_accessibility - previous_accessibility
    }

def update_ranks():
    """Update driver ranks based on total score"""
    sorted_drivers = sorted(
        driver_scores.values(),
        key=lambda x: x["total_score"],
        reverse=True
    )
    for i, driver in enumerate(sorted_drivers):
        driver["rank"] = i + 1


# ============================================
# WebSocket Manager
# ============================================

async def broadcast_score_update(update: dict):
    """Broadcast score update to all connected WebSocket clients"""
    if not active_connections:
        return
    
    message = {
        "type": "score_update",
        "data": update,
        "timestamp": datetime.utcnow().isoformat()
    }
    
    disconnected = set()
    for ws in active_connections:
        try:
            await ws.send_json(message)
        except Exception:
            disconnected.add(ws)
    
    for ws in disconnected:
        active_connections.discard(ws)


# ============================================
# Endpoints
# ============================================

@app.get("/")
async def root():
    return {"service": "Driver Score Service", "status": "active"}

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "drivers": len(driver_scores),
        "ws_connections": len(active_connections)
    }


@app.get("/driver-score/{driver_id}", response_model=DriverScore)
async def get_driver_score(driver_id: str):
    """Get driver scorecard"""
    if driver_id not in driver_scores:
        raise HTTPException(status_code=404, detail="Driver not found")
    
    return DriverScore(**driver_scores[driver_id])


@app.get("/driver-score/{driver_id}/history")
async def get_score_history(driver_id: str, days: int = 30):
    """Get driver score history for timeseries"""
    history = score_history.get(driver_id, [])
    
    # If no history, generate sample data
    if not history:
        base_score = driver_scores.get(driver_id, {}).get("total_score", 700)
        history = []
        for i in range(days):
            date = datetime.utcnow() - timedelta(days=days - i - 1)
            # Add some variation
            score = base_score + random.randint(-30, 30) * (1 - i/days)
            history.append({
                "date": date.strftime("%Y-%m-%d"),
                "score": round(max(0, min(1000, score)), 1)
            })
    
    return {"driver_id": driver_id, "history": history}


@app.get("/driver-score/{driver_id}/audit")
async def get_audit_log(driver_id: str, limit: int = 20):
    """Get score audit log for driver"""
    driver_audit = [a for a in audit_log if a.get("driver_id") == driver_id]
    driver_audit.sort(key=lambda x: x.get("created_at", datetime.min), reverse=True)
    return {"driver_id": driver_id, "entries": driver_audit[:limit]}


@app.post("/driver-score/{driver_id}/simulate")
async def simulate_score(driver_id: str, request: ScoreSimulateRequest):
    """
    Simulate score changes without persisting.
    Useful for previewing impact of changes.
    """
    if driver_id not in driver_scores:
        raise HTTPException(status_code=404, detail="Driver not found")
    
    # Copy current scores
    simulated = dict(driver_scores[driver_id])
    
    # Apply deltas
    for component, delta in request.deltas.items():
        score_key = f"{component}_score"
        if score_key in simulated:
            simulated[score_key] = min(100, max(0, simulated[score_key] + delta))
    
    # Recompute
    result = compute_total_score(simulated)
    simulated["total_score"] = result["total_score"]
    
    return {
        "current_score": driver_scores[driver_id]["total_score"],
        "simulated_score": simulated["total_score"],
        "delta": simulated["total_score"] - driver_scores[driver_id]["total_score"],
        "components": result["components"]
    }


@app.post("/driver-score/{driver_id}/qr-validation")
async def process_qr_validation(driver_id: str, event: QRValidationEvent):
    """
    Process a QR validation event.
    Updates driver accessibility score and broadcasts update.
    """
    if driver_id not in driver_scores:
        # Create new driver record
        driver_scores[driver_id] = {
            "driver_id": driver_id,
            "total_score": 500,
            "earnings_score": 50,
            "savings_score": 50,
            "behavior_score": 50,
            "reliability_score": 50,
            "accessibility_score": 50,
            "qr_validations_count": 0,
            "positive_reviews_count": 0,
            "rank": len(driver_scores) + 1,
            "monthly_target": 800,
            "last_updated": datetime.utcnow()
        }
    
    # Apply delta
    result = apply_qr_validation_delta(driver_id)
    
    # Create audit entry
    audit_entry = {
        "id": str(uuid.uuid4()),
        "driver_id": driver_id,
        "change_source": "qr_validation",
        "previous_score": result["previous_score"],
        "new_score": result["new_score"],
        "delta": result["delta"],
        "component_affected": "accessibility",
        "details": {
            "validation_id": event.validation_id,
            "trip_id": event.trip_id,
            "vehicle_id": event.vehicle_id
        },
        "created_at": datetime.utcnow()
    }
    audit_log.append(audit_entry)
    
    # Broadcast to WebSocket clients
    await broadcast_score_update({
        "driver_id": driver_id,
        "new_score": result["new_score"],
        "delta": result["delta"],
        "reason": "qr_validation",
        "rank": driver_scores[driver_id]["rank"]
    })
    
    logger.info(f"QR validation processed for driver {driver_id}: +{result['delta']:.2f}")
    
    return result


@app.post("/driver/{driver_id}/appeal")
async def submit_appeal(driver_id: str, audit_log_id: Optional[str] = None, reason: str = ""):
    """Submit an appeal for a score change"""
    appeal = {
        "id": str(uuid.uuid4()),
        "driver_id": driver_id,
        "audit_log_id": audit_log_id,
        "reason": reason,
        "status": "pending",
        "created_at": datetime.utcnow()
    }
    
    logger.info(f"Appeal submitted by driver {driver_id}: {appeal['id']}")
    
    return {"status": "submitted", "appeal_id": appeal["id"]}


@app.get("/leaderboard")
async def get_leaderboard(limit: int = 10):
    """Get driver leaderboard sorted by score"""
    sorted_drivers = sorted(
        driver_scores.values(),
        key=lambda x: x["total_score"],
        reverse=True
    )[:limit]
    
    return {
        "leaderboard": [
            {
                "rank": d["rank"],
                "driver_id": d["driver_id"],
                "total_score": d["total_score"],
                "qr_validations_count": d.get("qr_validations_count", 0)
            }
            for d in sorted_drivers
        ]
    }


@app.get("/impact/driver/{driver_id}")
async def get_driver_impact(driver_id: str):
    """Get impact metrics for driver (friction cost saved)"""
    if driver_id not in driver_scores:
        raise HTTPException(status_code=404, detail="Driver not found")
    
    driver = driver_scores[driver_id]
    
    # Calculate friction saved (simplified model)
    qr_count = driver.get("qr_validations_count", 0)
    reviews = driver.get("positive_reviews_count", 0)
    
    # Each QR validation saves ~₹15 in friction cost (boarding/deboarding time)
    # Each positive review indicates ~₹25 saved (reduced complaints/rework)
    friction_saved = (qr_count * 15) + (reviews * 25)
    
    return {
        "driver_id": driver_id,
        "friction_saved": friction_saved,
        "events_attributed": qr_count + reviews,
        "qr_validations": qr_count,
        "positive_reviews": reviews,
        "currency": "INR"
    }


# ============================================
# WebSocket Endpoint
# ============================================

@app.websocket("/ws/driver-scores")
async def websocket_driver_scores(websocket: WebSocket):
    """WebSocket for real-time driver score updates"""
    await websocket.accept()
    active_connections.add(websocket)
    
    logger.info(f"WebSocket connected. Total: {len(active_connections)}")
    
    # Send welcome message
    await websocket.send_json({
        "type": "connected",
        "data": {"message": "Connected to Driver Score stream"},
        "timestamp": datetime.utcnow().isoformat()
    })
    
    try:
        while True:
            # Wait for client messages (ping, subscribe, etc.)
            data = await websocket.receive_text()
            
            try:
                message = json.loads(data)
                if message.get("type") == "ping":
                    await websocket.send_json({
                        "type": "pong",
                        "timestamp": datetime.utcnow().isoformat()
                    })
            except json.JSONDecodeError:
                pass
    
    except WebSocketDisconnect:
        active_connections.discard(websocket)
        logger.info(f"WebSocket disconnected. Remaining: {len(active_connections)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003, log_level="info")
