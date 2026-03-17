"""
Geo-Matching Service for Sentinel AI
Map-match coordinates to BMTC stops and routes using GTFS data
"""

import csv
import math
import logging
from typing import Dict, List, Optional, Tuple
from pathlib import Path
import json

from app.config import settings

logger = logging.getLogger(__name__)


class GeoMatcher:
    """
    Geo-matching service using BMTC GTFS data.
    Matches lat/lng coordinates to nearest bus stops.
    """
    
    def __init__(self):
        self.stops: List[Dict] = []
        self.routes: Dict[str, Dict] = {}
        self._loaded = False
    
    def load_gtfs_data(self):
        """Load BMTC GTFS data from CSV files"""
        if self._loaded:
            return
        
        gtfs_path = Path(settings.BMTC_GTFS_PATH)
        
        # Load stops
        stops_file = gtfs_path / "stops.csv"
        if stops_file.exists():
            try:
                with open(stops_file, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        # Parse POINT geometry
                        geometry = row.get('geometry', '')
                        if 'POINT' in geometry:
                            # Extract coordinates from "POINT (lng lat)"
                            coords = geometry.replace('POINT (', '').replace(')', '').split()
                            if len(coords) == 2:
                                self.stops.append({
                                    'id': row.get('id', ''),
                                    'name': row.get('name', ''),
                                    'lat': float(coords[1]),
                                    'lng': float(coords[0]),
                                    'trip_count': int(row.get('trip_count', 0)),
                                    'route_count': int(row.get('route_count', 0))
                                })
                
                logger.info(f"Loaded {len(self.stops)} BMTC stops")
            except Exception as e:
                logger.error(f"Failed to load stops.csv: {e}")
        else:
            logger.warning(f"Stops file not found: {stops_file}")
            self._load_sample_stops()
        
        self._loaded = True
    
    def _load_sample_stops(self):
        """Load sample stops if GTFS not available"""
        # Sample high-traffic stops in Bangalore
        self.stops = [
            {"id": "mj", "name": "Majestic", "lat": 12.9767, "lng": 77.5713, "trip_count": 5000, "route_count": 200},
            {"id": "kbs", "name": "Kempegowda Bus Station", "lat": 12.9778, "lng": 77.5729, "trip_count": 4500, "route_count": 180},
            {"id": "sb", "name": "Silk Board", "lat": 12.9177, "lng": 77.6227, "trip_count": 3500, "route_count": 120},
            {"id": "wf", "name": "Whitefield", "lat": 12.9698, "lng": 77.7499, "trip_count": 2000, "route_count": 80},
            {"id": "ec", "name": "Electronic City", "lat": 12.8456, "lng": 77.6603, "trip_count": 2500, "route_count": 90},
            {"id": "btm", "name": "BTM Layout", "lat": 12.9166, "lng": 77.6101, "trip_count": 1800, "route_count": 60},
            {"id": "kr", "name": "KR Puram", "lat": 13.0012, "lng": 77.6966, "trip_count": 2200, "route_count": 85},
            {"id": "yw", "name": "Yeshwanthpur", "lat": 13.0294, "lng": 77.5410, "trip_count": 2800, "route_count": 100},
            {"id": "bsk", "name": "Banashankari", "lat": 12.9177, "lng": 77.5733, "trip_count": 2574, "route_count": 132},
            {"id": "jn", "name": "Jayanagar", "lat": 12.9318, "lng": 77.5839, "trip_count": 1500, "route_count": 55},
            {"id": "hsr", "name": "HSR Layout", "lat": 12.9163, "lng": 77.6347, "trip_count": 1200, "route_count": 45},
            {"id": "ind", "name": "Indiranagar", "lat": 12.9783, "lng": 77.6408, "trip_count": 1600, "route_count": 60},
            {"id": "byp", "name": "Bayyappanahalli", "lat": 12.9900, "lng": 77.6545, "trip_count": 695, "route_count": 159},
            {"id": "mrn", "name": "Marathahalli", "lat": 12.9591, "lng": 77.6974, "trip_count": 1800, "route_count": 70},
            {"id": "hbl", "name": "Hebbal", "lat": 13.0358, "lng": 77.5970, "trip_count": 1400, "route_count": 55},
        ]
        logger.info(f"Loaded {len(self.stops)} sample stops")
    
    @staticmethod
    def haversine_distance(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
        """
        Calculate distance between two points using Haversine formula.
        Returns distance in meters.
        """
        R = 6371000  # Earth radius in meters
        
        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        delta_phi = math.radians(lat2 - lat1)
        delta_lambda = math.radians(lng2 - lng1)
        
        a = math.sin(delta_phi / 2) ** 2 + \
            math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        
        return R * c
    
    def find_nearest_stop(
        self,
        lat: float,
        lng: float,
        max_distance: float = None
    ) -> Optional[Dict]:
        """
        Find the nearest BMTC stop to given coordinates.
        
        Args:
            lat: Latitude
            lng: Longitude
            max_distance: Maximum distance in meters (default from settings)
        
        Returns:
            Dict with stop info and distance, or None if no stop within range
        """
        if not self._loaded:
            self.load_gtfs_data()
        
        max_distance = max_distance or settings.MAX_STOP_DISTANCE_METERS
        
        nearest = None
        min_distance = float('inf')
        
        for stop in self.stops:
            distance = self.haversine_distance(lat, lng, stop['lat'], stop['lng'])
            if distance < min_distance:
                min_distance = distance
                nearest = stop
        
        if nearest and min_distance <= max_distance:
            return {
                'stop_id': nearest['id'],
                'stop_name': nearest['name'],
                'stop_lat': nearest['lat'],
                'stop_lng': nearest['lng'],
                'distance_meters': round(min_distance, 2)
            }
        
        return None
    
    def find_stops_in_bbox(
        self,
        min_lat: float,
        max_lat: float,
        min_lng: float,
        max_lng: float
    ) -> List[Dict]:
        """
        Find all stops within a bounding box.
        
        Args:
            min_lat, max_lat: Latitude bounds
            min_lng, max_lng: Longitude bounds
        
        Returns:
            List of stops within the bounding box
        """
        if not self._loaded:
            self.load_gtfs_data()
        
        result = []
        for stop in self.stops:
            if (min_lat <= stop['lat'] <= max_lat and
                min_lng <= stop['lng'] <= max_lng):
                result.append(stop)
        
        return result
    
    def get_stops_by_route(self, route_id: str) -> List[Dict]:
        """Get all stops for a given route (requires route-stop mapping)"""
        # This would require additional GTFS data (stop_times.txt, trips.txt)
        # For now, return empty list
        return []
    
    def map_match_message(
        self,
        lat: Optional[float],
        lng: Optional[float],
        route_id: Optional[str] = None
    ) -> Dict:
        """
        Map-match a message's location to transit context.
        
        Args:
            lat: Message latitude
            lng: Message longitude
            route_id: Optional route ID for context
        
        Returns:
            Dict with matched location info
        """
        result = {
            'place_id': None,
            'stop_id': None,
            'stop_name': None,
            'matched': False
        }
        
        if lat is not None and lng is not None:
            nearest = self.find_nearest_stop(lat, lng)
            if nearest:
                result['stop_id'] = nearest['stop_id']
                result['stop_name'] = nearest['stop_name']
                result['place_id'] = f"bmtc_{nearest['stop_id']}"
                result['distance_meters'] = nearest['distance_meters']
                result['matched'] = True
        
        return result


# Singleton instance
geo_matcher = GeoMatcher()
