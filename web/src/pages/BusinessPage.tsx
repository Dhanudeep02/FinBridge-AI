import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { Card } from "../components/common/Card";
import { StatusBadge } from "../components/common/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { useRealtime } from "../context/RealtimeContext";
import { financeService, formatMinorInr, majorToMinor } from "../services/financeService";
import type {
  BusinessDashboard,
  BusinessReport,
  InvoiceRecord,
  NotificationItem,
  ProductRecord,
  ReminderRecord,
} from "../types/finance";

export function BusinessPage() {
  const { accessToken, memberships, activeOrgId, setActiveOrgId } = useAuth();
  const { eventVersion } = useRealtime();
  const orgId = activeOrgId ?? memberships[0]?.organization_id ?? null;
  const currentMembership = memberships.find((m) => m.organization_id === orgId) ?? null;
  const canManage =
    currentMembership?.permissions.includes("operations:manage") ?? false;

  const [dashboard, setDashboard] = useState<BusinessDashboard | null>(null);
  const [report, setReport] = useState<BusinessReport | null>(null);
  const [products, setProducts] = useState<ProductRecord[]>([]);
  const [invoices, setInvoices] = useState<InvoiceRecord[]>([]);
  const [reminders, setReminders] = useState<ReminderRecord[]>([]);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);

  const [prodName, setProdName] = useState("");
  const [prodSku, setProdSku] = useState("");
  const [prodPrice, setProdPrice] = useState("");
  const [prodCost, setProdCost] = useState("");
  const [prodStock, setProdStock] = useState("10");
  const [prodReorder, setProdReorder] = useState("5");

  const [saleCustomer, setSaleCustomer] = useState("Walk-in Customer");
  const [saleProductId, setSaleProductId] = useState("");
  const [saleQty, setSaleQty] = useState("1");

  const [remTitle, setRemTitle] = useState("");
  const [remAmount, setRemAmount] = useState("");
  const [remDate, setRemDate] = useState(new Date().toISOString().slice(0, 10));

  const [loading, setLoading] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!accessToken || !orgId) return;
    setLoading(true);
    setError(null);
    try {
      const [dash, prods, invs, rems, notifs] = await Promise.all([
        financeService.getBusinessDashboard(accessToken, orgId),
        financeService.listProducts(accessToken, orgId),
        financeService.listInvoices(accessToken, orgId),
        financeService.listReminders(accessToken, orgId),
        financeService.listNotifications(accessToken, orgId),
      ]);
      setDashboard(dash);
      setProducts(prods);
      setInvoices(invs);
      setReminders(rems);
      setNotifications(notifs);
      if (prods.length > 0 && !saleProductId) {
        setSaleProductId(prods[0].id);
      }
      if (canManage) {
        const rep = await financeService.getBusinessReport(accessToken, orgId);
        setReport(rep);
      } else {
        setReport(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load business workspace");
    } finally {
      setLoading(false);
    }
  }, [accessToken, orgId, canManage, saleProductId]);

  useEffect(() => {
    void loadData();
  }, [loadData, eventVersion]);

  if (!orgId) {
    return (
      <Card
        title="Business Automation"
        subtitle="Create or join a business organization to access sales, invoicing, and inventory"
      >
        <p className="fb-empty-text">
          You don&apos;t belong to an organization yet.{" "}
          <Link to="/profile">Create one on your Profile page</Link>.
        </p>
      </Card>
    );
  }

  async function handleCreateProduct(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!accessToken || !orgId) return;
    setError(null);
    setNotice(null);
    try {
      await financeService.createProduct(accessToken, orgId, {
        name: prodName,
        sku: prodSku,
        selling_price_minor: majorToMinor(prodPrice),
        cost_price_minor: majorToMinor(prodCost),
        current_stock: Number.parseInt(prodStock, 10) || 0,
        reorder_level: Number.parseInt(prodReorder, 10) || 5,
      });
      setProdName("");
      setProdSku("");
      setProdPrice("");
      setProdCost("");
      setNotice("Product added to inventory.");
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add product");
    }
  }

  async function handleRecordSale(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!accessToken || !orgId) return;
    const selectedProduct = products.find((p) => p.id === saleProductId);
    if (!selectedProduct) {
      setError("Add and select a product first.");
      return;
    }
    setError(null);
    setNotice(null);
    try {
      await financeService.recordSale(accessToken, orgId, {
        customer_name: saleCustomer,
        create_invoice: true,
        mark_paid: true,
        items: [
          {
            product_id: selectedProduct.id,
            description: selectedProduct.name,
            quantity: Number.parseInt(saleQty, 10) || 1,
          },
        ],
      });
      setNotice("Sale recorded, inventory updated, and invoice generated.");
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sale failed");
    }
  }

  async function handleAddReminder(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!accessToken || !orgId) return;
    setError(null);
    try {
      await financeService.createReminder(accessToken, {
        title: remTitle,
        category_name: "Utilities",
        amount_minor: majorToMinor(remAmount),
        frequency: "monthly",
        next_due_date: remDate,
        organization_id: orgId,
      });
      setRemTitle("");
      setRemAmount("");
      await financeService.checkDueReminders(accessToken, orgId);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add reminder");
    }
  }

  return (
    <div className="fb-stack">
      {memberships.length > 1 ? (
        <div className="fb-filter-row">
          <select
            aria-label="Select business organization"
            className="fb-input-inline"
            value={orgId}
            onChange={(e) => setActiveOrgId(e.target.value)}
          >
            {memberships.map((m) => (
              <option key={m.organization_id} value={m.organization_id}>
                {m.organization_name} ({m.role})
              </option>
            ))}
          </select>
        </div>
      ) : null}

      <div className="fb-kpi-grid">
        <div className="fb-kpi-card">
          <span className="fb-kpi-label">Business Revenue</span>
          <strong className="fb-kpi-value">
            {dashboard ? formatMinorInr(dashboard.total_revenue_minor) : "—"}
          </strong>
        </div>
        <div className="fb-kpi-card">
          <span className="fb-kpi-label">Total Sales</span>
          <strong className="fb-kpi-value">{dashboard ? dashboard.sales_count : "—"}</strong>
        </div>
        <div className="fb-kpi-card">
          <span className="fb-kpi-label">Low Stock SKUs</span>
          <strong className="fb-kpi-value">
            {dashboard ? dashboard.low_stock_products.length : "—"}
          </strong>
        </div>
        <div className="fb-kpi-card">
          <span className="fb-kpi-label">Unpaid Invoices</span>
          <strong className="fb-kpi-value">
            {dashboard ? dashboard.unpaid_invoices_count : "—"}
          </strong>
        </div>
      </div>

      {notice ? <p className="fb-success-text">{notice}</p> : null}
      {error ? <p className="fb-error-text">{error}</p> : null}

      <div className="fb-grid">
        <Card title="Record Sale & Auto-Invoice" subtitle="Deducts stock atomically and alerts on low stock">
          <form onSubmit={(e) => void handleRecordSale(e)} className="fb-form">
            <label className="fb-field">
              <span>Customer Name</span>
              <input
                type="text"
                required
                value={saleCustomer}
                onChange={(e) => setSaleCustomer(e.target.value)}
              />
            </label>
            <label className="fb-field">
              <span>Product</span>
              <select value={saleProductId} onChange={(e) => setSaleProductId(e.target.value)}>
                {products.length === 0 ? <option value="">No products yet</option> : null}
                {products.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name} ({formatMinorInr(p.selling_price_minor)} • Stock: {p.current_stock})
                  </option>
                ))}
              </select>
            </label>
            <label className="fb-field">
              <span>Quantity</span>
              <input
                type="number"
                min="1"
                required
                value={saleQty}
                onChange={(e) => setSaleQty(e.target.value)}
              />
            </label>
            <button type="submit" className="fb-button" disabled={products.length === 0}>
              Record Sale
            </button>
          </form>
        </Card>

        {canManage ? (
          <Card title="Add Inventory Product" subtitle="Owner & Manager catalog control">
            <form onSubmit={(e) => void handleCreateProduct(e)} className="fb-form">
              <label className="fb-field">
                <span>Product Name</span>
                <input
                  type="text"
                  required
                  value={prodName}
                  onChange={(e) => setProdName(e.target.value)}
                  placeholder="Organic Rice 5kg"
                />
              </label>
              <label className="fb-field">
                <span>SKU</span>
                <input
                  type="text"
                  required
                  value={prodSku}
                  onChange={(e) => setProdSku(e.target.value)}
                  placeholder="RICE-5KG"
                />
              </label>
              <div className="fb-filter-row">
                <label className="fb-field-inline">
                  <span>Sell Price (INR)</span>
                  <input
                    type="number"
                    step="0.01"
                    min="1"
                    required
                    value={prodPrice}
                    onChange={(e) => setProdPrice(e.target.value)}
                  />
                </label>
                <label className="fb-field-inline">
                  <span>Cost Price (INR)</span>
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    value={prodCost}
                    onChange={(e) => setProdCost(e.target.value)}
                  />
                </label>
              </div>
              <div className="fb-filter-row">
                <label className="fb-field-inline">
                  <span>Initial Stock</span>
                  <input
                    type="number"
                    min="0"
                    value={prodStock}
                    onChange={(e) => setProdStock(e.target.value)}
                  />
                </label>
                <label className="fb-field-inline">
                  <span>Reorder Level</span>
                  <input
                    type="number"
                    min="0"
                    value={prodReorder}
                    onChange={(e) => setProdReorder(e.target.value)}
                  />
                </label>
              </div>
              <button type="submit" className="fb-button">
                Add Product
              </button>
            </form>
          </Card>
        ) : null}
      </div>

      <div className="fb-grid">
        <Card title="Inventory & Low-Stock Alerts" subtitle="Current stock vs reorder thresholds">
          {loading ? (
            <p>Loading inventory...</p>
          ) : products.length === 0 ? (
            <p className="fb-empty-text">No inventory products recorded yet.</p>
          ) : (
            <ul className="fb-module-list">
              {products.map((p) => (
                <li key={p.id} className="fb-module-item fb-row-between">
                  <div>
                    <strong>
                      {p.name} ({p.sku})
                    </strong>
                    <span>
                      Stock: {p.current_stock} (Reorder at {p.reorder_level}) •{" "}
                      {formatMinorInr(p.selling_price_minor)}
                    </span>
                  </div>
                  <div className="fb-row-gap">
                    <StatusBadge
                      tone={p.is_low_stock ? "error" : "success"}
                      label={p.is_low_stock ? "LOW STOCK" : "IN STOCK"}
                    />
                    {canManage ? (
                      <button
                        type="button"
                        className="fb-button fb-button--secondary"
                        onClick={() =>
                          void financeService
                            .adjustStock(accessToken!, orgId, p.id, {
                              quantity_delta: 5,
                              movement_type: "restock",
                            })
                            .then(loadData)
                        }
                      >
                        +5 Restock
                      </button>
                    ) : null}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card title="Invoices & Recurring Reminders" subtitle="Customer bills and upcoming recurring expenses">
          {invoices.length === 0 ? (
            <p className="fb-empty-text">No invoices yet.</p>
          ) : (
            <ul className="fb-module-list">
              {invoices.slice(0, 5).map((inv) => (
                <li key={inv.id} className="fb-module-item fb-row-between">
                  <div>
                    <strong>
                      {inv.invoice_number} — {formatMinorInr(inv.total_minor)}
                    </strong>
                    <span>{inv.customer_name}</span>
                  </div>
                  <div className="fb-row-gap">
                    <StatusBadge
                      tone={inv.payment_status === "paid" ? "success" : "warning"}
                      label={inv.payment_status}
                    />
                    {inv.payment_status === "unpaid" ? (
                      <button
                        type="button"
                        className="fb-button"
                        onClick={() =>
                          void financeService
                            .updateInvoiceStatus(accessToken!, orgId, inv.id, "paid")
                            .then(loadData)
                        }
                      >
                        Mark Paid
                      </button>
                    ) : null}
                  </div>
                </li>
              ))}
            </ul>
          )}

          <div className="fb-section-block">
            <h3 className="fb-subheading">Recurring Expense Reminders</h3>
            <form onSubmit={(e) => void handleAddReminder(e)} className="fb-filter-row">
              <input
                type="text"
                required
                className="fb-input-inline"
                placeholder="Bill title (e.g. Shop Rent)"
                value={remTitle}
                onChange={(e) => setRemTitle(e.target.value)}
              />
              <input
                type="number"
                required
                min="1"
                className="fb-input-inline"
                placeholder="Amount (INR)"
                value={remAmount}
                onChange={(e) => setRemAmount(e.target.value)}
              />
              <input
                type="date"
                required
                className="fb-input-inline"
                value={remDate}
                onChange={(e) => setRemDate(e.target.value)}
              />
              <button type="submit" className="fb-button">
                Add Reminder
              </button>
            </form>
            <ul className="fb-module-list fb-section-block">
              {reminders.map((r) => (
                <li key={r.id} className="fb-module-item fb-row-between">
                  <div>
                    <strong>
                      {r.title} — {formatMinorInr(r.amount_minor)}
                    </strong>
                    <span>
                      {r.frequency} • Due {r.next_due_date}
                    </span>
                  </div>
                  <StatusBadge
                    tone={r.is_due_soon ? "warning" : "neutral"}
                    label={r.is_due_soon ? "DUE SOON" : "SCHEDULED"}
                  />
                </li>
              ))}
            </ul>
          </div>
        </Card>
      </div>

      <div className="fb-grid">
        {report ? (
          <Card title="Business Profit & Revenue Report" subtitle="Owner & Manager report">
            <dl className="fb-meta-list">
              <div>
                <dt>Sales Revenue</dt>
                <dd>{formatMinorInr(report.total_sales_revenue_minor)}</dd>
              </div>
              <div>
                <dt>Estimated COGS</dt>
                <dd>{formatMinorInr(report.estimated_cogs_minor)}</dd>
              </div>
              <div>
                <dt>Gross Profit</dt>
                <dd>{formatMinorInr(report.gross_profit_minor)}</dd>
              </div>
              <div>
                <dt>Net Operating Result</dt>
                <dd>{formatMinorInr(report.net_operating_minor)}</dd>
              </div>
            </dl>
          </Card>
        ) : null}

        <Card title="Business Notifications" subtitle="Low-stock & reminder alerts">
          {notifications.length === 0 ? (
            <p className="fb-empty-text">No alerts right now.</p>
          ) : (
            <ul className="fb-module-list">
              {notifications.slice(0, 6).map((n) => (
                <li key={n.id} className="fb-module-item fb-row-between">
                  <div>
                    <strong>{n.title}</strong>
                    <span>{n.message}</span>
                  </div>
                  {!n.is_read ? (
                    <button
                      type="button"
                      className="fb-button fb-button--secondary"
                      onClick={() =>
                        void financeService.markNotificationRead(accessToken!, n.id).then(loadData)
                      }
                    >
                      Mark Read
                    </button>
                  ) : (
                    <StatusBadge tone="neutral" label="Read" />
                  )}
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </div>
  );
}

