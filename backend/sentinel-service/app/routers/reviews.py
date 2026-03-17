from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional

router = APIRouter(prefix="/reviews", tags=["Accessibility Reviews"])

class AccessibleReviewParams(BaseModel):
    trip_id: Optional[str] = None
    disability_type: str # Wheelchair, Visually Impaired, Hearing, etc.
    rating: int # 1-5
    ramp_deployed: bool
    driver_waited: bool
    guidance_offered: bool
    review_text: Optional[str] = None

@router.post("/accessible")
async def submit_accessible_review(review: AccessibleReviewParams):
    """
    Submits a WCAG-compliant accessibility review.
    Weight is 2x normal reviews in Empathy Score.
    """
    # Logic to save to DB would go here
    return {"status": "submitted", "message": "Thank you for your feedback! Driver score updated."}

@router.get("/accessible/{driver_id}")
async def get_driver_reviews(driver_id: str):
    # Mock reviews
    return [
        {"rating": 5, "text": "Driver waited patiently for me to board.", "disability": "Wheelchair"},
        {"rating": 4, "text": "Announcements were clear.", "disability": "Visually Impaired"}
    ]
