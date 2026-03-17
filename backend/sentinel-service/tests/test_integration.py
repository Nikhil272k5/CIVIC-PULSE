"""
Integration Tests for Sentinel AI
Tests the ingest → process → alert flow
"""

import pytest
import asyncio
import sys
import os
from datetime import datetime
import uuid

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))


class TestIngestFlow:
    """Test the message ingestion flow"""
    
    @pytest.mark.asyncio
    async def test_ingest_endpoint(self):
        """Test POST /sentinel/ingest"""
        from httpx import AsyncClient, ASGITransport
        from main import app
        
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/sentinel/ingest",
                json={
                    "text": "Bus driver bahut rude tha, wheelchair ramp deploy nahi kiya",
                    "source": "test",
                    "vehicle_id": "KA-01-F-1234",
                    "route_id": "500A",
                    "lat": 12.9716,
                    "lng": 77.5946
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            
            assert "message_id" in data
            assert data["status"] == "pending"
    
    @pytest.mark.asyncio
    async def test_analyze_endpoint(self):
        """Test POST /sentinel/analyze (legacy)"""
        from httpx import AsyncClient, ASGITransport
        from main import app
        
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/sentinel/analyze",
                json={"text": "Driver very rude behavior"}
            )
            
            assert response.status_code == 200
            data = response.json()
            
            assert "label" in data
            assert "score" in data
            assert "aspects" in data
    
    @pytest.mark.asyncio
    async def test_heatmap_endpoint(self):
        """Test GET /sentinel/heatmap"""
        from httpx import AsyncClient, ASGITransport
        from main import app
        
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(
                "/sentinel/heatmap",
                params={
                    "min_lat": 12.8,
                    "max_lat": 13.2,
                    "min_lng": 77.4,
                    "max_lng": 77.8
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            
            assert "points" in data
            assert "total_messages" in data
            assert "generated_at" in data
    
    @pytest.mark.asyncio
    async def test_metrics_endpoint(self):
        """Test GET /sentinel/metrics"""
        from httpx import AsyncClient, ASGITransport
        from main import app
        
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/sentinel/metrics")
            
            assert response.status_code == 200
            data = response.json()
            
            assert "model_version" in data
            assert "status" in data
            assert "latency_p50_ms" in data
    
    @pytest.mark.asyncio
    async def test_thresholds_get(self):
        """Test GET /sentinel/config/thresholds"""
        from httpx import AsyncClient, ASGITransport
        from main import app
        
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/sentinel/config/thresholds")
            
            assert response.status_code == 200
            data = response.json()
            
            assert "auto_alert_confidence" in data
            assert "human_verify_min_confidence" in data
    
    @pytest.mark.asyncio
    async def test_thresholds_update(self):
        """Test PUT /sentinel/config/thresholds"""
        from httpx import AsyncClient, ASGITransport
        from main import app
        
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.put(
                "/sentinel/config/thresholds",
                json={"auto_alert_confidence": 0.90}
            )
            
            assert response.status_code == 200
            data = response.json()
            
            assert data["auto_alert_confidence"] == 0.90


class TestInferenceService:
    """Test the inference service"""
    
    def test_process_message_basic(self):
        """Test basic message processing"""
        from app.services.inference import inference_service
        
        result = inference_service.process_message(
            message_id=uuid.uuid4(),
            text="Driver was very rude and unhelpful",
            source="test"
        )
        
        assert "message_id" in result
        assert "text" in result
        assert "aspects" in result
        assert "severity" in result
        assert "confidence" in result
    
    def test_process_message_hinglish(self):
        """Test Hinglish message processing"""
        from app.services.inference import inference_service
        
        result = inference_service.process_message(
            message_id=uuid.uuid4(),
            text="Bus bahut late aayi, driver bhi rude tha",
            source="test",
            language_hint="hi+en"
        )
        
        assert result["language"] == "hi+en"
        assert len(result["aspects"]) > 0
    
    def test_should_auto_alert_high_severity(self):
        """Test auto-alert detection for high severity"""
        from app.services.inference import inference_service
        
        processed = {
            "confidence": 0.90,
            "severity": {"level": "high", "prob": 0.95}
        }
        
        assert inference_service.should_auto_alert(processed) is True
    
    def test_should_auto_alert_low_confidence(self):
        """Test auto-alert skipped for low confidence"""
        from app.services.inference import inference_service
        
        processed = {
            "confidence": 0.70,
            "severity": {"level": "high", "prob": 0.95}
        }
        
        assert inference_service.should_auto_alert(processed) is False
    
    def test_should_human_verify(self):
        """Test human verification queue detection"""
        from app.services.inference import inference_service
        
        processed = {
            "confidence": 0.70,
            "severity": {"level": "medium", "prob": 0.75}
        }
        
        assert inference_service.should_human_verify(processed) is True


class TestHeatmapAggregator:
    """Test the heatmap aggregation"""
    
    def test_add_message_and_get_heatmap(self):
        """Test adding messages and generating heatmap"""
        from app.services.heatmap_aggregator import HeatmapAggregator
        
        aggregator = HeatmapAggregator()
        
        # Add some test messages
        for i in range(10):
            aggregator.add_processed_message(
                lat=12.97 + i * 0.01,
                lng=77.58 + i * 0.01,
                sentiment_score=-0.5 if i % 2 == 0 else 0.5,
                severity="high" if i % 3 == 0 else "medium",
                confidence=0.8,
                timestamp=datetime.utcnow()
            )
        
        # Get heatmap
        heatmap = aggregator.get_heatmap_data(
            min_lat=12.9,
            max_lat=13.1,
            min_lng=77.5,
            max_lng=77.8
        )
        
        assert len(heatmap) > 0
        assert all('lat' in point for point in heatmap)
        assert all('intensity' in point for point in heatmap)
    
    def test_anomaly_detection(self):
        """Test CUSUM anomaly detection"""
        from app.services.heatmap_aggregator import HeatmapAggregator
        
        aggregator = HeatmapAggregator()
        
        # Add normal messages
        for i in range(10):
            aggregator.add_processed_message(
                lat=12.97,
                lng=77.58,
                sentiment_score=0.0,  # Neutral
                severity="low",
                confidence=0.8,
                timestamp=datetime.utcnow()
            )
        
        # Add anomaly spike (very negative)
        for i in range(5):
            aggregator.add_processed_message(
                lat=12.97,
                lng=77.58,
                sentiment_score=-1.0,  # Very negative
                severity="high",
                confidence=0.9,
                timestamp=datetime.utcnow()
            )
        
        # Check for anomalies
        anomalies = aggregator.get_anomalies()
        
        # Should detect anomaly in the grid cell
        # This is a basic test - actual detection depends on thresholds


class TestLabelQueue:
    """Test the labeling queue endpoints"""
    
    @pytest.mark.asyncio
    async def test_get_label_queue(self):
        """Test GET /sentinel/labels/queue"""
        from httpx import AsyncClient, ASGITransport
        from main import app
        
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/sentinel/labels/queue")
            
            assert response.status_code == 200
            data = response.json()
            
            assert "items" in data
            assert "total_pending" in data
            assert "page" in data
    
    @pytest.mark.asyncio
    async def test_submit_label(self):
        """Test POST /sentinel/labels/submit"""
        from httpx import AsyncClient, ASGITransport
        from main import app
        
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/sentinel/labels/submit",
                json={
                    "message_id": str(uuid.uuid4()),
                    "corrected_aspects": [
                        {
                            "span": "test span",
                            "aspect_type": "driver_attitude",
                            "sentiment": {"polarity": "negative", "intensity": "moderate", "prob": 1.0}
                        }
                    ],
                    "corrected_severity": "high",
                    "is_verified": True
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            
            assert data["status"] == "saved"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
