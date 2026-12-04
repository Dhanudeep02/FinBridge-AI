"""Pydantic schemas for Unified Event Envelope v1 and Event Inbox responses."""

from datetime import datetime, timezone
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.validators import validate_supported_currency

EventSource = Literal["synthetic", "sandbox", "user"]
SupportedEventType = Literal[
    "transaction.created",
    "income.created",
    "expense.created",
    "payment.captured",
    "payment.failed",
    "sale.created",
]

FORBIDDEN_METADATA_KEYS = frozenset(
    {
        "pin",
        "upi_pin",
        "otp",
        "cvv",
        "cvc",
        "card_security_code",
        "bank_password",
        "password",
    }
)


def _check_metadata_safe(obj: Any) -> None:
    if isinstance(obj, dict):
        for key, value in obj.items():
            if str(key).strip().lower() in FORBIDDEN_METADATA_KEYS:
                raise ValueError(f"Prohibited credential field in event metadata: {key}")
            _check_metadata_safe(value)
    elif isinstance(obj, list):
        for item in obj:
            _check_metadata_safe(item)


class EventEnvelope(BaseModel):
    """Canonical unified event envelope across synthetic, sandbox, and user sources."""

    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(min_length=3, max_length=120)
    event_type: SupportedEventType
    source: EventSource
    schema_version: Literal[1] = 1
    user_id: UUID
    organization_id: UUID | None = None
    amount_minor: int = Field(gt=0, le=500_000_000)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    category: str = Field(min_length=2, max_length=60)
    occurred_at: datetime
    received_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, value: str) -> str:
        return validate_supported_currency(value)

    @field_validator("category")
    @classmethod
    def clean_category(cls, value: str) -> str:
        return value.strip()

    @field_validator("occurred_at")
    @classmethod
    def normalize_occurred_at(cls, value: datetime) -> datetime:
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)

    @field_validator("metadata")
    @classmethod
    def sanitize_metadata(cls, value: dict[str, Any]) -> dict[str, Any]:
        _check_metadata_safe(value)
        return value


class FinancialEventResponse(BaseModel):
    """Persisted event inbox record."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source: str
    external_event_id: str
    event_type: str
    schema_version: int
    user_id: UUID
    organization_id: UUID | None
    amount_minor: int
    currency: str
    category: str
    status: str
    error_message: str | None
    retry_count: int
    transaction_id: UUID | None
    occurred_at: datetime
    received_at: datetime
    processed_at: datetime | None
    duplicate: bool = False

