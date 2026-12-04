"""Idempotent unified event ingestion, transactional routing, and retry logic."""

from datetime import datetime, timezone
import logging
from uuid import UUID, uuid4

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.events.models import FinancialEvent
from app.events.schemas import EventEnvelope, FinancialEventResponse
from app.modules.auth.scope import resolve_finance_scope
from app.modules.business.models import Sale
from app.modules.expenses.models import Expense
from app.modules.expenses.service import _check_budget_threshold_alert
from app.modules.finance.models import IncomeRecord
from app.modules.notifications.models import Notification
from app.modules.payments.models import Payment, Transaction
from app.modules.users.models import User
from app.realtime.manager import realtime_manager

logger = logging.getLogger(__name__)


def _to_response(row: FinancialEvent, *, duplicate: bool = False) -> FinancialEventResponse:
    return FinancialEventResponse(
        id=row.id,
        source=row.source,
        external_event_id=row.external_event_id,
        event_type=row.event_type,
        schema_version=row.schema_version,
        user_id=row.user_id,
        organization_id=row.organization_id,
        amount_minor=row.amount_minor,
        currency=row.currency,
        category=row.category,
        status=row.status,
        error_message=row.error_message,
        retry_count=row.retry_count,
        transaction_id=row.transaction_id,
        occurred_at=row.occurred_at,
        received_at=row.received_at,
        processed_at=row.processed_at,
        duplicate=duplicate,
    )


def _minimal_ws_payload(row: FinancialEvent) -> dict[str, object]:
    """Build minimal non-sensitive real-time notification payload."""
    occurred = (
        row.occurred_at
        if row.occurred_at.tzinfo
        else row.occurred_at.replace(tzinfo=timezone.utc)
    )
    return {
        "type": "financial_event",
        "event_id": row.external_event_id,
        "event_type": row.event_type,
        "source": row.source,
        "organization_id": str(row.organization_id) if row.organization_id else None,
        "transaction_id": str(row.transaction_id) if row.transaction_id else None,
        "occurred_at": occurred.isoformat(),
    }


def _apply_domain_effects(db: Session, row: FinancialEvent, envelope: EventEnvelope) -> UUID | None:
    """Apply transactional domain updates for a validated financial event."""
    if envelope.metadata.get("simulate_failure") is True:
        raise ValueError("Simulated event processing failure.")

    meta = envelope.metadata
    occurred_at = envelope.occurred_at
    txn_id: UUID | None = None

    if envelope.event_type == "income.created":
        txn = Transaction(
            user_id=envelope.user_id,
            organization_id=envelope.organization_id,
            amount_minor=envelope.amount_minor,
            currency=envelope.currency,
            transaction_type="income",
            category=envelope.category,
            description=str(meta.get("title") or meta.get("description") or envelope.category),
            source=envelope.source,
            status="posted",
            occurred_at=occurred_at,
        )
        db.add(txn)
        db.flush()
        db.add(
            IncomeRecord(
                transaction_id=txn.id,
                user_id=envelope.user_id,
                organization_id=envelope.organization_id,
                title=str(meta.get("title") or f"{envelope.source.title()} Income"),
                income_source=envelope.category,
                amount_minor=envelope.amount_minor,
                currency=envelope.currency,
                received_at=occurred_at,
            )
        )
        txn_id = txn.id

    elif envelope.event_type == "expense.created" or (
        envelope.event_type == "transaction.created" and meta.get("kind") == "expense"
    ):
        txn = Transaction(
            user_id=envelope.user_id,
            organization_id=envelope.organization_id,
            amount_minor=envelope.amount_minor,
            currency=envelope.currency,
            transaction_type="expense",
            category=envelope.category,
            description=str(meta.get("description") or meta.get("merchant_name") or envelope.category),
            source=envelope.source,
            status="posted",
            occurred_at=occurred_at,
        )
        db.add(txn)
        db.flush()
        db.add(
            Expense(
                transaction_id=txn.id,
                user_id=envelope.user_id,
                organization_id=envelope.organization_id,
                category_name=envelope.category,
                merchant_name=str(meta["merchant_name"]) if meta.get("merchant_name") else None,
                description=str(meta.get("description") or envelope.category),
                amount_minor=envelope.amount_minor,
                currency=envelope.currency,
                payment_method=str(meta.get("payment_method") or "demo_upi"),
                incurred_at=occurred_at,
            )
        )
        db.flush()
        _check_budget_threshold_alert(
            db,
            user_id=envelope.user_id,
            organization_id=envelope.organization_id,
            category_name=envelope.category,
            incurred_at=occurred_at,
        )
        txn_id = txn.id

    elif envelope.event_type == "sale.created":
        if envelope.organization_id is None:
            raise ValueError("sale.created event requires organization_id.")
        txn = Transaction(
            user_id=envelope.user_id,
            organization_id=envelope.organization_id,
            amount_minor=envelope.amount_minor,
            currency=envelope.currency,
            transaction_type="sale",
            category=envelope.category,
            description=str(meta.get("description") or "Synthetic Business Sale"),
            source=envelope.source,
            status="posted",
            occurred_at=occurred_at,
        )
        db.add(txn)
        db.flush()
        db.add(
            Sale(
                organization_id=envelope.organization_id,
                transaction_id=txn.id,
                recorded_by_user_id=envelope.user_id,
                customer_name=str(meta.get("customer_name") or "Walk-in Customer"),
                total_minor=envelope.amount_minor,
                sale_date=occurred_at,
            )
        )
        txn_id = txn.id

    elif envelope.event_type in {"payment.captured", "payment.failed"}:
        provider_order_id = str(meta.get("provider_order_id") or f"wh_{envelope.event_id}")
        provider_payment_id = str(meta.get("provider_payment_id") or f"pay_{uuid4().hex[:12]}")
        provider_name = str(meta.get("provider") or "razorpay_sandbox")
        payment_method = str(meta.get("payment_method") or "sandbox_upi")
        target_status = "captured" if envelope.event_type == "payment.captured" else "failed"

        payment = db.query(Payment).filter(Payment.provider_order_id == provider_order_id).first()
        if target_status == "captured":
            txn = Transaction(
                user_id=envelope.user_id,
                organization_id=envelope.organization_id,
                amount_minor=envelope.amount_minor,
                currency=envelope.currency,
                transaction_type="payment",
                category="sandbox_payment",
                description=f"[SANDBOX] {provider_name} {payment_method}",
                source="sandbox",
                status="posted",
                occurred_at=occurred_at,
            )
            db.add(txn)
            db.flush()
            txn_id = txn.id

        if payment is None:
            payment = Payment(
                transaction_id=txn_id,
                user_id=envelope.user_id,
                organization_id=envelope.organization_id,
                provider=provider_name,
                provider_order_id=provider_order_id,
                provider_payment_id=provider_payment_id,
                payment_method=payment_method,
                amount_minor=envelope.amount_minor,
                currency=envelope.currency,
                payment_status=target_status,
                is_sandbox=True,
                reference_note=str(meta.get("reference_note") or "[SANDBOX WEBHOOK]"),
                verified_at=datetime.now(timezone.utc),
            )
        else:
            payment.provider_payment_id = provider_payment_id
            payment.payment_status = target_status
            payment.verified_at = datetime.now(timezone.utc)
            if txn_id is not None:
                payment.transaction_id = txn_id

        db.add(payment)
        db.add(
            Notification(
                user_id=envelope.user_id,
                organization_id=envelope.organization_id,
                title=f"Sandbox Webhook: {target_status.title()}",
                message=f"[TEST/SANDBOX] Order {provider_order_id} updated via webhook ({target_status}).",
                notification_type="payment",
            )
        )

    else:
        txn = Transaction(
            user_id=envelope.user_id,
            organization_id=envelope.organization_id,
            amount_minor=envelope.amount_minor,
            currency=envelope.currency,
            transaction_type="payment",
            category=envelope.category,
            description=str(meta.get("description") or f"[{envelope.source.upper()}] {envelope.category}"),
            source=envelope.source,
            status="posted",
            occurred_at=occurred_at,
        )
        db.add(txn)
        db.flush()
        txn_id = txn.id

    row.transaction_id = txn_id
    return txn_id


def _validate_target_authority(
    db: Session,
    *,
    envelope: EventEnvelope,
    actor_user: User | None,
) -> None:
    target_user = db.get(User, envelope.user_id)
    if target_user is None or not target_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Target user for event does not exist or is inactive.",
        )

    if actor_user is not None:
        if actor_user.platform_role != "admin" and actor_user.id != envelope.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot ingest events for another user.",
            )

    resolve_finance_scope(
        db,
        current_user=target_user,
        organization_id=envelope.organization_id,
        required_org_permission="operations:record",
    )


def ingest_event(
    db: Session,
    *,
    envelope: EventEnvelope,
    actor_user: User | None,
) -> tuple[FinancialEventResponse, dict[str, object] | None]:
    """Persist event in inbox idempotently, execute side effects, and return minimal WS trigger."""
    _validate_target_authority(db, envelope=envelope, actor_user=actor_user)

    existing = (
        db.query(FinancialEvent)
        .filter(
            FinancialEvent.source == envelope.source,
            FinancialEvent.external_event_id == envelope.event_id,
        )
        .first()
    )
    if existing is not None:
        if existing.status == "processed":
            return _to_response(existing, duplicate=True), None
        inbox_row = existing
    else:
        now = datetime.now(timezone.utc)
        inbox_row = FinancialEvent(
            source=envelope.source,
            external_event_id=envelope.event_id,
            event_type=envelope.event_type,
            schema_version=envelope.schema_version,
            user_id=envelope.user_id,
            organization_id=envelope.organization_id,
            amount_minor=envelope.amount_minor,
            currency=envelope.currency,
            category=envelope.category,
            payload=envelope.model_dump(mode="json"),
            status="received",
            occurred_at=envelope.occurred_at,
            received_at=now,
        )
        db.add(inbox_row)
        db.commit()
        db.refresh(inbox_row)

    try:
        _apply_domain_effects(db, inbox_row, envelope)
        inbox_row.status = "processed"
        inbox_row.error_message = None
        inbox_row.processed_at = datetime.now(timezone.utc)
        db.add(inbox_row)
        db.commit()
        db.refresh(inbox_row)
        return _to_response(inbox_row), _minimal_ws_payload(inbox_row)
    except Exception as exc:
        db.rollback()
        failed_row = db.get(FinancialEvent, inbox_row.id)
        assert failed_row is not None
        failed_row.status = "failed"
        safe_message = (
            "Simulated event processing failure."
            if envelope.metadata.get("simulate_failure") is True
            else "Event processing failed safely; verify payload and retry."
        )
        failed_row.error_message = safe_message
        failed_row.retry_count += 1
        db.add(failed_row)
        db.commit()
        db.refresh(failed_row)
        logger.warning(
            "Event processing failed (%s) for event_id=%s source=%s",
            type(exc).__name__,
            failed_row.external_event_id,
            failed_row.source,
        )
        return _to_response(failed_row), None


def record_user_domain_event(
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
    """Record already-applied user/sandbox action in financial_events and push live WS trigger."""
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
        payload=_minimal_ws_payload(row),
    )


def list_event_history(
    db: Session,
    *,
    current_user: User,
    organization_id: UUID | None = None,
    source: str | None = None,
    status_filter: str | None = None,
) -> list[FinancialEventResponse]:
    """List permitted event inbox history."""
    scope_org_id = resolve_finance_scope(
        db,
        current_user=current_user,
        organization_id=organization_id,
        required_org_permission="org:read",
    )

    q = db.query(FinancialEvent)
    if scope_org_id is None:
        q = q.filter(
            FinancialEvent.user_id == current_user.id,
            FinancialEvent.organization_id.is_(None),
        )
    else:
        q = q.filter(FinancialEvent.organization_id == scope_org_id)

    if source:
        q = q.filter(FinancialEvent.source == source)
    if status_filter:
        q = q.filter(FinancialEvent.status == status_filter)

    return [_to_response(r) for r in q.order_by(FinancialEvent.received_at.desc()).limit(100).all()]


def retry_event(
    db: Session,
    *,
    event_row_id: UUID,
    current_user: User,
    clear_simulated_failure: bool = True,
) -> tuple[FinancialEventResponse, dict[str, object] | None]:
    """Retry a failed event from the inbox."""
    row = db.get(FinancialEvent, event_row_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")

    if row.organization_id is None:
        if row.user_id != current_user.id and current_user.platform_role != "admin":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    else:
        resolve_finance_scope(
            db,
            current_user=current_user,
            organization_id=row.organization_id,
            required_org_permission="operations:manage",
        )

    if row.status == "processed":
        return _to_response(row, duplicate=True), None

    payload = dict(row.payload)
    if clear_simulated_failure and isinstance(payload.get("metadata"), dict):
        meta = dict(payload["metadata"])
        meta.pop("simulate_failure", None)
        payload["metadata"] = meta

    envelope = EventEnvelope.model_validate(payload)
    return ingest_event(db, envelope=envelope, actor_user=current_user)

