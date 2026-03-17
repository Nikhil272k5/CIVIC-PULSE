"""
QR Service - QR Code Generation and Validation
FastAPI service for the Civic Pulse QR flow
"""

from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import uuid
import hashlib
import hmac
import base64
import json
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="QR Service",
    description="QR Code Generation and Validation for Civic Pulse",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
QR_SECRET = os.getenv("QR_SECRET", "civic-pulse-qr-secret-key-change-in-production")
KAFKA_ENABLED = os.getenv("KAFKA_ENABLED", "false").lower() == "true"

# In-memory stores (replace with database in production)
qr_catalog: Dict[str, Dict] = {}
qr_validations: list = []


# ============================================
# Schemas
# ============================================

class QRGenerateRequest(BaseModel):
    vehicle_id: str
    trip_id: str
    driver_id: Optional[str] = None
    route_id: Optional[str] = None
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    
class QRGenerateResponse(BaseModel):
    qr_id: str
    qr_payload: str
    url: str
    valid_from: datetime
    valid_until: datetime

class QRScanRequest(BaseModel):
    qr_payload: str
    passenger_hash: Optional[str] = None
    location: Optional[Dict[str, float]] = None
    timestamp: Optional[datetime] = None
    method: str = "onboard_qr"

class QRScanResponse(BaseModel):
    validated: bool
    message: str
    validation_id: Optional[str] = None
    driver_id: Optional[str] = None
    vehicle_id: Optional[str] = None
    trip_id: Optional[str] = None

class ValidationRecord(BaseModel):
    id: str
    qr_id: str
    vehicle_id: str
    trip_id: str
    driver_id: Optional[str]
    passenger_hash: str
    verified: bool
    method: str
    location: Optional[Dict[str, float]]
    created_at: datetime


# ============================================
# QR Engine Functions
# ============================================

def generate_signature(data: str) -> str:
    """Generate HMAC signature for QR data"""
    return hmac.new(
        QR_SECRET.encode('utf-8'),
        data.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()[:32]

def verify_signature(data: str, signature: str) -> bool:
    """Verify HMAC signature"""
    expected = generate_signature(data)
    return hmac.compare_digest(expected, signature)

def encode_qr_payload(qr_id: str, vehicle_id: str, trip_id: str, valid_until: datetime) -> str:
    """Encode QR data with signature into base64 payload"""
    data = f"{qr_id}|{vehicle_id}|{trip_id}|{valid_until.isoformat()}"
    signature = generate_signature(data)
    payload = f"{data}|{signature}"
    return base64.urlsafe_b64encode(payload.encode('utf-8')).decode('utf-8')

def decode_qr_payload(payload: str) -> Dict[str, Any]:
    """Decode and verify QR payload"""
    try:
        decoded = base64.urlsafe_b64decode(payload.encode('utf-8')).decode('utf-8')
        parts = decoded.split('|')
        
        if len(parts) != 5:
            return {"valid": False, "error": "Invalid payload format"}
        
        qr_id, vehicle_id, trip_id, valid_until_str, signature = parts
        data = f"{qr_id}|{vehicle_id}|{trip_id}|{valid_until_str}"
        
        # Verify signature
        if not verify_signature(data, signature):
            return {"valid": False, "error": "Invalid signature - possible tampering"}
        
        # Check expiry
        valid_until = datetime.fromisoformat(valid_until_str)
        if datetime.utcnow() > valid_until:
            return {"valid": False, "error": "QR code has expired"}
        
        return {
            "valid": True,
            "qr_id": qr_id,
            "vehicle_id": vehicle_id,
            "trip_id": trip_id,
            "valid_until": valid_until
        }
    except Exception as e:
        return {"valid": False, "error": str(e)}

def hash_passenger_id(passenger_id: str) -> str:
    """Hash passenger identifier for privacy"""
    if not passenger_id:
        # Generate anonymous hash
        return hashlib.sha256(f"anon-{uuid.uuid4()}".encode()).hexdigest()[:16]
    return hashlib.sha256(passenger_id.encode()).hexdigest()[:16]


# ============================================
# Kafka Publisher (mock if not enabled)
# ============================================

async def publish_qr_validation(validation: dict):
    """Publish QR validation event to Kafka"""
    if KAFKA_ENABLED:
        # Real Kafka publishing would go here
        pass
    logger.info(f"QR Validation event: {validation['id']}")


# ============================================
# Endpoints
# ============================================

@app.get("/")
async def root():
    return {"service": "QR Service", "status": "active"}

@app.get("/health")
async def health():
    return {"status": "healthy", "qr_count": len(qr_catalog), "validations": len(qr_validations)}


@app.post("/admin/qr/generate", response_model=QRGenerateResponse)
async def generate_qr(request: QRGenerateRequest, authorization: str = Header(None)):
    """
    Generate a signed QR code for a vehicle/trip.
    Admin only - requires authorization.
    """
    # In production, verify admin JWT token here
    
    qr_id = str(uuid.uuid4())
    valid_from = request.valid_from or datetime.utcnow()
    valid_until = request.valid_until or (datetime.utcnow() + timedelta(hours=12))
    
    # Generate signed payload
    qr_payload = encode_qr_payload(qr_id, request.vehicle_id, request.trip_id, valid_until)
    
    # Store in catalog
    qr_catalog[qr_id] = {
        "id": qr_id,
        "vehicle_id": request.vehicle_id,
        "trip_id": request.trip_id,
        "driver_id": request.driver_id,
        "route_id": request.route_id,
        "valid_from": valid_from,
        "valid_until": valid_until,
        "active": True,
        "signature": generate_signature(f"{qr_id}|{request.vehicle_id}|{request.trip_id}|{valid_until.isoformat()}"),
        "created_at": datetime.utcnow()
    }
    
    # Generate scan URL
    base_url = os.getenv("QR_SCAN_BASE_URL", "https://civicpulse.app/scan")
    scan_url = f"{base_url}?q={qr_payload}"
    
    logger.info(f"Generated QR {qr_id} for vehicle {request.vehicle_id}")
    
    return QRGenerateResponse(
        qr_id=qr_id,
        qr_payload=qr_payload,
        url=scan_url,
        valid_from=valid_from,
        valid_until=valid_until
    )


@app.post("/qr/scan", response_model=QRScanResponse)
async def scan_qr(request: QRScanRequest):
    """
    Validate a scanned QR code.
    Called by passenger app or QR reader.
    """
    # Decode and verify payload
    result = decode_qr_payload(request.qr_payload)
    
    if not result["valid"]:
        return QRScanResponse(
            validated=False,
            message=result["error"]
        )
    
    qr_id = result["qr_id"]
    
    # Get QR from catalog
    qr_data = qr_catalog.get(qr_id)
    if not qr_data:
        # QR might be in database but not in memory - in production query DB
        qr_data = {
            "id": qr_id,
            "vehicle_id": result["vehicle_id"],
            "trip_id": result["trip_id"],
            "driver_id": None
        }
    
    # Check if QR is still active
    if qr_data.get("active") is False:
        return QRScanResponse(
            validated=False,
            message="QR code has been deactivated"
        )
    
    # Hash passenger ID
    passenger_hash = request.passenger_hash or hash_passenger_id(None)
    
    # Create validation record
    validation_id = str(uuid.uuid4())
    validation = {
        "id": validation_id,
        "qr_id": qr_id,
        "vehicle_id": result["vehicle_id"],
        "trip_id": result["trip_id"],
        "driver_id": qr_data.get("driver_id"),
        "route_id": qr_data.get("route_id"),
        "passenger_hash": passenger_hash,
        "verified": True,
        "method": request.method,
        "location": request.location,
        "created_at": datetime.utcnow()
    }
    
    # Store validation
    qr_validations.append(validation)
    
    # Publish to Kafka
    await publish_qr_validation(validation)
    
    logger.info(f"QR scan validated: {validation_id} for driver {qr_data.get('driver_id')}")
    
    return QRScanResponse(
        validated=True,
        message="QR scan validated successfully",
        validation_id=validation_id,
        driver_id=qr_data.get("driver_id"),
        vehicle_id=result["vehicle_id"],
        trip_id=result["trip_id"]
    )


@app.get("/qr/validations")
async def get_recent_validations(
    vehicle_id: Optional[str] = None,
    driver_id: Optional[str] = None,
    limit: int = 50
):
    """Get recent QR validations with optional filters"""
    filtered = qr_validations
    
    if vehicle_id:
        filtered = [v for v in filtered if v.get("vehicle_id") == vehicle_id]
    if driver_id:
        filtered = [v for v in filtered if v.get("driver_id") == driver_id]
    
    # Sort by created_at descending
    filtered = sorted(filtered, key=lambda x: x.get("created_at", datetime.min), reverse=True)
    
    return {"validations": filtered[:limit], "total": len(filtered)}


@app.get("/qr/{qr_id}")
async def get_qr(qr_id: str):
    """Get QR code details"""
    qr = qr_catalog.get(qr_id)
    if not qr:
        raise HTTPException(status_code=404, detail="QR not found")
    return qr


@app.delete("/qr-validations/{validation_id}")
async def delete_validation(validation_id: str, reason: str = "user_request"):
    """
    Delete a QR validation (right-to-delete for privacy).
    Creates audit trail.
    """
    global qr_validations
    
    # Find and remove
    found = None
    for i, v in enumerate(qr_validations):
        if v.get("id") == validation_id:
            found = v
            qr_validations.pop(i)
            break
    
    if not found:
        raise HTTPException(status_code=404, detail="Validation not found")
    
    # Log deletion (in production, store in audit table)
    logger.info(f"Deleted validation {validation_id}, reason: {reason}")
    
    return {"status": "deleted", "validation_id": validation_id}


@app.get("/admin/qr/catalog")
async def list_qr_catalog(active_only: bool = True, limit: int = 100):
    """List generated QR codes (admin)"""
    catalog = list(qr_catalog.values())
    
    if active_only:
        catalog = [q for q in catalog if q.get("active")]
    
    return {"qr_codes": catalog[:limit], "total": len(catalog)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002, log_level="info")
