import datetime
from typing import TYPE_CHECKING

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.concept import Concept
    from app.models.question import Question
    from app.models.user import User


class Attempt(Base):
    __tablename__ = "attempts"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_id: Mapped[int | None] = mapped_column(
        sa.ForeignKey("questions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    concept_id: Mapped[int] = mapped_column(
        sa.ForeignKey("concepts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    kind: Mapped[str] = mapped_column(
        sa.String(30), nullable=False
    )  # diagnostic / quiz / teach_back / chat_check
    user_answer: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    is_correct: Mapped[bool | None] = mapped_column(sa.Boolean, nullable=True)
    score: Mapped[float | None] = mapped_column(sa.Float, nullable=True)
    feedback: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
    )

    user: Mapped["User"] = relationship("User")
    question: Mapped["Question | None"] = relationship(
        "Question", back_populates="attempts"
    )
    concept: Mapped["Concept"] = relationship("Concept")
