"""SQLAlchemy model for storing ML prediction outputs and audit metadata."""

from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import JSON, DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class ModelPrediction(Base):
    """Persisted ML inference output with model version and explanation."""

    __tablename__ = "model_predictions"
    __table_args__ = (
        Index("ix_model_predictions_user_model", "user_id", "model_name", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    organization_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=True,
    )
    model_name: Mapped[str] = mapped_column(String(60), nullable=False)
    prediction_type: Mapped[str] = mapped_column(String(40), nullable=False)
    input_reference: Mapped[str] = mapped_column(String(120), nullable=False)
    prediction_result: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    model_version: Mapped[str] = mapped_column(String(30), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

