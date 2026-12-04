import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Card } from "../components/common/Card";
import { MonthlyBarChart } from "../components/common/MonthlyBarChart";
import { StatusBadge } from "../components/common/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { useRealtime } from "../context/RealtimeContext";
import { financeService, formatMinorInr, majorToMinor } from "../services/financeService";
import type { BudgetStatus, FinancialReport, IncomeRecord } from "../types/finance";

export function FinancePage() {
  const { accessToken, activeOrgId } = useAuth();
  const { eventVersion } = useRealtime();
  const now = new Date();
  const [month, setMonth] = useState(now.getUTCMonth() + 1);
  const [year, setYear] = useState(now.getUTCFullYear());

  const [incomeTitle, setIncomeTitle] = useState("");
  const [incomeSource, setIncomeSource] = useState("salary");
  const [incomeAmount, setIncomeAmount] = useState("");

  const [budgetCategory, setBudgetCategory] = useState("Food");
  const [budgetLimit, setBudgetLimit] = useState("");
  const [budgetThreshold, setBudgetThreshold] = useState("80");

  const [incomes, setIncomes] = useState<IncomeRecord[]>([]);
  const [budgets, setBudgets] = useState<BudgetStatus[]>([]);
  const [report, setReport] = useState<FinancialReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    try {
      const [incList, budList, rep] = await Promise.all([
        financeService.listIncome(accessToken, activeOrgId),
        financeService.listBudgets(accessToken, { organization_id: activeOrgId, month, year }),
        financeService.getFinancialReport(accessToken, { organization_id: activeOrgId, month, year }),
      ]);
      setIncomes(incList);
      setBudgets(budList);
      setReport(rep);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load financial data");
    } finally {
      setLoading(false);
    }
  }, [accessToken, activeOrgId, month, year]);

  useEffect(() => {
    void loadData();
  }, [loadData, eventVersion]);

  async function handleAddIncome(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!accessToken) return;
    const minor = majorToMinor(incomeAmount);
    if (minor <= 0) {
      setError("Enter a valid positive income amount.");
      return;
    }
    setError(null);
    setNotice(null);
    try {
      await financeService.addIncome(accessToken, {
        title: incomeTitle,
        income_source: incomeSource,
        amount_minor: minor,
        organization_id: activeOrgId,
      });
      setIncomeTitle("");
      setIncomeAmount("");
      setNotice("Income recorded and balance summary updated.");
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to record income");
    }
  }

  async function handleSetBudget(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!accessToken) return;
    const minor = majorToMinor(budgetLimit);
    if (minor <= 0) {
      setError("Enter a valid positive budget limit.");
      return;
    }
    setError(null);
    setNotice(null);
    try {
      await financeService.setBudget(accessToken, {
        category: budgetCategory,
        monthly_limit_minor: minor,
        alert_threshold_pct: Number.parseInt(budgetThreshold, 10) || 80,
        month,
        year,
        organization_id: activeOrgId,
      });
      setBudgetLimit("");
      setNotice(`Budget saved for ${budgetCategory}.`);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save budget");
    }
  }

  const summary = report?.summary;

  return (
    <div className="fb-stack">
      <div className="fb-filter-row">
        <label className="fb-field-inline">
          <span>Month</span>
          <input
            type="number"
            min={1}
            max={12}
            value={month}
            onChange={(e) => setMonth(Number(e.target.value) || 1)}
          />
        </label>
        <label className="fb-field-inline">
          <span>Year</span>
          <input
            type="number"
            min={2020}
            max={2100}
            value={year}
            onChange={(e) => setYear(Number(e.target.value) || now.getUTCFullYear())}
          />
        </label>
      </div>

      <div className="fb-kpi-grid">
        <div className="fb-kpi-card">
          <span className="fb-kpi-label">Total Income</span>
          <strong className="fb-kpi-value">
            {summary ? formatMinorInr(summary.total_income_minor) : "—"}
          </strong>
        </div>
        <div className="fb-kpi-card">
          <span className="fb-kpi-label">Total Expenses</span>
          <strong className="fb-kpi-value">
            {summary ? formatMinorInr(summary.total_expense_minor) : "—"}
          </strong>
        </div>
        <div className="fb-kpi-card">
          <span className="fb-kpi-label">Net Balance</span>
          <strong className="fb-kpi-value">
            {summary ? formatMinorInr(summary.net_balance_minor) : "—"}
          </strong>
        </div>
        <div className="fb-kpi-card">
          <span className="fb-kpi-label">Monthly Net</span>
          <strong className="fb-kpi-value">
            {summary ? formatMinorInr(summary.monthly_net_minor) : "—"}
          </strong>
        </div>
      </div>

      {notice ? <p className="fb-success-text">{notice}</p> : null}
      {error ? <p className="fb-error-text">{error}</p> : null}

      <div className="fb-grid">
        <Card title="Record Income" subtitle="Track salary, freelance, or business revenue">
          <form onSubmit={(e) => void handleAddIncome(e)} className="fb-form">
            <label className="fb-field">
              <span>Title</span>
              <input
                type="text"
                required
                value={incomeTitle}
                onChange={(e) => setIncomeTitle(e.target.value)}
                placeholder="October Salary"
              />
            </label>
            <label className="fb-field">
              <span>Source</span>
              <select value={incomeSource} onChange={(e) => setIncomeSource(e.target.value)}>
                <option value="salary">Salary</option>
                <option value="freelance">Freelance</option>
                <option value="business_revenue">Business Revenue</option>
                <option value="allowance">Allowance</option>
                <option value="other">Other</option>
              </select>
            </label>
            <label className="fb-field">
              <span>Amount (INR)</span>
              <input
                type="number"
                step="0.01"
                min="1"
                required
                value={incomeAmount}
                onChange={(e) => setIncomeAmount(e.target.value)}
                placeholder="25000"
              />
            </label>
            <button type="submit" className="fb-button">
              Add Income
            </button>
          </form>
        </Card>

        <Card title="Set Monthly Budget" subtitle="Monitor spending against category limits">
          <form onSubmit={(e) => void handleSetBudget(e)} className="fb-form">
            <label className="fb-field">
              <span>Category</span>
              <input
                type="text"
                required
                value={budgetCategory}
                onChange={(e) => setBudgetCategory(e.target.value)}
              />
            </label>
            <label className="fb-field">
              <span>Monthly Limit (INR)</span>
              <input
                type="number"
                step="0.01"
                min="1"
                required
                value={budgetLimit}
                onChange={(e) => setBudgetLimit(e.target.value)}
                placeholder="5000"
              />
            </label>
            <label className="fb-field">
              <span>Alert Threshold (%)</span>
              <input
                type="number"
                min="1"
                max="100"
                value={budgetThreshold}
                onChange={(e) => setBudgetThreshold(e.target.value)}
              />
            </label>
            <button type="submit" className="fb-button">
              Save Budget
            </button>
          </form>
        </Card>
      </div>

      <div className="fb-grid">
        <Card title="Budget Monitoring" subtitle={`Active budgets for ${month}/${year}`}>
          {loading ? (
            <p>Loading budgets...</p>
          ) : budgets.length === 0 ? (
            <p className="fb-empty-text">No budgets configured for this month.</p>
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
                      label={`${b.utilization_pct}% (${b.status})`}
                    />
                  </div>
                  <div className="fb-progress-track">
                    <div
                      className={`fb-progress-fill fb-progress-fill--${b.status}`}
                      style={{ width: `${Math.min(100, b.utilization_pct)}%` }}
                    />
                  </div>
                  <span>
                    Spent {formatMinorInr(b.spent_minor)} of {formatMinorInr(b.monthly_limit_minor)}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card title="Monthly Cash-Flow Report" subtitle="Income vs Expenses across months">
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
      </div>

      <Card title="Recorded Income History" subtitle="All income entries for active workspace">
        {incomes.length === 0 ? (
          <p className="fb-empty-text">No income records yet.</p>
        ) : (
          <ul className="fb-module-list">
            {incomes.map((inc) => (
              <li key={inc.id} className="fb-module-item fb-row-between">
                <div>
                  <strong>
                    {inc.title} — {formatMinorInr(inc.amount_minor)}
                  </strong>
                  <span>
                    {inc.income_source} • {new Date(inc.received_at).toLocaleDateString()}
                  </span>
                </div>
                <button
                  type="button"
                  className="fb-button fb-button--secondary"
                  onClick={() => void financeService.deleteIncome(accessToken!, inc.id).then(loadData)}
                >
                  Delete
                </button>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}

