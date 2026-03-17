"""
Prediction Service - ML-powered Crisis Prediction
LSTM time-series model for forecasting behavioral issues
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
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

# FastAPI App
app = FastAPI(
    title="Prediction Service",
    description="ML-powered crisis prediction for behavioral issues",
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

class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class RoutePrediction(BaseModel):
    route_id: str
    route_name: str
    risk_level: RiskLevel
    crisis_probability: float = Field(ge=0.0, le=1.0)
    predicted_complaints: int
    sentiment_trend: str  # "improving", "stable", "declining"
    contributing_factors: List[str]
    recommended_interventions: List[str]
    confidence: float

class PredictionRequest(BaseModel):
    route_ids: Optional[List[str]] = None
    forecast_days: int = Field(5, ge=1, le=14)
    include_interventions: bool = True

class CrisisAlert(BaseModel):
    alert_id: str
    route_id: str
    route_name: str
    probability: float
    predicted_date: datetime
    severity: str
    factors: List[str]
    recommended_actions: List[str]
    created_at: datetime

class ModelMetrics(BaseModel):
    model_version: str
    precision: float
    recall: float
    f1_score: float
    last_trained: datetime
    training_samples: int


# ============================================
# In-Memory Storage & Mock Data
# ============================================

# Mock route data for predictions
ROUTES = {
    "500A": {"name": "Majestic - Electronic City", "base_risk": 0.3, "sentiment_base": 0.65},
    "500D": {"name": "Majestic - Whitefield", "base_risk": 0.25, "sentiment_base": 0.70},
    "401": {"name": "Shivajinagar - Yelahanka", "base_risk": 0.35, "sentiment_base": 0.60},
    "365": {"name": "Banashankari - KR Market", "base_risk": 0.40, "sentiment_base": 0.55},
    "201": {"name": "Kengeri - Majestic", "base_risk": 0.45, "sentiment_base": 0.50},
    "335E": {"name": "ITPL - Majestic", "base_risk": 0.20, "sentiment_base": 0.75},
    "500C": {"name": "Koramangala - Majestic", "base_risk": 0.28, "sentiment_base": 0.68},
}

crisis_alerts: List[CrisisAlert] = []
prediction_history: Dict[str, Dict] = {}

# Model metrics (simulated)
model_metrics = ModelMetrics(
    model_version="lstm-v2.1.0",
    precision=0.82,
    recall=0.78,
    f1_score=0.80,
    last_trained=datetime.utcnow() - timedelta(days=3),
    training_samples=15420
)


# ============================================
# Prediction Engine (Simulated LSTM)
# ============================================

class CrisisPredictionEngine:
    """Simulated LSTM-based crisis prediction"""
    
    CONTRIBUTING_FACTORS = [
        "Driver fatigue increase detected",
        "Historical pattern matches past crisis",
        "Weather forecast: heavy rain expected",
        "Festival/event causing congestion",
        "Recent complaint spike",
        "Staff shortage on route",
        "Vehicle maintenance overdue",
        "Peak hour overcrowding"
    ]
    
    INTERVENTIONS = [
        "Schedule additional driver training",
        "Deploy support staff on route",
        "Send preventive coaching nudges",
        "Alert operations manager",
        "Increase bus frequency",
        "Deploy accessibility monitors",
        "Pre-position response team",
        "Enable real-time sentiment monitoring"
    ]
    
    def __init__(self):
        self.feature_weights = {
            "sentiment_trend": 0.25,
            "complaint_volume": 0.20,
            "weather": 0.10,
            "day_type": 0.15,
            "driver_fatigue": 0.15,
            "historical_pattern": 0.15
        }
    
    def extract_features(self, route_id: str, day_offset: int) -> Dict[str, float]:
        """Extract features for prediction (simulated)"""
        route = ROUTES.get(route_id, ROUTES["500A"])
        
        # Simulate 7-day rolling features
        base_sentiment = route["sentiment_base"]
        
        # Add some realistic variation
        day_of_week = (datetime.utcnow().weekday() + day_offset) % 7
        is_weekend = day_of_week >= 5
        
        features = {
            "sentiment_trend": base_sentiment + random.uniform(-0.1, 0.1),
            "complaint_volume": random.uniform(0.2, 0.8) + (0.1 if not is_weekend else 0),
            "weather": random.uniform(0.0, 0.5),
            "day_type": 0.3 if is_weekend else 0.5,
            "driver_fatigue": random.uniform(0.2, 0.6) + (0.1 * day_offset / 7),
            "historical_pattern": route["base_risk"] + random.uniform(-0.1, 0.1)
        }
        
        return features
    
    def predict_crisis(self, route_id: str, forecast_days: int = 5) -> List[RoutePrediction]:
        """Generate crisis predictions for a route"""
        predictions = []
        route = ROUTES.get(route_id, {"name": f"Route {route_id}", "base_risk": 0.35, "sentiment_base": 0.60})
        
        for day in range(1, forecast_days + 1):
            features = self.extract_features(route_id, day)
            
            # Calculate weighted probability
            probability = sum(
                features[f] * self.feature_weights[f]
                for f in self.feature_weights
            )
            
            # Add route-specific bias
            probability = min(0.99, probability + route["base_risk"] * 0.3)
            
            # Some random variation
            probability = min(0.99, max(0.05, probability + random.uniform(-0.1, 0.1)))
            
            # Determine risk level
            if probability >= 0.85:
                risk_level = RiskLevel.CRITICAL
            elif probability >= 0.65:
                risk_level = RiskLevel.HIGH
            elif probability >= 0.40:
                risk_level = RiskLevel.MEDIUM
            else:
                risk_level = RiskLevel.LOW
            
            # Determine sentiment trend
            if features["sentiment_trend"] > 0.7:
                sentiment_trend = "improving"
            elif features["sentiment_trend"] < 0.5:
                sentiment_trend = "declining"
            else:
                sentiment_trend = "stable"
            
            # Select contributing factors
            num_factors = 2 if probability < 0.5 else (3 if probability < 0.75 else 4)
            factors = random.sample(self.CONTRIBUTING_FACTORS, num_factors)
            
            # Select interventions based on risk
            num_interventions = max(1, int(probability * 4))
            interventions = random.sample(self.INTERVENTIONS, min(num_interventions, len(self.INTERVENTIONS)))
            
            prediction = RoutePrediction(
                route_id=route_id,
                route_name=route["name"],
                risk_level=risk_level,
                crisis_probability=round(probability, 3),
                predicted_complaints=int(probability * 20),
                sentiment_trend=sentiment_trend,
                contributing_factors=factors,
                recommended_interventions=interventions,
                confidence=0.75 + random.uniform(0, 0.15)
            )
            predictions.append(prediction)
        
        return predictions
    
    def get_high_risk_routes(self, threshold: float = 0.65) -> List[CrisisAlert]:
        """Get routes with high crisis probability"""
        alerts = []
        
        for route_id in ROUTES:
            predictions = self.predict_crisis(route_id, forecast_days=5)
            
            for i, pred in enumerate(predictions):
                if pred.crisis_probability >= threshold:
                    alert = CrisisAlert(
                        alert_id=str(uuid.uuid4()),
                        route_id=route_id,
                        route_name=pred.route_name,
                        probability=pred.crisis_probability,
                        predicted_date=datetime.utcnow() + timedelta(days=i+1),
                        severity=pred.risk_level.value,
                        factors=pred.contributing_factors,
                        recommended_actions=pred.recommended_interventions,
                        created_at=datetime.utcnow()
                    )
                    alerts.append(alert)
        
        return sorted(alerts, key=lambda x: x.probability, reverse=True)


# Singleton engine
prediction_engine = CrisisPredictionEngine()


# ============================================
# Endpoints
# ============================================

@app.get("/")
async def root():
    return {
        "service": "Prediction Service",
        "status": "active",
        "model_version": model_metrics.model_version,
        "routes_monitored": len(ROUTES)
    }

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "model_loaded": True,
        "model_version": model_metrics.model_version,
        "last_prediction": datetime.utcnow().isoformat()
    }

@app.post("/predict/crisis")
async def predict_crisis(request: PredictionRequest):
    """Get crisis predictions for specified routes"""
    route_ids = request.route_ids or list(ROUTES.keys())
    results = {}
    
    for route_id in route_ids:
        predictions = prediction_engine.predict_crisis(route_id, request.forecast_days)
        results[route_id] = [p.dict() for p in predictions]
    
    return {
        "predictions": results,
        "forecast_days": request.forecast_days,
        "generated_at": datetime.utcnow().isoformat(),
        "model_version": model_metrics.model_version
    }

@app.get("/predict/alerts")
async def get_crisis_alerts(threshold: float = 0.65):
    """Get routes with high crisis probability"""
    alerts = prediction_engine.get_high_risk_routes(threshold)
    return {
        "alerts": [a.dict() for a in alerts],
        "threshold": threshold,
        "total_alerts": len(alerts),
        "generated_at": datetime.utcnow().isoformat()
    }

@app.get("/predict/route/{route_id}")
async def get_route_prediction(route_id: str, days: int = 5):
    """Get prediction for a specific route"""
    if route_id not in ROUTES:
        raise HTTPException(status_code=404, detail="Route not found")
    
    predictions = prediction_engine.predict_crisis(route_id, days)
    
    return {
        "route_id": route_id,
        "route_name": ROUTES[route_id]["name"],
        "predictions": [p.dict() for p in predictions],
        "summary": {
            "max_risk": max(p.crisis_probability for p in predictions),
            "avg_risk": sum(p.crisis_probability for p in predictions) / len(predictions),
            "high_risk_days": sum(1 for p in predictions if p.crisis_probability >= 0.65)
        }
    }

@app.get("/predict/heatmap")
async def get_risk_heatmap():
    """Get risk heatmap for all routes"""
    heatmap = []
    
    for route_id, route_info in ROUTES.items():
        predictions = prediction_engine.predict_crisis(route_id, forecast_days=1)
        pred = predictions[0]
        
        heatmap.append({
            "route_id": route_id,
            "route_name": route_info["name"],
            "risk_level": pred.risk_level.value,
            "probability": pred.crisis_probability,
            "sentiment_trend": pred.sentiment_trend
        })
    
    return {
        "heatmap": sorted(heatmap, key=lambda x: x["probability"], reverse=True),
        "generated_at": datetime.utcnow().isoformat()
    }

@app.post("/predict/retrain")
async def trigger_retrain(background_tasks: BackgroundTasks):
    """Trigger model retraining"""
    # Simulate retraining
    async def mock_retrain():
        await asyncio.sleep(5)  # Simulate training time
        global model_metrics
        model_metrics = ModelMetrics(
            model_version=f"lstm-v2.2.{random.randint(0, 9)}",
            precision=min(0.95, model_metrics.precision + 0.01),
            recall=min(0.95, model_metrics.recall + 0.01),
            f1_score=min(0.95, model_metrics.f1_score + 0.01),
            last_trained=datetime.utcnow(),
            training_samples=model_metrics.training_samples + random.randint(100, 500)
        )
        logger.info(f"Retraining completed: {model_metrics.model_version}")
    
    background_tasks.add_task(mock_retrain)
    
    return {
        "status": "retraining_started",
        "message": "Model retraining initiated in background"
    }

@app.get("/predict/metrics", response_model=ModelMetrics)
async def get_model_metrics():
    """Get model performance metrics"""
    return model_metrics

@app.get("/predict/interventions/{route_id}")
async def get_recommended_interventions(route_id: str):
    """Get recommended interventions for a route"""
    predictions = prediction_engine.predict_crisis(route_id, forecast_days=3)
    max_risk_prediction = max(predictions, key=lambda x: x.crisis_probability)
    
    return {
        "route_id": route_id,
        "risk_level": max_risk_prediction.risk_level.value,
        "probability": max_risk_prediction.crisis_probability,
        "recommended_interventions": max_risk_prediction.recommended_interventions,
        "urgency": "immediate" if max_risk_prediction.crisis_probability >= 0.85 else (
            "high" if max_risk_prediction.crisis_probability >= 0.65 else "normal"
        )
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8012, log_level="info")
