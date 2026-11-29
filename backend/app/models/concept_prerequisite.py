from typing import TYPE_CHECKING

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.concept import Concept


class ConceptPrerequisite(Base):
    __tablename__ = "concept_prerequisites"

    concept_id: Mapped[int] = mapped_column(
        sa.ForeignKey("concepts.id", ondelete="CASCADE"),
        primary_key=True,
    )
    prerequisite_id: Mapped[int] = mapped_column(
        sa.ForeignKey("concepts.id", ondelete="CASCADE"),
        primary_key=True,
    )

    concept: Mapped["Concept"] = relationship(
        "Concept",
        foreign_keys=[concept_id],
        back_populates="prerequisites",
    )
    prerequisite: Mapped["Concept"] = relationship(
        "Concept",
        foreign_keys=[prerequisite_id],
        back_populates="required_by",
    )
