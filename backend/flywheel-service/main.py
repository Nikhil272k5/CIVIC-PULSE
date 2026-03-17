from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List
import uuid
import random

app = FastAPI(title="Behavioral Flywheel Service")

from app.routers import credit_score
app.include_router(credit_score.router)

class DriverScore(BaseModel):
    driver_id: str
    name: str
    empathy_score: int
    rank: int
    badges: List[str]

@app.post("/flywheel/qr/validate")
async def validate_qr(qr_code: str):
    """
    Validates a passenger QR code scan confirming a 'Good Deed'
    """
    # In prod, this checks DB for valid generated QR
    if "valid" in qr_code:
        return {"status": "success", "points_awarded": 50, "driver_id": "D-1024"}
    else:
        raise HTTPException(status_code=400, detail="Invalid or Expired QR")

@app.get("/flywheel/leaderboard", response_model=List[DriverScore])
async def get_leaderboard():
    """
    Returns top drivers for the digital leaderboard.
    """
    names = ["Ramesh K", "Suresh P", "Abdul M", "John D", "Lakshmi N"]
    leaderboard = []
    
    for i, name in enumerate(names):
        leaderboard.append(DriverScore(
            driver_id=f"D-100{i}",
            name=name,
            empathy_score=random.randint(800, 1000) - (i * 50),
            rank=i+1,
            badges=["Safe Driver", "Empathy Star"] if i == 0 else ["Safe Driver"]
        ))
    return leaderboard

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8004)
