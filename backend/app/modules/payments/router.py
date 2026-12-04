"""Digital Payments REST API endpoints (/api/v1/payments)."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.payments.schemas import (
    CreateSandboxOrderRequest,
    PaymentResponse,
    PaymentSummaryResponse,
    TransactionResponse,
    VerifySandboxPaymentRequest,
)
from app.modules.payments.service import (
    create_sandbox_order,
    get_payment_by_id,
    get_payment_summary,
    list_payment_history,
    search_transactions,
    verify_sandbox_payment,
)
from app.modules.users.models import User

router = APIRouter(prefix="/payments", tags=["payments"])


@router.post("/create-order", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
def create_order(
    payload: CreateSandboxOrderRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PaymentResponse:
    """Create a sandbox/test payment order (no real money movement)."""
    payment = create_sandbox_order(db, current_user=current_user, payload=payload)
    return PaymentResponse.model_validate(payment)


@router.get("/history", response_model=list[PaymentResponse])
def history(
    organization_id: UUID | None = Query(default=None),
    payment_status: str | None = Query(default=None),
    payment_method: str | None = Query(default=None),
    search: str | None = Query(default=None),
    from_date: datetime | None = Query(default=None),
    to_date: datetime | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[PaymentResponse]:
    """List and filter sandbox payment history."""
    rows = list_payment_history(
        db,
        current_user=current_user,
        organization_id=organization_id,
        payment_status=payment_status,
        payment_method=payment_method,
        search=search,
        from_date=from_date,
        to_date=to_date,
    )
    return [PaymentResponse.model_validate(row) for row in rows]


@router.get("/summary", response_model=PaymentSummaryResponse)
def summary(
    organization_id: UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PaymentSummaryResponse:
    """Get sandbox payment summary totals."""
    return get_payment_summary(db, current_user=current_user, organization_id=organization_id)


@router.get("/transactions", response_model=list[TransactionResponse])
def transactions(
    organization_id: UUID | None = Query(default=None),
    transaction_type: str | None = Query(default=None),
    category: str | None = Query(default=None),
    source: str | None = Query(default=None),
    search: str | None = Query(default=None),
    from_date: datetime | None = Query(default=None),
    to_date: datetime | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[TransactionResponse]:
    """Search and filter canonical transactions."""
    rows = search_transactions(
        db,
        current_user=current_user,
        organization_id=organization_id,
        transaction_type=transaction_type,
        category=category,
        source=source,
        search=search,
        from_date=from_date,
        to_date=to_date,
    )
    return [TransactionResponse.model_validate(row) for row in rows]


@router.get("/{payment_id}", response_model=PaymentResponse)
def payment_detail(
    payment_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PaymentResponse:
    """Get single payment details."""
    payment = get_payment_by_id(db, current_user=current_user, payment_id=payment_id)
    return PaymentResponse.model_validate(payment)


@router.post("/{payment_id}/verify", response_model=PaymentResponse)
def verify_payment(
    payment_id: UUID,
    payload: VerifySandboxPaymentRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PaymentResponse:
    """Verify sandbox payment status server-side."""
    payment = verify_sandbox_payment(
        db,
        current_user=current_user,
        payment_id=payment_id,
        payload=payload,
    )
    return PaymentResponse.model_validate(payment)

