"""Business logic for Digital Payments and transaction search/filtering."""

from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.events.publisher import record_domain_event
from app.modules.auth.scope import resolve_finance_scope
from app.modules.notifications.models import Notification
from app.modules.payments.models import Payment, Transaction
from app.modules.payments.sandbox import get_sandbox_provider
from app.modules.payments.schemas import (
    CreateSandboxOrderRequest,
    PaymentSummaryResponse,
    VerifySandboxPaymentRequest,
)
from app.modules.users.models import User


def create_sandbox_order(
    db: Session,
    *,
    current_user: User,
    payload: CreateSandboxOrderRequest,
) -> Payment:
    """Create a sandbox payment order scoped to personal account or organization."""
    scope_org_id = resolve_finance_scope(
        db,
        current_user=current_user,
        organization_id=payload.organization_id,
        required_org_permission="operations:record",
    )

    provider = get_sandbox_provider(payload.provider)
    order = provider.create_order(amount_minor=payload.amount_minor, currency=payload.currency)

    payment = Payment(
        user_id=current_user.id,
        organization_id=scope_org_id,
        provider=order.provider,
        provider_order_id=order.provider_order_id,
        payment_method=payload.payment_method,
        amount_minor=payload.amount_minor,
        currency=payload.currency,
        payment_status="created",
        is_sandbox=True,
        reference_note=payload.reference_note,
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)
    record_domain_event(
        db,
        event_type="payment.captured" if payment.payment_status == "captured" else "payment.failed",
        source="sandbox",
        user_id=payment.user_id,
        organization_id=payment.organization_id,
        amount_minor=payment.amount_minor,
        currency=payment.currency,
        category="sandbox_payment",
        transaction_id=payment.transaction_id,
        metadata={"provider": payment.provider, "payment_method": payment.payment_method},
    )
    return payment


def verify_sandbox_payment(
    db: Session,
    *,
    current_user: User,
    payment_id: UUID,
    payload: VerifySandboxPaymentRequest,
) -> Payment:
    """Verify sandbox payment server-side and record canonical transaction on capture."""
    payment = get_payment_by_id(db, current_user=current_user, payment_id=payment_id)

    if payment.payment_status in {"captured", "failed"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Payment already finalized with status '{payment.payment_status}'.",
        )

    adapter = get_sandbox_provider(payment.provider)
    result = adapter.verify_payment(
        provider_order_id=payment.provider_order_id,
        outcome=payload.outcome,
    )

    payment.provider_payment_id = result.provider_payment_id
    payment.payment_status = result.payment_status
    payment.verified_at = result.verified_at

    if result.payment_status == "captured" and payment.transaction_id is None:
        txn = Transaction(
            user_id=payment.user_id,
            organization_id=payment.organization_id,
            amount_minor=payment.amount_minor,
            currency=payment.currency,
            transaction_type="payment",
            category="sandbox_payment",
            description=payment.reference_note or f"[SANDBOX] {payment.payment_method} payment",
            source="sandbox",
            status="posted",
            occurred_at=result.verified_at,
        )
        db.add(txn)
        db.flush()
        payment.transaction_id = txn.id

    db.add(
        Notification(
            user_id=current_user.id,
            organization_id=payment.organization_id,
            title=f"Sandbox Payment {result.payment_status.title()}",
            message=(
                f"[TEST/SANDBOX] Order {payment.provider_order_id} "
                f"({payment.payment_method}) status: {result.payment_status}."
            ),
            notification_type="payment",
        )
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)
    record_domain_event(
        db,
        event_type="payment.captured" if payment.payment_status == "captured" else "payment.failed",
        source="sandbox",
        user_id=payment.user_id,
        organization_id=payment.organization_id,
        amount_minor=payment.amount_minor,
        currency=payment.currency,
        category="sandbox_payment",
        transaction_id=payment.transaction_id,
        metadata={"provider": payment.provider, "payment_method": payment.payment_method},
    )
    return payment


def get_payment_by_id(db: Session, *, current_user: User, payment_id: UUID) -> Payment:
    """Retrieve a single payment enforcing personal/org access isolation."""
    payment = db.get(Payment, payment_id)
    if payment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment not found.")

    if payment.organization_id is None:
        if payment.user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    else:
        resolve_finance_scope(
            db,
            current_user=current_user,
            organization_id=payment.organization_id,
            required_org_permission="org:read",
        )
    return payment


def list_payment_history(
    db: Session,
    *,
    current_user: User,
    organization_id: UUID | None = None,
    payment_status: str | None = None,
    payment_method: str | None = None,
    search: str | None = None,
    from_date: datetime | None = None,
    to_date: datetime | None = None,
) -> list[Payment]:
    """List payment history for personal account or authorized organization."""
    scope_org_id = resolve_finance_scope(
        db,
        current_user=current_user,
        organization_id=organization_id,
        required_org_permission="org:read",
    )

    query = db.query(Payment)
    if scope_org_id is None:
        query = query.filter(Payment.user_id == current_user.id, Payment.organization_id.is_(None))
    else:
        query = query.filter(Payment.organization_id == scope_org_id)

    if payment_status:
        query = query.filter(Payment.payment_status == payment_status)
    if payment_method:
        query = query.filter(Payment.payment_method == payment_method)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Payment.provider_order_id.ilike(pattern),
                Payment.reference_note.ilike(pattern),
                Payment.payment_method.ilike(pattern),
            )
        )
    if from_date:
        query = query.filter(Payment.created_at >= from_date)
    if to_date:
        query = query.filter(Payment.created_at <= to_date)

    return query.order_by(Payment.created_at.desc()).limit(100).all()


def get_payment_summary(
    db: Session,
    *,
    current_user: User,
    organization_id: UUID | None = None,
) -> PaymentSummaryResponse:
    """Compute aggregated payment totals and method breakdown."""
    records = list_payment_history(db, current_user=current_user, organization_id=organization_id)
    captured_amount = 0
    pending_count = 0
    failed_count = 0
    by_method: dict[str, int] = {}

    for rec in records:
        by_method[rec.payment_method] = by_method.get(rec.payment_method, 0) + rec.amount_minor
        if rec.payment_status == "captured":
            captured_amount += rec.amount_minor
        elif rec.payment_status in {"created", "authorized"}:
            pending_count += 1
        elif rec.payment_status == "failed":
            failed_count += 1

    return PaymentSummaryResponse(
        total_count=len(records),
        captured_amount_minor=captured_amount,
        pending_count=pending_count,
        failed_count=failed_count,
        by_method=by_method,
    )


def search_transactions(
    db: Session,
    *,
    current_user: User,
    organization_id: UUID | None = None,
    transaction_type: str | None = None,
    category: str | None = None,
    source: str | None = None,
    search: str | None = None,
    from_date: datetime | None = None,
    to_date: datetime | None = None,
) -> list[Transaction]:
    """Search canonical transactions scoped to personal or organization records."""
    scope_org_id = resolve_finance_scope(
        db,
        current_user=current_user,
        organization_id=organization_id,
        required_org_permission="org:read",
    )

    query = db.query(Transaction)
    if scope_org_id is None:
        query = query.filter(
            Transaction.user_id == current_user.id,
            Transaction.organization_id.is_(None),
        )
    else:
        query = query.filter(Transaction.organization_id == scope_org_id)

    if transaction_type:
        query = query.filter(Transaction.transaction_type == transaction_type)
    if category:
        query = query.filter(Transaction.category == category)
    if source:
        query = query.filter(Transaction.source == source)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Transaction.description.ilike(pattern),
                Transaction.category.ilike(pattern),
            )
        )
    if from_date:
        query = query.filter(Transaction.occurred_at >= from_date)
    if to_date:
        query = query.filter(Transaction.occurred_at <= to_date)

    return query.order_by(Transaction.occurred_at.desc()).limit(200).all()

