from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from textblob import TextBlob
import random

app = FastAPI(title="Feedback Service")

class AccessibleReview(BaseModel):
    driver_id: str
    trip_id: str
    rating: int # 1-5
    disability_type: str
    checklist_ramp_deployed: bool
    checklist_announcements: bool
    text_feedback: Optional[str] = None
    voice_note_ref: Optional[str] = None
    
class ReviewResponse(BaseModel):
    review_id: str
    status: str # pending, verified, flagged
    sentiment_score: float

@app.post("/feedback/accessible", response_model=ReviewResponse)
def submit_feedback(review: AccessibleReview):
    # Sentiment Analysis
    sentiment = 0.0
    if review.text_feedback:
        blob = TextBlob(review.text_feedback)
        sentiment = blob.sentiment.polarity
    
    # Auto-Moderation Logic
    status = "verified"
    if sentiment < -0.5:
        status = "flagged_urgent" # Too negative
    elif not review.checklist_ramp_deployed and review.disability_type == "mobility":
        status = "flagged_compliance" # Critical failure
        
    return {
        "review_id": f"rev_{random.randint(1000,9999)}",
        "status": status,
        "sentiment_score": sentiment
    }

@app.get("/admin/feedback/flags")
def get_flagged_reviews():
    return [
        {"id": "rev_123", "driver_id": "driver5", "issue": "Ramp not deployed", "severity": "high"},
        {"id": "rev_456", "driver_id": "driver2", "issue": "Rude behavior", "severity": "medium"}
    ]
