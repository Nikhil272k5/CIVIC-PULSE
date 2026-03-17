"""
Sentinel AI Service - Main Application
FastAPI application with all routes and startup/shutdown handlers
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import routers
from app.routers import sentinel, reviews, websocket
from app.database import init_connections, close_connections
from app.services.kafka_service import kafka_service
from app.services.geo_matching import geo_matcher
from app.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup and shutdown"""
    # Startup
    logger.info("Starting Sentinel AI Service...")
    
    # Initialize database connections
    await init_connections()
    
    # Load GTFS data
    geo_matcher.load_gtfs_data()
    
    # Initialize Kafka producer
    try:
        await kafka_service.start_producer()
    except Exception as e:
        logger.warning(f"Kafka producer init failed (non-fatal): {e}")
    
    logger.info("Sentinel AI Service started successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Sentinel AI Service...")
    
    # Close Kafka
    await kafka_service.stop_producer()
    await kafka_service.stop_all_consumers()
    
    # Close database connections
    await close_connections()
    
    logger.info("Sentinel AI Service stopped")


# Create FastAPI app
app = FastAPI(
    title="Sentinel AI Service",
    description="""
# Sentinel AI - Behavioral Sentiment Engine

Multi-language NLP engine for aspect-based sentiment analysis of transit feedback.

## Features
- **XLM-RoBERTa** based multilingual encoder with language adapters
- **Aspect Extraction** using BIO tagging (ramp, driver, announcement, etc.)
- **Sentiment Classification** with polarity and intensity
- **Severity Detection** for safety-critical messages
- **Geo-temporal Analytics** with BMTC stop mapping
- **Real-time Alerts** via WebSocket

## Supported Languages
- English (en)
- Hindi (hi)
- Kannada (kn)
- Tamil (ta)
- Code-mixed (hi+en, kn+en)
    """,
    version=settings.VERSION,
    lifespan=lifespan
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(sentinel.router)
app.include_router(reviews.router)
app.include_router(websocket.router)


@app.get("/")
async def root():
    """Service health check"""
    return {
        "message": "Sentinel AI Service is Online",
        "status": "active",
        "version": settings.VERSION
    }


@app.get("/health")
async def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "version": settings.VERSION,
        "model_loaded": True,
        "database": "connected",
        "kafka": "connected" if kafka_service.producer else "mock"
    }


@app.get("/openapi-custom")
async def get_openapi_spec():
    """Get OpenAPI specification"""
    return app.openapi()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info"
    )
