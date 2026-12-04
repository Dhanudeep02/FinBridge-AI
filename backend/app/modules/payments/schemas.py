"""Pydantic schemas for Digital Payments and Transaction Search."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.validators import validate_supported_currency

PaymentMethodCategory = Literal[
    "sandbox_upi",
    "sandbox_card",
    "sandbox_netbanking",
    "sandbox_wallet",
    "cash",
]
SandboxProviderName = Literal["local_sandbox", "razorpay_sandbox"]
VerifyOutcome = Literal["captured", "authorized", "failed"]


class CreateSandboxOrderRequest(BaseModel):
    """Request to create a clearly marked sandbox/test payment order."""

    model_config = ConfigDict(extra="forbid")

    amount_minor: int = Field(gt=0, le=100_000_000)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    payment_method: PaymentMethodCategory = "sandbox_upi"
    provider: SandboxProviderName = "local_sandbox"
    organization_id: UUID | None = None
    category: str = Field(default="payments", min_length=2, max_length=60)
    reference_note: str | None = Field(default=None, max_length=200)

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return validate_supported_currency(value)

    @field_validator("reference_note")
    @classmethod
    def block_sensitive_credentials(cls, value: str | None) -> str | None:
        if value is None:
            return None
        lowered = value.lower()
        for forbidden in ("cvv", "pin", "otp", "card_number", "password"):
            if forbidden in lowered:
                raise ValueError("Do not include payment credentials or PIN/OTP/CVV data.")
        return value.strip()


class VerifySandboxPaymentRequest(BaseModel):
    """Server-side verification request for a sandbox payment order."""

    model_config = ConfigDict(extra="forbid")

    outcome: VerifyOutcome = "captured"


class PaymentResponse(BaseModel):
    """Public payment record with explicit sandbox marker."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    transaction_id: UUID | None
    user_id: UUID
    organization_id: UUID | None
    provider: str
    provider_order_id: str
    provider_payment_id: str | None
    payment_method: str
    amount_minor: int
    currency: str
    payment_status: str
    is_sandbox: bool
    reference_note: str | None
    verified_at: datetime | None
    created_at: datetime


class TransactionResponse(BaseModel):
    """Canonical transaction record returned by search and history APIs."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    organization_id: UUID | None
    amount_minor: int
    currency: str
    transaction_type: str
    category: str
    description: str
    source: str
    status: str
    occurred_at: datetime
    created_at: datetime


class PaymentSummaryResponse(BaseModel):
    """Aggregated sandbox payment metrics by status and method."""

    total_count: int
    captured_amount_minor: int
    pending_count: int
    failed_count: int
    by_method: dict[str, int]

