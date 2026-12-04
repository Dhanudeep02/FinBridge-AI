import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Card } from "../components/common/Card";
import { StatusBadge } from "../components/common/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { useRealtime } from "../context/RealtimeContext";
import { financeService, formatMinorInr, majorToMinor } from "../services/financeService";
import { realtimeService } from "../services/realtimeService";
import type { PaymentRecord, PaymentSummary, TransactionRecord } from "../types/finance";

export function PaymentsPage() {
  const { accessToken, activeOrgId, user } = useAuth();
  const { status: wsStatus, recentEvents, eventVersion } = useRealtime();

  const [amountRupees, setAmountRupees] = useState("500");
  const [paymentMethod, setPaymentMethod] = useState("sandbox_upi");
  const [referenceNote, setReferenceNote] = useState("");
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");

  const [payments, setPayments] = useState<PaymentRecord[]>([]);
  const [transactions, setTransactions] = useState<TransactionRecord[]>([]);
  const [summary, setSummary] = useState<PaymentSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    try {
      const [payList, sum, txnList] = await Promise.all([
        financeService.listPayments(accessToken, {
          organization_id: activeOrgId,
          payment_status: statusFilter || undefined,
          search: search || undefined,
        }),
        financeService.getPaymentSummary(accessToken, activeOrgId),
        financeService.searchTransactions(accessToken, {
          organization_id: activeOrgId,
          search: search || undefined,
        }),
      ]);
      setPayments(payList);
      setSummary(sum);
      setTransactions(txnList);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load payments");
    } finally {
      setLoading(false);
    }
  }, [accessToken, activeOrgId, statusFilter, search]);

  useEffect(() => {
    void loadData();
  }, [loadData, eventVersion]);

  async function handleEmitSynthetic() {
    if (!accessToken || !user) return;
    setError(null);
    setNotice(null);
    try {
      const eventId = `syn_ui_${Date.now()}`;
      await realtimeService.ingestEvent(accessToken, {
        event_id: eventId,
        event_type: "expense.created",
        source: "synthetic",
        schema_version: 1,
        user_id: user.id,
        organization_id: activeOrgId,
        amount_minor: 27500,
        currency: "INR",
        category: "Food",
        occurred_at: new Date().toISOString(),
        metadata: {
          merchant_name: "Synthetic Demo Cafe",
          description: "[SYNTHETIC] Live stream test expense",
          payment_method: "demo_upi",
        },
      });
      setNotice(`Synthetic event ${eventId} ingested.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to emit synthetic event");
    }
  }

  async function handleCreateOrder(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!accessToken) return;
    const minor = majorToMinor(amountRupees);
    if (minor <= 0) {
      setError("Enter a valid positive amount in INR.");
      return;
    }
    setSubmitting(true);
    setError(null);
    setNotice(null);
    try {
      const created = await financeService.createSandboxOrder(accessToken, {
        amount_minor: minor,
        payment_method: paymentMethod,
        organization_id: activeOrgId,
        reference_note: referenceNote.trim() || undefined,
      });
      setReferenceNote("");
      setNotice(`Sandbox order ${created.provider_order_id} created. Verify outcome below.`);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create sandbox order");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleVerify(paymentId: string, outcome: "captured" | "failed") {
    if (!accessToken) return;
    setError(null);
    setNotice(null);
    try {
      const updated = await financeService.verifySandboxPayment(accessToken, paymentId, outcome);
      setNotice(`Sandbox payment ${updated.provider_order_id} marked ${updated.payment_status}.`);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verification failed");
    }
  }

  return (
    <div className="fb-stack">
      <div className="fb-kpi-grid">
        <div className="fb-kpi-card">
          <span className="fb-kpi-label">Captured (Sandbox)</span>
          <strong className="fb-kpi-value">
            {summary ? formatMinorInr(summary.captured_amount_minor) : "—"}
          </strong>
        </div>
        <div className="fb-kpi-card">
          <span className="fb-kpi-label">Total Orders</span>
          <strong className="fb-kpi-value">{summary ? summary.total_count : "—"}</strong>
        </div>
        <div className="fb-kpi-card">
          <span className="fb-kpi-label">Pending Orders</span>
          <strong className="fb-kpi-value">{summary ? summary.pending_count : "—"}</strong>
        </div>
        <div className="fb-kpi-card">
          <span className="fb-kpi-label">Failed Orders</span>
          <strong className="fb-kpi-value">{summary ? summary.failed_count : "—"}</strong>
        </div>
      </div>

      <div className="fb-grid">
        <Card
          title="Initiate Sandbox Payment"
          subtitle="Test-only sandbox workflow — no real money or payment credentials"
        >
          <form onSubmit={(e) => void handleCreateOrder(e)} className="fb-form">
            <label className="fb-field">
              <span>Amount (INR)</span>
              <input
                type="number"
                step="0.01"
                min="1"
                required
                value={amountRupees}
                onChange={(e) => setAmountRupees(e.target.value)}
              />
            </label>
            <label className="fb-field">
              <span>Payment Method Category</span>
              <select value={paymentMethod} onChange={(e) => setPaymentMethod(e.target.value)}>
                <option value="sandbox_upi">Sandbox UPI</option>
                <option value="sandbox_card">Sandbox Card</option>
                <option value="sandbox_netbanking">Sandbox NetBanking</option>
                <option value="sandbox_wallet">Sandbox Wallet</option>
                <option value="cash">Cash</option>
              </select>
            </label>
            <label className="fb-field">
              <span>Reference Note (Optional)</span>
              <input
                type="text"
                value={referenceNote}
                onChange={(e) => setReferenceNote(e.target.value)}
                placeholder="Order or bill reference"
              />
            </label>

            {notice ? <p className="fb-success-text">{notice}</p> : null}
            {error ? <p className="fb-error-text">{error}</p> : null}

            <button type="submit" className="fb-button" disabled={submitting}>
              {submitting ? "Creating..." : "Create Sandbox Order"}
            </button>
          </form>
        </Card>

        <Card
          title="Payment History & Sandbox Verification"
          subtitle="All sandbox records are explicitly tagged TEST / SANDBOX"
        >
          <div className="fb-filter-row">
            <input
              type="search"
              className="fb-input-inline"
              placeholder="Search order ID or note..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
            <select
              className="fb-input-inline"
              aria-label="Filter by payment status"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="">All Statuses</option>
              <option value="created">Created</option>
              <option value="captured">Captured</option>
              <option value="failed">Failed</option>
            </select>
          </div>

          {loading ? (
            <p>Loading payment history...</p>
          ) : payments.length === 0 ? (
            <p className="fb-empty-text">No sandbox payments recorded yet.</p>
          ) : (
            <ul className="fb-module-list">
              {payments.map((p) => (
                <li key={p.id} className="fb-module-item fb-row-between">
                  <div>
                    <strong>
                      {formatMinorInr(p.amount_minor)} • {p.payment_method}
                    </strong>
                    <span>
                      {p.provider_order_id}
                      {p.reference_note ? ` • ${p.reference_note}` : ""}
                    </span>
                  </div>
                  <div className="fb-row-gap">
                    {p.is_sandbox ? <StatusBadge tone="warning" label="SANDBOX" /> : null}
                    <StatusBadge
                      tone={
                        p.payment_status === "captured"
                          ? "success"
                          : p.payment_status === "failed"
                            ? "error"
                            : "neutral"
                      }
                      label={p.payment_status}
                    />
                    {p.payment_status === "created" ? (
                      <>
                        <button
                          type="button"
                          className="fb-button"
                          onClick={() => void handleVerify(p.id, "captured")}
                        >
                          Verify Capture
                        </button>
                        <button
                          type="button"
                          className="fb-button fb-button--secondary"
                          onClick={() => void handleVerify(p.id, "failed")}
                        >
                          Simulate Fail
                        </button>
                      </>
                    ) : null}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>

      <Card
        title="Canonical Transaction Ledger"
        subtitle={`Live stream status: ${wsStatus} — auto-updates without page refresh`}
        actions={
          <button
            type="button"
            className="fb-button fb-button--secondary"
            onClick={() => void handleEmitSynthetic()}
          >
            Emit Synthetic Event
          </button>
        }
      >
        {recentEvents.length > 0 ? (
          <div className="fb-section-block">
            <h3 className="fb-subheading">Recent Live Events ({recentEvents.length})</h3>
            <ul className="fb-module-list">
              {recentEvents.slice(0, 4).map((evt) => (
                <li key={evt.event_id} className="fb-module-item fb-row-between">
                  <span>
                    <strong>{evt.event_type}</strong> • {evt.event_id}
                  </span>
                  <StatusBadge
                    tone={evt.source === "synthetic" ? "warning" : "neutral"}
                    label={evt.source.toUpperCase()}
                  />
                </li>
              ))}
            </ul>
          </div>
        ) : null}

        {transactions.length === 0 ? (
          <p className="fb-empty-text">No matching transactions found.</p>
        ) : (
          <ul className="fb-module-list">
            {transactions.map((t) => (
              <li key={t.id} className="fb-module-item fb-row-between">
                <div>
                  <strong>
                    {t.transaction_type.toUpperCase()} — {formatMinorInr(t.amount_minor)}
                  </strong>
                  <span>
                    {t.category} • {t.description}
                  </span>
                </div>
                <StatusBadge
                  tone={t.source === "sandbox" ? "warning" : "neutral"}
                  label={t.source.toUpperCase()}
                />
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}

