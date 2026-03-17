"""
Sentinel AI Configuration
Environment variables and settings for the NLP engine
"""

from pydantic_settings import BaseSettings
from typing import Optional, List
import os

class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Service Info
    SERVICE_NAME: str = "sentinel-service"
    VERSION: str = "2.0.0"
    DEBUG: bool = True
    
    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/civicpulse")
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    
    # Kafka
    KAFKA_BOOTSTRAP_SERVERS: str = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    KAFKA_TOPIC_RAW: str = "sentinel-raw"
    KAFKA_TOPIC_PROCESSED: str = "sentinel-processed"
    KAFKA_TOPIC_ALERTS: str = "sentinel-alerts"
    KAFKA_TOPIC_LABELS: str = "sentinel-label-queue"
    KAFKA_CONSUMER_GROUP: str = "sentinel-processor"
    
    # Model Configuration
    MODEL_NAME: str = "xlm-roberta-base"
    MODEL_PATH: str = os.getenv("MODEL_PATH", "./models/sentinel_v1")
    USE_ADAPTERS: bool = True
    ADAPTER_LANGUAGES: List[str] = ["hi", "en", "kn", "ta"]
    
    # Inference Settings
    MAX_SEQUENCE_LENGTH: int = 512
    BATCH_SIZE: int = 8
    USE_GPU: bool = os.getenv("USE_GPU", "false").lower() == "true"
    MC_DROPOUT_SAMPLES: int = 5  # Monte Carlo dropout samples for uncertainty
    
    # Thresholds (defaults, can be overridden via API)
    AUTO_ALERT_CONFIDENCE: float = 0.85
    HUMAN_VERIFY_MIN_CONFIDENCE: float = 0.6
    HUMAN_VERIFY_MAX_CONFIDENCE: float = 0.85
    
    # Geo Configuration
    BMTC_GTFS_PATH: str = os.getenv("BMTC_GTFS_PATH", "./data/bmtc-gtfs")
    MAX_STOP_DISTANCE_METERS: float = 500.0
    
    # Heatmap Settings
    HEATMAP_DECAY_FACTOR: float = 0.95
    HEATMAP_WINDOW_HOURS: int = 24
    HEATMAP_GRID_SIZE: float = 0.01  # Degrees (~1km)
    
    # Anomaly Detection (EWMA/CUSUM)
    EWMA_ALPHA: float = 0.3
    ANOMALY_THRESHOLD_SIGMA: float = 2.5
    
    # API Keys (optional)
    GOOGLE_MAPS_API_KEY: Optional[str] = os.getenv("GOOGLE_MAPS_API_KEY")
    
    # AWS (for model storage)
    AWS_S3_BUCKET: Optional[str] = os.getenv("AWS_S3_BUCKET")
    AWS_REGION: str = os.getenv("AWS_REGION", "ap-south-1")
    
    # Monitoring
    PROMETHEUS_PORT: int = 9090
    ENABLE_METRICS: bool = True
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Aspect types for classification
ASPECT_TYPES = [
    "ramp_deployment",
    "driver_attitude", 
    "announcement",
    "crowding",
    "accessibility",
    "safety",
    "punctuality",
    "cleanliness",
    "fare",
    "route",
    "other"
]

# Sentiment labels
SENTIMENT_POLARITIES = ["positive", "neutral", "negative"]
SENTIMENT_INTENSITIES = ["mild", "moderate", "severe"]

# Severity levels
SEVERITY_LEVELS = ["low", "medium", "high"]

# Language codes
SUPPORTED_LANGUAGES = {
    "hi": "Hindi",
    "en": "English",
    "kn": "Kannada",
    "ta": "Tamil",
    "hi+en": "Hinglish",
    "kn+en": "Kanglish"
}

# Singleton settings instance
settings = Settings()
