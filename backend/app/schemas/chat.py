from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    citations: Optional[List[dict]] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class MessageCreate(BaseModel):
    role: str
    content: str
    citations: Optional[List[dict]] = None


class ChatSessionOut(BaseModel):
    id: int
    course_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatSessionCreate(BaseModel):
    course_id: int