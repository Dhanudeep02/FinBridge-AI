"""Pydantic schemas for Financial Management (Income, Budgets, Summaries, Reports)."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.validators import validate_supported_currency

IncomeSourceType = Literal["salary", "freelance", "business_revenue", "allowance", "other"]


class IncomeCreateRequest(BaseModel):
    """Record an income inflow."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=2, max_length=150)
    income_source: IncomeSourceType = "salary"
    amount_minor: int = Field(gt=0, le=500_000_000)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    notes: str | None = Field(default=None, max_length=500)
    organization_id: UUID | None = None
    received_at: datetime | None = None

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        return value.strip()

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return validate_supported_currency(value)


class IncomeResponse(BaseModel):
    """Public income record."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    transaction_id: UUID
    user_id: UUID
    organization_id: UUID | None
    title: str
    income_source: str
    amount_minor: int
    currency: str
    notes: str | None
    received_at: datetime
    created_at: datetime


class BudgetCreateRequest(BaseModel):
    """Create or set a monthly category budget."""

    model_config = ConfigDict(extra="forbid")

    category: str = Field(min_length=2, max_length=60)
    monthly_limit_minor: int = Field(gt=0, le=500_000_000)
    alert_threshold_pct: int = Field(default=80, ge=1, le=100)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    month: int = Field(ge=1, le=12)
    year: int = Field(ge=2020, le=2100)
    organization_id: UUID | None = None

    @field_validator("category")
    @classmethod
    def clean_category(cls, value: str) -> str:
        return value.strip()

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return validate_supported_currency(value)


class BudgetUpdateRequest(BaseModel):
    """Update monthly budget limit or threshold."""

    model_config = ConfigDict(extra="forbid")

    monthly_limit_minor: int = Field(gt=0, le=500_000_000)
    alert_threshold_pct: int = Field(default=80, ge=1, le=100)


class BudgetStatusResponse(BaseModel):
    """Budget with real-time utilization computed from recorded expenses."""

    id: UUID
    user_id: UUID
    organization_id: UUID | None
    category: str
    monthly_limit_minor: int
    alert_threshold_pct: int
    currency: str
    month: int
    year: int
    spent_minor: int
    remaining_minor: int
    utilization_pct: float
    status: Literal["ok", "warning", "exceeded"]
    created_at: datetime


class FinancialSummaryResponse(BaseModel):
    """Balance and monthly financial summary derived strictly from recorded transactions."""

    currency: str
    month: int
    year: int
    total_income_minor: int
    total_expense_minor: int
    net_balance_minor: int
    monthly_income_minor: int
    monthly_expense_minor: int
    monthly_net_minor: int
    active_budgets_count: int
    budgets_at_risk_count: int


class MonthlyCashflowPoint(BaseModel):
    """Monthly income vs expense point for reports."""

    month_key: str
    label: str
    income_minor: int
    expense_minor: int
    net_minor: int


class FinancialReportResponse(BaseModel):
    """Period financial report with monthly cashflow and category totals."""

    summary: FinancialSummaryResponse
    monthly_breakdown: list[MonthlyCashflowPoint]
    expense_by_category: dict[str, int]
    income_by_source: dict[str, int]

