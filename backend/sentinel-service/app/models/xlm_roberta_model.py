"""
XLM-RoBERTa Model with Language Adapters
Multi-task model for aspect extraction and sentiment classification
"""

import torch
import torch.nn as nn
from typing import Dict, List, Optional, Tuple
import logging
import numpy as np

logger = logging.getLogger(__name__)

# Try to import transformers, fallback to mock if not available
try:
    from transformers import XLMRobertaModel, XLMRobertaTokenizer, XLMRobertaConfig
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    logger.warning("transformers not installed, using mock model")


class LanguageAdapter(nn.Module):
    """
    Language-specific adapter layer for low-resource language support.
    Implements bottleneck adapter architecture.
    """
    
    def __init__(self, hidden_size: int = 768, adapter_size: int = 64, dropout: float = 0.1):
        super().__init__()
        self.down_project = nn.Linear(hidden_size, adapter_size)
        self.up_project = nn.Linear(adapter_size, hidden_size)
        self.activation = nn.GELU()
        self.dropout = nn.Dropout(dropout)
        self.layer_norm = nn.LayerNorm(hidden_size)
    
    def forward(self, hidden_states: torch.Tensor) -> torch.Tensor:
        residual = hidden_states
        x = self.down_project(hidden_states)
        x = self.activation(x)
        x = self.dropout(x)
        x = self.up_project(x)
        x = self.dropout(x)
        return self.layer_norm(residual + x)


class AspectExtractionHead(nn.Module):
    """
    BIO tagging head for aspect span extraction.
    Outputs B-ASP, I-ASP, O tags for each token.
    """
    
    def __init__(self, hidden_size: int = 768, num_aspect_types: int = 11, dropout: float = 0.1):
        super().__init__()
        # BIO tags: O, B-type, I-type for each aspect type
        self.num_labels = 1 + 2 * num_aspect_types  # O + B/I for each type
        self.dropout = nn.Dropout(dropout)
        self.classifier = nn.Linear(hidden_size, self.num_labels)
        self.crf = None  # Optional: Add CRF layer for better sequence labeling
    
    def forward(self, hidden_states: torch.Tensor, attention_mask: torch.Tensor = None) -> torch.Tensor:
        hidden_states = self.dropout(hidden_states)
        logits = self.classifier(hidden_states)
        return logits


class SentimentClassificationHead(nn.Module):
    """
    Multi-task sentiment head for polarity and intensity classification.
    """
    
    def __init__(self, hidden_size: int = 768, num_polarities: int = 3, num_intensities: int = 3, dropout: float = 0.1):
        super().__init__()
        self.dropout = nn.Dropout(dropout)
        self.polarity_classifier = nn.Linear(hidden_size, num_polarities)
        self.intensity_classifier = nn.Linear(hidden_size, num_intensities)
    
    def forward(self, hidden_states: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        # Use [CLS] token representation
        cls_output = hidden_states[:, 0, :]
        cls_output = self.dropout(cls_output)
        
        polarity_logits = self.polarity_classifier(cls_output)
        intensity_logits = self.intensity_classifier(cls_output)
        
        return polarity_logits, intensity_logits


class SeverityClassificationHead(nn.Module):
    """
    Binary/multi-class severity classifier for safety-critical messages.
    """
    
    def __init__(self, hidden_size: int = 768, num_classes: int = 3, dropout: float = 0.1):
        super().__init__()
        self.dropout = nn.Dropout(dropout)
        self.classifier = nn.Sequential(
            nn.Linear(hidden_size, hidden_size // 2),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_size // 2, num_classes)
        )
    
    def forward(self, hidden_states: torch.Tensor) -> torch.Tensor:
        cls_output = hidden_states[:, 0, :]
        return self.classifier(cls_output)


class SentinelXLMRobertaModel(nn.Module):
    """
    Complete Sentinel AI Model based on XLM-RoBERTa.
    
    Features:
    - XLM-RoBERTa base encoder for multilingual support
    - Language-specific adapters (hi, kn, ta, en)
    - Aspect extraction head (BIO tagging)
    - Sentiment classification head (polarity + intensity)
    - Severity classification head
    - Monte Carlo dropout for uncertainty estimation
    """
    
    def __init__(
        self,
        model_name: str = "xlm-roberta-base",
        num_aspect_types: int = 11,
        num_polarities: int = 3,
        num_intensities: int = 3,
        num_severity_classes: int = 3,
        adapter_languages: List[str] = None,
        use_adapters: bool = True,
        dropout: float = 0.1,
        adapter_size: int = 64
    ):
        super().__init__()
        
        self.model_name = model_name
        self.adapter_languages = adapter_languages or ["hi", "en", "kn", "ta"]
        self.use_adapters = use_adapters
        
        # Load base encoder
        if TRANSFORMERS_AVAILABLE:
            self.config = XLMRobertaConfig.from_pretrained(model_name)
            self.encoder = XLMRobertaModel.from_pretrained(model_name)
            self.hidden_size = self.config.hidden_size
        else:
            self.hidden_size = 768
            self.encoder = None
            logger.warning("Using mock encoder (transformers not available)")
        
        # Language adapters
        if use_adapters:
            self.adapters = nn.ModuleDict({
                lang: LanguageAdapter(self.hidden_size, adapter_size, dropout)
                for lang in self.adapter_languages
            })
        
        # Task-specific heads
        self.aspect_head = AspectExtractionHead(self.hidden_size, num_aspect_types, dropout)
        self.sentiment_head = SentimentClassificationHead(self.hidden_size, num_polarities, num_intensities, dropout)
        self.severity_head = SeverityClassificationHead(self.hidden_size, num_severity_classes, dropout)
        
        # Temperature scaling for calibration
        self.temperature = nn.Parameter(torch.ones(1))
    
    def forward(
        self,
        input_ids: torch.Tensor,
        attention_mask: torch.Tensor,
        language: str = "en",
        mc_dropout: bool = False
    ) -> Dict[str, torch.Tensor]:
        """
        Forward pass with optional Monte Carlo dropout for uncertainty.
        
        Args:
            input_ids: Tokenized input
            attention_mask: Attention mask
            language: Language code for adapter selection
            mc_dropout: Enable MC dropout for uncertainty estimation
        
        Returns:
            Dictionary with logits for all heads
        """
        if mc_dropout:
            self.train()  # Enable dropout
        
        # Encode input
        if self.encoder is not None:
            outputs = self.encoder(
                input_ids=input_ids,
                attention_mask=attention_mask
            )
            hidden_states = outputs.last_hidden_state
        else:
            # Mock encoding for development
            batch_size, seq_len = input_ids.shape
            hidden_states = torch.randn(batch_size, seq_len, self.hidden_size)
        
        # Apply language adapter
        if self.use_adapters and language in self.adapters:
            hidden_states = self.adapters[language](hidden_states)
        
        # Get predictions from all heads
        aspect_logits = self.aspect_head(hidden_states, attention_mask)
        polarity_logits, intensity_logits = self.sentiment_head(hidden_states)
        severity_logits = self.severity_head(hidden_states)
        
        # Apply temperature scaling
        aspect_logits = aspect_logits / self.temperature
        polarity_logits = polarity_logits / self.temperature
        intensity_logits = intensity_logits / self.temperature
        severity_logits = severity_logits / self.temperature
        
        return {
            "aspect_logits": aspect_logits,
            "polarity_logits": polarity_logits,
            "intensity_logits": intensity_logits,
            "severity_logits": severity_logits,
            "hidden_states": hidden_states
        }
    
    def predict_with_uncertainty(
        self,
        input_ids: torch.Tensor,
        attention_mask: torch.Tensor,
        language: str = "en",
        num_samples: int = 5
    ) -> Dict[str, torch.Tensor]:
        """
        Predict with Monte Carlo dropout for uncertainty estimation.
        
        Args:
            input_ids: Tokenized input
            attention_mask: Attention mask
            language: Language code
            num_samples: Number of forward passes for MC dropout
        
        Returns:
            Mean predictions and uncertainty scores
        """
        all_outputs = []
        
        for _ in range(num_samples):
            outputs = self.forward(input_ids, attention_mask, language, mc_dropout=True)
            all_outputs.append(outputs)
        
        # Compute mean and variance
        mean_outputs = {}
        uncertainty = {}
        
        for key in all_outputs[0].keys():
            if key == "hidden_states":
                continue
            stacked = torch.stack([o[key] for o in all_outputs])
            mean_outputs[key] = stacked.mean(dim=0)
            uncertainty[key] = stacked.var(dim=0).mean().item()
        
        mean_outputs["uncertainty"] = uncertainty
        return mean_outputs
    
    def save_pretrained(self, save_path: str):
        """Save model weights and config"""
        torch.save({
            "model_state_dict": self.state_dict(),
            "model_name": self.model_name,
            "adapter_languages": self.adapter_languages,
            "use_adapters": self.use_adapters,
            "temperature": self.temperature.item()
        }, f"{save_path}/sentinel_model.pt")
        logger.info(f"Model saved to {save_path}")
    
    @classmethod
    def load_pretrained(cls, load_path: str, device: str = "cpu"):
        """Load model from checkpoint"""
        checkpoint = torch.load(f"{load_path}/sentinel_model.pt", map_location=device)
        
        model = cls(
            model_name=checkpoint["model_name"],
            adapter_languages=checkpoint["adapter_languages"],
            use_adapters=checkpoint["use_adapters"]
        )
        model.load_state_dict(checkpoint["model_state_dict"])
        model.temperature = nn.Parameter(torch.tensor([checkpoint["temperature"]]))
        
        logger.info(f"Model loaded from {load_path}")
        return model


class MockSentinelModel:
    """Mock model for development without GPU/transformers"""
    
    def __init__(self):
        self.aspect_types = [
            "ramp_deployment", "driver_attitude", "announcement",
            "crowding", "accessibility", "safety", "punctuality",
            "cleanliness", "fare", "route", "other"
        ]
        self.polarities = ["positive", "neutral", "negative"]
        self.intensities = ["mild", "moderate", "severe"]
        self.severities = ["low", "medium", "high"]
    
    def predict(self, text: str, language: str = "en") -> Dict:
        """Generate mock predictions based on keyword matching"""
        text_lower = text.lower()
        
        # Keyword-based aspect detection
        aspects = []
        aspect_keywords = {
            "ramp_deployment": ["ramp", "wheelchair", "deploy", "accessible"],
            "driver_attitude": ["driver", "rude", "polite", "behavior", "attitude", "helpful"],
            "announcement": ["announcement", "announce", "audio", "speaker"],
            "crowding": ["crowd", "crowded", "packed", "empty", "full"],
            "accessibility": ["disable", "accessibility", "blind", "deaf"],
            "safety": ["safe", "unsafe", "danger", "accident", "brake"],
            "punctuality": ["late", "delay", "wait", "time", "punctual", "early"],
            "cleanliness": ["dirty", "clean", "smell", "garbage"],
        }
        
        for aspect_type, keywords in aspect_keywords.items():
            for kw in keywords:
                if kw in text_lower:
                    aspects.append({
                        "type": aspect_type,
                        "keyword": kw
                    })
                    break
        
        # Sentiment detection based on keywords
        negative_words = ["bad", "worst", "terrible", "rude", "late", "dirty", "unsafe", "not", "never", "no", "hate"]
        positive_words = ["good", "great", "excellent", "nice", "helpful", "clean", "safe", "thank", "love"]
        
        neg_count = sum(1 for w in negative_words if w in text_lower)
        pos_count = sum(1 for w in positive_words if w in text_lower)
        
        if neg_count > pos_count:
            polarity = "negative"
            intensity = "severe" if neg_count > 2 else "moderate"
        elif pos_count > neg_count:
            polarity = "positive"
            intensity = "mild"
        else:
            polarity = "neutral"
            intensity = "mild"
        
        # Severity based on safety keywords
        safety_keywords = ["accident", "brake", "danger", "unsafe", "emergency", "hurt", "injured"]
        severity = "high" if any(kw in text_lower for kw in safety_keywords) else (
            "medium" if polarity == "negative" else "low"
        )
        
        # Confidence based on keyword matches
        confidence = min(0.95, 0.6 + 0.1 * (len(aspects) + neg_count + pos_count))
        
        return {
            "aspects": aspects,
            "polarity": polarity,
            "intensity": intensity,
            "severity": severity,
            "confidence": confidence
        }


# Factory function to get appropriate model
def get_sentinel_model(use_mock: bool = False):
    """Get Sentinel model (real or mock based on availability)"""
    if use_mock or not TRANSFORMERS_AVAILABLE:
        logger.info("Using MockSentinelModel")
        return MockSentinelModel()
    
    logger.info("Loading SentinelXLMRobertaModel")
    return SentinelXLMRobertaModel()
