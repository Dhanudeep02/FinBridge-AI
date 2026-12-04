"""Service logic for Income, Budgets, Balance Summaries, and Financial Reports."""

from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.events.publisher import record_domain_event
from app.modules.auth.scope import resolve_finance_scope
from app.modules.expenses.models import Expense
from app.modules.finance.models import Budget, IncomeRecord
from app.modules.finance.schemas import (
    BudgetCreateRequest,
    BudgetStatusResponse,
    BudgetUpdateRequest,
    FinancialReportResponse,
    FinancialSummaryResponse,
    IncomeCreateRequest,
    MonthlyCashflowPoint,
)
from app.modules.payments.models import Transaction
from app.modules.users.models import User


def create_income(
    db: Session,
    *,
    current_user: User,
    payload: IncomeCreateRequest,
) -> IncomeRecord:
    """Create an income record and canonical transaction."""
    scope_org_id = resolve_finance_scope(
        db,
        current_user=current_user,
        organization_id=payload.organization_id,
        required_org_permission="operations:record",
    )
    received_at = payload.received_at or datetime.now(timezone.utc)
    if received_at.tzinfo is None:
        received_at = received_at.replace(tzinfo=timezone.utc)

    txn = Transaction(
        user_id=current_user.id,
        organization_id=scope_org_id,
        amount_minor=payload.amount_minor,
        currency=payload.currency,
        transaction_type="income",
        category=payload.income_source,
        description=payload.title,
        source="user",
        status="posted",
        occurred_at=received_at,
    )
    db.add(txn)
    db.flush()

    record = IncomeRecord(
        transaction_id=txn.id,
        user_id=current_user.id,
        organization_id=scope_org_id,
        title=payload.title,
        income_source=payload.income_source,
        amount_minor=payload.amount_minor,
        currency=payload.currency,
        notes=payload.notes,
        received_at=received_at,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    record_domain_event(
        db,
        event_type="income.created",
        source="user",
        user_id=record.user_id,
        organization_id=record.organization_id,
        amount_minor=record.amount_minor,
        currency=record.currency,
        category=record.income_source,
        transaction_id=record.transaction_id,
        metadata={"title": record.title},
    )
    return record


def list_income(
    db: Session,
    *,
    current_user: User,
    organization_id: UUID | None = None,
    from_date: datetime | None = None,
    to_date: datetime | None = None,
) -> list[IncomeRecord]:
    """List income records for personal or organization scope."""
    scope_org_id = resolve_finance_scope(
        db,
        current_user=current_user,
        organization_id=organization_id,
        required_org_permission="org:read",
    )
    query = db.query(IncomeRecord)
    if scope_org_id is None:
        query = query.filter(
            IncomeRecord.user_id == current_user.id,
            IncomeRecord.organization_id.is_(None),
        )
    else:
        query = query.filter(IncomeRecord.organization_id == scope_org_id)

    if from_date:
        query = query.filter(IncomeRecord.received_at >= from_date)
    if to_date:
        query = query.filter(IncomeRecord.received_at <= to_date)

    return query.order_by(IncomeRecord.received_at.desc()).limit(200).all()


def delete_income(db: Session, *, current_user: User, income_id: UUID) -> None:
    """Delete an income record and its canonical transaction."""
    record = db.get(IncomeRecord, income_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Income record not found.")

    if record.organization_id is None:
        if record.user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    else:
        resolve_finance_scope(
            db,
            current_user=current_user,
            organization_id=record.organization_id,
            required_org_permission="operations:manage",
        )

    txn = db.get(Transaction, record.transaction_id)
    db.delete(record)
    if txn is not None:
        db.delete(txn)
    db.commit()


def _month_bounds(year: int, month: int) -> tuple[datetime, datetime]:
    start = datetime(year, month, 1, tzinfo=timezone.utc)
    if month == 12:
        end = datetime(year + 1, 1, 1, tzinfo=timezone.utc)
    else:
        end = datetime(year, month + 1, 1, tzinfo=timezone.utc)
    return start, end


def _compute_budget_status(db: Session, budget: Budget) -> BudgetStatusResponse:
    start, end = _month_bounds(budget.year, budget.month)
    exp_q = db.query(Expense).filter(Expense.incurred_at >= start, Expense.incurred_at < end)
    if budget.organization_id is None:
        exp_q = exp_q.filter(Expense.user_id == budget.user_id, Expense.organization_id.is_(None))
    else:
        exp_q = exp_q.filter(Expense.organization_id == budget.organization_id)

    spent_minor = sum(
        e.amount_minor for e in exp_q.all() if e.category_name.lower() == budget.category.lower()
    )
    remaining_minor = budget.monthly_limit_minor - spent_minor
    utilization_pct = round((spent_minor * 100.0) / budget.monthly_limit_minor, 1)

    if utilization_pct >= 100.0:
        b_status = "exceeded"
    elif utilization_pct >= budget.alert_threshold_pct:
        b_status = "warning"
    else:
        b_status = "ok"

    return BudgetStatusResponse(
        id=budget.id,
        user_id=budget.user_id,
        organization_id=budget.organization_id,
        category=budget.category,
        monthly_limit_minor=budget.monthly_limit_minor,
        alert_threshold_pct=budget.alert_threshold_pct,
        currency=budget.currency,
        month=budget.month,
        year=budget.year,
        spent_minor=spent_minor,
        remaining_minor=remaining_minor,
        utilization_pct=utilization_pct,
        status=b_status,
        created_at=budget.created_at,
    )


def create_or_update_budget(
    db: Session,
    *,
    current_user: User,
    payload: BudgetCreateRequest,
) -> BudgetStatusResponse:
    """Create a monthly budget (or update existing one for same scope/category/period)."""
    scope_org_id = resolve_finance_scope(
        db,
        current_user=current_user,
        organization_id=payload.organization_id,
        required_org_permission="operations:record",
    )

    q = db.query(Budget).filter(Budget.month == payload.month, Budget.year == payload.year)
    if scope_org_id is None:
        q = q.filter(Budget.user_id == current_user.id, Budget.organization_id.is_(None))
    else:
        q = q.filter(Budget.organization_id == scope_org_id)

    existing = next(
        (b for b in q.all() if b.category.lower() == payload.category.lower()),
        None,
    )
    if existing is not None:
        existing.monthly_limit_minor = payload.monthly_limit_minor
        existing.alert_threshold_pct = payload.alert_threshold_pct
        db.add(existing)
        db.commit()
        db.refresh(existing)
        return _compute_budget_status(db, existing)

    budget = Budget(
        user_id=current_user.id,
        organization_id=scope_org_id,
        category=payload.category,
        monthly_limit_minor=payload.monthly_limit_minor,
        alert_threshold_pct=payload.alert_threshold_pct,
        currency=payload.currency.strip().upper(),
        month=payload.month,
        year=payload.year,
    )
    db.add(budget)
    db.commit()
    db.refresh(budget)
    return _compute_budget_status(db, budget)


def list_budgets(
    db: Session,
    *,
    current_user: User,
    organization_id: UUID | None = None,
    month: int | None = None,
    year: int | None = None,
) -> list[BudgetStatusResponse]:
    """List budgets with live utilization computed from recorded expenses."""
    scope_org_id = resolve_finance_scope(
        db,
        current_user=current_user,
        organization_id=organization_id,
        required_org_permission="org:read",
    )
    now = datetime.now(timezone.utc)
    target_month = month or now.month
    target_year = year or now.year

    q = db.query(Budget).filter(Budget.month == target_month, Budget.year == target_year)
    if scope_org_id is None:
        q = q.filter(Budget.user_id == current_user.id, Budget.organization_id.is_(None))
    else:
        q = q.filter(Budget.organization_id == scope_org_id)

    return [_compute_budget_status(db, b) for b in q.order_by(Budget.category.asc()).all()]


def update_budget(
    db: Session,
    *,
    current_user: User,
    budget_id: UUID,
    payload: BudgetUpdateRequest,
) -> BudgetStatusResponse:
    """Update a budget's limit or threshold."""
    budget = db.get(Budget, budget_id)
    if budget is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Budget not found.")

    if budget.organization_id is None:
        if budget.user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    else:
        resolve_finance_scope(
            db,
            current_user=current_user,
            organization_id=budget.organization_id,
            required_org_permission="operations:manage",
        )

    budget.monthly_limit_minor = payload.monthly_limit_minor
    budget.alert_threshold_pct = payload.alert_threshold_pct
    db.add(budget)
    db.commit()
    db.refresh(budget)
    return _compute_budget_status(db, budget)


def delete_budget(db: Session, *, current_user: User, budget_id: UUID) -> None:
    """Delete a budget."""
    budget = db.get(Budget, budget_id)
    if budget is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Budget not found.")
    if budget.organization_id is None:
        if budget.user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    else:
        resolve_finance_scope(
            db,
            current_user=current_user,
            organization_id=budget.organization_id,
            required_org_permission="operations:manage",
        )
    db.delete(budget)
    db.commit()


def get_financial_summary(
    db: Session,
    *,
    current_user: User,
    organization_id: UUID | None = None,
    month: int | None = None,
    year: int | None = None,
) -> FinancialSummaryResponse:
    """Compute overall and monthly balance summaries strictly from recorded records."""
    scope_org_id = resolve_finance_scope(
        db,
        current_user=current_user,
        organization_id=organization_id,
        required_org_permission="org:read",
    )
    now = datetime.now(timezone.utc)
    target_month = month or now.month
    target_year = year or now.year
    m_start, m_end = _month_bounds(target_year, target_month)

    incomes = list_income(db, current_user=current_user, organization_id=scope_org_id)
    exp_q = db.query(Expense)
    if scope_org_id is None:
        exp_q = exp_q.filter(Expense.user_id == current_user.id, Expense.organization_id.is_(None))
    else:
        exp_q = exp_q.filter(Expense.organization_id == scope_org_id)
    expenses = exp_q.all()

    total_income = sum(i.amount_minor for i in incomes)
    total_expense = sum(e.amount_minor for e in expenses)

    monthly_income = 0
    for inc in incomes:
        dt = inc.received_at if inc.received_at.tzinfo else inc.received_at.replace(tzinfo=timezone.utc)
        if m_start <= dt < m_end:
            monthly_income += inc.amount_minor

    monthly_expense = 0
    for exp in expenses:
        dt = exp.incurred_at if exp.incurred_at.tzinfo else exp.incurred_at.replace(tzinfo=timezone.utc)
        if m_start <= dt < m_end:
            monthly_expense += exp.amount_minor

    budgets = list_budgets(
        db,
        current_user=current_user,
        organization_id=scope_org_id,
        month=target_month,
        year=target_year,
    )
    at_risk = sum(1 for b in budgets if b.status in {"warning", "exceeded"})

    return FinancialSummaryResponse(
        currency="INR",
        month=target_month,
        year=target_year,
        total_income_minor=total_income,
        total_expense_minor=total_expense,
        net_balance_minor=total_income - total_expense,
        monthly_income_minor=monthly_income,
        monthly_expense_minor=monthly_expense,
        monthly_net_minor=monthly_income - monthly_expense,
        active_budgets_count=len(budgets),
        budgets_at_risk_count=at_risk,
    )


def get_financial_report(
    db: Session,
    *,
    current_user: User,
    organization_id: UUID | None = None,
    month: int | None = None,
    year: int | None = None,
) -> FinancialReportResponse:
    """Build monthly cash-flow report and category/source breakdowns."""
    summary = get_financial_summary(
        db,
        current_user=current_user,
        organization_id=organization_id,
        month=month,
        year=year,
    )
    incomes = list_income(db, current_user=current_user, organization_id=organization_id)
    exp_q = db.query(Expense)
    if organization_id is None:
        exp_q = exp_q.filter(Expense.user_id == current_user.id, Expense.organization_id.is_(None))
    else:
        exp_q = exp_q.filter(Expense.organization_id == organization_id)
    expenses = exp_q.all()

    monthly_map: dict[str, list[int]] = {}
    income_by_source: dict[str, int] = {}
    expense_by_category: dict[str, int] = {}

    for inc in incomes:
        dt = inc.received_at if inc.received_at.tzinfo else inc.received_at.replace(tzinfo=timezone.utc)
        key = f"{dt.year:04d}-{dt.month:02d}"
        pair = monthly_map.setdefault(key, [0, 0])
        pair[0] += inc.amount_minor
        income_by_source[inc.income_source] = income_by_source.get(inc.income_source, 0) + inc.amount_minor

    for exp in expenses:
        dt = exp.incurred_at if exp.incurred_at.tzinfo else exp.incurred_at.replace(tzinfo=timezone.utc)
        key = f"{dt.year:04d}-{dt.month:02d}"
        pair = monthly_map.setdefault(key, [0, 0])
        pair[1] += exp.amount_minor
        expense_by_category[exp.category_name] = (
            expense_by_category.get(exp.category_name, 0) + exp.amount_minor
        )

    monthly_breakdown = [
        MonthlyCashflowPoint(
            month_key=key,
            label=datetime.strptime(key, "%Y-%m").strftime("%b %Y"),
            income_minor=vals[0],
            expense_minor=vals[1],
            net_minor=vals[0] - vals[1],
        )
        for key, vals in sorted(monthly_map.items())
    ]

    return FinancialReportResponse(
        summary=summary,
        monthly_breakdown=monthly_breakdown,
        expense_by_category=expense_by_category,
        income_by_source=income_by_source,
    )

