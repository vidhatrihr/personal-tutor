"""student profile and learning observation foundation

Revision ID: f08c1a9d2b71
Revises: ae7a6b658247
Create Date: 2026-11-30
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "f08c1a9d2b71"
down_revision: str | Sequence[str] | None = "ae7a6b658247"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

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


def upgrade() -> None:
    op.add_column("courses", sa.Column("grade_level", sa.String(50), nullable=True))
    op.add_column("courses", sa.Column("subject", sa.String(100), nullable=True))
    op.add_column(
        "courses", sa.Column("curriculum_board", sa.String(100), nullable=True)
    )
    op.add_column("concepts", sa.Column("skill_category", sa.String(100), nullable=True))
    op.add_column("concepts", sa.Column("learning_objective", sa.Text(), nullable=True))

    op.create_table(
        "student_profiles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("grade_level", sa.String(50), nullable=True),
        sa.Column("age_band", sa.String(20), nullable=True),
        sa.Column("curriculum_board", sa.String(100), nullable=True),
        sa.Column(
            "interests",
            sa.JSON(),
            server_default=sa.text("'[]'"),
            nullable=False,
        ),
        sa.Column(
            "learning_goals",
            sa.JSON(),
            server_default=sa.text("'[]'"),
            nullable=False,
        ),
        sa.Column(
            "accessibility_preferences",
            sa.JSON(),
            server_default=sa.text("'{}'"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_student_profiles_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("student_profiles_pkey")),
        sa.UniqueConstraint("user_id", name=op.f("student_profiles_user_id_key")),
    )

    op.create_table(
        "learning_observations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("course_id", sa.Integer(), nullable=True),
        sa.Column("concept_id", sa.Integer(), nullable=True),
        sa.Column("session_id", sa.Integer(), nullable=True),
        sa.Column("teaching_approach", sa.String(50), nullable=False),
        sa.Column("evidence_type", sa.String(50), nullable=False),
        sa.Column("outcome_score", sa.Float(), nullable=True),
        sa.Column("hints_used", sa.Integer(), server_default="0", nullable=False),
        sa.Column(
            "independent_success",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
        sa.Column("helpfulness_feedback", sa.Text(), nullable=True),
        sa.Column("observation_metadata", sa.JSON(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "teaching_approach IN ("
            + ", ".join(f"'{value}'" for value in TEACHING_APPROACHES)
            + ")",
            name=op.f("ck_learning_observations_teaching_approach"),
        ),
        sa.CheckConstraint(
            "evidence_type IN (" + ", ".join(f"'{value}'" for value in EVIDENCE_TYPES) + ")",
            name=op.f("ck_learning_observations_evidence_type"),
        ),
        sa.CheckConstraint(
            "hints_used >= 0",
            name=op.f("ck_learning_observations_hints_used_nonnegative"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_learning_observations_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["course_id"],
            ["courses.id"],
            name=op.f("fk_learning_observations_course_id_courses"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["concept_id"],
            ["concepts.id"],
            name=op.f("fk_learning_observations_concept_id_concepts"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["chat_sessions.id"],
            name=op.f("fk_learning_observations_session_id_chat_sessions"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("learning_observations_pkey")),
    )
    op.create_index(
        op.f("ix_learning_observations_user_id"),
        "learning_observations",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_learning_observations_course_id"),
        "learning_observations",
        ["course_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_learning_observations_concept_id"),
        "learning_observations",
        ["concept_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_learning_observations_session_id"),
        "learning_observations",
        ["session_id"],
        unique=False,
    )
    op.create_index(
        "ix_learning_observations_user_created_at",
        "learning_observations",
        ["user_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_learning_observations_user_created_at", table_name="learning_observations")
    op.drop_index(
        op.f("ix_learning_observations_session_id"),
        table_name="learning_observations",
    )
    op.drop_index(
        op.f("ix_learning_observations_concept_id"),
        table_name="learning_observations",
    )
    op.drop_index(
        op.f("ix_learning_observations_course_id"),
        table_name="learning_observations",
    )
    op.drop_index(
        op.f("ix_learning_observations_user_id"),
        table_name="learning_observations",
    )
    op.drop_table("learning_observations")
    op.drop_table("student_profiles")
    op.drop_column("concepts", "learning_objective")
    op.drop_column("concepts", "skill_category")
    op.drop_column("courses", "curriculum_board")
    op.drop_column("courses", "subject")
    op.drop_column("courses", "grade_level")
