"""Financial Management REST API endpoints (/api/v1/finance)."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.finance.schemas import (
    BudgetCreateRequest,
    BudgetStatusResponse,
    BudgetUpdateRequest,
    FinancialReportResponse,
    FinancialSummaryResponse,
    IncomeCreateRequest,
    IncomeResponse,
)
from app.modules.finance.service import (
    create_income,
    create_or_update_budget,
    delete_budget,
    delete_income,
    get_financial_report,
    get_financial_summary,
    list_budgets,
    list_income,
    update_budget,
)
from app.modules.users.models import User

router = APIRouter(prefix="/finance", tags=["finance"])


@router.post("/income", response_model=IncomeResponse, status_code=status.HTTP_201_CREATED)
def add_income(
    payload: IncomeCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> IncomeResponse:
    """Record an income entry."""
    rec = create_income(db, current_user=current_user, payload=payload)
    return IncomeResponse.model_validate(rec)


@router.get("/income", response_model=list[IncomeResponse])
def get_income(
    organization_id: UUID | None = Query(default=None),
    from_date: datetime | None = Query(default=None),
    to_date: datetime | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[IncomeResponse]:
    """List income records."""
    rows = list_income(
        db,
        current_user=current_user,
        organization_id=organization_id,
        from_date=from_date,
        to_date=to_date,
    )
    return [IncomeResponse.model_validate(r) for r in rows]


@router.delete("/income/{income_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_income(
    income_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Delete an income record."""
    delete_income(db, current_user=current_user, income_id=income_id)


@router.post("/budgets", response_model=BudgetStatusResponse, status_code=status.HTTP_201_CREATED)
def set_budget(
    payload: BudgetCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BudgetStatusResponse:
    """Create or update a monthly category budget."""
    return create_or_update_budget(db, current_user=current_user, payload=payload)


@router.get("/budgets", response_model=list[BudgetStatusResponse])
def get_budgets(
    organization_id: UUID | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    year: int | None = Query(default=None, ge=2020, le=2100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[BudgetStatusResponse]:
    """List monthly budgets with live utilization."""
    return list_budgets(
        db,
        current_user=current_user,
        organization_id=organization_id,
        month=month,
        year=year,
    )


@router.put("/budgets/{budget_id}", response_model=BudgetStatusResponse)
def edit_budget(
    budget_id: UUID,
    payload: BudgetUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BudgetStatusResponse:
    """Update a budget's monthly limit or threshold."""
    return update_budget(db, current_user=current_user, budget_id=budget_id, payload=payload)


@router.delete("/budgets/{budget_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_budget(
    budget_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Delete a budget."""
    delete_budget(db, current_user=current_user, budget_id=budget_id)


@router.get("/summary", response_model=FinancialSummaryResponse)
def summary(
    organization_id: UUID | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    year: int | None = Query(default=None, ge=2020, le=2100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FinancialSummaryResponse:
    """Get calculated income, expense, and net balance summary."""
    return get_financial_summary(
        db,
        current_user=current_user,
        organization_id=organization_id,
        month=month,
        year=year,
    )


@router.get("/reports", response_model=FinancialReportResponse)
def reports(
    organization_id: UUID | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    year: int | None = Query(default=None, ge=2020, le=2100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FinancialReportResponse:
    """Get monthly financial report and category/source breakdowns."""
    return get_financial_report(
        db,
        current_user=current_user,
        organization_id=organization_id,
        month=month,
        year=year,
    )

