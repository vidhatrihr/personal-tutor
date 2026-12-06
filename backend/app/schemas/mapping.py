from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class CoordinateInput(BaseModel):
    lat: float = Field(ge=-90.0, le=90.0)
    lng: float = Field(ge=-180.0, le=180.0)


class MapActivityOut(BaseModel):
    id: str
    title: str
    competency: str
    grade_level: str
    map_asset: str
    activity_type: Literal["find_region", "find_location"]
    learning_objective: str
    instructions: str
    target_location: dict[str, Any]
    hints: list[str]
    feedback: dict[str, str]
    difficulty: str


class MapActivitiesResponse(BaseModel):
    activities: list[MapActivityOut]
    attribution: dict[str, str]


class MapAttemptCreate(BaseModel):
    activity_id: str = Field(min_length=1, max_length=100)
    selected_region: str | None = Field(default=None, max_length=200)
    selected_coordinate: CoordinateInput | None = None
    hints_used: int = Field(default=0, ge=0, le=10)
    completed: bool | None = None


class MapAttemptOut(BaseModel):
    id: int
    user_id: int
    activity_type: str
    activity_key: str
    selected_region: str | None = None
    selected_coordinate: dict[str, float] | None = None
    hints_used: int
    is_correct: bool
    completed: bool
    score: float
    distance_km: float | None = None
    feedback: str
    created_at: datetime


class MapCompetencyProgressOut(BaseModel):
    total_activities: int
    completed_activities: int
    total_attempts: int
    correct_attempts: int
    completed_activity_ids: list[str]
    competencies: dict[str, dict[str, int]]
