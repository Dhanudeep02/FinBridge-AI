"""Pydantic schemas for Expense Tracking and Categories."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.validators import validate_supported_currency

ExpensePaymentMethod = Literal[
    "cash",
    "sandbox_upi",
    "sandbox_card",
    "bank_transfer",
    "other",
]


class CategoryCreateRequest(BaseModel):
    """Create a custom personal or organization expense category."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=2, max_length=60)
    color_hex: str = Field(default="#2563eb", pattern=r"^#[0-9a-fA-F]{6}$")
    organization_id: UUID | None = None

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Category name must be at least 2 characters.")
        return cleaned


class CategoryResponse(BaseModel):
    """Expense category item (system or custom)."""

    id: UUID | None = None
    name: str
    slug: str
    color_hex: str
    is_system: bool
    organization_id: UUID | None = None


class ExpenseCreateRequest(BaseModel):
    """Create a personal or organization expense record."""

    model_config = ConfigDict(extra="forbid")

    amount_minor: int = Field(gt=0, le=100_000_000)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    category_name: str = Field(min_length=2, max_length=60)
    category_id: UUID | None = None
    merchant_name: str | None = Field(default=None, max_length=120)
    description: str = Field(default="", max_length=500)
    payment_method: ExpensePaymentMethod = "cash"
    organization_id: UUID | None = None
    incurred_at: datetime | None = None

    @field_validator("category_name")
    @classmethod
    def clean_category(cls, value: str) -> str:
        return value.strip()

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return validate_supported_currency(value)


class ExpenseUpdateRequest(BaseModel):
    """Update an existing expense record."""

    model_config = ConfigDict(extra="forbid")

    amount_minor: int = Field(gt=0, le=100_000_000)
    category_name: str = Field(min_length=2, max_length=60)
    category_id: UUID | None = None
    merchant_name: str | None = Field(default=None, max_length=120)
    description: str = Field(default="", max_length=500)
    payment_method: ExpensePaymentMethod = "cash"
    incurred_at: datetime | None = None

    @field_validator("category_name")
    @classmethod
    def clean_category(cls, value: str) -> str:
        return value.strip()


class ExpenseResponse(BaseModel):
    """Public expense response."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    transaction_id: UUID
    user_id: UUID
    organization_id: UUID | None
    category_id: UUID | None
    category_name: str
    merchant_name: str | None
    description: str
    amount_minor: int
    currency: str
    payment_method: str
    classification_source: str = "user"
    confidence_score: float | None = None
    user_corrected: bool = False
    incurred_at: datetime
    created_at: datetime
    updated_at: datetime


class CategorySummaryItem(BaseModel):
    """Aggregated expense total for a category."""

    category_name: str
    total_minor: int
    count: int


class MonthlyExpensePoint(BaseModel):
    """Monthly total for expense bar/line charts."""

    month_key: str
    label: str
    total_minor: int


class ExpenseAnalyticsResponse(BaseModel):
    """Combined category-wise summary and monthly expense chart series."""

    total_minor: int
    expense_count: int
    by_category: list[CategorySummaryItem]
    monthly_series: list[MonthlyExpensePoint]

