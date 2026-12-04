"""student discovery, activity attempts, achievements and rewards

Revision ID: 7c6a1f2d9e44
Revises: 2d7c9e4f1a31
"""

from alembic import op
import sqlalchemy as sa


revision = "7c6a1f2d9e44"
down_revision = "2d7c9e4f1a31"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "learning_activity_attempts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("activity_type", sa.String(length=50), nullable=False),
        sa.Column("activity_key", sa.String(length=100), nullable=False),
        sa.Column("response_data", sa.JSON(), nullable=False),
        sa.Column("score", sa.Float(), nullable=True),
        sa.Column("completed", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("reflection", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_learning_activity_attempts_user_id", "learning_activity_attempts", ["user_id"])
    op.create_index("ix_learning_activity_attempts_activity_type", "learning_activity_attempts", ["activity_type"])
    op.create_index("ix_learning_activity_attempts_activity_key", "learning_activity_attempts", ["activity_key"])

    op.create_table(
        "achievements",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("slug", sa.String(length=100), nullable=False, unique=True),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("icon", sa.String(length=20), nullable=False),
        sa.Column("criteria_type", sa.String(length=50), nullable=False),
        sa.Column("criteria_config", sa.JSON(), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
    )
    op.create_table(
        "user_achievements",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("achievement_id", sa.Integer(), nullable=False),
        sa.Column("earned_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["achievement_id"], ["achievements.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", "achievement_id", name="uq_user_achievement"),
    )
    op.create_index("ix_user_achievements_user_id", "user_achievements", ["user_id"])
    op.create_index("ix_user_achievements_achievement_id", "user_achievements", ["achievement_id"])

    op.create_table(
        "reward_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("points", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(length=200), nullable=False),
        sa.Column("activity_reference", sa.String(length=200), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_reward_events_user_id", "reward_events", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_reward_events_user_id", table_name="reward_events")
    op.drop_table("reward_events")
    op.drop_index("ix_user_achievements_achievement_id", table_name="user_achievements")
    op.drop_index("ix_user_achievements_user_id", table_name="user_achievements")
    op.drop_table("user_achievements")
    op.drop_table("achievements")
    op.drop_index("ix_learning_activity_attempts_activity_key", table_name="learning_activity_attempts")
    op.drop_index("ix_learning_activity_attempts_activity_type", table_name="learning_activity_attempts")
    op.drop_index("ix_learning_activity_attempts_user_id", table_name="learning_activity_attempts")
    op.drop_table("learning_activity_attempts")
