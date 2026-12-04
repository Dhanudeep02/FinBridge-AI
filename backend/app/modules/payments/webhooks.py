"""Authorized payment sandbox webhook receiver (/api/v1/webhooks/payments/{provider})."""

from datetime import datetime, timezone
import json
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.validators import validate_supported_currency
from app.database.session import get_db
from app.events.schemas import EventEnvelope, FinancialEventResponse
from app.events.service import ingest_event
from app.modules.payments.models import Payment
from app.modules.payments.sandbox import verify_webhook_signature
from app.realtime.manager import realtime_manager

router = APIRouter(prefix="/webhooks/payments", tags=["webhooks"])


class SandboxWebhookPayload(BaseModel):
    """Normalized sandbox webhook request body."""

    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(min_length=3, max_length=120)
    event_type: Literal["payment.captured", "payment.failed"]
    provider_order_id: str = Field(min_length=3, max_length=100)
    provider_payment_id: str | None = Field(default=None, max_length=100)
    amount_minor: int = Field(gt=0, le=100_000_000)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    payment_method: str = Field(default="sandbox_upi", max_length=40)
    user_id: UUID | None = None
    organization_id: UUID | None = None
    occurred_at: datetime | None = None

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return validate_supported_currency(value)


@router.post("/{provider}", response_model=FinancialEventResponse)
async def receive_payment_webhook(
    provider: Literal["local_sandbox", "razorpay_sandbox"],
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> FinancialEventResponse:
    """Verify sandbox webhook HMAC signature and route idempotently through event inbox."""
    secret = get_settings().payment_webhook_secret
    if not secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Payment webhook secret is not configured.",
        )

    raw_body = await request.body()
    signature = request.headers.get("X-Webhook-Signature") or request.headers.get(
        "X-Razorpay-Signature"
    )
    if not verify_webhook_signature(raw_body, signature, secret):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing webhook signature.",
        )

    try:
        parsed = SandboxWebhookPayload.model_validate(json.loads(raw_body.decode("utf-8")))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Malformed webhook payload.",
        ) from exc

    existing_payment = (
        db.query(Payment)
        .filter(Payment.provider_order_id == parsed.provider_order_id)
        .first()
    )
    if existing_payment is not None:
        if (
            parsed.amount_minor != existing_payment.amount_minor
            or parsed.currency != existing_payment.currency
        ):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Webhook amount or currency does not match original sandbox order.",
            )
        if parsed.user_id is not None and parsed.user_id != existing_payment.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Webhook user target conflicts with sandbox order ownership.",
            )
        if (
            parsed.organization_id is not None
            and parsed.organization_id != existing_payment.organization_id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Webhook organization target conflicts with sandbox order ownership.",
            )

    target_user_id = existing_payment.user_id if existing_payment else parsed.user_id
    target_org_id = (
        existing_payment.organization_id if existing_payment else parsed.organization_id
    )
    if target_user_id is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Could not resolve user for sandbox payment order.",
        )

    envelope = EventEnvelope(
        event_id=parsed.event_id,
        event_type=parsed.event_type,
        source="sandbox",
        schema_version=1,
        user_id=target_user_id,
        organization_id=target_org_id,
        amount_minor=parsed.amount_minor,
        currency=parsed.currency,
        category="sandbox_payment",
        occurred_at=parsed.occurred_at or datetime.now(timezone.utc),
        metadata={
            "provider": provider,
            "provider_order_id": parsed.provider_order_id,
            "provider_payment_id": parsed.provider_payment_id,
            "payment_method": parsed.payment_method,
            "is_sandbox": True,
        },
    )

    result, ws_payload = ingest_event(db, envelope=envelope, actor_user=None)
    if result.duplicate:
        response.status_code = status.HTTP_200_OK
    else:
        response.status_code = status.HTTP_201_CREATED

    if ws_payload is not None:
        await realtime_manager.broadcast_event(
            user_id=result.user_id,
            organization_id=result.organization_id,
            payload=ws_payload,
        )
    return result

