import datetime
from typing import TYPE_CHECKING, Any

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

TEACHING_APPROACHES = (
    "worked_example",
    "socratic_questioning",
    "concrete_to_abstract",
    "scaffolding",
    "retrieval_practice",
    "metacognition",
    "visual_explanation",
    "practical_activity",
    "verbal_explanation",
)

EVIDENCE_TYPES = (
    "answer_accuracy",
    "hint_usage",
    "independent_completion",
    "student_feedback",
    "activity_completion",
    "explanation_quality",
)

if TYPE_CHECKING:
    from app.models.chat_session import ChatSession
    from app.models.concept import Concept
    from app.models.course import Course
    from app.models.user import User


class LearningObservation(Base):
    __tablename__ = "learning_observations"
    __table_args__ = (
        sa.CheckConstraint(
            "teaching_approach IN ("
            + ", ".join(f"'{value}'" for value in TEACHING_APPROACHES)
            + ")",
            name="ck_learning_observations_teaching_approach",
        ),
        sa.CheckConstraint(
            "evidence_type IN (" + ", ".join(f"'{value}'" for value in EVIDENCE_TYPES) + ")",
            name="ck_learning_observations_evidence_type",
        ),
        sa.CheckConstraint(
            "hints_used >= 0", name="ck_learning_observations_hints_used_nonnegative"
        ),
        sa.Index("ix_learning_observations_user_created_at", "user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    course_id: Mapped[int | None] = mapped_column(
        sa.ForeignKey("courses.id", ondelete="SET NULL"), nullable=True, index=True
    )
    concept_id: Mapped[int | None] = mapped_column(
        sa.ForeignKey("concepts.id", ondelete="SET NULL"), nullable=True, index=True
    )
    session_id: Mapped[int | None] = mapped_column(
        sa.ForeignKey("chat_sessions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    teaching_approach: Mapped[str] = mapped_column(sa.String(50), nullable=False)
    evidence_type: Mapped[str] = mapped_column(sa.String(50), nullable=False)
    outcome_score: Mapped[float | None] = mapped_column(sa.Float, nullable=True)
    hints_used: Mapped[int] = mapped_column(
        sa.Integer, default=0, server_default="0", nullable=False
    )
    independent_success: Mapped[bool] = mapped_column(
        sa.Boolean, default=False, server_default=sa.false(), nullable=False
    )
    helpfulness_feedback: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    observation_metadata: Mapped[dict[str, Any] | None] = mapped_column(
        sa.JSON, nullable=True
    )
    created_at: Mapped[datetime.datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
    )

    user: Mapped["User"] = relationship(
        "User", back_populates="learning_observations"
    )
    course: Mapped["Course | None"] = relationship(
        "Course", back_populates="learning_observations"
    )
    concept: Mapped["Concept | None"] = relationship(
        "Concept", back_populates="learning_observations"
    )
    session: Mapped["ChatSession | None"] = relationship(
        "ChatSession", back_populates="learning_observations"
    )
