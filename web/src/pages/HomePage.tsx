import { Link } from "react-router-dom";
import { Card } from "../components/common/Card";
import { StatusBadge } from "../components/common/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { useBackendHealth } from "../hooks/useBackendHealth";
import { DashboardPage } from "./DashboardPage";

const CORE_MODULES = [
  {
    name: "Digital Payments",
    route: "/payments",
    description: "Sandbox orders, server verification, method filters & searchable history",
  },
  {
    name: "Financial Management",
    route: "/finance",
    description: "Income records, calculated balance summaries, monthly budgets & reports",
  },
  {
    name: "Expense Tracking",
    route: "/expenses",
    description: "Add/edit/delete expenses, custom categories, date filters & monthly charts",
  },
  {
    name: "Business Automation",
    route: "/business",
    description: "Sales, invoices, inventory with low-stock alerts, reminders & profit reports",
  },
  {
    name: "Financial Inclusion",
    route: "/inclusion",
    description: "Plain-language summary, 50/30/20 guidance, EN/HI/TE lessons & glossary",
  },
  {
    name: "AI Insights",
    route: "/ai-insights",
    description: "Expense classification, anomaly review, forecasts & business suggestions",
  },
];

export function HomePage() {
  const { health, loading, error, refresh } = useBackendHealth();
  const { isAuthenticated } = useAuth();

  if (isAuthenticated) {
    return <DashboardPage />;
  }

  const statusTone = loading
    ? "neutral"
    : error
      ? "error"
      : health?.database === "connected"
        ? "success"
        : "warning";

  const statusLabel = loading
    ? "Checking..."
    : error
      ? "Backend Unreachable"
      : health?.status === "ok"
        ? "Healthy"
        : "Degraded";

  return (
    <div className="fb-grid">
      <Card
        title="Backend & PostgreSQL Status"
        subtitle="Live probe against /api/v1/health"
        actions={
          <button type="button" className="fb-button" onClick={refresh} disabled={loading}>
            {loading ? "Checking..." : "Refresh"}
          </button>
        }
      >
        <div className="fb-status-row">
          <span>API Status</span>
          <StatusBadge tone={statusTone} label={statusLabel} />
        </div>

        {error ? <p className="fb-error-text">{error}</p> : null}

        {health ? (
          <dl className="fb-meta-list">
            <div>
              <dt>Service</dt>
              <dd>{health.service}</dd>
            </div>
            <div>
              <dt>Version</dt>
              <dd>{health.version}</dd>
            </div>
            <div>
              <dt>Environment</dt>
              <dd>{health.environment}</dd>
            </div>
            <div>
              <dt>Database</dt>
              <dd>{health.database}</dd>
            </div>
          </dl>
        ) : null}
      </Card>

      <Card
        title="Five Core Financial Modules"
        subtitle="Sign in or register to access your unified FinTech workspace"
      >
        <ul className="fb-module-list">
          {CORE_MODULES.map((mod) => (
            <li key={mod.name} className="fb-module-item fb-row-between">
              <div>
                <strong>{mod.name}</strong>
                <span>{mod.description}</span>
              </div>
              <Link to="/login" className="fb-button">
                Sign In
              </Link>
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
