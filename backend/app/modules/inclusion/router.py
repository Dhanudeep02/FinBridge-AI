"""Financial Inclusion REST API endpoints (/api/v1/inclusion)."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.finance.service import get_financial_summary
from app.modules.inclusion.content import GLOSSARY_TERMS, LITERACY_LESSONS
from app.modules.inclusion.models import LiteracyProgress
from app.modules.inclusion.schemas import (
    BudgetGuidanceResponse,
    GlossaryTermResponse,
    LiteracyLessonResponse,
    SimpleDashboardResponse,
)
from app.modules.users.models import User

router = APIRouter(prefix="/inclusion", tags=["inclusion"])


def _resolve_lang(requested: str | None, user: User) -> str:
    candidate = (requested or user.preferred_language or "en").lower()
    return candidate if candidate in {"en", "hi", "te"} else "en"


@router.get("/simple-dashboard", response_model=SimpleDashboardResponse)
def simple_dashboard(
    lang: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SimpleDashboardResponse:
    """Easy-to-understand personal summary with plain guidance."""
    resolved_lang = _resolve_lang(lang, current_user)
    now = datetime.now(timezone.utc)
    summary = get_financial_summary(
        db,
        current_user=current_user,
        organization_id=None,
        month=now.month,
        year=now.year,
    )
    completed_count = (
        db.query(LiteracyProgress)
        .filter(LiteracyProgress.user_id == current_user.id)
        .count()
    )

    money_in = summary.monthly_income_minor
    money_out = summary.monthly_expense_minor
    money_left = summary.monthly_net_minor

    if money_in == 0 and money_out == 0:
        status_label = "Get Started"
        plain_summary = "No income or expenses recorded this month yet."
        next_step_tip = "Start by adding your monthly income and today's expenses."
    elif money_left >= 0:
        status_label = "Balanced"
        plain_summary = (
            f"This month you recorded ₹{money_in / 100:.2f} coming in and "
            f"₹{money_out / 100:.2f} going out, leaving ₹{money_left / 100:.2f}."
        )
        next_step_tip = (
            "Review your budget limits regularly and keep business and personal expenses separate."
            if summary.budgets_at_risk_count == 0
            else "One or more budgets are near or over their limit — check the Budgets view."
        )
    else:
        status_label = "Overspending"
        plain_summary = (
            f"Your expenses (₹{money_out / 100:.2f}) are higher than your recorded income "
            f"(₹{money_in / 100:.2f}) by ₹{abs(money_left) / 100:.2f} this month."
        )
        next_step_tip = "Review your top expense categories and adjust non-essential spending."

    return SimpleDashboardResponse(
        language=resolved_lang,
        money_in_minor=money_in,
        money_out_minor=money_out,
        money_left_minor=money_left,
        status_label=status_label,
        plain_summary=plain_summary,
        next_step_tip=next_step_tip,
        lessons_completed=completed_count,
        total_lessons=len(LITERACY_LESSONS),
    )


@router.get("/budget-guidance", response_model=BudgetGuidanceResponse)
def budget_guidance(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BudgetGuidanceResponse:
    """Educational 50/30/20 allocation guide based on recorded monthly income."""
    now = datetime.now(timezone.utc)
    summary = get_financial_summary(
        db,
        current_user=current_user,
        organization_id=None,
        month=now.month,
        year=now.year,
    )
    inc = summary.monthly_income_minor
    needs = int(inc * 0.50)
    wants = int(inc * 0.30)
    savings = inc - needs - wants

    return BudgetGuidanceResponse(
        monthly_income_minor=inc,
        suggested_needs_minor=needs,
        suggested_wants_minor=wants,
        suggested_savings_minor=savings,
        guidance_note=(
            "A common starting rule is 50% for essentials (food, rent, utilities), "
            "30% for flexible spending, and 20% for savings."
            if inc > 0
            else "Record your monthly income to see a personalized 50/30/20 educational breakdown."
        ),
        disclaimer="Educational budgeting guidance only — not personalized investment or lending advice.",
    )


@router.get("/lessons", response_model=list[LiteracyLessonResponse])
def list_lessons(
    lang: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[LiteracyLessonResponse]:
    """List localized financial literacy lessons with user completion status."""
    resolved_lang = _resolve_lang(lang, current_user)
    completed_slugs = {
        row.lesson_slug
        for row in db.query(LiteracyProgress).filter(LiteracyProgress.user_id == current_user.id).all()
    }
    results: list[LiteracyLessonResponse] = []
    for item in LITERACY_LESSONS:
        t = item["translations"].get(resolved_lang, item["translations"]["en"])
        results.append(
            LiteracyLessonResponse(
                slug=item["slug"],
                category=item["category"],
                read_minutes=item["read_minutes"],
                title=t["title"],
                summary=t["summary"],
                key_points=t["key_points"],
                completed=item["slug"] in completed_slugs,
            )
        )
    return results


@router.post("/lessons/{slug}/complete", status_code=status.HTTP_204_NO_CONTENT)
def complete_lesson(
    slug: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Mark a financial literacy lesson as completed."""
    if not any(item["slug"] == slug for item in LITERACY_LESSONS):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson not found.")

    existing = (
        db.query(LiteracyProgress)
        .filter(LiteracyProgress.user_id == current_user.id, LiteracyProgress.lesson_slug == slug)
        .first()
    )
    if existing is None:
        db.add(LiteracyProgress(user_id=current_user.id, lesson_slug=slug))
        db.commit()


@router.get("/glossary", response_model=list[GlossaryTermResponse])
def glossary(
    lang: str | None = Query(default=None),
    search: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
) -> list[GlossaryTermResponse]:
    """Plain-language explanations of financial terms."""
    resolved_lang = _resolve_lang(lang, current_user)
    q = (search or "").strip().lower()
    results: list[GlossaryTermResponse] = []
    for item in GLOSSARY_TERMS:
        explanation = item["translations"].get(resolved_lang, item["translations"]["en"])
        if q and q not in item["term"].lower() and q not in explanation.lower():
            continue
        results.append(GlossaryTermResponse(term=item["term"], explanation=explanation))
    return results

