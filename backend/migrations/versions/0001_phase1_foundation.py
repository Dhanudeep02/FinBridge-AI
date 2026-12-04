"""Phase 1 foundation baseline migration.

Revision ID: 0001_phase1_foundation
Revises:
Create Date: 2026-12-04 11:25:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0001_phase1_foundation"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create minimal system_metadata table to validate foundation migrations."""
    op.create_table(
        "system_metadata",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("key", sa.String(length=100), nullable=False),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_system_metadata")),
        sa.UniqueConstraint("key", name=op.f("uq_system_metadata_key")),
    )


def downgrade() -> None:
    """Drop system_metadata table."""
    op.drop_table("system_metadata")

