from datetime import datetime

from pydantic import BaseModel, Field


class CourseBase(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    grade_level: str | None = Field(default=None, max_length=50)
    subject: str | None = Field(default=None, max_length=100)
    curriculum_board: str | None = Field(default=None, max_length=100)


class CourseCreate(CourseBase):
    pass


class CourseOut(CourseBase):
    id: int
    owner_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ConceptBase(BaseModel):
    slug: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    skill_category: str | None = Field(default=None, max_length=100)
    learning_objective: str | None = None
    difficulty: int = Field(default=1, ge=1, le=5)
    order_index: int = Field(default=0, ge=0)


class ConceptCreate(ConceptBase):
    course_id: int


class ConceptOut(ConceptBase):
    id: int
    course_id: int
    prerequisites: list[str] = []

    model_config = {"from_attributes": True}
