import datetime
from typing import TYPE_CHECKING

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.attempt import Attempt
    from app.models.concept import Concept


class Question(Base):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(primary_key=True)
    concept_id: Mapped[int] = mapped_column(
        sa.ForeignKey("concepts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    type: Mapped[str] = mapped_column(
        sa.String(20), nullable=False
    )  # mcq / short_answer
    prompt: Mapped[str] = mapped_column(sa.Text, nullable=False)
    options: Mapped[list[str] | None] = mapped_column(sa.JSON, nullable=True)
    answer_key: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    rubric: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    difficulty: Mapped[int] = mapped_column(sa.Integer, nullable=False, default=1)
    is_diagnostic: Mapped[bool] = mapped_column(
        sa.Boolean, default=False, nullable=False
    )
    created_at: Mapped[datetime.datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
    )

    concept: Mapped["Concept"] = relationship("Concept", back_populates="questions")
    attempts: Mapped[list["Attempt"]] = relationship(
        "Attempt", back_populates="question", cascade="all, delete-orphan"
    )
