from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

ResponseType = Literal["message", "question", "hint", "assessment", "activity", "feedback"]
TeachingApproach = Literal[
    "worked_example",
    "socratic_questioning",
    "concrete_to_abstract",
    "scaffolding",
    "retrieval_practice",
    "metacognition",
]


class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    citations: list[dict] | None = None
    response_metadata: dict[str, Any] | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class MessageCreate(BaseModel):
    role: str
    content: str
    citations: list[dict] | None = None


class ChatSessionOut(BaseModel):
    id: int
    course_id: int
    title: str | None = None
    is_archived: bool = False
    created_at: datetime
    updated_at: datetime
    last_message_at: datetime | None = None

    model_config = {"from_attributes": True}


class ChatSessionCreate(BaseModel):
    course_id: int
    title: str | None = Field(default=None, max_length=120)


class ChatSessionRename(BaseModel):
    title: str = Field(min_length=1, max_length=120)


class TutorResponse(BaseModel):
    response_type: ResponseType = "message"
    message: str
    teaching_approach: TeachingApproach = "scaffolding"
    hint_level: int = Field(default=0, ge=0, le=4)
    competency: str | None = None
    question: str | None = None
    activity_type: str | None = None
    activity_payload: dict[str, Any] | None = None
    assessment_result: dict[str, Any] | None = None
    feedback: str | None = None
    next_action: str | None = None


class VisionAnalysisOut(BaseModel):
    image_description: str = ""
    visible_text: str = ""
    detected_subject: str = "General"
    possible_topic: str = ""
    observations: list[str] = Field(default_factory=list)
    uncertainty: str = ""


class ImageUploadResponse(BaseModel):
    user_message: MessageOut
    assistant_message: MessageOut
    vision_analysis: VisionAnalysisOut
