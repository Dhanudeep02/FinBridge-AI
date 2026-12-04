import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Card } from "../components/common/Card";
import { MonthlyBarChart } from "../components/common/MonthlyBarChart";
import { StatusBadge } from "../components/common/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { useRealtime } from "../context/RealtimeContext";
import {
  aiService,
  type AnomalyDetectionResponse,
  type ExpenseForecastResponse,
} from "../services/aiService";
import { financeService, formatMinorInr } from "../services/financeService";
import type {
  BudgetStatus,
  ExpenseAnalytics,
  FinancialReport,
  TransactionRecord,
} from "../types/finance";

export function DashboardPage() {
  const { accessToken, activeOrgId, user } = useAuth();
  const { eventVersion, status: wsStatus } = useRealtime();
  const now = new Date();
  const month = now.getUTCMonth() + 1;
  const year = now.getUTCFullYear();

  const [report, setReport] = useState<FinancialReport | null>(null);
  const [budgets, setBudgets] = useState<BudgetStatus[]>([]);
  const [expAnalytics, setExpAnalytics] = useState<ExpenseAnalytics | null>(null);
  const [recentTxns, setRecentTxns] = useState<TransactionRecord[]>([]);
  const [forecast, setForecast] = useState<ExpenseForecastResponse | null>(null);
  const [anomalies, setAnomalies] = useState<AnomalyDetectionResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadDashboard = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    try {
      const [rep, budList, anal, txns, fcst, anom] = await Promise.all([
        financeService.getFinancialReport(accessToken, { organization_id: activeOrgId, month, year }),
        financeService.listBudgets(accessToken, { organization_id: activeOrgId, month, year }),
        financeService.getExpenseAnalytics(accessToken, { organization_id: activeOrgId }),
        financeService.searchTransactions(accessToken, { organization_id: activeOrgId }),
        aiService.getExpenseForecast(accessToken, 30, activeOrgId),
        aiService.getAnomalies(accessToken, activeOrgId),
      ]);
      setReport(rep);
      setBudgets(budList);
      setExpAnalytics(anal);
      setRecentTxns(txns.slice(0, 6));
      setForecast(fcst);
      setAnomalies(anom);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard data");
    } finally {
      setLoading(false);
    }
  }, [accessToken, activeOrgId, month, year]);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard, eventVersion]);

  const summary = report?.summary;

  return (
    <div className="fb-stack">
      <div className="fb-row-between">
        <div>
          <h1 className="fb-page-title">Welcome back, {user?.full_name}</h1>
          <p className="fb-card-subtitle">
            Real-time financial overview ({wsStatus === "connected" ? "Live WebSocket active" : wsStatus})
          </p>
        </div>
        <div className="fb-row-gap">
          <Link to="/finance" className="fb-button">
            + Add Income
          </Link>
          <Link to="/expenses" className="fb-button fb-button--secondary">
            + Add Expense
          </Link>
        </div>
      </div>

      {error ? (
        <p className="fb-error-text" role="alert">
          {error}
        </p>
      ) : null}

      <div className="fb-kpi-grid">
        <div className="fb-kpi-card">
          <span className="fb-kpi-label">Total Recorded Income</span>
          <strong className="fb-kpi-value">
            {summary ? formatMinorInr(summary.total_income_minor) : loading ? "..." : "—"}
          </strong>
        </div>
        <div className="fb-kpi-card">
          <span className="fb-kpi-label">Total Recorded Expenses</span>
          <strong className="fb-kpi-value">
            {summary ? formatMinorInr(summary.total_expense_minor) : loading ? "..." : "—"}
          </strong>
        </div>
        <div className="fb-kpi-card">
          <span className="fb-kpi-label">Available Balance</span>
          <strong className="fb-kpi-value">
            {summary ? formatMinorInr(summary.net_balance_minor) : loading ? "..." : "—"}
          </strong>
        </div>
        <div className="fb-kpi-card">
          <span className="fb-kpi-label">Budgets At Risk</span>
          <strong className="fb-kpi-value">
            {summary ? `${summary.budgets_at_risk_count} / ${summary.active_budgets_count}` : "—"}
          </strong>
        </div>
      </div>

      <div className="fb-grid">
        <Card
          title="Monthly Financial Trends"
          subtitle="Income vs Expenses across recorded months"
          actions={<Link to="/reports">Full Reports</Link>}
        >
          <MonthlyBarChart
            title="Monthly Income vs Expenses"
            primaryLabel="Income"
            secondaryLabel="Expenses"
            points={(report?.monthly_breakdown ?? []).map((pt) => ({
              label: pt.label,
              valueMinor: pt.income_minor,
              secondaryMinor: pt.expense_minor,
            }))}
          />
        </Card>

        <Card
          title="AI Insights Snapshot"
          subtitle="Local Scikit-learn forecasts & review flags"
          actions={<Link to="/ai-insights">Open AI Insights</Link>}
        >
          {loading ? (
            <p>Analyzing patterns...</p>
          ) : (
            <div className="fb-stack-sm">
              <div>
                <strong>30-Day Expense Forecast: </strong>
                {forecast?.insufficient_data ? (
                  <StatusBadge tone="warning" label="Insufficient Data" />
                ) : forecast?.predicted_total_minor !== null && forecast?.predicted_total_minor !== undefined ? (
                  <span>
                    {formatMinorInr(forecast.predicted_total_minor)} (Range{" "}
                    {formatMinorInr(forecast.lower_bound_minor ?? 0)} –{" "}
                    {formatMinorInr(forecast.upper_bound_minor ?? 0)})
                  </span>
                ) : (
                  <span>—</span>
                )}
                {forecast ? <p className="fb-card-subtitle">{forecast.message}</p> : null}
              </div>

              <div>
                <strong>Unusual Spending Review: </strong>
                {anomalies?.insufficient_data ? (
                  <StatusBadge tone="warning" label="Insufficient Data" />
                ) : (
                  <StatusBadge
                    tone={anomalies && anomalies.alerts.length > 0 ? "warning" : "success"}
                    label={`${anomalies?.alerts.length ?? 0} item(s) for review`}
                  />
                )}
                {anomalies ? <p className="fb-card-subtitle">{anomalies.message}</p> : null}
              </div>
            </div>
          )}
        </Card>
      </div>

      <div className="fb-grid">
        <Card
          title="Budget Progress"
          subtitle={`Configured limits for ${month}/${year}`}
          actions={<Link to="/finance">Manage Budgets</Link>}
        >
          {budgets.length === 0 ? (
            <p className="fb-empty-text">No budgets set for this month yet.</p>
          ) : (
            <ul className="fb-module-list">
              {budgets.map((b) => (
                <li key={b.id} className="fb-module-item">
                  <div className="fb-row-between">
                    <strong>{b.category}</strong>
                    <StatusBadge
                      tone={
                        b.status === "exceeded"
                          ? "error"
                          : b.status === "warning"
                            ? "warning"
                            : "success"
                      }
                      label={`${b.utilization_pct}%`}
                    />
                  </div>
                  <div className="fb-progress-track">
                    <div
                      className={`fb-progress-fill fb-progress-fill--${b.status}`}
                      style={{ width: `${Math.min(100, b.utilization_pct)}%` }}
                    />
                  </div>
                  <span>
                    {formatMinorInr(b.spent_minor)} of {formatMinorInr(b.monthly_limit_minor)}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card
          title="Expense Breakdown"
          subtitle="Category totals from recorded expenses"
          actions={<Link to="/expenses">Manage Expenses</Link>}
        >
          {!expAnalytics || expAnalytics.by_category.length === 0 ? (
            <p className="fb-empty-text">No expenses recorded yet.</p>
          ) : (
            <ul className="fb-module-list">
              {expAnalytics.by_category.map((cat) => (
                <li key={cat.category_name} className="fb-module-item fb-row-between">
                  <strong>
                    {cat.category_name} ({cat.count})
                  </strong>
                  <span>{formatMinorInr(cat.total_minor)}</span>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>

      <Card
        title="Recent Transactions"
        subtitle="Latest recorded inflows, expenses, sales & sandbox payments"
        actions={<Link to="/transactions">View All History</Link>}
      >
        {recentTxns.length === 0 ? (
          <p className="fb-empty-text">No transactions recorded yet.</p>
        ) : (
          <ul className="fb-module-list">
            {recentTxns.map((t) => (
              <li key={t.id} className="fb-module-item fb-row-between">
                <div>
                  <strong>
                    {t.transaction_type.toUpperCase()} — {formatMinorInr(t.amount_minor)}
                  </strong>
                  <span>
                    {t.category} • {t.description} • {new Date(t.occurred_at).toLocaleDateString()}
                  </span>
                </div>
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
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}

