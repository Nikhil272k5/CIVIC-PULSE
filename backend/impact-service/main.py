from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Dict
import random

app = FastAPI(title="Impact Correlator Service")

class ROIMetrics(BaseModel):
    buses_deployed: int
    accidents_prevented: int
    sentiment_lift: float # % Increase
    friction_cost_saved: float # In Rupees or USD
    roi_multiple: float # e.g. 5x

@app.get("/impact/roi", response_model=ROIMetrics)
async def get_roi_metrics():
    """
    Calculates dynamic ROI based on 'Friction Cost Model'
    Formula: (AccidentCostAvoided + BrandEquityGained) / PlatformCost
    """
    # Mock Simulation of 1 month data
    accidents_prevented = 14
    avg_accident_cost = 500000 # INR
    
    total_savings = accidents_prevented * avg_accident_cost
    platform_cost = 1500000 # Implementation cost
    
    roi = total_savings / platform_cost
    
    return ROIMetrics(
        buses_deployed=50,
        accidents_prevented=accidents_prevented,
        sentiment_lift=23.5,
        friction_cost_saved=total_savings,
        roi_multiple=round(roi, 2)
    )

@app.get("/health")
def health():
    return {"status": "ok"}
    
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)
