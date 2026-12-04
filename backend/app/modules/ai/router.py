"""AI and Machine Learning Insights REST endpoints (/api/v1/ai)."""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.modules.ai.schemas import (
    AnomalyDetectionResponse,
    BusinessInsightsResponse,
    CashflowForecastResponse,
    ClassificationFeedbackRequest,
    ClassifyExpenseRequest,
    ClassifyExpenseResponse,
    ExpenseForecastResponse,
    SpendingInsightsResponse,
)
from app.modules.ai.service import (
    classify_expense_text,
    detect_spending_anomalies,
    forecast_cashflow,
    forecast_expenses,
    generate_business_insights,
    generate_spending_insights,
    get_model_registry,
    submit_classification_feedback,
)
from app.modules.auth.dependencies import get_current_user
from app.modules.expenses.schemas import ExpenseResponse
from app.modules.users.models import User

router = APIRouter(prefix="/ai", tags=["ai"])


@router.get("/model-status")
def model_status(_current_user: User = Depends(get_current_user)) -> dict[str, Any]:
    """Return trained model versions, evaluation metrics, and documented limitations."""
    return get_model_registry()


@router.post("/classify-expense", response_model=ClassifyExpenseResponse)
def classify_expense(
    payload: ClassifyExpenseRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ClassifyExpenseResponse:
    """Predict expense category from description and merchant using local ML."""
    return classify_expense_text(db, current_user=current_user, payload=payload)


@router.post("/expenses/{expense_id}/feedback", response_model=ExpenseResponse)
def classification_feedback(
    expense_id: UUID,
    payload: ClassificationFeedbackRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ExpenseResponse:
    """Review and correct an expense's category classification."""
    return submit_classification_feedback(
        db,
        current_user=current_user,
        expense_id=expense_id,
        payload=payload,
    )


@router.get("/anomaly-alerts", response_model=AnomalyDetectionResponse)
def anomaly_alerts(
    organization_id: UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AnomalyDetectionResponse:
    """Identify unusual spending patterns for user review (never labeled fraudulent)."""
    return detect_spending_anomalies(
        db,
        current_user=current_user,
        organization_id=organization_id,
    )


@router.get("/expense-forecast", response_model=ExpenseForecastResponse)
def expense_forecast(
    organization_id: UUID | None = Query(default=None),
    horizon_days: int = Query(default=30, ge=7, le=90),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ExpenseForecastResponse:
    """Estimate future expenses from historical records."""
    return forecast_expenses(
        db,
        current_user=current_user,
        organization_id=organization_id,
        horizon_days=horizon_days,
    )


@router.get("/cashflow-forecast", response_model=CashflowForecastResponse)
def cashflow_forecast(
    organization_id: UUID | None = Query(default=None),
    horizon_days: int = Query(default=30, ge=7, le=90),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CashflowForecastResponse:
    """Estimate upcoming income, expenses, and net cash flow."""
    return forecast_cashflow(
        db,
        current_user=current_user,
        organization_id=organization_id,
        horizon_days=horizon_days,
    )


@router.get("/spending-insights", response_model=SpendingInsightsResponse)
def spending_insights(
    organization_id: UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SpendingInsightsResponse:
    """Analyze category spend and budgets to recommend monthly category limits."""
    return generate_spending_insights(
        db,
        current_user=current_user,
        organization_id=organization_id,
    )


@router.get("/business-insights/{organization_id}", response_model=BusinessInsightsResponse)
def business_insights(
    organization_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BusinessInsightsResponse:
    """Generate revenue, expense, and inventory demand insights for an organization."""
    return generate_business_insights(
        db,
        current_user=current_user,
        organization_id=organization_id,
    )

