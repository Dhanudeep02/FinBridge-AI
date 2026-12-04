"""Pydantic schemas for AI Insights, Forecasting, Anomalies, and Classification."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ClassifyExpenseRequest(BaseModel):
    """Input for expense category prediction."""

    model_config = ConfigDict(extra="forbid")

    description: str = Field(default="", max_length=500)
    merchant_name: str | None = Field(default=None, max_length=120)
    amount_minor: int | None = Field(default=None, gt=0)
    organization_id: UUID | None = None


class ClassifyExpenseResponse(BaseModel):
    """Expense classification prediction with confidence and human-readable explanation."""

    predicted_category: str
    confidence: float
    classification_source: str
    explanation: str
    top_candidates: list[dict[str, Any]]
    model_version: str
    predicted_at: datetime
    disclaimer: str


class ClassificationFeedbackRequest(BaseModel):
    """User review and correction for an expense category."""

    model_config = ConfigDict(extra="forbid")

    corrected_category: str = Field(min_length=2, max_length=60)


class AnomalyAlertItem(BaseModel):
    """Unusual transaction flagged for user review (never labeled fraudulent)."""

    expense_id: UUID
    category_name: str
    amount_minor: int
    description: str
    incurred_at: datetime
    review_status: str
    severity: str
    anomaly_score: float
    reason: str


class AnomalyDetectionResponse(BaseModel):
    """Anomaly detection result including insufficient-data handling."""

    insufficient_data: bool
    message: str
    records_analyzed: int
    min_records_required: int
    method_used: str
    model_version: str
    predicted_at: datetime
    alerts: list[AnomalyAlertItem]
    disclaimer: str


class ExpenseForecastResponse(BaseModel):
    """Future expense estimate with uncertainty interval."""

    insufficient_data: bool
    message: str
    horizon_days: int
    days_available: int
    min_days_required: int
    predicted_total_minor: int | None
    lower_bound_minor: int | None
    upper_bound_minor: int | None
    daily_average_minor: int | None
    top_categories: list[dict[str, Any]]
    explanation: str
    model_version: str
    predicted_at: datetime
    disclaimer: str


class CashflowForecastResponse(BaseModel):
    """Projected upcoming income, expenses, and net cash flow."""

    insufficient_data: bool
    message: str
    horizon_days: int
    days_available: int
    min_days_required: int
    projected_income_minor: int | None
    projected_expense_minor: int | None
    projected_net_minor: int | None
    confidence_note: str
    explanation: str
    model_version: str
    predicted_at: datetime
    disclaimer: str


class BusinessInsightsResponse(BaseModel):
    """Revenue, expense, and inventory demand insights for an organization."""

    organization_id: UUID
    insufficient_data: bool
    message: str
    total_revenue_minor: int
    total_expenses_minor: int
    cogs_minor: int = 0
    gross_profit_minor: int | None = None
    gross_margin_pct: float | None = None
    cost_data_missing: bool = False
    top_selling_products: list[dict[str, Any]]
    inventory_recommendations: list[dict[str, Any]]
    suggestions: list[str]
    model_version: str
    predicted_at: datetime
    disclaimer: str


class BudgetRecommendationItem(BaseModel):
    """Budget alert or category limit recommendation (monetary fields in minor units)."""

    category: str
    recommendation_type: Literal["over_budget", "near_limit", "suggested_budget"]
    spent_minor: int
    current_limit_minor: int | None = None
    utilization_pct: float | None = None
    suggested_limit_minor: int | None = None
    reason: str


class SpendingInsightsResponse(BaseModel):
    """Historical category spending insights and monthly budget recommendations."""

    insufficient_data: bool
    message: str
    month: int
    year: int
    records_analyzed: int
    recommendations: list[BudgetRecommendationItem]
    model_version: str
    predicted_at: datetime
    generated_at: datetime
    disclaimer: str

