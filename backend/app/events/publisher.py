"""Leaf helper recording user/sandbox actions into financial_events and broadcasting WS triggers."""

from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from app.events.models import FinancialEvent
from app.realtime.manager import realtime_manager


def record_domain_event(
    db: Session,
    *,
    event_type: str,
    source: str,
    user_id: UUID,
    organization_id: UUID | None,
    amount_minor: int,
    currency: str,
    category: str,
    transaction_id: UUID | None,
    metadata: dict[str, object] | None = None,
) -> None:
    """Persist an event record for an already-committed user/sandbox action and notify WS."""
    now = datetime.now(timezone.utc)
    ext_id = f"{source}_{uuid4().hex[:16]}"
    row = FinancialEvent(
        source=source,
        external_event_id=ext_id,
        event_type=event_type,
        schema_version=1,
        user_id=user_id,
        organization_id=organization_id,
        amount_minor=amount_minor,
        currency=currency,
        category=category,
        payload={
            "event_id": ext_id,
            "event_type": event_type,
            "source": source,
            "schema_version": 1,
            "user_id": str(user_id),
            "organization_id": str(organization_id) if organization_id else None,
            "amount_minor": amount_minor,
            "currency": currency,
            "category": category,
            "occurred_at": now.isoformat(),
            "metadata": metadata or {},
        },
        status="processed",
        transaction_id=transaction_id,
        occurred_at=now,
        received_at=now,
        processed_at=now,
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    realtime_manager.publish_from_sync(
        user_id=row.user_id,
        organization_id=row.organization_id,
        payload={
            "type": "financial_event",
            "event_id": row.external_event_id,
            "event_type": row.event_type,
            "source": row.source,
            "organization_id": str(row.organization_id) if row.organization_id else None,
            "transaction_id": str(row.transaction_id) if row.transaction_id else None,
            "occurred_at": now.isoformat(),
        },
    )

