from pydantic import BaseModel

class FrictionCostModel:
    def calculate(self, incidents: int, avg_delay_mins: float = 30):
        """
        Formula: Cost = (Alternative Transport) + (Lost Productivity) + (Emotional Distress) + (Brand Damage)
        Reference: Executive Summary Section 3.1
        """
        
        # 1. Alternative Transport Cost (Cab/Auto instead of Bus)
        alt_transport = incidents * 350.0 # INR avg delta
        
        # 2. Lost Productivity (Avg hourly wage assumption)
        # Assuming 300 INR/hr
        lost_productivity = incidents * (avg_delay_mins / 60) * 300.0
        
        # 3. Emotional Distress (Quantified Liability Proxy)
        emotional_distress = incidents * 2000.0 
        
        # 4. Brand Damage (Marketing cost to repair reputation per grievance)
        brand_damage = incidents * 5000.0
        
        total_cost = alt_transport + lost_productivity + emotional_distress + brand_damage
        
        return {
            "total_friction_cost": total_cost,
            "breakdown": {
                "alternative_transport": alt_transport,
                "lost_productivity": lost_productivity,
                "emotional_distress": emotional_distress,
                "brand_damage": brand_damage
            }
        }

friction_engine = FrictionCostModel()
