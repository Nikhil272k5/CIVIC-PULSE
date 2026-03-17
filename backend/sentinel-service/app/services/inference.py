"""
Inference Service for Sentinel AI
Model loading, batch inference, and result processing
"""

import uuid
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
import random

from app.config import settings, ASPECT_TYPES, SENTIMENT_POLARITIES, SENTIMENT_INTENSITIES, SEVERITY_LEVELS
from app.services.preprocessing import preprocessor
from app.models.xlm_roberta_model import get_sentinel_model, MockSentinelModel

logger = logging.getLogger(__name__)


class InferenceService:
    """
    Inference service for Sentinel NLP model.
    Handles model loading, inference, and post-processing.
    """
    
    def __init__(self):
        self.model = None
        self.is_mock = True
        self.model_version = "mock-v1.0"
        self._load_model()
    
    def _load_model(self):
        """Load the NLP model"""
        try:
            self.model = get_sentinel_model(use_mock=True)  # Use mock for now
            if isinstance(self.model, MockSentinelModel):
                self.is_mock = True
                self.model_version = "mock-v1.0"
            else:
                self.is_mock = False
                self.model_version = "xlm-roberta-v1.0"
            logger.info(f"Model loaded: {self.model_version}")
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            self.model = MockSentinelModel()
            self.is_mock = True
    
    def process_message(
        self,
        message_id: uuid.UUID,
        text: str,
        source: str = "api",
        vehicle_id: Optional[str] = None,
        route_id: Optional[str] = None,
        lat: Optional[float] = None,
        lng: Optional[float] = None,
        timestamp: Optional[datetime] = None,
        language_hint: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Process a single message and return full analysis.
        
        Args:
            message_id: Unique message identifier
            text: Message text to analyze
            source: Source of the message
            vehicle_id: Optional vehicle ID
            route_id: Optional route ID
            lat/lng: Optional coordinates
            timestamp: Optional message timestamp
            language_hint: Optional language hint
        
        Returns:
            Complete processed message following the output schema
        """
        # Preprocess text
        preprocessed = preprocessor.preprocess_for_model(text)
        
        # Detect or use hinted language
        language = language_hint or preprocessed['language']
        
        # Run model inference
        if self.is_mock:
            prediction = self.model.predict(text, language)
        else:
            # Real model inference would go here
            prediction = self._run_model_inference(preprocessed, language)
        
        # Build aspects from prediction
        aspects = self._build_aspects(
            text=text,
            prediction=prediction,
            candidate_aspects=preprocessed['candidate_aspects']
        )
        
        # Build severity result
        severity = {
            "level": prediction.get('severity', 'low'),
            "prob": prediction.get('confidence', 0.5) + random.uniform(-0.05, 0.05)
        }
        
        # Generate explanations
        explanations = self._generate_explanations(text, aspects, prediction)
        
        # Calculate overall confidence
        confidence = self._calculate_confidence(prediction, aspects)
        
        # Build final result
        result = {
            "message_id": str(message_id),
            "text": text,
            "source": source,
            "vehicle_id": vehicle_id,
            "route_id": route_id,
            "lat": lat,
            "lng": lng,
            "timestamp": (timestamp or datetime.utcnow()).isoformat(),
            "language": language,
            "aspects": aspects,
            "severity": severity,
            "confidence": confidence,
            "explanation": explanations,
            "processed_at": datetime.utcnow().isoformat()
        }
        
        return result
    
    def _run_model_inference(self, preprocessed: Dict, language: str) -> Dict:
        """Run actual model inference (when not using mock)"""
        # This would use the actual XLM-RoBERTa model
        # For now, fall back to mock
        return self.model.predict(preprocessed['normalized_text'], language)
    
    def _build_aspects(
        self,
        text: str,
        prediction: Dict,
        candidate_aspects: List[Dict]
    ) -> List[Dict]:
        """Build structured aspect results"""
        aspects = []
        
        # Use model predictions combined with rule-based candidates
        prediction_aspects = prediction.get('aspects', [])
        
        # Merge with candidate aspects from preprocessing
        seen_spans = set()
        
        for pred_asp in prediction_aspects:
            aspect_type = pred_asp.get('type', 'other')
            keyword = pred_asp.get('keyword', '')
            
            # Find span in text
            text_lower = text.lower()
            start_idx = text_lower.find(keyword)
            end_idx = start_idx + len(keyword) if start_idx >= 0 else 0
            
            span = text[start_idx:end_idx] if start_idx >= 0 else keyword
            span_key = (start_idx, end_idx, aspect_type)
            
            if span_key not in seen_spans and span:
                seen_spans.add(span_key)
                
                # Determine sentiment based on context
                polarity = prediction.get('polarity', 'neutral')
                intensity = prediction.get('intensity', 'mild')
                
                aspects.append({
                    "aspect_id": str(uuid.uuid4()),
                    "span": span,
                    "start_idx": max(0, start_idx),
                    "end_idx": max(0, end_idx),
                    "aspect_type": aspect_type,
                    "sentiment": {
                        "polarity": polarity,
                        "intensity": intensity,
                        "prob": prediction.get('confidence', 0.7) + random.uniform(-0.1, 0.1)
                    }
                })
        
        # Add candidate aspects not covered by model
        for candidate in candidate_aspects:
            span_key = (candidate['start_idx'], candidate['end_idx'], candidate['aspect_type'])
            if span_key not in seen_spans:
                seen_spans.add(span_key)
                
                # Adjust sentiment for negation
                polarity = 'negative' if candidate.get('is_negated') else prediction.get('polarity', 'neutral')
                
                aspects.append({
                    "aspect_id": str(uuid.uuid4()),
                    "span": candidate['span'],
                    "start_idx": candidate['start_idx'],
                    "end_idx": candidate['end_idx'],
                    "aspect_type": candidate['aspect_type'],
                    "sentiment": {
                        "polarity": polarity,
                        "intensity": prediction.get('intensity', 'mild'),
                        "prob": 0.6 + random.uniform(0, 0.2)  # Lower confidence for rule-based
                    }
                })
        
        return aspects[:10]  # Limit to top 10 aspects
    
    def _generate_explanations(
        self,
        text: str,
        aspects: List[Dict],
        prediction: Dict
    ) -> List[Dict]:
        """Generate explainability spans for the prediction"""
        explanations = []
        
        # Add explanations for top aspects
        for aspect in aspects[:3]:
            reason = self._get_explanation_reason(aspect, prediction)
            explanations.append({
                "span": aspect['span'],
                "score": aspect['sentiment']['prob'],
                "reason": reason
            })
        
        return explanations
    
    def _get_explanation_reason(self, aspect: Dict, prediction: Dict) -> str:
        """Generate human-readable explanation for an aspect"""
        aspect_type = aspect['aspect_type']
        polarity = aspect['sentiment']['polarity']
        
        reasons_map = {
            ('ramp_deployment', 'negative'): 'accessibility issue detected + negative context',
            ('ramp_deployment', 'positive'): 'wheelchair accessibility mentioned positively',
            ('driver_attitude', 'negative'): 'driver behavior complaint + negative sentiment',
            ('driver_attitude', 'positive'): 'driver praised + positive sentiment',
            ('announcement', 'negative'): 'announcement issue + negative context',
            ('crowding', 'negative'): 'overcrowding complaint detected',
            ('accessibility', 'negative'): 'accessibility barrier mentioned',
            ('safety', 'negative'): 'safety concern identified + high severity',
            ('punctuality', 'negative'): 'delay/timing complaint detected',
        }
        
        key = (aspect_type, polarity)
        return reasons_map.get(key, f'{aspect_type} detected with {polarity} sentiment')
    
    def _calculate_confidence(self, prediction: Dict, aspects: List[Dict]) -> float:
        """Calculate overall confidence score"""
        base_confidence = prediction.get('confidence', 0.5)
        
        # Boost confidence if multiple aspects agree
        if len(aspects) > 1:
            base_confidence += 0.05 * min(len(aspects), 3)
        
        # Cap at 0.99
        return min(0.99, max(0.1, base_confidence))
    
    def should_auto_alert(self, processed: Dict) -> bool:
        """Check if message should trigger automatic alert"""
        confidence = processed['confidence']
        severity = processed['severity']['level']
        
        return (
            confidence >= settings.AUTO_ALERT_CONFIDENCE and
            severity == 'high'
        )
    
    def should_human_verify(self, processed: Dict) -> bool:
        """Check if message should go to human verification queue"""
        confidence = processed['confidence']
        severity = processed['severity']['level']
        
        return (
            settings.HUMAN_VERIFY_MIN_CONFIDENCE <= confidence < settings.HUMAN_VERIFY_MAX_CONFIDENCE and
            severity in ('medium', 'high')
        )
    
    def get_model_info(self) -> Dict:
        """Get model metadata"""
        return {
            "version": self.model_version,
            "is_mock": self.is_mock,
            "supported_languages": list(settings.ADAPTER_LANGUAGES),
            "aspect_types": ASPECT_TYPES,
        }


# Singleton instance
inference_service = InferenceService()
