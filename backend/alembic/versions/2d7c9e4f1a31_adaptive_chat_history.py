"""adaptive chat history

Revision ID: 2d7c9e4f1a31
Revises: f08c1a9d2b71
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "2d7c9e4f1a31"
down_revision: str | Sequence[str] | None = "f08c1a9d2b71"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("chat_sessions", sa.Column("title", sa.String(length=120), nullable=True))
    op.add_column(
        "chat_sessions",
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.add_column("chat_sessions", sa.Column("last_message_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column(
        "chat_sessions",
        sa.Column("is_archived", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.add_column("messages", sa.Column("response_metadata", sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column("messages", "response_metadata")
    op.drop_column("chat_sessions", "is_archived")
    op.drop_column("chat_sessions", "last_message_at")
    op.drop_column("chat_sessions", "updated_at")
    op.drop_column("chat_sessions", "title")
