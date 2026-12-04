import { requestJson } from "./apiClient";
import type { ExpenseRecord } from "../types/finance";

export interface ClassifyExpenseResponse {
  predicted_category: string;
  confidence: number;
  classification_source: string;
  explanation: string;
  top_candidates: { category: string; confidence: number }[];
  model_version: string;
  predicted_at: string;
  disclaimer: string;
}

export interface AnomalyAlertItem {
  expense_id: string;
  category_name: string;
  amount_minor: number;
  description: string;
  incurred_at: string;
  review_status: string;
  severity: string;
  anomaly_score: number;
  reason: string;
}

export interface AnomalyDetectionResponse {
  insufficient_data: boolean;
  message: string;
  records_analyzed: number;
  min_records_required: number;
  method_used: string;
  model_version: string;
  predicted_at: string;
  alerts: AnomalyAlertItem[];
  disclaimer: string;
}

export interface ExpenseForecastResponse {
  insufficient_data: boolean;
  message: string;
  horizon_days: number;
  days_available: number;
  min_days_required: number;
  predicted_total_minor: number | null;
  lower_bound_minor: number | null;
  upper_bound_minor: number | null;
  daily_average_minor: number | null;
  top_categories: { category: string; total_minor: number }[];
  explanation: string;
  model_version: string;
  predicted_at: string;
  disclaimer: string;
}

export interface CashflowForecastResponse {
  insufficient_data: boolean;
  message: string;
  horizon_days: number;
  days_available: number;
  min_days_required: number;
  projected_income_minor: number | null;
  projected_expense_minor: number | null;
  projected_net_minor: number | null;
  confidence_note: string;
  explanation: string;
  model_version: string;
  predicted_at: string;
  disclaimer: string;
}

export interface BusinessInsightsResponse {
  organization_id: string;
  insufficient_data: boolean;
  message: string;
  total_revenue_minor: number;
  total_expenses_minor: number;
  cogs_minor?: number;
  gross_profit_minor?: number | null;
  gross_margin_pct: number | null;
  cost_data_missing?: boolean;
  top_selling_products: {
    product_id: string;
    name: string;
    units_sold: number;
    estimated_revenue_minor: number;
  }[];
  inventory_recommendations: {
    product_name: string;
    sku: string;
    current_stock: number;
    estimated_days_remaining: number | null;
    suggested_restock_qty: number;
    reason: string;
  }[];
  suggestions: string[];
  model_version: string;
  predicted_at: string;
  disclaimer: string;
}

export interface BudgetRecommendationItem {
  category: string;
  recommendation_type: "over_budget" | "near_limit" | "suggested_budget";
  spent_minor: number;
  current_limit_minor: number | null;
  utilization_pct: number | null;
  suggested_limit_minor: number | null;
  reason: string;
}

export interface SpendingInsightsResponse {
  insufficient_data: boolean;
  message: string;
  month: number;
  year: number;
  records_analyzed: number;
  recommendations: BudgetRecommendationItem[];
  model_version: string;
  predicted_at: string;
  generated_at: string;
  disclaimer: string;
}

export interface ModelRegistryResponse {
  trained_at?: string;
  model_version: string;
  models: Record<string, Record<string, unknown>>;
  limitations: string[];
}

export const aiService = {
  classifyExpense(
    token: string,
    payload: { description: string; merchant_name?: string; organization_id?: string | null }
  ): Promise<ClassifyExpenseResponse> {
    return requestJson<ClassifyExpenseResponse>("/ai/classify-expense", {
      method: "POST",
      token,
      body: payload,
    });
  },

  submitFeedback(
    token: string,
    expenseId: string,
    correctedCategory: string
  ): Promise<ExpenseRecord> {
    return requestJson<ExpenseRecord>(`/ai/expenses/${expenseId}/feedback`, {
      method: "POST",
      token,
      body: { corrected_category: correctedCategory },
    });
  },

  getAnomalies(token: string, orgId?: string | null): Promise<AnomalyDetectionResponse> {
    const q = orgId ? `?organization_id=${encodeURIComponent(orgId)}` : "";
    return requestJson<AnomalyDetectionResponse>(`/ai/anomaly-alerts${q}`, { token });
  },

  getExpenseForecast(
    token: string,
    horizonDays = 30,
    orgId?: string | null
  ): Promise<ExpenseForecastResponse> {
    const params = new URLSearchParams({ horizon_days: String(horizonDays) });
    if (orgId) params.set("organization_id", orgId);
    return requestJson<ExpenseForecastResponse>(`/ai/expense-forecast?${params.toString()}`, {
      token,
    });
  },

  getCashflowForecast(
    token: string,
    horizonDays = 30,
    orgId?: string | null
  ): Promise<CashflowForecastResponse> {
    const params = new URLSearchParams({ horizon_days: String(horizonDays) });
    if (orgId) params.set("organization_id", orgId);
    return requestJson<CashflowForecastResponse>(`/ai/cashflow-forecast?${params.toString()}`, {
      token,
    });
  },

  getBusinessInsights(token: string, orgId: string): Promise<BusinessInsightsResponse> {
    return requestJson<BusinessInsightsResponse>(`/ai/business-insights/${orgId}`, { token });
  },

  getSpendingInsights(token: string, orgId?: string | null): Promise<SpendingInsightsResponse> {
    const q = orgId ? `?organization_id=${encodeURIComponent(orgId)}` : "";
    return requestJson<SpendingInsightsResponse>(`/ai/spending-insights${q}`, { token });
  },

  getModelStatus(token: string): Promise<ModelRegistryResponse> {
    return requestJson<ModelRegistryResponse>("/ai/model-status", { token });
  },
};

