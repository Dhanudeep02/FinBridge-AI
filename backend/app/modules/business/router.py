"""Business Automation REST API endpoints (/api/v1/business)."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.modules.auth.dependencies import OrgContext, get_current_user, require_org_permission
from app.modules.business.schemas import (
    BusinessDashboardResponse,
    BusinessReportResponse,
    InvoiceCreateRequest,
    InvoiceResponse,
    InvoiceStatusUpdateRequest,
    ProductCreateRequest,
    ProductResponse,
    ReminderCreateRequest,
    ReminderResponse,
    SaleCreateRequest,
    SaleResponse,
    StockAdjustmentRequest,
)
from app.modules.business.service import (
    adjust_product_stock,
    create_invoice,
    create_product,
    create_reminder,
    delete_reminder,
    generate_due_reminder_notifications,
    get_business_dashboard,
    get_business_report,
    list_invoices,
    list_products,
    list_reminders,
    list_sales,
    record_sale,
    update_invoice_status,
)
from app.modules.users.models import User

router = APIRouter(prefix="/business", tags=["business"])


@router.post("/reminders", response_model=ReminderResponse, status_code=status.HTTP_201_CREATED)
def add_reminder(
    payload: ReminderCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReminderResponse:
    """Create a recurring expense reminder."""
    return create_reminder(db, current_user=current_user, payload=payload)


@router.get("/reminders", response_model=list[ReminderResponse])
def get_reminders(
    organization_id: UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ReminderResponse]:
    """List active recurring expense reminders."""
    return list_reminders(db, current_user=current_user, organization_id=organization_id)


@router.post("/reminders/check-due", response_model=list[ReminderResponse])
def trigger_due_reminders(
    organization_id: UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ReminderResponse]:
    """Generate notifications for upcoming due reminders."""
    return generate_due_reminder_notifications(
        db,
        current_user=current_user,
        organization_id=organization_id,
    )


@router.delete("/reminders/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_reminder(
    reminder_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Delete a recurring expense reminder."""
    delete_reminder(db, current_user=current_user, reminder_id=reminder_id)


@router.get("/{org_id}/dashboard", response_model=BusinessDashboardResponse)
def dashboard(
    db: Session = Depends(get_db),
    context: OrgContext = Depends(require_org_permission("org:read")),
) -> BusinessDashboardResponse:
    """Business operational dashboard."""
    return get_business_dashboard(db, context=context)


@router.post(
    "/{org_id}/products",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_product(
    payload: ProductCreateRequest,
    db: Session = Depends(get_db),
    context: OrgContext = Depends(require_org_permission("operations:manage")),
) -> ProductResponse:
    """Add product SKU to inventory (owner/manager)."""
    return create_product(db, context=context, payload=payload)


@router.get("/{org_id}/products", response_model=list[ProductResponse])
def get_products(
    db: Session = Depends(get_db),
    context: OrgContext = Depends(require_org_permission("org:read")),
) -> list[ProductResponse]:
    """List organization products and stock levels."""
    return list_products(db, org_id=context.organization.id)


@router.post("/{org_id}/products/{product_id}/adjust-stock", response_model=ProductResponse)
def adjust_stock(
    product_id: UUID,
    payload: StockAdjustmentRequest,
    db: Session = Depends(get_db),
    context: OrgContext = Depends(require_org_permission("operations:manage")),
) -> ProductResponse:
    """Restock or adjust inventory quantity (owner/manager)."""
    return adjust_product_stock(db, context=context, product_id=product_id, payload=payload)


@router.post("/{org_id}/sales", response_model=SaleResponse, status_code=status.HTTP_201_CREATED)
def add_sale(
    payload: SaleCreateRequest,
    db: Session = Depends(get_db),
    context: OrgContext = Depends(require_org_permission("operations:record")),
) -> SaleResponse:
    """Record a business sale with atomic inventory deduction and optional invoice."""
    sale = record_sale(db, context=context, payload=payload)
    return SaleResponse.model_validate(sale)


@router.get("/{org_id}/sales", response_model=list[SaleResponse])
def get_sales(
    db: Session = Depends(get_db),
    context: OrgContext = Depends(require_org_permission("org:read")),
) -> list[SaleResponse]:
    """List organization sales."""
    rows = list_sales(db, org_id=context.organization.id)
    return [SaleResponse.model_validate(r) for r in rows]


@router.post("/{org_id}/invoices", response_model=InvoiceResponse, status_code=status.HTTP_201_CREATED)
def add_invoice(
    payload: InvoiceCreateRequest,
    db: Session = Depends(get_db),
    context: OrgContext = Depends(require_org_permission("operations:record")),
) -> InvoiceResponse:
    """Create a standalone invoice."""
    return create_invoice(db, context=context, payload=payload)


@router.get("/{org_id}/invoices", response_model=list[InvoiceResponse])
def get_invoices(
    db: Session = Depends(get_db),
    context: OrgContext = Depends(require_org_permission("org:read")),
) -> list[InvoiceResponse]:
    """List organization invoices."""
    return list_invoices(db, org_id=context.organization.id)


@router.patch("/{org_id}/invoices/{invoice_id}/status", response_model=InvoiceResponse)
def patch_invoice_status(
    invoice_id: UUID,
    payload: InvoiceStatusUpdateRequest,
    db: Session = Depends(get_db),
    context: OrgContext = Depends(require_org_permission("operations:record")),
) -> InvoiceResponse:
    """Update invoice payment status."""
    return update_invoice_status(
        db,
        context=context,
        invoice_id=invoice_id,
        payment_status=payload.payment_status,
    )


@router.get("/{org_id}/reports", response_model=BusinessReportResponse)
def business_reports(
    db: Session = Depends(get_db),
    context: OrgContext = Depends(require_org_permission("operations:manage")),
) -> BusinessReportResponse:
    """Get owner/manager business profit and revenue report."""
    return get_business_report(db, context=context)

