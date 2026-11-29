from datetime import datetime

from pydantic import BaseModel


class MasteryOut(BaseModel):
    concept_id: int
    concept_slug: str | None = None
    concept_name: str | None = None
    score: float
    attempts: int
    correct: int
    classification: str
    next_review_at: datetime | None = None

    model_config = {"from_attributes": True}
