"""
Heatmap Aggregator for Sentinel AI
Time-decayed empathy heatmap and anomaly detection
"""

import math
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from collections import defaultdict
import statistics

from app.config import settings
from app.services.geo_matching import geo_matcher

logger = logging.getLogger(__name__)


class HeatmapAggregator:
    """
    Aggregator for generating empathy cold-spot heatmaps with time decay.
    Implements EWMA/CUSUM for spatio-temporal anomaly detection.
    """
    
    def __init__(self):
        self.grid_data: Dict[str, Dict] = {}  # Grid cell -> aggregated data
        self.baseline: Dict[str, Dict] = {}   # Grid cell -> baseline stats
        self.ewma_state: Dict[str, float] = {}  # EWMA state per grid
        self.cusum_state: Dict[str, Dict] = {}  # CUSUM state per grid
    
    def _get_grid_cell(self, lat: float, lng: float) -> str:
        """Convert lat/lng to grid cell ID"""
        grid_size = settings.HEATMAP_GRID_SIZE
        grid_lat = int(lat / grid_size) * grid_size
        grid_lng = int(lng / grid_size) * grid_size
        return f"{grid_lat:.3f}_{grid_lng:.3f}"
    
    def _get_grid_center(self, cell_id: str) -> Tuple[float, float]:
        """Get center coordinates of a grid cell"""
        parts = cell_id.split('_')
        lat = float(parts[0]) + settings.HEATMAP_GRID_SIZE / 2
        lng = float(parts[1]) + settings.HEATMAP_GRID_SIZE / 2
        return lat, lng
    
    def add_processed_message(
        self,
        lat: float,
        lng: float,
        sentiment_score: float,  # -1 to 1
        severity: str,
        confidence: float,
        timestamp: datetime = None
    ):
        """
        Add a processed message to the heatmap aggregation.
        
        Args:
            lat, lng: Message coordinates
            sentiment_score: Sentiment from -1 (negative) to 1 (positive)
            severity: Severity level (low, medium, high)
            confidence: Model confidence
            timestamp: Message timestamp
        """
        if lat is None or lng is None:
            return
        
        cell_id = self._get_grid_cell(lat, lng)
        timestamp = timestamp or datetime.utcnow()
        
        if cell_id not in self.grid_data:
            self.grid_data[cell_id] = {
                'messages': [],
                'total_sentiment': 0,
                'count': 0,
                'severity_counts': {'low': 0, 'medium': 0, 'high': 0},
                'last_updated': timestamp
            }
        
        cell = self.grid_data[cell_id]
        cell['messages'].append({
            'sentiment': sentiment_score,
            'severity': severity,
            'confidence': confidence,
            'timestamp': timestamp
        })
        cell['total_sentiment'] += sentiment_score
        cell['count'] += 1
        cell['severity_counts'][severity] = cell['severity_counts'].get(severity, 0) + 1
        cell['last_updated'] = timestamp
        
        # Update EWMA
        self._update_ewma(cell_id, sentiment_score)
        
        # Check for anomalies
        self._check_cusum_anomaly(cell_id, sentiment_score)
    
    def _calculate_time_decay(self, timestamp: datetime, decay_factor: float = None) -> float:
        """
        Calculate exponential time decay weight.
        
        Args:
            timestamp: Message timestamp
            decay_factor: Decay factor (default from settings)
        
        Returns:
            Weight between 0 and 1
        """
        decay_factor = decay_factor or settings.HEATMAP_DECAY_FACTOR
        hours_ago = (datetime.utcnow() - timestamp).total_seconds() / 3600
        return decay_factor ** hours_ago
    
    def _update_ewma(self, cell_id: str, value: float):
        """Update Exponentially Weighted Moving Average"""
        alpha = settings.EWMA_ALPHA
        
        if cell_id not in self.ewma_state:
            self.ewma_state[cell_id] = value
        else:
            self.ewma_state[cell_id] = alpha * value + (1 - alpha) * self.ewma_state[cell_id]
    
    def _check_cusum_anomaly(self, cell_id: str, value: float) -> bool:
        """
        Check for anomaly using CUSUM algorithm.
        
        Returns:
            True if anomaly detected
        """
        if cell_id not in self.cusum_state:
            self.cusum_state[cell_id] = {
                'upper': 0.0,
                'lower': 0.0,
                'mean': value,
                'std': 0.1,
                'count': 1
            }
            return False
        
        state = self.cusum_state[cell_id]
        
        # Update running statistics
        old_mean = state['mean']
        state['count'] += 1
        state['mean'] += (value - old_mean) / state['count']
        
        if state['count'] > 5:
            # Update std
            state['std'] = max(0.1, abs(value - state['mean']) * 0.5 + state['std'] * 0.5)
        
        # CUSUM calculation
        normalized = (value - state['mean']) / state['std']
        k = 0.5  # Slack value
        
        state['upper'] = max(0, state['upper'] + normalized - k)
        state['lower'] = min(0, state['lower'] + normalized + k)
        
        # Check threshold
        threshold = settings.ANOMALY_THRESHOLD_SIGMA
        is_anomaly = state['upper'] > threshold or state['lower'] < -threshold
        
        if is_anomaly:
            logger.warning(f"Anomaly detected in grid {cell_id}: CUSUM upper={state['upper']:.2f}, lower={state['lower']:.2f}")
            # Reset CUSUM after detection
            state['upper'] = 0
            state['lower'] = 0
        
        return is_anomaly
    
    def get_heatmap_data(
        self,
        min_lat: float = 12.8,
        max_lat: float = 13.2,
        min_lng: float = 77.4,
        max_lng: float = 77.8,
        decay_factor: float = None,
        window_hours: int = None
    ) -> List[Dict]:
        """
        Generate heatmap data for a bounding box with time decay.
        
        Args:
            min_lat, max_lat: Latitude bounds
            min_lng, max_lng: Longitude bounds
            decay_factor: Time decay factor
            window_hours: Only include messages within this window
        
        Returns:
            List of heatmap points with intensity and sentiment
        """
        decay_factor = decay_factor or settings.HEATMAP_DECAY_FACTOR
        window_hours = window_hours or settings.HEATMAP_WINDOW_HOURS
        cutoff_time = datetime.utcnow() - timedelta(hours=window_hours)
        
        heatmap_points = []
        
        for cell_id, cell in self.grid_data.items():
            center_lat, center_lng = self._get_grid_center(cell_id)
            
            # Check bounds
            if not (min_lat <= center_lat <= max_lat and min_lng <= center_lng <= max_lng):
                continue
            
            # Filter messages by time window and apply decay
            weighted_sentiment = 0.0
            total_weight = 0.0
            severity_points = 0
            message_count = 0
            
            for msg in cell['messages']:
                msg_time = msg['timestamp']
                if isinstance(msg_time, str):
                    msg_time = datetime.fromisoformat(msg_time.replace('Z', '+00:00'))
                
                if msg_time < cutoff_time:
                    continue
                
                weight = self._calculate_time_decay(msg_time, decay_factor)
                weighted_sentiment += msg['sentiment'] * weight
                total_weight += weight
                message_count += 1
                
                # Add severity weight
                if msg['severity'] == 'high':
                    severity_points += 3 * weight
                elif msg['severity'] == 'medium':
                    severity_points += 2 * weight
                else:
                    severity_points += 1 * weight
            
            if total_weight > 0:
                avg_sentiment = weighted_sentiment / total_weight
                
                # Calculate intensity (0 = good, 1 = bad/hot)
                # Convert sentiment (-1 to 1) to intensity (0 to 1)
                intensity = (1 - avg_sentiment) / 2  # -1 -> 1.0, 1 -> 0.0
                
                # Boost intensity based on severity and volume
                intensity = min(1.0, intensity * (1 + severity_points / total_weight * 0.2))
                
                # Get nearest stop name
                nearest_stop = geo_matcher.find_nearest_stop(center_lat, center_lng)
                stop_name = nearest_stop['stop_name'] if nearest_stop else None
                
                heatmap_points.append({
                    'lat': center_lat,
                    'lng': center_lng,
                    'intensity': round(intensity, 3),
                    'sentiment_score': round(avg_sentiment, 3),
                    'message_count': message_count,
                    'stop_name': stop_name
                })
        
        # Sort by intensity (highest first)
        heatmap_points.sort(key=lambda x: x['intensity'], reverse=True)
        
        return heatmap_points
    
    def get_anomalies(self, min_lat: float = 12.8, max_lat: float = 13.2,
                      min_lng: float = 77.4, max_lng: float = 77.8) -> List[Dict]:
        """
        Get current anomaly alerts from CUSUM detection.
        
        Returns:
            List of grid cells with active anomalies
        """
        anomalies = []
        threshold = settings.ANOMALY_THRESHOLD_SIGMA
        
        for cell_id, state in self.cusum_state.items():
            center_lat, center_lng = self._get_grid_center(cell_id)
            
            # Check bounds
            if not (min_lat <= center_lat <= max_lat and min_lng <= center_lng <= max_lng):
                continue
            
            # Check if anomaly threshold exceeded
            if state['upper'] > threshold * 0.8 or state['lower'] < -threshold * 0.8:
                nearest_stop = geo_matcher.find_nearest_stop(center_lat, center_lng)
                
                anomalies.append({
                    'grid_cell': cell_id,
                    'lat': center_lat,
                    'lng': center_lng,
                    'cusum_upper': round(state['upper'], 3),
                    'cusum_lower': round(state['lower'], 3),
                    'severity': 'high' if abs(state['upper']) > threshold or abs(state['lower']) > threshold else 'medium',
                    'stop_name': nearest_stop['stop_name'] if nearest_stop else None
                })
        
        return anomalies
    
    def reset_grid(self, cell_id: str = None):
        """Reset grid data, optionally for specific cell"""
        if cell_id:
            self.grid_data.pop(cell_id, None)
            self.ewma_state.pop(cell_id, None)
            self.cusum_state.pop(cell_id, None)
        else:
            self.grid_data.clear()
            self.ewma_state.clear()
            self.cusum_state.clear()


# Singleton instance
heatmap_aggregator = HeatmapAggregator()
