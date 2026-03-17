"""
Telemetry Simulator for Sentinel AI
Generates synthetic code-mixed messages for testing
"""

import asyncio
import aiohttp
import random
import argparse
import json
from datetime import datetime, timedelta
import uuid
import sys

# BMTC Routes
ROUTES = [
    {"id": "500A", "name": "Majestic - Electronic City"},
    {"id": "335E", "name": "Kempegowda - Whitefield"},
    {"id": "401K", "name": "Yeshwanthpur - Silk Board"},
    {"id": "201D", "name": "Shivajinagar - Banashankari"},
    {"id": "600C", "name": "Majestic - Yelahanka"},
    {"id": "MBS-1", "name": "Metro Feeder - Purple Line"},
    {"id": "365", "name": "Kempegowda - KR Puram"},
    {"id": "500N", "name": "Majestic - Hosur Road"},
]

# Bus stops with coordinates
STOPS = [
    {"name": "Majestic", "lat": 12.9767, "lng": 77.5713},
    {"name": "Silk Board", "lat": 12.9177, "lng": 77.6227},
    {"name": "Whitefield", "lat": 12.9698, "lng": 77.7499},
    {"name": "Electronic City", "lat": 12.8456, "lng": 77.6603},
    {"name": "BTM Layout", "lat": 12.9166, "lng": 77.6101},
    {"name": "KR Puram", "lat": 13.0012, "lng": 77.6966},
    {"name": "Yeshwanthpur", "lat": 13.0294, "lng": 77.5410},
    {"name": "Banashankari", "lat": 12.9177, "lng": 77.5733},
    {"name": "Jayanagar", "lat": 12.9318, "lng": 77.5839},
    {"name": "HSR Layout", "lat": 12.9163, "lng": 77.6347},
    {"name": "Indiranagar", "lat": 12.9783, "lng": 77.6408},
    {"name": "Hebbal", "lat": 13.0358, "lng": 77.5970},
]

# Message templates (code-mixed Hindi-English)
NEGATIVE_TEMPLATES = [
    # Ramp issues (high severity)
    ("Wheelchair ramp deploy nahi hua bus {route} par", "ramp_deployment", "high"),
    ("Ramp broken hai, wheelchair user ko entry nahi mili", "ramp_deployment", "high"),
    ("Driver ne ramp use karne se mana kar diya", "ramp_deployment", "high"),
    
    # Driver attitude (medium-high severity)
    ("Bus driver bahut rude tha, shouting at passengers", "driver_attitude", "high"),
    ("Conductor ne help nahi ki elderly passenger ko", "driver_attitude", "medium"),
    ("Driver ignored my request to stop at {stop}", "driver_attitude", "medium"),
    
    # Safety issues (high severity)
    ("Bus rash driving kar raha tha near {stop}, almost accident", "safety", "high"),
    ("Driver phone pe tha while driving, very unsafe", "safety", "high"),
    ("Emergency exit blocked with luggage on bus {route}", "safety", "high"),
    
    # Crowding (medium severity)
    ("Bus {route} bahut crowded thi, standing room bhi nahi", "crowding", "medium"),
    ("Overcrowded bus, bahut uncomfortable journey", "crowding", "medium"),
    
    # Punctuality (low-medium severity)
    ("Bus 40 minutes late aayi at {stop}", "punctuality", "medium"),
    ("Waiting for 1 hour, bus {route} nahi aayi", "punctuality", "medium"),
    ("Service frequency bahut kam hai on route {route}", "punctuality", "low"),
    
    # Accessibility (high severity)
    ("Blind passenger ko koi help nahi mili", "accessibility", "high"),
    ("Deaf passenger ke liye no sign language support", "accessibility", "high"),
    ("Senior citizen seat nahi mili, all occupied by youngsters", "accessibility", "medium"),
    
    # Announcements (low severity)
    ("No announcement at stops, missed my destination", "announcement", "medium"),
    ("Audio system not working in bus {route}", "announcement", "low"),
    
    # Cleanliness (low severity)
    ("Bus mein smell bahut kharab thi", "cleanliness", "low"),
    ("Seats dirty thi bus {route} mein", "cleanliness", "low"),
]

POSITIVE_TEMPLATES = [
    ("Bahut helpful driver on {route}, helped with wheelchair", "driver_attitude", "low"),
    ("Ramp properly deployed, thank you BMTC!", "ramp_deployment", "low"),
    ("Bus on time aayi, excellent service", "punctuality", "low"),
    ("Driver very polite and helpful today", "driver_attitude", "low"),
    ("Clean bus, comfortable journey on {route}", "cleanliness", "low"),
    ("Good announcement system, clear audio", "announcement", "low"),
    ("Wheelchair accessible bus on route {route}", "accessibility", "low"),
]


class TelemetrySimulator:
    """Simulates telemetry messages for Sentinel AI testing"""
    
    def __init__(self, base_url: str = "http://localhost:8001"):
        self.base_url = base_url
        self.messages_sent = 0
        self.alerts_triggered = 0
    
    def generate_message(self, force_negative: bool = False, force_severity: str = None) -> dict:
        """Generate a random synthetic message"""
        # 70% negative for testing alert detection
        is_negative = force_negative or random.random() < 0.7
        
        if is_negative:
            template, aspect, severity = random.choice(NEGATIVE_TEMPLATES)
        else:
            template, aspect, severity = random.choice(POSITIVE_TEMPLATES)
        
        if force_severity:
            severity = force_severity
        
        route = random.choice(ROUTES)
        stop = random.choice(STOPS)
        
        # Format template
        text = template.format(
            route=route["id"],
            stop=stop["name"]
        )
        
        # Add some variation
        if random.random() < 0.3:
            text = text + " @BMTC"
        if random.random() < 0.2:
            text = text + " #BMTCFeedback"
        
        # Generate coordinates with small random offset
        lat = stop["lat"] + random.uniform(-0.01, 0.01)
        lng = stop["lng"] + random.uniform(-0.01, 0.01)
        
        return {
            "text": text,
            "source": random.choice(["twitter", "grievance", "feedback", "api"]),
            "vehicle_id": f"KA-01-F-{random.randint(1000, 9999)}",
            "route_id": route["id"],
            "lat": lat,
            "lng": lng,
            "timestamp": datetime.utcnow().isoformat(),
            "language_hint": random.choice(["hi+en", "en", None])
        }
    
    async def send_message(self, session: aiohttp.ClientSession, message: dict) -> dict:
        """Send a message to the ingest endpoint"""
        try:
            async with session.post(
                f"{self.base_url}/sentinel/ingest",
                json=message,
                timeout=aiohttp.ClientTimeout(total=10)
            ) as response:
                if response.status == 200:
                    result = await response.json()
                    self.messages_sent += 1
                    return result
                else:
                    print(f"Error: {response.status} - {await response.text()}")
                    return None
        except Exception as e:
            print(f"Request failed: {e}")
            return None
    
    async def run_continuous(self, rate_per_minute: int = 10, duration_minutes: int = 5):
        """Run continuous simulation at specified rate"""
        print(f"Starting simulation: {rate_per_minute} messages/min for {duration_minutes} minutes")
        
        delay = 60.0 / rate_per_minute
        end_time = datetime.now() + timedelta(minutes=duration_minutes)
        
        async with aiohttp.ClientSession() as session:
            while datetime.now() < end_time:
                message = self.generate_message()
                result = await self.send_message(session, message)
                
                if result:
                    print(f"[{self.messages_sent}] Sent: {message['text'][:50]}... -> {result.get('message_id', 'N/A')}")
                
                await asyncio.sleep(delay)
        
        print(f"\nSimulation complete. Sent {self.messages_sent} messages.")
    
    async def run_spike(self, count: int = 50, severity: str = "high", delay_ms: int = 100):
        """Simulate a spike of high-severity messages for anomaly detection"""
        print(f"Simulating spike: {count} {severity} severity messages")
        
        # Pick a specific location for the spike
        spike_stop = random.choice(STOPS)
        print(f"Spike location: {spike_stop['name']}")
        
        async with aiohttp.ClientSession() as session:
            for i in range(count):
                message = self.generate_message(force_negative=True, force_severity=severity)
                # Override location to cluster at spike point
                message["lat"] = spike_stop["lat"] + random.uniform(-0.005, 0.005)
                message["lng"] = spike_stop["lng"] + random.uniform(-0.005, 0.005)
                
                result = await self.send_message(session, message)
                
                if result:
                    print(f"[{i+1}/{count}] Spike message sent")
                
                await asyncio.sleep(delay_ms / 1000.0)
        
        print(f"\nSpike simulation complete at {spike_stop['name']}")
    
    async def run_batch(self, count: int = 100):
        """Send a batch of messages quickly for load testing"""
        print(f"Sending batch of {count} messages...")
        
        messages = [self.generate_message() for _ in range(count)]
        
        async with aiohttp.ClientSession() as session:
            tasks = [self.send_message(session, msg) for msg in messages]
            results = await asyncio.gather(*tasks)
            
            success = sum(1 for r in results if r is not None)
            print(f"Batch complete: {success}/{count} successful")


def main():
    parser = argparse.ArgumentParser(description="Sentinel AI Telemetry Simulator")
    parser.add_argument("--url", default="http://localhost:8001", help="Sentinel service URL")
    parser.add_argument("--mode", choices=["continuous", "spike", "batch"], default="continuous")
    parser.add_argument("--rate", type=int, default=10, help="Messages per minute (continuous mode)")
    parser.add_argument("--duration", type=int, default=5, help="Duration in minutes (continuous mode)")
    parser.add_argument("--count", type=int, default=50, help="Message count (spike/batch mode)")
    parser.add_argument("--severity", default="high", help="Severity level for spike mode")
    
    args = parser.parse_args()
    
    simulator = TelemetrySimulator(base_url=args.url)
    
    if args.mode == "continuous":
        asyncio.run(simulator.run_continuous(
            rate_per_minute=args.rate,
            duration_minutes=args.duration
        ))
    elif args.mode == "spike":
        asyncio.run(simulator.run_spike(
            count=args.count,
            severity=args.severity
        ))
    elif args.mode == "batch":
        asyncio.run(simulator.run_batch(count=args.count))


if __name__ == "__main__":
    main()
