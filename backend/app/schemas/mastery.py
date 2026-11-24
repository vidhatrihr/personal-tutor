from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class MasteryOut(BaseModel):
    concept_id: int
    concept_slug: Optional[str] = None
    concept_name: Optional[str] = None
    score: float
    attempts: int
    correct: int
    classification: str
    next_review_at: Optional[datetime] = None

    model_config = {"from_attributes": True}