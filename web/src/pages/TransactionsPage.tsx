import { useCallback, useEffect, useState } from "react";
import { Card } from "../components/common/Card";
import { StatusBadge } from "../components/common/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { useRealtime } from "../context/RealtimeContext";
import { financeService, formatMinorInr } from "../services/financeService";
import type { TransactionRecord } from "../types/finance";

export function TransactionsPage() {
  const { accessToken, activeOrgId } = useAuth();
  const { eventVersion, status: wsStatus } = useRealtime();

  const [search, setSearch] = useState("");
  const [txnType, setTxnType] = useState("");
  const [sourceFilter, setSourceFilter] = useState("");
  const [transactions, setTransactions] = useState<TransactionRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadTransactions = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    try {
      const list = await financeService.searchTransactions(accessToken, {
        organization_id: activeOrgId,
        transaction_type: txnType || undefined,
        search: search || undefined,
      });
      setTransactions(
        sourceFilter ? list.filter((item) => item.source === sourceFilter) : list
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load transactions");
    } finally {
      setLoading(false);
    }
  }, [accessToken, activeOrgId, txnType, search, sourceFilter]);

  useEffect(() => {
    void loadTransactions();
  }, [loadTransactions, eventVersion]);

  return (
    <div className="fb-stack">
      <div className="fb-row-between">
        <div>
          <h1 className="fb-page-title">Transaction History</h1>
          <p className="fb-card-subtitle">
            Unified personal &amp; organization ledger ({wsStatus === "connected" ? "Real-time sync on" : wsStatus})
          </p>
        </div>
        <button type="button" className="fb-button" onClick={() => void loadTransactions()}>
          Refresh
        </button>
      </div>

      <Card title="Search & Filter" subtitle="Filter across user, sandbox, and synthetic records">
        <div className="fb-filter-row">
          <input
            type="search"
            className="fb-input-inline"
            aria-label="Search transactions"
            placeholder="Search description or category..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <select
            className="fb-input-inline"
            aria-label="Filter by transaction type"
            value={txnType}
            onChange={(e) => setTxnType(e.target.value)}
          >
            <option value="">All Types</option>
            <option value="income">Income</option>
            <option value="expense">Expense</option>
            <option value="payment">Payment</option>
            <option value="sale">Sale</option>
          </select>
          <select
            className="fb-input-inline"
            aria-label="Filter by source"
            value={sourceFilter}
            onChange={(e) => setSourceFilter(e.target.value)}
          >
            <option value="">All Sources</option>
            <option value="user">User Entered</option>
            <option value="sandbox">Payment Sandbox</option>
            <option value="synthetic">Synthetic Stream</option>
          </select>
        </div>

        {error ? <p className="fb-error-text">{error}</p> : null}

        {loading ? (
          <p>Loading transactions...</p>
        ) : transactions.length === 0 ? (
          <p className="fb-empty-text">No transactions match the selected filters.</p>
        ) : (
          <div className="fb-table-wrap">
            <table className="fb-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Type</th>
                  <th>Category</th>
                  <th>Description</th>
                  <th>Source</th>
                  <th>Amount</th>
                </tr>
              </thead>
              <tbody>
                {transactions.map((t) => (
                  <tr key={t.id}>
                    <td>{new Date(t.occurred_at).toLocaleString()}</td>
                    <td>{t.transaction_type.toUpperCase()}</td>
                    <td>{t.category}</td>
                    <td>{t.description || "—"}</td>
                    <td>
                      <StatusBadge
                        tone={
                          t.source === "sandbox"
                            ? "warning"
                            : t.source === "synthetic"
                              ? "neutral"
                              : "success"
                        }
                        label={t.source.toUpperCase()}
                      />
                    </td>
                    <td>
                      <strong>{formatMinorInr(t.amount_minor)}</strong>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}

