import { useCallback, useEffect, useState } from "react";
import { Card } from "../components/common/Card";
import { MonthlyBarChart } from "../components/common/MonthlyBarChart";
import { useAuth } from "../context/AuthContext";
import { useRealtime } from "../context/RealtimeContext";
import { financeService, formatMinorInr } from "../services/financeService";
import type { BusinessReport, FinancialReport } from "../types/finance";

export function ReportsPage() {
  const { accessToken, activeOrgId, memberships } = useAuth();
  const { eventVersion } = useRealtime();
  const now = new Date();
  const [month, setMonth] = useState(now.getUTCMonth() + 1);
  const [year, setYear] = useState(now.getUTCFullYear());

  const [report, setReport] = useState<FinancialReport | null>(null);
  const [bizReport, setBizReport] = useState<BusinessReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const activeMembership = memberships.find((m) => m.organization_id === activeOrgId) ?? null;
  const canViewBizReport =
    Boolean(activeOrgId) &&
    (activeMembership?.permissions.includes("operations:manage") ?? false);

  const loadReports = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    try {
      const rep = await financeService.getFinancialReport(accessToken, {
        organization_id: activeOrgId,
        month,
        year,
      });
      setReport(rep);
      if (activeOrgId && canViewBizReport) {
        setBizReport(await financeService.getBusinessReport(accessToken, activeOrgId));
      } else {
        setBizReport(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load reports");
    } finally {
      setLoading(false);
    }
  }, [accessToken, activeOrgId, month, year, canViewBizReport]);

  useEffect(() => {
    void loadReports();
  }, [loadReports, eventVersion]);

  function csvCell(raw: string): string {
    const safe = /^[=+\-@]/.test(raw) ? `'${raw}` : raw;
    return `"${safe.replace(/"/g, '""')}"`;
  }

  function handleExportCsv() {
    if (!report) return;
    const lines = [
      "Month,Income (INR),Expenses (INR),Net (INR)",
      ...report.monthly_breakdown.map(
        (m) =>
          `${csvCell(m.label)},${(m.income_minor / 100).toFixed(2)},${(m.expense_minor / 100).toFixed(2)},${(m.net_minor / 100).toFixed(2)}`
      ),
    ];
    const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `finbridge-report-${year}-${String(month).padStart(2, "0")}.csv`;
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="fb-stack">
      <div className="fb-row-between">
        <div>
          <h1 className="fb-page-title">Financial Reports</h1>
          <p className="fb-card-subtitle">Calculated strictly from recorded transactions</p>
        </div>
        <button
          type="button"
          className="fb-button"
          disabled={!report || report.monthly_breakdown.length === 0}
          onClick={handleExportCsv}
        >
          Export Monthly CSV
        </button>
      </div>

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

      {error ? <p className="fb-error-text">{error}</p> : null}

      {loading ? (
        <p>Generating financial reports...</p>
      ) : report ? (
        <>
          <div className="fb-grid">
            <Card title="Monthly Income vs Expenses" subtitle="Period cash-flow breakdown">
              <MonthlyBarChart
                title="Monthly Report"
                primaryLabel="Income"
                secondaryLabel="Expenses"
                points={report.monthly_breakdown.map((m) => ({
                  label: m.label,
                  valueMinor: m.income_minor,
                  secondaryMinor: m.expense_minor,
                }))}
              />
            </Card>

            <Card title="Category & Source Breakdown" subtitle="Where money came from and went">
              <h3 className="fb-subheading">Income by Source</h3>
              {Object.keys(report.income_by_source).length === 0 ? (
                <p className="fb-empty-text">No income recorded.</p>
              ) : (
                <ul className="fb-module-list">
                  {Object.entries(report.income_by_source).map(([src, amt]) => (
                    <li key={src} className="fb-module-item fb-row-between">
                      <strong>{src}</strong>
                      <span>{formatMinorInr(amt)}</span>
                    </li>
                  ))}
                </ul>
              )}

              <h3 className="fb-subheading fb-section-block">Expenses by Category</h3>
              {Object.keys(report.expense_by_category).length === 0 ? (
                <p className="fb-empty-text">No expenses recorded.</p>
              ) : (
                <ul className="fb-module-list">
                  {Object.entries(report.expense_by_category).map(([cat, amt]) => (
                    <li key={cat} className="fb-module-item fb-row-between">
                      <strong>{cat}</strong>
                      <span>{formatMinorInr(amt)}</span>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </div>

          {bizReport ? (
            <Card title="Organization Profit & Loss Summary" subtitle="Owner & Manager business report">
              <dl className="fb-meta-list">
                <div>
                  <dt>Sales Revenue</dt>
                  <dd>{formatMinorInr(bizReport.total_sales_revenue_minor)}</dd>
                </div>
                <div>
                  <dt>Estimated COGS</dt>
                  <dd>{formatMinorInr(bizReport.estimated_cogs_minor)}</dd>
                </div>
                <div>
                  <dt>Gross Profit</dt>
                  <dd>{formatMinorInr(bizReport.gross_profit_minor)}</dd>
                </div>
                <div>
                  <dt>Net Operating Result</dt>
                  <dd>{formatMinorInr(bizReport.net_operating_minor)}</dd>
                </div>
              </dl>
            </Card>
          ) : null}
        </>
      ) : null}
    </div>
  );
}

