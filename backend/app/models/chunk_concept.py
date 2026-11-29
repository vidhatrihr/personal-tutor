from typing import TYPE_CHECKING

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.chunk import Chunk
    from app.models.concept import Concept


class ChunkConcept(Base):
    __tablename__ = "chunk_concepts"

    chunk_id: Mapped[int] = mapped_column(
        sa.ForeignKey("chunks.id", ondelete="CASCADE"),
        primary_key=True,
    )
    concept_id: Mapped[int] = mapped_column(
        sa.ForeignKey("concepts.id", ondelete="CASCADE"),
        primary_key=True,
    )

    chunk: Mapped["Chunk"] = relationship("Chunk", back_populates="concept_links")
    concept: Mapped["Concept"] = relationship("Concept", back_populates="chunk_links")
