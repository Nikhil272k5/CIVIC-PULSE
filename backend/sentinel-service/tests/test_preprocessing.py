"""
Unit Tests for Sentinel AI Preprocessing
"""

import pytest
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.services.preprocessing import TextPreprocessor, preprocessor


class TestTextPreprocessor:
    """Test cases for text preprocessing"""
    
    def setup_method(self):
        self.preprocessor = TextPreprocessor()
    
    def test_normalize_text_basic(self):
        """Test basic text normalization"""
        text = "Hello World"
        result = self.preprocessor.normalize_text(text)
        assert result == "hello world"
    
    def test_normalize_text_url_removal(self):
        """Test URL removal"""
        text = "Check this https://example.com for details"
        result = self.preprocessor.normalize_text(text)
        assert "[URL]" in result
        assert "https://example.com" not in result
    
    def test_normalize_text_mention_replacement(self):
        """Test mention replacement"""
        text = "Thanks @BMTC for the service"
        result = self.preprocessor.normalize_text(text)
        assert "[USER]" in result
        assert "@BMTC" not in result
    
    def test_normalize_text_hashtag(self):
        """Test hashtag text extraction"""
        text = "Great service #BMTCFeedback"
        result = self.preprocessor.normalize_text(text)
        assert "bmtcfeedback" in result
        assert "#" not in result
    
    def test_normalize_text_whitespace(self):
        """Test whitespace normalization"""
        text = "Multiple   spaces   here"
        result = self.preprocessor.normalize_text(text)
        assert "  " not in result
    
    def test_normalize_text_hindi(self):
        """Test Hindi text preservation"""
        text = "बहुत अच्छी सेवा"
        result = self.preprocessor.normalize_text(text)
        # Hindi characters should be preserved
        assert "बहुत" in result
    
    def test_detect_language_english(self):
        """Test English language detection"""
        text = "The bus was late today"
        result = self.preprocessor.detect_language(text)
        assert "en" in result
    
    def test_detect_language_hindi(self):
        """Test Hindi language detection"""
        text = "बस आज देर से आई"
        result = self.preprocessor.detect_language(text)
        assert "hi" in result
    
    def test_detect_language_hinglish(self):
        """Test Hinglish (code-mixed) detection"""
        text = "Bus bahut late aayi aaj"
        result = self.preprocessor.detect_language(text)
        # Should detect as Hindi or code-mixed
        assert "hi" in result or "en" in result
    
    def test_detect_language_kannada(self):
        """Test Kannada language detection"""
        text = "ಬಸ್ ತಡವಾಗಿ ಬಂತು"
        result = self.preprocessor.detect_language(text)
        assert "kn" in result
    
    def test_extract_aspects_ramp(self):
        """Test aspect extraction for ramp issues"""
        text = "wheelchair ramp not deployed"
        result = self.preprocessor.extract_aspects_spans(text)
        assert any(a['aspect_type'] == 'ramp_deployment' for a in result)
    
    def test_extract_aspects_driver(self):
        """Test aspect extraction for driver attitude"""
        text = "driver was very rude to passengers"
        result = self.preprocessor.extract_aspects_spans(text)
        aspect_types = [a['aspect_type'] for a in result]
        assert 'driver_attitude' in aspect_types
    
    def test_extract_aspects_crowding(self):
        """Test aspect extraction for crowding"""
        text = "bus very crowded no place to stand"
        result = self.preprocessor.extract_aspects_spans(text)
        assert any(a['aspect_type'] == 'crowding' for a in result)
    
    def test_extract_aspects_punctuality(self):
        """Test aspect extraction for punctuality"""
        text = "bus was 40 minutes late"
        result = self.preprocessor.extract_aspects_spans(text)
        assert any(a['aspect_type'] == 'punctuality' for a in result)
    
    def test_detect_negation(self):
        """Test negation detection"""
        text = "driver did not help with ramp"
        result = self.preprocessor.detect_negation(text, 15, 23)  # "help" span
        assert result is True
    
    def test_detect_negation_no_negation(self):
        """Test when no negation present"""
        text = "driver helped with wheelchair"
        result = self.preprocessor.detect_negation(text, 7, 13)  # "helped" span
        assert result is False
    
    def test_preprocess_for_model(self):
        """Test full preprocessing pipeline"""
        text = "Bus driver bahut rude tha @BMTC"
        result = self.preprocessor.preprocess_for_model(text)
        
        assert 'original_text' in result
        assert 'normalized_text' in result
        assert 'language' in result
        assert 'candidate_aspects' in result
        assert 'has_transit_terms' in result
        
        # Should detect transit terms
        assert result['has_transit_terms'] is True
    
    def test_haversine_distance(self):
        """Test Haversine distance calculation"""
        from app.services.geo_matching import GeoMatcher
        
        # Distance between two known points (Majestic to Silk Board ~8km)
        lat1, lng1 = 12.9767, 77.5713  # Majestic
        lat2, lng2 = 12.9177, 77.6227  # Silk Board
        
        distance = GeoMatcher.haversine_distance(lat1, lng1, lat2, lng2)
        
        # Should be approximately 8km (8000m)
        assert 7000 < distance < 9000


class TestGeoMatcher:
    """Test cases for geo-matching"""
    
    def test_find_nearest_stop(self):
        """Test finding nearest stop"""
        from app.services.geo_matching import geo_matcher
        
        # Load data
        geo_matcher.load_gtfs_data()
        
        # Test with coordinates near Majestic
        result = geo_matcher.find_nearest_stop(12.977, 77.572)
        
        assert result is not None
        assert 'stop_id' in result
        assert 'stop_name' in result
        assert 'distance_meters' in result
    
    def test_find_stops_in_bbox(self):
        """Test finding stops in bounding box"""
        from app.services.geo_matching import geo_matcher
        
        # Small bbox around central Bangalore
        result = geo_matcher.find_stops_in_bbox(
            min_lat=12.9,
            max_lat=13.0,
            min_lng=77.5,
            max_lng=77.7
        )
        
        assert len(result) > 0
    
    def test_map_match_message(self):
        """Test map-matching a message location"""
        from app.services.geo_matching import geo_matcher
        
        result = geo_matcher.map_match_message(
            lat=12.9767,
            lng=77.5713,
            route_id="500A"
        )
        
        assert 'place_id' in result
        assert 'matched' in result


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
