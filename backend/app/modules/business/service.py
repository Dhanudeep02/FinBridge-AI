"""Service logic for Business Automation (Products, Inventory, Sales, Invoices, Reminders)."""

from datetime import date, datetime, timedelta, timezone
from uuid import UUID, uuid4

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.events.publisher import record_domain_event
from app.modules.auth.dependencies import OrgContext
from app.modules.auth.scope import resolve_finance_scope
from app.modules.business.models import (
    InventoryMovement,
    Invoice,
    InvoiceItem,
    Product,
    RecurringExpenseReminder,
    Sale,
)
from app.modules.business.schemas import (
    BusinessDashboardResponse,
    BusinessReportResponse,
    InvoiceCreateRequest,
    InvoiceItemResponse,
    InvoiceResponse,
    LineItemInput,
    ProductCreateRequest,
    ProductResponse,
    ReminderCreateRequest,
    ReminderResponse,
    SaleCreateRequest,
    SaleResponse,
    StockAdjustmentRequest,
)
from app.modules.expenses.models import Expense
from app.modules.notifications.models import Notification
from app.modules.payments.models import Transaction
from app.modules.users.models import User


def _to_product_response(product: Product) -> ProductResponse:
    return ProductResponse(
        id=product.id,
        organization_id=product.organization_id,
        name=product.name,
        sku=product.sku,
        selling_price_minor=product.selling_price_minor,
        cost_price_minor=product.cost_price_minor,
        current_stock=product.current_stock,
        reorder_level=product.reorder_level,
        is_active=product.is_active,
        is_low_stock=product.current_stock <= product.reorder_level,
        created_at=product.created_at,
    )


def _emit_low_stock_notification(db: Session, *, context: OrgContext, product: Product) -> None:
    if product.current_stock <= product.reorder_level:
        db.add(
            Notification(
                user_id=context.organization.owner_id,
                organization_id=context.organization.id,
                title=f"Low Stock Alert: {product.name}",
                message=(
                    f"{product.name} (SKU: {product.sku}) has {product.current_stock} units left "
                    f"(reorder level: {product.reorder_level})."
                ),
                notification_type="low_stock",
            )
        )


def create_product(db: Session, *, context: OrgContext, payload: ProductCreateRequest) -> ProductResponse:
    """Create a product SKU in the organization catalog."""
    existing = (
        db.query(Product)
        .filter(Product.organization_id == context.organization.id, Product.sku == payload.sku)
        .first()
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Product SKU '{payload.sku}' already exists.",
        )

    product = Product(
        organization_id=context.organization.id,
        name=payload.name,
        sku=payload.sku,
        selling_price_minor=payload.selling_price_minor,
        cost_price_minor=payload.cost_price_minor,
        current_stock=payload.current_stock,
        reorder_level=payload.reorder_level,
        is_active=True,
    )
    db.add(product)
    db.flush()

    if payload.current_stock > 0:
        db.add(
            InventoryMovement(
                organization_id=context.organization.id,
                product_id=product.id,
                movement_type="restock",
                quantity_delta=payload.current_stock,
                note="Initial stock",
            )
        )
    _emit_low_stock_notification(db, context=context, product=product)

    db.commit()
    db.refresh(product)
    return _to_product_response(product)


def list_products(db: Session, *, org_id: UUID) -> list[ProductResponse]:
    """List active products for an organization."""
    rows = (
        db.query(Product)
        .filter(Product.organization_id == org_id, Product.is_active.is_(True))
        .order_by(Product.name.asc())
        .all()
    )
    return [_to_product_response(p) for p in rows]


def adjust_product_stock(
    db: Session,
    *,
    context: OrgContext,
    product_id: UUID,
    payload: StockAdjustmentRequest,
) -> ProductResponse:
    """Adjust inventory stock safely without allowing negative stock."""
    product = (
        db.query(Product)
        .filter(Product.id == product_id, Product.organization_id == context.organization.id)
        .first()
    )
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

    next_stock = product.current_stock + payload.quantity_delta
    if next_stock < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient stock for {product.name}. Available: {product.current_stock}.",
        )

    product.current_stock = next_stock
    db.add(product)
    db.add(
        InventoryMovement(
            organization_id=context.organization.id,
            product_id=product.id,
            movement_type=payload.movement_type,
            quantity_delta=payload.quantity_delta,
            note=payload.note,
        )
    )
    _emit_low_stock_notification(db, context=context, product=product)

    db.commit()
    db.refresh(product)
    return _to_product_response(product)


def _resolve_line_items(
    db: Session,
    *,
    context: OrgContext,
    raw_items: list[LineItemInput],
    deduct_stock: bool,
    ref_id: UUID,
) -> tuple[list[dict], int]:
    resolved: list[dict] = []
    subtotal_minor = 0

    for item in raw_items:
        unit_price = item.unit_price_minor
        if item.product_id is not None:
            product = (
                db.query(Product)
                .filter(
                    Product.id == item.product_id,
                    Product.organization_id == context.organization.id,
                )
                .first()
            )
            if product is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Referenced product does not belong to this organization.",
                )
            if unit_price is None:
                unit_price = product.selling_price_minor

            if deduct_stock:
                if product.current_stock < item.quantity:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Insufficient stock for '{product.name}'. Available: {product.current_stock}.",
                    )
                product.current_stock -= item.quantity
                db.add(product)
                db.add(
                    InventoryMovement(
                        organization_id=context.organization.id,
                        product_id=product.id,
                        movement_type="sale",
                        quantity_delta=-item.quantity,
                        reference_id=ref_id,
                        note="Sale deduction",
                    )
                )
                _emit_low_stock_notification(db, context=context, product=product)
        elif unit_price is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="unit_price_minor is required when product_id is not provided.",
            )

        line_total = unit_price * item.quantity
        subtotal_minor += line_total
        resolved.append(
            {
                "product_id": item.product_id,
                "description": item.description.strip(),
                "quantity": item.quantity,
                "unit_price_minor": unit_price,
                "line_total_minor": line_total,
            }
        )

    return resolved, subtotal_minor


def _next_invoice_number(db: Session, org_id: UUID) -> str:
    count = db.query(Invoice).filter(Invoice.organization_id == org_id).count()
    return f"INV-{count + 1:05d}-{uuid4().hex[:4].upper()}"


def create_invoice(db: Session, *, context: OrgContext, payload: InvoiceCreateRequest) -> InvoiceResponse:
    """Create an itemized invoice for the organization."""
    temp_ref = uuid4()
    resolved_items, subtotal_minor = _resolve_line_items(
        db,
        context=context,
        raw_items=payload.items,
        deduct_stock=False,
        ref_id=temp_ref,
    )
    total_minor = subtotal_minor + payload.tax_minor
    invoice = Invoice(
        organization_id=context.organization.id,
        customer_name=payload.customer_name.strip(),
        customer_phone=payload.customer_phone,
        invoice_number=_next_invoice_number(db, context.organization.id),
        subtotal_minor=subtotal_minor,
        tax_minor=payload.tax_minor,
        total_minor=total_minor,
        payment_status=payload.payment_status,
        due_at=payload.due_at,
    )
    db.add(invoice)
    db.flush()

    item_rows: list[InvoiceItem] = []
    for line in resolved_items:
        row = InvoiceItem(invoice_id=invoice.id, **line)
        db.add(row)
        item_rows.append(row)

    db.commit()
    db.refresh(invoice)
    return InvoiceResponse(
        id=invoice.id,
        organization_id=invoice.organization_id,
        customer_name=invoice.customer_name,
        customer_phone=invoice.customer_phone,
        invoice_number=invoice.invoice_number,
        subtotal_minor=invoice.subtotal_minor,
        tax_minor=invoice.tax_minor,
        total_minor=invoice.total_minor,
        payment_status=invoice.payment_status,
        issued_at=invoice.issued_at,
        due_at=invoice.due_at,
        created_at=invoice.created_at,
        items=[InvoiceItemResponse.model_validate(i) for i in item_rows],
    )


def list_invoices(db: Session, *, org_id: UUID) -> list[InvoiceResponse]:
    """List invoices with items for an organization."""
    invoices = (
        db.query(Invoice)
        .filter(Invoice.organization_id == org_id)
        .order_by(Invoice.issued_at.desc())
        .limit(100)
        .all()
    )
    results: list[InvoiceResponse] = []
    for inv in invoices:
        items = db.query(InvoiceItem).filter(InvoiceItem.invoice_id == inv.id).all()
        results.append(
            InvoiceResponse(
                id=inv.id,
                organization_id=inv.organization_id,
                customer_name=inv.customer_name,
                customer_phone=inv.customer_phone,
                invoice_number=inv.invoice_number,
                subtotal_minor=inv.subtotal_minor,
                tax_minor=inv.tax_minor,
                total_minor=inv.total_minor,
                payment_status=inv.payment_status,
                issued_at=inv.issued_at,
                due_at=inv.due_at,
                created_at=inv.created_at,
                items=[InvoiceItemResponse.model_validate(i) for i in items],
            )
        )
    return results


def update_invoice_status(
    db: Session,
    *,
    context: OrgContext,
    invoice_id: UUID,
    payment_status: str,
) -> InvoiceResponse:
    """Update invoice payment status."""
    invoice = (
        db.query(Invoice)
        .filter(Invoice.id == invoice_id, Invoice.organization_id == context.organization.id)
        .first()
    )
    if invoice is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found.")
    invoice.payment_status = payment_status
    db.add(invoice)
    db.commit()
    db.refresh(invoice)
    items = db.query(InvoiceItem).filter(InvoiceItem.invoice_id == invoice.id).all()
    return InvoiceResponse(
        id=invoice.id,
        organization_id=invoice.organization_id,
        customer_name=invoice.customer_name,
        customer_phone=invoice.customer_phone,
        invoice_number=invoice.invoice_number,
        subtotal_minor=invoice.subtotal_minor,
        tax_minor=invoice.tax_minor,
        total_minor=invoice.total_minor,
        payment_status=invoice.payment_status,
        issued_at=invoice.issued_at,
        due_at=invoice.due_at,
        created_at=invoice.created_at,
        items=[InvoiceItemResponse.model_validate(i) for i in items],
    )


def record_sale(db: Session, *, context: OrgContext, payload: SaleCreateRequest) -> Sale:
    """Atomically record a business sale, deduct stock, create invoice, and log transaction."""
    sale_id = uuid4()
    resolved_items, subtotal_minor = _resolve_line_items(
        db,
        context=context,
        raw_items=payload.items,
        deduct_stock=True,
        ref_id=sale_id,
    )
    total_minor = subtotal_minor + payload.tax_minor
    if total_minor <= 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Sale total must be greater than zero.",
        )

    now = datetime.now(timezone.utc)
    txn = Transaction(
        user_id=context.user.id,
        organization_id=context.organization.id,
        amount_minor=total_minor,
        currency=context.organization.currency,
        transaction_type="sale",
        category="business_sale",
        description=f"Sale to {payload.customer_name.strip()}",
        source="user",
        status="posted",
        occurred_at=now,
    )
    db.add(txn)
    db.flush()

    invoice_id: UUID | None = None
    if payload.create_invoice:
        inv = Invoice(
            organization_id=context.organization.id,
            customer_name=payload.customer_name.strip(),
            customer_phone=payload.customer_phone,
            invoice_number=_next_invoice_number(db, context.organization.id),
            subtotal_minor=subtotal_minor,
            tax_minor=payload.tax_minor,
            total_minor=total_minor,
            payment_status="paid" if payload.mark_paid else "unpaid",
            issued_at=now,
        )
        db.add(inv)
        db.flush()
        invoice_id = inv.id
        for line in resolved_items:
            db.add(InvoiceItem(invoice_id=inv.id, **line))

    sale = Sale(
        id=sale_id,
        organization_id=context.organization.id,
        invoice_id=invoice_id,
        transaction_id=txn.id,
        recorded_by_user_id=context.user.id,
        customer_name=payload.customer_name.strip(),
        total_minor=total_minor,
        sale_date=now,
    )
    db.add(sale)
    db.commit()
    db.refresh(sale)
    record_domain_event(
        db,
        event_type="sale.created",
        source="user",
        user_id=context.user.id,
        organization_id=sale.organization_id,
        amount_minor=sale.total_minor,
        currency=context.organization.currency,
        category="business_sale",
        transaction_id=sale.transaction_id,
        metadata={"customer_name": sale.customer_name or "Walk-in Customer"},
    )
    return sale


def list_sales(db: Session, *, org_id: UUID) -> list[Sale]:
    """List sales for an organization."""
    return (
        db.query(Sale)
        .filter(Sale.organization_id == org_id)
        .order_by(Sale.sale_date.desc())
        .limit(100)
        .all()
    )


def create_reminder(
    db: Session,
    *,
    current_user: User,
    payload: ReminderCreateRequest,
) -> ReminderResponse:
    """Create a recurring expense reminder for personal or organization scope."""
    scope_org_id = resolve_finance_scope(
        db,
        current_user=current_user,
        organization_id=payload.organization_id,
        required_org_permission="operations:record",
    )
    rem = RecurringExpenseReminder(
        user_id=current_user.id,
        organization_id=scope_org_id,
        title=payload.title.strip(),
        category_name=payload.category_name.strip(),
        amount_minor=payload.amount_minor,
        frequency=payload.frequency,
        next_due_date=payload.next_due_date,
        is_active=True,
    )
    db.add(rem)
    db.commit()
    db.refresh(rem)
    return _to_reminder_response(rem)


def _to_reminder_response(rem: RecurringExpenseReminder) -> ReminderResponse:
    today = date.today()
    return ReminderResponse(
        id=rem.id,
        user_id=rem.user_id,
        organization_id=rem.organization_id,
        title=rem.title,
        category_name=rem.category_name,
        amount_minor=rem.amount_minor,
        frequency=rem.frequency,
        next_due_date=rem.next_due_date,
        is_active=rem.is_active,
        is_due_soon=rem.is_active and rem.next_due_date <= (today + timedelta(days=7)),
        created_at=rem.created_at,
    )


def list_reminders(
    db: Session,
    *,
    current_user: User,
    organization_id: UUID | None = None,
) -> list[ReminderResponse]:
    """List recurring expense reminders."""
    scope_org_id = resolve_finance_scope(
        db,
        current_user=current_user,
        organization_id=organization_id,
        required_org_permission="org:read",
    )
    q = db.query(RecurringExpenseReminder).filter(RecurringExpenseReminder.is_active.is_(True))
    if scope_org_id is None:
        q = q.filter(
            RecurringExpenseReminder.user_id == current_user.id,
            RecurringExpenseReminder.organization_id.is_(None),
        )
    else:
        q = q.filter(RecurringExpenseReminder.organization_id == scope_org_id)
    return [_to_reminder_response(r) for r in q.order_by(RecurringExpenseReminder.next_due_date.asc()).all()]


def generate_due_reminder_notifications(
    db: Session,
    *,
    current_user: User,
    organization_id: UUID | None = None,
) -> list[ReminderResponse]:
    """Create notifications for reminders due within 7 days."""
    reminders = list_reminders(db, current_user=current_user, organization_id=organization_id)
    due = [r for r in reminders if r.is_due_soon]
    for rem in due:
        db.add(
            Notification(
                user_id=current_user.id,
                organization_id=rem.organization_id,
                title=f"Upcoming Expense: {rem.title}",
                message=f"Recurring {rem.frequency} expense ({rem.category_name}) due on {rem.next_due_date.isoformat()}.",
                notification_type="recurring_reminder",
            )
        )
    if due:
        db.commit()
    return due


def delete_reminder(db: Session, *, current_user: User, reminder_id: UUID) -> None:
    """Deactivate/delete a recurring expense reminder."""
    rem = db.get(RecurringExpenseReminder, reminder_id)
    if rem is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found.")
    if rem.organization_id is None:
        if rem.user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    else:
        resolve_finance_scope(
            db,
            current_user=current_user,
            organization_id=rem.organization_id,
            required_org_permission="operations:manage",
        )
    db.delete(rem)
    db.commit()


def get_business_dashboard(db: Session, *, context: OrgContext) -> BusinessDashboardResponse:
    """Assemble business operational dashboard."""
    org_id = context.organization.id
    sales = list_sales(db, org_id=org_id)
    products = list_products(db, org_id=org_id)
    low_stock = [p for p in products if p.is_low_stock]
    invoices = db.query(Invoice).filter(Invoice.organization_id == org_id).all()
    unpaid = [inv for inv in invoices if inv.payment_status == "unpaid"]

    due_reminders = [
        r for r in list_reminders(db, current_user=context.user, organization_id=org_id) if r.is_due_soon
    ]

    return BusinessDashboardResponse(
        organization_id=org_id,
        organization_name=context.organization.name,
        total_revenue_minor=sum(s.total_minor for s in sales),
        sales_count=len(sales),
        unpaid_invoices_count=len(unpaid),
        unpaid_invoices_minor=sum(i.total_minor for i in unpaid),
        low_stock_products=low_stock,
        due_reminders_count=len(due_reminders),
        recent_sales=[SaleResponse.model_validate(s) for s in sales[:10]],
    )


def get_business_report(db: Session, *, context: OrgContext) -> BusinessReportResponse:
    """Compute manager/owner revenue, COGS, expenses, and net operating summary."""
    org_id = context.organization.id
    sales = db.query(Sale).filter(Sale.organization_id == org_id).all()
    total_revenue = sum(s.total_minor for s in sales)

    # Estimate COGS from invoice_items linked to products + direct inventory movements
    movements = (
        db.query(InventoryMovement, Product)
        .join(Product, Product.id == InventoryMovement.product_id)
        .filter(
            InventoryMovement.organization_id == org_id,
            InventoryMovement.movement_type == "sale",
        )
        .all()
    )
    estimated_cogs = sum(abs(mov.quantity_delta) * prod.cost_price_minor for mov, prod in movements)

    expenses = db.query(Expense).filter(Expense.organization_id == org_id).all()
    recorded_expenses = sum(e.amount_minor for e in expenses)

    invoices = db.query(Invoice).filter(Invoice.organization_id == org_id).all()
    paid_count = sum(1 for i in invoices if i.payment_status == "paid")
    unpaid_count = sum(1 for i in invoices if i.payment_status == "unpaid")

    gross_profit = total_revenue - estimated_cogs
    return BusinessReportResponse(
        organization_id=org_id,
        total_sales_revenue_minor=total_revenue,
        estimated_cogs_minor=estimated_cogs,
        gross_profit_minor=gross_profit,
        recorded_expenses_minor=recorded_expenses,
        net_operating_minor=gross_profit - recorded_expenses,
        sales_count=len(sales),
        paid_invoices_count=paid_count,
        unpaid_invoices_count=unpaid_count,
    )

