from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

TeachingApproach = Literal[
    "worked_example",
    "socratic_questioning",
    "concrete_to_abstract",
    "scaffolding",
    "retrieval_practice",
    "metacognition",
    "visual_explanation",
    "practical_activity",
    "verbal_explanation",
]
EvidenceType = Literal[
    "answer_accuracy",
    "hint_usage",
    "independent_completion",
    "student_feedback",
    "activity_completion",
    "explanation_quality",
]


class ProfileUpdate(BaseModel):
    preferred_language: str = Field(default="en", min_length=1, max_length=10)
    grade_level: str | None = Field(default=None, max_length=50)
    age_band: str | None = Field(default=None, max_length=20)
    curriculum_board: str | None = Field(default=None, max_length=100)
    interests: list[str] = Field(default_factory=list)
    learning_goals: list[str] = Field(default_factory=list)
    accessibility_preferences: dict[str, Any] = Field(default_factory=dict)


class ProfileOut(BaseModel):
    username: str
    preferred_language: str
    grade_level: str | None
    age_band: str | None
    curriculum_board: str | None
    interests: list[str]
    learning_goals: list[str]
    accessibility_preferences: dict[str, Any]


class LearningObservationOut(BaseModel):
    id: int
    course_id: int | None
    concept_id: int | None
    session_id: int | None
    teaching_approach: TeachingApproach
    evidence_type: EvidenceType
    outcome_score: float | None
    hints_used: int
    independent_success: bool
    helpfulness_feedback: str | None
    observation_metadata: dict[str, Any] | None
    created_at: datetime

    model_config = {"from_attributes": True}


class LearningObservationSummary(BaseModel):
    observation_count: int
    independent_success_count: int
    average_hints_used: float
    teaching_approaches_that_helped: list[TeachingApproach]


class LearningObservationsOut(BaseModel):
    observations: list[LearningObservationOut]
    summary: LearningObservationSummary
