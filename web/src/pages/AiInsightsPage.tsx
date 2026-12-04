import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Card } from "../components/common/Card";
import { StatusBadge } from "../components/common/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { useRealtime } from "../context/RealtimeContext";
import {
  aiService,
  type AnomalyDetectionResponse,
  type BusinessInsightsResponse,
  type CashflowForecastResponse,
  type ClassifyExpenseResponse,
  type ExpenseForecastResponse,
  type ModelRegistryResponse,
  type SpendingInsightsResponse,
} from "../services/aiService";
import { financeService, formatMinorInr } from "../services/financeService";
import type { ExpenseCategoryItem, ExpenseRecord } from "../types/finance";

const MODEL_TITLE_MAP: Record<string, string> = {
  expense_classifier: "Expense Classifier",
  spending_anomaly_detector: "Spending Anomaly Detector",
  expense_forecaster: "Expense Forecaster",
};

const RATIO_METRIC_LABELS: Record<string, string> = {
  accuracy: "Accuracy",
  macro_f1: "Macro F1",
  macro_precision: "Macro Precision",
  macro_recall: "Macro Recall",
  precision: "Precision",
  recall: "Recall",
  f1: "F1 Score",
};

const MINOR_METRIC_LABELS: Record<string, string> = {
  mae_minor: "MAE",
  rmse_minor: "RMSE",
  baseline_moving_avg_mae_minor: "Baseline Moving Avg MAE",
};

const COUNT_METRIC_LABELS: Record<string, string> = {
  train_samples: "Train Samples",
  test_samples: "Test Samples",
  train_days: "Train Days",
  test_days: "Test Days",
  cv_splits: "Time Series Split Folds",
};

function formatBusinessSuggestion(raw: string): string {
  if (raw.includes("cost_price_minor")) {
    return "Set product cost prices to compute an accurate Gross Margin.";
  }
  return raw;
}

function formatGeneratedTimestamp(isoString?: string | null): string {
  if (!isoString) return "Unavailable";
  const parsed = new Date(isoString);
  return Number.isNaN(parsed.getTime()) ? isoString : parsed.toLocaleString();
}

function AiMetaFooter({
  modelVersion,
  generatedAt,
  disclaimer,
}: {
  modelVersion?: string;
  generatedAt?: string | null;
  disclaimer?: string;
}) {
  return (
    <div className="fb-ai-footer">
      <div className="fb-ai-meta-row">
        <span>Model v{modelVersion ?? "1.0.0"}</span>
        <span>•</span>
        <span>Generated: {formatGeneratedTimestamp(generatedAt)}</span>
      </div>
      {disclaimer ? <p className="fb-card-subtitle">{disclaimer}</p> : null}
    </div>
  );
}

function renderModelEvaluationMetrics(metrics: Record<string, unknown>) {
  const entries: { label: string; value: string }[] = [];
  const tags: { title: string; items: string[] }[] = [];
  const notes: string[] = [];

  for (const [field, rawVal] of Object.entries(metrics)) {
    if (field === "model_name" || field === "model_version" || field === "dataset") {
      continue;
    }
    if (field in MINOR_METRIC_LABELS && typeof rawVal === "number") {
      entries.push({
        label: MINOR_METRIC_LABELS[field],
        value: formatMinorInr(Math.round(rawVal)),
      });
    } else if (field in RATIO_METRIC_LABELS && typeof rawVal === "number") {
      entries.push({
        label: RATIO_METRIC_LABELS[field],
        value: `${(rawVal * 100).toFixed(1)}%`,
      });
    } else if (field in COUNT_METRIC_LABELS && typeof rawVal === "number") {
      entries.push({
        label: COUNT_METRIC_LABELS[field],
        value: String(rawVal),
      });
    } else if (Array.isArray(rawVal)) {
      tags.push({
        title: field === "feature_columns" ? "Features" : "Categories",
        items: rawVal.map(String),
      });
    } else if (field === "note" && typeof rawVal === "string") {
      notes.push(rawVal);
    } else if (typeof rawVal === "string" || typeof rawVal === "number") {
      entries.push({ label: field.replace(/_/g, " "), value: String(rawVal) });
    }
  }

  return (
    <div className="fb-stack-sm">
      {entries.length > 0 ? (
        <dl className="fb-eval-metrics">
          {entries.map((item) => (
            <div key={item.label} className="fb-eval-metric-item">
              <dt>{item.label}</dt>
              <dd>{item.value}</dd>
            </div>
          ))}
        </dl>
      ) : null}

      {tags.map((group) => (
        <div key={group.title} className="fb-stack-xs">
          <span className="fb-kpi-label">{group.title}</span>
          <div className="fb-eval-tags">
            {group.items.map((tag) => (
              <StatusBadge key={tag} tone="neutral" label={tag} />
            ))}
          </div>
        </div>
      ))}

      {notes.map((n) => (
        <p key={n} className="fb-card-subtitle">
          {n}
        </p>
      ))}
    </div>
  );
}

export function AiInsightsPage() {
  const { accessToken, activeOrgId } = useAuth();
  const { eventVersion } = useRealtime();

  const [horizonDays, setHorizonDays] = useState(30);
  const [sampleDesc, setSampleDesc] = useState("Monthly broadband wifi recharge");
  const [sampleMerchant, setSampleMerchant] = useState("FiberNet");
  const [clsResult, setClsResult] = useState<ClassifyExpenseResponse | null>(null);

  const [anomalies, setAnomalies] = useState<AnomalyDetectionResponse | null>(null);
  const [expForecast, setExpForecast] = useState<ExpenseForecastResponse | null>(null);
  const [cfForecast, setCfForecast] = useState<CashflowForecastResponse | null>(null);
  const [spendingInsights, setSpendingInsights] = useState<SpendingInsightsResponse | null>(null);
  const [bizInsights, setBizInsights] = useState<BusinessInsightsResponse | null>(null);
  const [modelStatus, setModelStatus] = useState<ModelRegistryResponse | null>(null);

  const [expenses, setExpenses] = useState<ExpenseRecord[]>([]);
  const [categories, setCategories] = useState<ExpenseCategoryItem[]>([]);
  const [selectedCorrections, setSelectedCorrections] = useState<Record<string, string>>({});

  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    try {
      const [anom, expF, cfF, spendIns, modStatus, expList, catList] = await Promise.all([
        aiService.getAnomalies(accessToken, activeOrgId),
        aiService.getExpenseForecast(accessToken, horizonDays, activeOrgId),
        aiService.getCashflowForecast(accessToken, horizonDays, activeOrgId),
        aiService.getSpendingInsights(accessToken, activeOrgId),
        aiService.getModelStatus(accessToken),
        financeService.listExpenses(accessToken, { organization_id: activeOrgId }),
        financeService.listExpenseCategories(accessToken, activeOrgId),
      ]);
      setAnomalies(anom);
      setExpForecast(expF);
      setCfForecast(cfF);
      setSpendingInsights(
        spendIns && typeof spendIns.insufficient_data === "boolean" ? spendIns : null
      );
      setModelStatus(modStatus);
      setExpenses(expList.slice(0, 6));
      setCategories(catList);

      // Strict workspace isolation: only fetch business insights when a Business workspace is selected.
      if (activeOrgId) {
        const biz = await aiService.getBusinessInsights(accessToken, activeOrgId);
        setBizInsights(biz);
      } else {
        setBizInsights(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load AI insights");
    } finally {
      setLoading(false);
    }
  }, [accessToken, activeOrgId, horizonDays]);

  useEffect(() => {
    void loadAll();
  }, [loadAll, eventVersion]);

  async function handleClassify(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!accessToken) return;
    setError(null);
    try {
      const res = await aiService.classifyExpense(accessToken, {
        description: sampleDesc,
        merchant_name: sampleMerchant.trim() || undefined,
        organization_id: activeOrgId,
      });
      setClsResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Classification failed");
    }
  }

  async function handleCorrectExpense(expenseId: string, fallbackCategory: string) {
    if (!accessToken) return;
    const chosen = selectedCorrections[expenseId] || fallbackCategory;
    setNotice(null);
    setError(null);
    try {
      const updated = await aiService.submitFeedback(accessToken, expenseId, chosen);
      setNotice(
        `Saved review: "${updated.description || updated.id}" categorized as ${updated.category_name}.`
      );
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save classification correction");
    }
  }

  return (
    <div className="fb-stack">
      <div className="fb-filter-row">
        <label className="fb-field-inline">
          <span>Forecast Horizon</span>
          <select
            aria-label="Forecast Horizon"
            value={horizonDays}
            onChange={(e) => setHorizonDays(Number(e.target.value))}
          >
            <option value={7}>Next 7 Days</option>
            <option value={30}>Next 30 Days</option>
            <option value={60}>Next 60 Days</option>
          </select>
        </label>
        <StatusBadge
          tone="neutral"
          label={
            activeOrgId
              ? "Scope: Business Workspace"
              : "Scope: Personal Account"
          }
        />
        <StatusBadge tone="neutral" label="Local Scikit-learn Engine (No External AI)" />
      </div>

      {notice ? <p className="fb-success-text">{notice}</p> : null}
      {error ? <p className="fb-error-text">{error}</p> : null}

      <div className="fb-grid">
        <Card
          title="Expense Forecast"
          subtitle={`Horizon: ${horizonDays} days • Recorded history projection`}
        >
          {loading || !expForecast ? (
            <p>Loading expense forecast...</p>
          ) : expForecast.insufficient_data ? (
            <div className="fb-stack-sm">
              <StatusBadge tone="warning" label="Insufficient Data" />
              <p>{expForecast.message}</p>
              <p className="fb-card-subtitle">{expForecast.explanation}</p>
              <AiMetaFooter
                modelVersion={expForecast.model_version}
                generatedAt={expForecast.predicted_at}
                disclaimer={expForecast.disclaimer}
              />
            </div>
          ) : (
            <div className="fb-stack-sm">
              <strong className="fb-kpi-value">
                {formatMinorInr(expForecast.predicted_total_minor ?? 0)}
              </strong>
              <span>
                Uncertainty range: {formatMinorInr(expForecast.lower_bound_minor ?? 0)} –{" "}
                {formatMinorInr(expForecast.upper_bound_minor ?? 0)}
              </span>
              <p>{expForecast.explanation}</p>
              <AiMetaFooter
                modelVersion={expForecast.model_version}
                generatedAt={expForecast.predicted_at}
                disclaimer={expForecast.disclaimer}
              />
            </div>
          )}
        </Card>

        <Card
          title="Cash-Flow Analysis"
          subtitle={`Projected inflows vs outflows (${horizonDays} days)`}
        >
          {loading || !cfForecast ? (
            <p>Loading cash-flow analysis...</p>
          ) : cfForecast.insufficient_data ? (
            <div className="fb-stack-sm">
              <StatusBadge tone="warning" label="Insufficient Data" />
              <p>{cfForecast.message}</p>
              <p className="fb-card-subtitle">{cfForecast.confidence_note}</p>
              <AiMetaFooter
                modelVersion={cfForecast.model_version}
                generatedAt={cfForecast.predicted_at}
                disclaimer={cfForecast.disclaimer}
              />
            </div>
          ) : (
            <div className="fb-stack-sm">
              <dl className="fb-meta-list">
                <div>
                  <dt>Projected Income</dt>
                  <dd>{formatMinorInr(cfForecast.projected_income_minor ?? 0)}</dd>
                </div>
                <div>
                  <dt>Projected Expenses</dt>
                  <dd>{formatMinorInr(cfForecast.projected_expense_minor ?? 0)}</dd>
                </div>
                <div>
                  <dt>Projected Net</dt>
                  <dd>{formatMinorInr(cfForecast.projected_net_minor ?? 0)}</dd>
                </div>
              </dl>
              <p>{cfForecast.explanation}</p>
              <p className="fb-card-subtitle">{cfForecast.confidence_note}</p>
              <AiMetaFooter
                modelVersion={cfForecast.model_version}
                generatedAt={cfForecast.predicted_at}
                disclaimer={cfForecast.disclaimer}
              />
            </div>
          )}
        </Card>
      </div>

      <div className="fb-grid">
        <Card
          title="Unusual Spending Review"
          subtitle="Statistical / Isolation Forest review flags (never auto-labeled as fraud)"
        >
          {loading || !anomalies ? (
            <p>Checking spending patterns...</p>
          ) : anomalies.insufficient_data ? (
            <div className="fb-stack-sm">
              <StatusBadge tone="warning" label="Insufficient Data" />
              <p>{anomalies.message}</p>
              <AiMetaFooter
                modelVersion={anomalies.model_version}
                generatedAt={anomalies.predicted_at}
                disclaimer={anomalies.disclaimer}
              />
            </div>
          ) : anomalies.alerts.length === 0 ? (
            <div className="fb-stack-sm">
              <p className="fb-empty-text">
                {anomalies.message} No unusual spending patterns detected.
              </p>
              <AiMetaFooter
                modelVersion={anomalies.model_version}
                generatedAt={anomalies.predicted_at}
                disclaimer={anomalies.disclaimer}
              />
            </div>
          ) : (
            <div className="fb-stack-sm">
              <ul className="fb-module-list">
                {anomalies.alerts.map((alert) => (
                  <li key={alert.expense_id} className="fb-module-item">
                    <div className="fb-row-between">
                      <strong>
                        {alert.category_name} — {formatMinorInr(alert.amount_minor)}
                      </strong>
                      <StatusBadge tone="warning" label="REVIEW RECOMMENDED" />
                    </div>
                    <span>{alert.reason}</span>
                  </li>
                ))}
              </ul>
              <AiMetaFooter
                modelVersion={anomalies.model_version}
                generatedAt={anomalies.predicted_at}
                disclaimer={anomalies.disclaimer}
              />
            </div>
          )}
        </Card>

        <Card
          title="Budget Recommendations"
          subtitle="Adaptive category limits based on spending history and active budgets"
        >
          {loading ? (
            <p>Analyzing category spending &amp; budgets...</p>
          ) : !spendingInsights || spendingInsights.insufficient_data ? (
            <div className="fb-stack-sm">
              <StatusBadge tone="warning" label="Insufficient Data" />
              <p>
                {spendingInsights?.message ??
                  "Record at least 2 expenses or configure a monthly budget to unlock personalized budget recommendations."}
              </p>
              {spendingInsights ? (
                <AiMetaFooter
                  modelVersion={spendingInsights.model_version}
                  generatedAt={spendingInsights.generated_at}
                  disclaimer={spendingInsights.disclaimer}
                />
              ) : null}
            </div>
          ) : spendingInsights.recommendations.length === 0 ? (
            <div className="fb-stack-sm">
              <StatusBadge tone="success" label="ON TRACK" />
              <p className="fb-empty-text">{spendingInsights.message} All tracked budgets are within healthy limits.</p>
              <AiMetaFooter
                modelVersion={spendingInsights.model_version}
                generatedAt={spendingInsights.generated_at}
                disclaimer={spendingInsights.disclaimer}
              />
            </div>
          ) : (
            <div className="fb-stack-sm">
              <ul className="fb-module-list">
                {spendingInsights.recommendations.map((rec) => (
                  <li key={`${rec.category}-${rec.recommendation_type}`} className="fb-module-item">
                    <div className="fb-row-between">
                      <strong>{rec.category}</strong>
                      <StatusBadge
                        tone={
                          rec.recommendation_type === "over_budget"
                            ? "error"
                            : rec.recommendation_type === "near_limit"
                              ? "warning"
                              : "neutral"
                        }
                        label={
                          rec.recommendation_type === "over_budget"
                            ? "OVER BUDGET"
                            : rec.recommendation_type === "near_limit"
                              ? "NEAR LIMIT"
                              : "SUGGESTED LIMIT"
                        }
                      />
                    </div>
                    <span>
                      Spent: {formatMinorInr(rec.spent_minor)}
                      {rec.current_limit_minor !== null
                        ? ` / Limit: ${formatMinorInr(rec.current_limit_minor)}`
                        : ""}
                      {rec.suggested_limit_minor !== null
                        ? ` • Suggested Cap: ${formatMinorInr(rec.suggested_limit_minor)}`
                        : ""}
                    </span>
                    <span className="fb-card-subtitle">{rec.reason}</span>
                  </li>
                ))}
              </ul>
              <AiMetaFooter
                modelVersion={spendingInsights.model_version}
                generatedAt={spendingInsights.generated_at}
                disclaimer={spendingInsights.disclaimer}
              />
            </div>
          )}
        </Card>
      </div>

      <div className="fb-grid">
        <Card
          title="Expense Classification Assistant"
          subtitle="Test TF-IDF + Logistic Regression classification with explanation"
        >
          <form onSubmit={(e) => void handleClassify(e)} className="fb-form">
            <label className="fb-field">
              <span>Description</span>
              <input
                type="text"
                value={sampleDesc}
                onChange={(e) => setSampleDesc(e.target.value)}
                placeholder="e.g. Monthly electricity bill"
              />
            </label>
            <label className="fb-field">
              <span>Merchant (Optional)</span>
              <input
                type="text"
                value={sampleMerchant}
                onChange={(e) => setSampleMerchant(e.target.value)}
              />
            </label>
            <button type="submit" className="fb-button">
              Classify Expense
            </button>
          </form>

          {clsResult ? (
            <div className="fb-section-block fb-stack-sm">
              <div className="fb-row-between">
                <strong>Predicted: {clsResult.predicted_category}</strong>
                <StatusBadge
                  tone="success"
                  label={`${Math.round(clsResult.confidence * 100)}% confidence (${clsResult.classification_source})`}
                />
              </div>
              <span>{clsResult.explanation}</span>
              <AiMetaFooter
                modelVersion={clsResult.model_version}
                generatedAt={clsResult.predicted_at}
                disclaimer={clsResult.disclaimer}
              />
            </div>
          ) : null}
        </Card>

        <Card
          title="Review & Correct Expense Categories"
          subtitle="Human-in-the-loop review updates your expense record directly"
        >
          {expenses.length === 0 ? (
            <p className="fb-empty-text">No recorded expenses to review yet.</p>
          ) : (
            <ul className="fb-module-list">
              {expenses.map((exp) => (
                <li key={exp.id} className="fb-module-item fb-row-between fb-row-wrap">
                  <div className="fb-stack-xs fb-expense-review-meta">
                    <strong>
                      {exp.description || exp.category_name} ({formatMinorInr(exp.amount_minor)})
                    </strong>
                    <span>
                      Current: {exp.category_name} • Source: {exp.classification_source ?? "user"}
                      {exp.user_corrected ? " (Verified)" : ""}
                    </span>
                  </div>
                  <div className="fb-row-gap">
                    <select
                      aria-label={`Correct category for ${exp.id}`}
                      className="fb-input-inline"
                      value={selectedCorrections[exp.id] ?? exp.category_name}
                      onChange={(e) =>
                        setSelectedCorrections((prev) => ({ ...prev, [exp.id]: e.target.value }))
                      }
                    >
                      {categories.map((c) => (
                        <option key={c.slug} value={c.name}>
                          {c.name}
                        </option>
                      ))}
                    </select>
                    <button
                      type="button"
                      className="fb-button fb-button--secondary"
                      onClick={() => void handleCorrectExpense(exp.id, exp.category_name)}
                    >
                      Save Review
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>

      {activeOrgId === null ? (
        <Card
          title="Business Revenue & Inventory Insights"
          subtitle="Organization-scoped sales, COGS gross margin & inventory restock signals"
        >
          <p className="fb-empty-text">
            Personal Account is active. Switch to a Business workspace in the header to view Business Revenue &amp; Inventory Insights.
          </p>
        </Card>
      ) : bizInsights ? (
        <Card title="Business Revenue & Inventory Insights" subtitle={bizInsights.message}>
          {bizInsights.insufficient_data ? (
            <div className="fb-stack-sm">
              <StatusBadge tone="warning" label="Insufficient Data" />
              <p>{bizInsights.suggestions[0]}</p>
              <AiMetaFooter
                modelVersion={bizInsights.model_version}
                generatedAt={bizInsights.predicted_at}
                disclaimer={bizInsights.disclaimer}
              />
            </div>
          ) : (
            <div className="fb-stack-sm">
              <dl className="fb-meta-list">
                <div>
                  <dt>Total Revenue</dt>
                  <dd>{formatMinorInr(bizInsights.total_revenue_minor)}</dd>
                </div>
                <div>
                  <dt>Gross Profit</dt>
                  <dd>
                    {bizInsights.gross_profit_minor !== null &&
                    bizInsights.gross_profit_minor !== undefined &&
                    !bizInsights.cost_data_missing
                      ? formatMinorInr(bizInsights.gross_profit_minor)
                      : "N/A"}
                  </dd>
                </div>
                <div>
                  <dt>Gross Margin</dt>
                  <dd>
                    {bizInsights.gross_margin_pct !== null && !bizInsights.cost_data_missing
                      ? `${bizInsights.gross_margin_pct}%`
                      : "N/A (Set product cost prices)"}
                  </dd>
                </div>
              </dl>
              {bizInsights.inventory_recommendations.length > 0 ? (
                <ul className="fb-module-list">
                  {bizInsights.inventory_recommendations.map((rec) => (
                    <li key={rec.sku} className="fb-module-item">
                      <strong>
                        Restock {rec.product_name} (+{rec.suggested_restock_qty} units)
                      </strong>
                      <span>{rec.reason}</span>
                    </li>
                  ))}
                </ul>
              ) : null}
              {bizInsights.suggestions.map((s) => (
                <p key={s} className="fb-success-text">
                  • {formatBusinessSuggestion(s)}
                </p>
              ))}
              <AiMetaFooter
                modelVersion={bizInsights.model_version}
                generatedAt={bizInsights.predicted_at}
                disclaimer={bizInsights.disclaimer}
              />
            </div>
          )}
        </Card>
      ) : null}

      {modelStatus ? (
        <Card
          title="Model Evaluation & Limitations"
          subtitle={`Version ${modelStatus.model_version} • Evaluated offline on synthetic splits`}
        >
          <div className="fb-eval-grid">
            {Object.entries(modelStatus.models).map(([key, metrics]) => (
              <div key={key} className="fb-eval-card">
                <div className="fb-row-between">
                  <strong>{MODEL_TITLE_MAP[key] ?? key.replace(/_/g, " ")}</strong>
                  <StatusBadge
                    tone="neutral"
                    label={`v${String(metrics.model_version ?? modelStatus.model_version)}`}
                  />
                </div>
                {typeof metrics.dataset === "string" ? (
                  <span className="fb-card-subtitle">Dataset: {metrics.dataset.replace(/_/g, " ")}</span>
                ) : null}
                {renderModelEvaluationMetrics(metrics)}
              </div>
            ))}
          </div>

          <div className="fb-section-block fb-stack-xs">
            <span className="fb-kpi-label">Model Assumptions &amp; Limitations</span>
            <ul className="fb-module-list">
              {modelStatus.limitations.map((lim) => (
                <li key={lim} className="fb-module-item">
                  <span>{lim}</span>
                </li>
              ))}
            </ul>
          </div>
        </Card>
      ) : null}
    </div>
  );
}
