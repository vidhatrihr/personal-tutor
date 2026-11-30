import datetime
from typing import TYPE_CHECKING

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.chunk_concept import ChunkConcept
    from app.models.concept_prerequisite import ConceptPrerequisite
    from app.models.course import Course
    from app.models.learning_observation import LearningObservation
    from app.models.mastery import Mastery
    from app.models.question import Question


class Concept(Base):
    __tablename__ = "concepts"

    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(
        sa.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    slug: Mapped[str] = mapped_column(sa.String(100), nullable=False, index=True)
    name: Mapped[str] = mapped_column(sa.String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    skill_category: Mapped[str | None] = mapped_column(sa.String(100), nullable=True)
    learning_objective: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    difficulty: Mapped[int] = mapped_column(sa.Integer, nullable=False, default=1)
    order_index: Mapped[int] = mapped_column(sa.Integer, nullable=False, default=0)
    created_at: Mapped[datetime.datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
    )

    course: Mapped["Course"] = relationship("Course", back_populates="concepts")
    # concept_prerequisites: this concept depends on prerequisite_id
    prerequisites: Mapped[list["ConceptPrerequisite"]] = relationship(
        "ConceptPrerequisite",
        foreign_keys="[ConceptPrerequisite.concept_id]",
        back_populates="concept",
        cascade="all, delete-orphan",
    )
    # concept_prerequisites where this concept IS the prerequisite
    required_by: Mapped[list["ConceptPrerequisite"]] = relationship(
        "ConceptPrerequisite",
        foreign_keys="[ConceptPrerequisite.prerequisite_id]",
        back_populates="prerequisite",
        cascade="all, delete-orphan",
    )
    mastery_rows: Mapped[list["Mastery"]] = relationship(
        "Mastery", back_populates="concept", cascade="all, delete-orphan"
    )
    questions: Mapped[list["Question"]] = relationship(
        "Question", back_populates="concept", cascade="all, delete-orphan"
    )
    chunk_links: Mapped[list["ChunkConcept"]] = relationship(
        "ChunkConcept", back_populates="concept", cascade="all, delete-orphan"
    )
    learning_observations: Mapped[list["LearningObservation"]] = relationship(
        "LearningObservation", back_populates="concept"
    )
