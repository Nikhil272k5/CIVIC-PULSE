import time
import random

class DigitalTwinSimulator:
    def run_60_second_simulation(self):
        """
        Simulates 1 month of campaign data in 60 seconds.
        """
        days = 30
        results = []
        
        for day in range(1, days + 1):
            # Synthetic daily stats
            interventions = random.randint(50, 200)
            sentiment_lift = random.uniform(0.1, 0.5) * day # Cumulative
            roi = interventions * 15 # Mock multiplier
            
            results.append({
                "day": day,
                "interventions": interventions,
                "sentiment_lift": round(sentiment_lift, 2),
                "roi_generated": roi
            })
            
        return results

digital_twin = DigitalTwinSimulator()
