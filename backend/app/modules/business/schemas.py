"""Pydantic schemas for Module 4: Business Automation."""

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProductCreateRequest(BaseModel):
    """Create a business product SKU."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=2, max_length=150)
    sku: str = Field(min_length=2, max_length=64)
    selling_price_minor: int = Field(ge=0, le=500_000_000)
    cost_price_minor: int = Field(default=0, ge=0, le=500_000_000)
    current_stock: int = Field(default=0, ge=0, le=1_000_000)
    reorder_level: int = Field(default=5, ge=0, le=100_000)

    @field_validator("name", "sku")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()


class StockAdjustmentRequest(BaseModel):
    """Adjust inventory stock by positive restock or negative correction."""

    model_config = ConfigDict(extra="forbid")

    quantity_delta: int = Field(ge=-100_000, le=100_000)
    movement_type: Literal["restock", "adjustment"] = "restock"
    note: str | None = Field(default=None, max_length=200)

    @field_validator("quantity_delta")
    @classmethod
    def non_zero_delta(cls, value: int) -> int:
        if value == 0:
            raise ValueError("quantity_delta cannot be zero.")
        return value


class ProductResponse(BaseModel):
    """Product record with computed low-stock flag."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    name: str
    sku: str
    selling_price_minor: int
    cost_price_minor: int
    current_stock: int
    reorder_level: int
    is_active: bool
    is_low_stock: bool = False
    created_at: datetime


class LineItemInput(BaseModel):
    """Sale or invoice line item input."""

    model_config = ConfigDict(extra="forbid")

    product_id: UUID | None = None
    description: str = Field(min_length=1, max_length=255)
    quantity: int = Field(gt=0, le=100_000)
    unit_price_minor: int | None = Field(default=None, ge=0, le=500_000_000)


class SaleCreateRequest(BaseModel):
    """Record a business sale and optionally issue an invoice."""

    model_config = ConfigDict(extra="forbid")

    customer_name: str = Field(default="Walk-in Customer", min_length=1, max_length=150)
    customer_phone: str | None = Field(default=None, max_length=20)
    create_invoice: bool = True
    mark_paid: bool = True
    tax_minor: int = Field(default=0, ge=0, le=100_000_000)
    items: list[LineItemInput] = Field(min_length=1)


class InvoiceCreateRequest(BaseModel):
    """Create a standalone invoice."""

    model_config = ConfigDict(extra="forbid")

    customer_name: str = Field(min_length=1, max_length=150)
    customer_phone: str | None = Field(default=None, max_length=20)
    tax_minor: int = Field(default=0, ge=0, le=100_000_000)
    payment_status: Literal["unpaid", "paid"] = "unpaid"
    due_at: datetime | None = None
    items: list[LineItemInput] = Field(min_length=1)


class InvoiceStatusUpdateRequest(BaseModel):
    """Update invoice payment status."""

    model_config = ConfigDict(extra="forbid")

    payment_status: Literal["unpaid", "paid", "void"]


class InvoiceItemResponse(BaseModel):
    """Invoice line item projection."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    product_id: UUID | None
    description: str
    quantity: int
    unit_price_minor: int
    line_total_minor: int


class InvoiceResponse(BaseModel):
    """Invoice response with line items."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    customer_name: str
    customer_phone: str | None
    invoice_number: str
    subtotal_minor: int
    tax_minor: int
    total_minor: int
    payment_status: str
    issued_at: datetime
    due_at: datetime | None
    created_at: datetime
    items: list[InvoiceItemResponse] = Field(default_factory=list)


class SaleResponse(BaseModel):
    """Recorded business sale."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    invoice_id: UUID | None
    transaction_id: UUID | None
    recorded_by_user_id: UUID
    customer_name: str | None
    total_minor: int
    sale_date: datetime
    created_at: datetime


class ReminderCreateRequest(BaseModel):
    """Create a recurring expense reminder."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=2, max_length=150)
    category_name: str = Field(min_length=2, max_length=60)
    amount_minor: int = Field(gt=0, le=500_000_000)
    frequency: Literal["weekly", "monthly", "quarterly"] = "monthly"
    next_due_date: date
    organization_id: UUID | None = None


class ReminderResponse(BaseModel):
    """Recurring expense reminder with due-soon indicator."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    organization_id: UUID | None
    title: str
    category_name: str
    amount_minor: int
    frequency: str
    next_due_date: date
    is_active: bool
    is_due_soon: bool = False
    created_at: datetime


class BusinessDashboardResponse(BaseModel):
    """Operational business overview."""

    organization_id: UUID
    organization_name: str
    total_revenue_minor: int
    sales_count: int
    unpaid_invoices_count: int
    unpaid_invoices_minor: int
    low_stock_products: list[ProductResponse]
    due_reminders_count: int
    recent_sales: list[SaleResponse]


class BusinessReportResponse(BaseModel):
    """Manager/owner financial performance summary for a business."""

    organization_id: UUID
    total_sales_revenue_minor: int
    estimated_cogs_minor: int
    gross_profit_minor: int
    recorded_expenses_minor: int
    net_operating_minor: int
    sales_count: int
    paid_invoices_count: int
    unpaid_invoices_count: int
