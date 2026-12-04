"""Expense Tracking REST API endpoints (/api/v1/expenses)."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.expenses.schemas import (
    CategoryCreateRequest,
    CategoryResponse,
    ExpenseAnalyticsResponse,
    ExpenseCreateRequest,
    ExpenseResponse,
    ExpenseUpdateRequest,
)
from app.modules.expenses.service import (
    _get_scoped_expense,
    create_custom_category,
    create_expense,
    delete_expense,
    get_expense_analytics,
    list_categories,
    list_expenses,
    update_expense,
)
from app.modules.users.models import User

router = APIRouter(prefix="/expenses", tags=["expenses"])


@router.get("/categories", response_model=list[CategoryResponse])
def get_categories(
    organization_id: UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[CategoryResponse]:
    """List built-in and custom expense categories."""
    return list_categories(db, current_user=current_user, organization_id=organization_id)


@router.post("/categories", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def add_category(
    payload: CategoryCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CategoryResponse:
    """Create a custom expense category."""
    cat = create_custom_category(db, current_user=current_user, payload=payload)
    return CategoryResponse(
        id=cat.id,
        name=cat.name,
        slug=cat.slug,
        color_hex=cat.color_hex,
        is_system=False,
        organization_id=cat.organization_id,
    )


@router.get("/analytics", response_model=ExpenseAnalyticsResponse)
def analytics(
    organization_id: UUID | None = Query(default=None),
    from_date: datetime | None = Query(default=None),
    to_date: datetime | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ExpenseAnalyticsResponse:
    """Get category-wise totals and monthly expense chart series."""
    return get_expense_analytics(
        db,
        current_user=current_user,
        organization_id=organization_id,
        from_date=from_date,
        to_date=to_date,
    )


@router.post("", response_model=ExpenseResponse, status_code=status.HTTP_201_CREATED)
def add_expense(
    payload: ExpenseCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ExpenseResponse:
    """Add a new expense record."""
    exp = create_expense(db, current_user=current_user, payload=payload)
    return ExpenseResponse.model_validate(exp)


@router.get("", response_model=list[ExpenseResponse])
def get_expenses(
    organization_id: UUID | None = Query(default=None),
    category: str | None = Query(default=None),
    from_date: datetime | None = Query(default=None),
    to_date: datetime | None = Query(default=None),
    search: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ExpenseResponse]:
    """List expenses with optional category, date, and search filters."""
    rows = list_expenses(
        db,
        current_user=current_user,
        organization_id=organization_id,
        category=category,
        from_date=from_date,
        to_date=to_date,
        search=search,
    )
    return [ExpenseResponse.model_validate(r) for r in rows]


@router.get("/{expense_id}", response_model=ExpenseResponse)
def get_expense_detail(
    expense_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ExpenseResponse:
    """Get a single expense record."""
    exp = _get_scoped_expense(db, current_user=current_user, expense_id=expense_id, perm="org:read")
    return ExpenseResponse.model_validate(exp)


@router.put("/{expense_id}", response_model=ExpenseResponse)
def edit_expense(
    expense_id: UUID,
    payload: ExpenseUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ExpenseResponse:
    """Edit an existing expense record."""
    exp = update_expense(db, current_user=current_user, expense_id=expense_id, payload=payload)
    return ExpenseResponse.model_validate(exp)


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_expense(
    expense_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Delete an expense record."""
    delete_expense(db, current_user=current_user, expense_id=expense_id)

