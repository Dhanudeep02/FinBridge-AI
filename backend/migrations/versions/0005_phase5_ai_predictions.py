"""Phase 5 AI model_predictions table and expense classification metadata columns.

Revision ID: 0005_phase5_ai_predictions
Revises: 0004_phase4_events_inbox
Create Date: 2026-12-04 12:50:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0005_phase5_ai_predictions"
down_revision: Union[str, Sequence[str], None] = "0004_phase4_events_inbox"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "expenses",
        sa.Column(
            "classification_source",
            sa.String(length=20),
            server_default="user",
            nullable=False,
        ),
    )
    op.add_column(
        "expenses",
        sa.Column("confidence_score", sa.Float(), nullable=True),
    )
    op.add_column(
        "expenses",
        sa.Column(
            "user_corrected",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
    )

    op.create_table(
        "model_predictions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=True),
        sa.Column("model_name", sa.String(length=60), nullable=False),
        sa.Column("prediction_type", sa.String(length=40), nullable=False),
        sa.Column("input_reference", sa.String(length=120), nullable=False),
        sa.Column("prediction_result", sa.JSON(), nullable=False),
        sa.Column("model_version", sa.String(length=30), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_model_predictions_organization_id_organizations"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_model_predictions_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_model_predictions")),
    )
    op.create_index(
        "ix_model_predictions_user_model",
        "model_predictions",
        ["user_id", "model_name", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_model_predictions_user_model", table_name="model_predictions")
    op.drop_table("model_predictions")
    op.drop_column("expenses", "user_corrected")
    op.drop_column("expenses", "confidence_score")
    op.drop_column("expenses", "classification_source")

