from transformers import pipeline
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SentinelEngine:
    def __init__(self):
        logger.info("Loading Sentinel AI Model (BERT Multilingual)...")
        # Using a multilingual model to support diverse inputs (Hinglish approximation)
        try:
            self.analyzer = pipeline(
                "sentiment-analysis", 
                model="nlptown/bert-base-multilingual-uncased-sentiment"
            )
            logger.info("Model loaded successfully.")
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            self.analyzer = None

    def analyze_text(self, text: str):
        if not self.analyzer:
            return {"label": "neutral", "score": 0.5}
        
        # Model returns label like '1 star', '5 stars'. Mapping to sentiment.
        result = self.analyzer(text)[0]
        label_map = {
            "1 star": "negative",
            "2 stars": "negative",
            "3 stars": "neutral",
            "4 stars": "positive",
            "5 stars": "positive"
        }
        
        sentiment_label = label_map.get(result['label'], "neutral")
        
        # Mock Aspect Mining (In prod, this would be a separate head or model via spaCy)
        aspects = []
        text_lower = text.lower()
        if "bus" in text_lower or "driver" in text_lower:
            aspects.append("mobility")
        if "rude" in text_lower or "kind" in text_lower:
            aspects.append("behavior")
        if "wait" in text_lower or "late" in text_lower:
            aspects.append("punctuality")
            
        return {
            "label": sentiment_label,
            "score": result['score'],
            "aspects": aspects
        }

# Singleton instance
sentinel_engine = SentinelEngine()
