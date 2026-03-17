"""
Pydantic schemas for Sentinel AI API
Request/Response models with validation
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from uuid import UUID
import uuid


# ============================================
# Input Schemas
# ============================================

class IngestRequest(BaseModel):
    """Request for ingesting a new message"""
    text: str = Field(..., min_length=1, max_length=5000, description="Message text")
    source: str = Field(default="api", description="Source of the message (twitter, grievance, feedback, api)")
    vehicle_id: Optional[str] = Field(None, description="BMTC vehicle ID")
    route_id: Optional[str] = Field(None, description="Route ID")
    trip_id: Optional[str] = Field(None, description="Trip ID")
    lat: Optional[float] = Field(None, ge=-90, le=90, description="Latitude")
    lng: Optional[float] = Field(None, ge=-180, le=180, description="Longitude")
    timestamp: Optional[datetime] = Field(None, description="Message timestamp")
    language_hint: Optional[str] = Field(None, description="Language hint (hi, en, kn, ta)")
    media_refs: Optional[List[str]] = Field(default=[], description="Media references")


class AnalysisRequest(BaseModel):
    """Request for text analysis (legacy endpoint)"""
    text: str = Field(..., min_length=1, max_length=5000)


class SearchRequest(BaseModel):
    """Search query parameters"""
    query: Optional[str] = None
    route_id: Optional[str] = None
    severity: Optional[str] = None
    since: Optional[datetime] = None
    until: Optional[datetime] = None
    limit: int = Field(default=50, le=500)
    offset: int = Field(default=0, ge=0)


class HeatmapRequest(BaseModel):
    """Heatmap query parameters"""
    min_lat: float = Field(default=12.8, ge=-90, le=90)
    max_lat: float = Field(default=13.2, ge=-90, le=90)
    min_lng: float = Field(default=77.4, ge=-180, le=180)
    max_lng: float = Field(default=77.8, ge=-180, le=180)
    from_time: Optional[datetime] = None
    to_time: Optional[datetime] = None
    decay: float = Field(default=0.95, ge=0, le=1, description="Time decay factor")


class ThresholdUpdate(BaseModel):
    """Threshold configuration update"""
    auto_alert_confidence: Optional[float] = Field(None, ge=0, le=1)
    human_verify_min_confidence: Optional[float] = Field(None, ge=0, le=1)
    human_verify_max_confidence: Optional[float] = Field(None, ge=0, le=1)
    heatmap_decay_factor: Optional[float] = Field(None, ge=0, le=1)
    anomaly_threshold_sigma: Optional[float] = Field(None, ge=0, le=10)


class LabelSubmission(BaseModel):
    """Human label submission for active learning"""
    message_id: UUID
    corrected_aspects: List[Dict[str, Any]]
    corrected_severity: str = Field(..., pattern="^(low|medium|high)$")
    is_verified: bool = True


# ============================================
# Output Schemas
# ============================================

class AspectSentiment(BaseModel):
    """Sentiment analysis for an aspect"""
    polarity: str = Field(..., pattern="^(positive|neutral|negative)$")
    intensity: str = Field(..., pattern="^(mild|moderate|severe)$")
    prob: float = Field(..., ge=0, le=1)


class AspectResult(BaseModel):
    """Single aspect extraction result"""
    aspect_id: UUID = Field(default_factory=uuid.uuid4)
    span: str
    start_idx: int
    end_idx: int
    aspect_type: str
    sentiment: AspectSentiment


class SeverityResult(BaseModel):
    """Severity classification result"""
    level: str = Field(..., pattern="^(low|medium|high)$")
    prob: float = Field(..., ge=0, le=1)


class ExplanationSpan(BaseModel):
    """Explainability result for a span"""
    span: str
    score: float = Field(..., ge=0, le=1)
    reason: str


class ProcessedMessage(BaseModel):
    """Full processed message response"""
    message_id: UUID
    text: str
    source: str
    vehicle_id: Optional[str] = None
    route_id: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    timestamp: datetime
    language: str
    aspects: List[AspectResult]
    severity: SeverityResult
    confidence: float = Field(..., ge=0, le=1)
    explanation: List[ExplanationSpan]
    processed_at: datetime


class IngestResponse(BaseModel):
    """Response after message ingestion"""
    message_id: UUID
    status: str = "pending"
    estimated_processing_time_ms: int = 500


class SentimentResult(BaseModel):
    """Legacy sentiment result (for backward compatibility)"""
    label: str
    score: float
    aspects: List[str]


class HeatmapPoint(BaseModel):
    """Single point in empathy heatmap"""
    lat: float
    lng: float
    intensity: float = Field(..., ge=0, le=1, description="Friction intensity (1=high friction)")
    sentiment_score: float = Field(..., ge=-1, le=1)
    message_count: int = Field(default=1)
    stop_name: Optional[str] = None


class HeatmapResponse(BaseModel):
    """Heatmap API response"""
    points: List[HeatmapPoint]
    total_messages: int
    time_range_hours: int
    generated_at: datetime


class CrisisPrediction(BaseModel):
    """Crisis prediction response"""
    alert_level: str
    predicted_date: str
    confidence: float
    affected_zones: List[str]


class AlertMessage(BaseModel):
    """Real-time alert message (WebSocket)"""
    alert_id: UUID = Field(default_factory=uuid.uuid4)
    message_id: UUID
    text: str
    severity: str
    confidence: float
    lat: Optional[float] = None
    lng: Optional[float] = None
    route_id: Optional[str] = None
    vehicle_id: Optional[str] = None
    aspects: List[str]
    created_at: datetime


class ModelMetrics(BaseModel):
    """Model health metrics"""
    model_version: str
    status: str = "healthy"
    latency_p50_ms: float
    latency_p95_ms: float
    daily_messages: int
    daily_alerts: int
    label_backlog: int
    estimated_f1: float
    last_retrained: Optional[datetime] = None


class LabelQueueItem(BaseModel):
    """Item in the labeling queue"""
    label_id: UUID
    message_id: UUID
    text: str
    predicted_aspects: List[Dict[str, Any]]
    predicted_severity: str
    predicted_confidence: float
    priority: int
    created_at: datetime


class LabelQueueResponse(BaseModel):
    """Response for label queue listing"""
    items: List[LabelQueueItem]
    total_pending: int
    page: int
    page_size: int


class ThresholdConfig(BaseModel):
    """Current threshold configuration"""
    auto_alert_confidence: float
    auto_alert_severity: List[str]
    human_verify_min_confidence: float
    human_verify_max_confidence: float
    human_verify_severity: List[str]
    heatmap_decay_factor: float
    heatmap_window_hours: int
    anomaly_threshold_sigma: float
    updated_at: datetime


# ============================================
# WebSocket Messages
# ============================================

class WSMessage(BaseModel):
    """WebSocket message envelope"""
    type: str  # alert, heartbeat, error
    data: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.utcnow)
