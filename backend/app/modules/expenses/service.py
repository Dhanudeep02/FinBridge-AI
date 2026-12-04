"""Service logic for Expense Tracking, custom categories, budget alerts, and analytics."""

from datetime import datetime, timezone
import re
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.events.publisher import record_domain_event
from app.modules.auth.scope import resolve_finance_scope
from app.modules.expenses.models import Expense, ExpenseCategory
from app.modules.expenses.schemas import (
    CategoryCreateRequest,
    CategoryResponse,
    CategorySummaryItem,
    ExpenseAnalyticsResponse,
    ExpenseCreateRequest,
    ExpenseUpdateRequest,
    MonthlyExpensePoint,
)
from app.modules.finance.models import Budget
from app.modules.notifications.models import Notification
from app.modules.payments.models import Transaction
from app.modules.users.models import User

SYSTEM_CATEGORIES: tuple[tuple[str, str, str], ...] = (
    ("Food", "food", "#ea580c"),
    ("Transport", "transport", "#0284c7"),
    ("Shopping", "shopping", "#7c3aed"),
    ("Utilities", "utilities", "#0d9488"),
    ("Healthcare", "healthcare", "#dc2626"),
    ("Education", "education", "#2563eb"),
    ("Rent", "rent", "#4f46e5"),
    ("Business Supplies", "business-supplies", "#16a34a"),
    ("Other", "other", "#64748b"),
)


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")
    return slug or "custom"


def list_categories(
    db: Session,
    *,
    current_user: User,
    organization_id: UUID | None = None,
) -> list[CategoryResponse]:
    """Return built-in categories plus user/organization custom categories."""
    scope_org_id = resolve_finance_scope(
        db,
        current_user=current_user,
        organization_id=organization_id,
        required_org_permission="org:read",
    )

    items: list[CategoryResponse] = [
        CategoryResponse(name=name, slug=slug, color_hex=color, is_system=True)
        for name, slug, color in SYSTEM_CATEGORIES
    ]

    query = db.query(ExpenseCategory)
    if scope_org_id is None:
        query = query.filter(
            ExpenseCategory.user_id == current_user.id,
            ExpenseCategory.organization_id.is_(None),
        )
    else:
        query = query.filter(ExpenseCategory.organization_id == scope_org_id)

    for custom in query.order_by(ExpenseCategory.name.asc()).all():
        items.append(
            CategoryResponse(
                id=custom.id,
                name=custom.name,
                slug=custom.slug,
                color_hex=custom.color_hex,
                is_system=False,
                organization_id=custom.organization_id,
            )
        )
    return items


def create_custom_category(
    db: Session,
    *,
    current_user: User,
    payload: CategoryCreateRequest,
) -> ExpenseCategory:
    """Create a custom category scoped to personal user or organization."""
    scope_org_id = resolve_finance_scope(
        db,
        current_user=current_user,
        organization_id=payload.organization_id,
        required_org_permission="operations:record",
    )
    slug = _slugify(payload.name)

    existing_query = db.query(ExpenseCategory).filter(ExpenseCategory.slug == slug)
    if scope_org_id is None:
        existing_query = existing_query.filter(
            ExpenseCategory.user_id == current_user.id,
            ExpenseCategory.organization_id.is_(None),
        )
    else:
        existing_query = existing_query.filter(ExpenseCategory.organization_id == scope_org_id)

    if existing_query.first() is not None or any(s == slug for _, s, _ in SYSTEM_CATEGORIES):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Category already exists.",
        )

    cat = ExpenseCategory(
        user_id=current_user.id,
        organization_id=scope_org_id,
        name=payload.name,
        slug=slug,
        color_hex=payload.color_hex,
        is_system=False,
    )
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


def _check_budget_threshold_alert(
    db: Session,
    *,
    user_id: UUID,
    organization_id: UUID | None,
    category_name: str,
    incurred_at: datetime,
) -> None:
    """Create a notification when monthly category expenses cross a configured budget threshold."""
    dt = incurred_at if incurred_at.tzinfo else incurred_at.replace(tzinfo=timezone.utc)
    budget_q = db.query(Budget).filter(
        Budget.month == dt.month,
        Budget.year == dt.year,
    )
    if organization_id is None:
        budget_q = budget_q.filter(Budget.user_id == user_id, Budget.organization_id.is_(None))
    else:
        budget_q = budget_q.filter(Budget.organization_id == organization_id)

    budgets = budget_q.all()
    matching = [b for b in budgets if b.category.lower() == category_name.lower()]
    if not matching:
        return

    month_start = datetime(dt.year, dt.month, 1, tzinfo=timezone.utc)
    if dt.month == 12:
        next_month = datetime(dt.year + 1, 1, 1, tzinfo=timezone.utc)
    else:
        next_month = datetime(dt.year, dt.month + 1, 1, tzinfo=timezone.utc)

    exp_q = db.query(Expense).filter(
        Expense.incurred_at >= month_start,
        Expense.incurred_at < next_month,
    )
    if organization_id is None:
        exp_q = exp_q.filter(Expense.user_id == user_id, Expense.organization_id.is_(None))
    else:
        exp_q = exp_q.filter(Expense.organization_id == organization_id)

    spent_minor = sum(
        e.amount_minor for e in exp_q.all() if e.category_name.lower() == category_name.lower()
    )

    for budget in matching:
        pct = int((spent_minor * 100) / budget.monthly_limit_minor)
        if pct >= 100:
            db.add(
                Notification(
                    user_id=user_id,
                    organization_id=organization_id,
                    title=f"Budget Exceeded: {budget.category}",
                    message=f"{budget.category} spending reached {pct}% of your monthly budget.",
                    notification_type="budget_alert",
                )
            )
        elif pct >= budget.alert_threshold_pct:
            db.add(
                Notification(
                    user_id=user_id,
                    organization_id=organization_id,
                    title=f"Budget Alert: {budget.category}",
                    message=f"{budget.category} spending reached {pct}% of your monthly limit.",
                    notification_type="budget_alert",
                )
            )


def create_expense(
    db: Session,
    *,
    current_user: User,
    payload: ExpenseCreateRequest,
) -> Expense:
    """Create an expense and its canonical transaction record."""
    scope_org_id = resolve_finance_scope(
        db,
        current_user=current_user,
        organization_id=payload.organization_id,
        required_org_permission="operations:record",
    )
    incurred_at = payload.incurred_at or datetime.now(timezone.utc)
    if incurred_at.tzinfo is None:
        incurred_at = incurred_at.replace(tzinfo=timezone.utc)

    txn = Transaction(
        user_id=current_user.id,
        organization_id=scope_org_id,
        amount_minor=payload.amount_minor,
        currency=payload.currency,
        transaction_type="expense",
        category=payload.category_name,
        description=payload.description or payload.merchant_name or payload.category_name,
        source="user",
        status="posted",
        occurred_at=incurred_at,
    )
    db.add(txn)
    db.flush()

    expense = Expense(
        transaction_id=txn.id,
        user_id=current_user.id,
        organization_id=scope_org_id,
        category_id=payload.category_id,
        category_name=payload.category_name,
        merchant_name=payload.merchant_name,
        description=payload.description,
        amount_minor=payload.amount_minor,
        currency=payload.currency,
        payment_method=payload.payment_method,
        incurred_at=incurred_at,
    )
    db.add(expense)
    db.flush()

    _check_budget_threshold_alert(
        db,
        user_id=current_user.id,
        organization_id=scope_org_id,
        category_name=payload.category_name,
        incurred_at=incurred_at,
    )

    db.commit()
    db.refresh(expense)
    record_domain_event(
        db,
        event_type="expense.created",
        source="user",
        user_id=expense.user_id,
        organization_id=expense.organization_id,
        amount_minor=expense.amount_minor,
        currency=expense.currency,
        category=expense.category_name,
        transaction_id=expense.transaction_id,
        metadata={"payment_method": expense.payment_method},
    )
    return expense


def _get_scoped_expense(db: Session, *, current_user: User, expense_id: UUID, perm: str) -> Expense:
    expense = db.get(Expense, expense_id)
    if expense is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Expense not found.")

    if expense.organization_id is None:
        if expense.user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    else:
        resolve_finance_scope(
            db,
            current_user=current_user,
            organization_id=expense.organization_id,
            required_org_permission=perm,
        )
    return expense


def list_expenses(
    db: Session,
    *,
    current_user: User,
    organization_id: UUID | None = None,
    category: str | None = None,
    from_date: datetime | None = None,
    to_date: datetime | None = None,
    search: str | None = None,
) -> list[Expense]:
    """List expenses filtered by scope, category, date range, and text."""
    scope_org_id = resolve_finance_scope(
        db,
        current_user=current_user,
        organization_id=organization_id,
        required_org_permission="org:read",
    )

    query = db.query(Expense)
    if scope_org_id is None:
        query = query.filter(Expense.user_id == current_user.id, Expense.organization_id.is_(None))
    else:
        query = query.filter(Expense.organization_id == scope_org_id)

    if category:
        query = query.filter(Expense.category_name.ilike(category.strip()))
    if from_date:
        query = query.filter(Expense.incurred_at >= from_date)
    if to_date:
        query = query.filter(Expense.incurred_at <= to_date)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Expense.description.ilike(pattern),
                Expense.merchant_name.ilike(pattern),
                Expense.category_name.ilike(pattern),
            )
        )

    return query.order_by(Expense.incurred_at.desc()).limit(200).all()


def update_expense(
    db: Session,
    *,
    current_user: User,
    expense_id: UUID,
    payload: ExpenseUpdateRequest,
) -> Expense:
    """Update an expense and synchronize its canonical transaction."""
    expense = _get_scoped_expense(
        db,
        current_user=current_user,
        expense_id=expense_id,
        perm="operations:record",
    )
    incurred_at = payload.incurred_at or expense.incurred_at
    if incurred_at.tzinfo is None:
        incurred_at = incurred_at.replace(tzinfo=timezone.utc)

    expense.amount_minor = payload.amount_minor
    expense.category_name = payload.category_name
    expense.category_id = payload.category_id
    expense.merchant_name = payload.merchant_name
    expense.description = payload.description
    expense.payment_method = payload.payment_method
    expense.incurred_at = incurred_at

    txn = db.get(Transaction, expense.transaction_id)
    if txn is not None:
        txn.amount_minor = payload.amount_minor
        txn.category = payload.category_name
        txn.description = payload.description or payload.merchant_name or payload.category_name
        txn.occurred_at = incurred_at
        db.add(txn)

    db.add(expense)
    db.commit()
    db.refresh(expense)
    record_domain_event(
        db,
        event_type="expense.created",
        source="user",
        user_id=expense.user_id,
        organization_id=expense.organization_id,
        amount_minor=expense.amount_minor,
        currency=expense.currency,
        category=expense.category_name,
        transaction_id=expense.transaction_id,
        metadata={"payment_method": expense.payment_method},
    )
    return expense


def delete_expense(
    db: Session,
    *,
    current_user: User,
    expense_id: UUID,
) -> None:
    """Delete an expense and its linked transaction."""
    expense = _get_scoped_expense(
        db,
        current_user=current_user,
        expense_id=expense_id,
        perm="operations:manage",
    )
    txn = db.get(Transaction, expense.transaction_id)
    db.delete(expense)
    if txn is not None:
        db.delete(txn)
    db.commit()


def get_expense_analytics(
    db: Session,
    *,
    current_user: User,
    organization_id: UUID | None = None,
    from_date: datetime | None = None,
    to_date: datetime | None = None,
) -> ExpenseAnalyticsResponse:
    """Compute category-wise totals and monthly chart series."""
    expenses = list_expenses(
        db,
        current_user=current_user,
        organization_id=organization_id,
        from_date=from_date,
        to_date=to_date,
    )

    cat_totals: dict[str, tuple[int, int]] = {}
    monthly_totals: dict[str, int] = {}
    total_minor = 0

    for exp in expenses:
        total_minor += exp.amount_minor
        prev_amt, prev_cnt = cat_totals.get(exp.category_name, (0, 0))
        cat_totals[exp.category_name] = (prev_amt + exp.amount_minor, prev_cnt + 1)

        dt = exp.incurred_at if exp.incurred_at.tzinfo else exp.incurred_at.replace(tzinfo=timezone.utc)
        m_key = f"{dt.year:04d}-{dt.month:02d}"
        monthly_totals[m_key] = monthly_totals.get(m_key, 0) + exp.amount_minor

    by_category = [
        CategorySummaryItem(category_name=name, total_minor=amt, count=cnt)
        for name, (amt, cnt) in sorted(cat_totals.items(), key=lambda x: x[1][0], reverse=True)
    ]

    monthly_series = [
        MonthlyExpensePoint(
            month_key=key,
            label=datetime.strptime(key, "%Y-%m").strftime("%b %Y"),
            total_minor=val,
        )
        for key, val in sorted(monthly_totals.items())
    ]

    return ExpenseAnalyticsResponse(
        total_minor=total_minor,
        expense_count=len(expenses),
        by_category=by_category,
        monthly_series=monthly_series,
    )

