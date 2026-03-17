"""
Text Preprocessing for Sentinel AI
Code-mixed text normalization and language detection
"""

import re
import unicodedata
from typing import Dict, List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)

# Try to import language detection libraries
try:
    from langdetect import detect, detect_langs
    LANGDETECT_AVAILABLE = True
except ImportError:
    LANGDETECT_AVAILABLE = False
    logger.warning("langdetect not installed, using rule-based detection")


class TextPreprocessor:
    """
    Preprocessor for code-mixed multilingual text.
    Handles Hindi, Kannada, Tamil, English and mixed scripts.
    """
    
    # Unicode ranges for Indian scripts
    SCRIPT_RANGES = {
        'devanagari': (0x0900, 0x097F),  # Hindi
        'kannada': (0x0C80, 0x0CFF),
        'tamil': (0x0B80, 0x0BFF),
        'telugu': (0x0C00, 0x0C7F),
        'latin': (0x0000, 0x007F),
    }
    
    # Common Hindi/Hinglish words in Latin script
    HINDI_LATIN_WORDS = {
        'acha', 'accha', 'bahut', 'bura', 'kya', 'kyun', 'kaise',
        'nahi', 'nahin', 'hai', 'hain', 'tha', 'thi', 'ho', 'hona',
        'karna', 'dena', 'lena', 'jana', 'aana', 'raha', 'rahi',
        'bus', 'driver', 'ramp', 'wheelchair', 'conductor',
        'yahan', 'wahan', 'kab', 'abhi', 'jaldi', 'late', 'time',
        'paisa', 'ticket', 'seat', 'standing', 'crowd', 'rush',
        'rude', 'polite', 'help', 'helpful', 'problem', 'issue',
        'arre', 'bhai', 'yaar', 'dost', 'sir', 'madam',
        'bohot', 'bahut', 'itna', 'kitna', 'kaisa', 'aisa',
        'dekho', 'suno', 'bolo', 'chalo', 'ruko', 'jao',
    }
    
    # Transit-specific vocabulary
    TRANSIT_TERMS = {
        'bus', 'metro', 'bmtc', 'ksrtc', 'volvo', 'ordinary',
        'conductor', 'driver', 'ramp', 'wheelchair', 'stop',
        'station', 'terminal', 'depot', 'ticket', 'pass',
        'route', 'number', 'timing', 'schedule', 'delay',
        'crowd', 'rush', 'seat', 'standing', 'full',
        'announcement', 'display', 'board', 'signage',
    }
    
    # Negation words (important for sentiment)
    NEGATION_WORDS = {
        'not', 'no', 'never', 'none', "don't", "doesn't", "didn't",
        "won't", "wouldn't", "can't", "cannot", "couldn't",
        'nahi', 'nahin', 'mat', 'na', 'nope', 'neither', 'nor',
    }
    
    def __init__(self):
        self.url_pattern = re.compile(r'https?://\S+|www\.\S+')
        self.mention_pattern = re.compile(r'@\w+')
        self.hashtag_pattern = re.compile(r'#(\w+)')
        self.emoji_pattern = re.compile(
            "["
            u"\U0001F600-\U0001F64F"  # emoticons
            u"\U0001F300-\U0001F5FF"  # symbols & pictographs
            u"\U0001F680-\U0001F6FF"  # transport & map
            u"\U0001F1E0-\U0001F1FF"  # flags
            u"\U00002702-\U000027B0"
            u"\U000024C2-\U0001F251"
            "]+", flags=re.UNICODE
        )
        self.whitespace_pattern = re.compile(r'\s+')
        self.punctuation_pattern = re.compile(r'[^\w\s\u0900-\u097F\u0C80-\u0CFF\u0B80-\u0BFF]')
    
    def normalize_text(self, text: str) -> str:
        """
        Normalize text for NLP processing.
        Preserves Indian scripts while cleaning noise.
        """
        if not text:
            return ""
        
        # Unicode normalization
        text = unicodedata.normalize('NFC', text)
        
        # Remove URLs
        text = self.url_pattern.sub(' [URL] ', text)
        
        # Replace mentions with placeholder
        text = self.mention_pattern.sub(' [USER] ', text)
        
        # Extract hashtag text
        text = self.hashtag_pattern.sub(r'\1', text)
        
        # Keep emojis as sentiment signals
        # (optionally remove: text = self.emoji_pattern.sub('', text))
        
        # Normalize whitespace
        text = self.whitespace_pattern.sub(' ', text)
        
        # Lowercase Latin characters only (preserve Indic case)
        result = []
        for char in text:
            if ord(char) < 128:  # ASCII
                result.append(char.lower())
            else:
                result.append(char)
        text = ''.join(result)
        
        return text.strip()
    
    def detect_language(self, text: str) -> str:
        """
        Detect language(s) in text.
        Returns language code like 'hi', 'en', 'hi+en' for code-mixed.
        """
        if not text:
            return "en"
        
        # Count characters by script
        script_counts = {script: 0 for script in self.SCRIPT_RANGES}
        
        for char in text:
            code_point = ord(char)
            for script, (start, end) in self.SCRIPT_RANGES.items():
                if start <= code_point <= end:
                    script_counts[script] += 1
                    break
        
        total_chars = sum(script_counts.values())
        if total_chars == 0:
            return "en"
        
        # Calculate proportions
        latin_ratio = script_counts['latin'] / total_chars
        devanagari_ratio = script_counts['devanagari'] / total_chars
        kannada_ratio = script_counts['kannada'] / total_chars
        tamil_ratio = script_counts['tamil'] / total_chars
        
        # Check for code-mixing
        languages = []
        
        if devanagari_ratio > 0.1:
            languages.append('hi')
        if kannada_ratio > 0.1:
            languages.append('kn')
        if tamil_ratio > 0.1:
            languages.append('ta')
        
        # Check for Hindi words written in Latin script (Hinglish)
        if latin_ratio > 0.3:
            words = text.lower().split()
            hindi_word_count = sum(1 for w in words if w in self.HINDI_LATIN_WORDS)
            if hindi_word_count > len(words) * 0.2:
                if 'hi' not in languages:
                    languages.append('hi')
            if latin_ratio > 0.5:
                languages.append('en')
        
        if not languages:
            # Fallback to langdetect if available
            if LANGDETECT_AVAILABLE:
                try:
                    detected = detect(text)
                    lang_map = {'hi': 'hi', 'en': 'en', 'kn': 'kn', 'ta': 'ta'}
                    return lang_map.get(detected, 'en')
                except:
                    return 'en'
            return 'en'
        
        return '+'.join(sorted(languages))
    
    def extract_aspects_spans(self, text: str) -> List[Dict]:
        """
        Rule-based aspect span extraction for bootstrapping.
        Returns candidate spans with their positions.
        """
        aspects = []
        text_lower = text.lower()
        
        # Aspect keywords and patterns
        aspect_patterns = {
            'ramp_deployment': [
                r'ramp\s*(not|nahi|nahin)?\s*(deploy|down|up|work)',
                r'wheelchair\s*(access|ramp|entry)',
                r'(no|nahi|nahin)\s*ramp',
            ],
            'driver_attitude': [
                r'driver\s*(was|is)?\s*(rude|polite|helpful|bad|good|angry)',
                r'conductor\s*(was|is)?\s*(rude|polite|helpful)',
                r'(rude|polite|helpful)\s*(driver|conductor)',
            ],
            'announcement': [
                r'(no|nahi)?\s*announcement',
                r'(audio|speaker)\s*(not|nahi)?\s*(work|clear)',
                r'(can\'t|cannot)\s*hear',
            ],
            'crowding': [
                r'(very|too|bahut|bohot)?\s*(crowd|crowded|packed|rush)',
                r'no\s*(seat|place|room)',
                r'standing\s*(only|crowd)',
            ],
            'accessibility': [
                r'(not|nahi)?\s*(accessible|access)',
                r'(disable|disabled|blind|deaf)',
                r'wheelchair',
            ],
            'punctuality': [
                r'(late|delay|delayed|waiting)',
                r'(always|bahut)\s*(late|delay)',
                r'(30|40|50|60)\s*(min|minute)',
            ],
            'safety': [
                r'(unsafe|dangerous|accident|brake)',
                r'(rash|fast)\s*driving',
                r'(almost|nearly)\s*(hit|accident)',
            ],
        }
        
        for aspect_type, patterns in aspect_patterns.items():
            for pattern in patterns:
                for match in re.finditer(pattern, text_lower):
                    aspects.append({
                        'span': match.group(),
                        'start_idx': match.start(),
                        'end_idx': match.end(),
                        'aspect_type': aspect_type,
                    })
        
        return aspects
    
    def detect_negation(self, text: str, span_start: int, span_end: int) -> bool:
        """
        Check if a span is negated by nearby negation words.
        """
        # Look for negation in the 5 words before the span
        text_before = text[:span_start].lower()
        words_before = text_before.split()[-5:]
        
        for word in words_before:
            if word in self.NEGATION_WORDS:
                return True
        
        return False
    
    def preprocess_for_model(self, text: str) -> Dict:
        """
        Full preprocessing pipeline for model input.
        
        Returns:
            Dict with normalized text, detected language, and candidate aspects
        """
        # Normalize
        normalized = self.normalize_text(text)
        
        # Detect language
        language = self.detect_language(text)
        
        # Extract candidate aspect spans
        candidate_aspects = self.extract_aspects_spans(normalized)
        
        # Add negation detection
        for aspect in candidate_aspects:
            aspect['is_negated'] = self.detect_negation(
                normalized, 
                aspect['start_idx'], 
                aspect['end_idx']
            )
        
        return {
            'original_text': text,
            'normalized_text': normalized,
            'language': language,
            'candidate_aspects': candidate_aspects,
            'has_transit_terms': any(term in normalized.lower() for term in self.TRANSIT_TERMS),
        }


# Singleton instance
preprocessor = TextPreprocessor()
