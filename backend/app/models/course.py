import datetime
from typing import TYPE_CHECKING

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.chat_session import ChatSession
    from app.models.concept import Concept
    from app.models.document import Document
    from app.models.learning_observation import LearningObservation
    from app.models.user import User


class Course(Base):
    __tablename__ = "courses"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(sa.String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    grade_level: Mapped[str | None] = mapped_column(sa.String(50), nullable=True)
    subject: Mapped[str | None] = mapped_column(sa.String(100), nullable=True)
    curriculum_board: Mapped[str | None] = mapped_column(sa.String(100), nullable=True)
    owner_id: Mapped[int] = mapped_column(
        sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    created_at: Mapped[datetime.datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
    )

    owner: Mapped["User"] = relationship("User", back_populates="courses")
    concepts: Mapped[list["Concept"]] = relationship(
        "Concept", back_populates="course", cascade="all, delete-orphan"
    )
    documents: Mapped[list["Document"]] = relationship(
        "Document", back_populates="course", cascade="all, delete-orphan"
    )
    chat_sessions: Mapped[list["ChatSession"]] = relationship(
        "ChatSession", back_populates="course", cascade="all, delete-orphan"
    )
    learning_observations: Mapped[list["LearningObservation"]] = relationship(
        "LearningObservation", back_populates="course"
    )
