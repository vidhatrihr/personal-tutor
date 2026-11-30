import datetime
from typing import TYPE_CHECKING

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.course import Course
    from app.models.learning_observation import LearningObservation
    from app.models.student_profile import StudentProfile


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(
        sa.String(255), unique=True, index=True, nullable=False
    )
    username: Mapped[str] = mapped_column(
        sa.String(100), unique=True, index=True, nullable=False
    )
    hashed_password: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)
    preferred_language: Mapped[str] = mapped_column(
        sa.String(10), default="en", nullable=False
    )
    level: Mapped[str] = mapped_column(
        sa.String(20), default="beginner", nullable=False
    )
    created_at: Mapped[datetime.datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
    )

    courses: Mapped[list["Course"]] = relationship(
        "Course", back_populates="owner", cascade="all, delete-orphan"
    )
    student_profile: Mapped["StudentProfile | None"] = relationship(
        "StudentProfile",
        back_populates="user",
        cascade="all, delete-orphan",
        uselist=False,
    )
    learning_observations: Mapped[list["LearningObservation"]] = relationship(
        "LearningObservation", back_populates="user", cascade="all, delete-orphan"
    )
