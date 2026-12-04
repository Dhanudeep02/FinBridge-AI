import { mobileRequestJson } from "./authService";

export interface MobileClassifyResponse {
  predicted_category: string;
  confidence: number;
  classification_source: string;
  explanation: string;
  model_version: string;
  disclaimer: string;
}

export interface MobileAnomalyResponse {
  insufficient_data: boolean;
  message: string;
  method_used: string;
  alerts: {
    expense_id: string;
    category_name: string;
    amount_minor: number;
    review_status: string;
    reason: string;
  }[];
  disclaimer: string;
}

export interface MobileExpenseForecastResponse {
  insufficient_data: boolean;
  message: string;
  predicted_total_minor: number | null;
  lower_bound_minor: number | null;
  upper_bound_minor: number | null;
  explanation: string;
  disclaimer: string;
}

export interface MobileCashflowForecastResponse {
  insufficient_data: boolean;
  message: string;
  projected_income_minor: number | null;
  projected_expense_minor: number | null;
  projected_net_minor: number | null;
  explanation: string;
  disclaimer: string;
}

export interface MobileBusinessInsightsResponse {
  insufficient_data: boolean;
  message: string;
  total_revenue_minor: number;
  gross_margin_pct: number | null;
  suggestions: string[];
  inventory_recommendations: { product_name: string; suggested_restock_qty: number; reason: string }[];
}

export const mobileAiService = {
  classifyExpense(
    token: string,
    payload: { description: string; merchant_name?: string },
    fetchImpl?: typeof fetch,
    baseUrl?: string
  ): Promise<MobileClassifyResponse> {
    return mobileRequestJson<MobileClassifyResponse>("/ai/classify-expense", {
      method: "POST",
      token,
      body: payload,
      fetchImpl,
      baseUrl,
    });
  },

  submitFeedback(token: string, expenseId: string, correctedCategory: string): Promise<unknown> {
    return mobileRequestJson(`/ai/expenses/${expenseId}/feedback`, {
      method: "POST",
      token,
      body: { corrected_category: correctedCategory },
    });
  },

  getAnomalies(token: string): Promise<MobileAnomalyResponse> {
    return mobileRequestJson<MobileAnomalyResponse>("/ai/anomaly-alerts", { token });
  },

  getExpenseForecast(
    token: string,
    horizonDays = 30,
    fetchImpl?: typeof fetch,
    baseUrl?: string
  ): Promise<MobileExpenseForecastResponse> {
    return mobileRequestJson<MobileExpenseForecastResponse>(
      `/ai/expense-forecast?horizon_days=${horizonDays}`,
      { token, fetchImpl, baseUrl }
    );
  },

  getCashflowForecast(token: string, horizonDays = 30): Promise<MobileCashflowForecastResponse> {
    return mobileRequestJson<MobileCashflowForecastResponse>(
      `/ai/cashflow-forecast?horizon_days=${horizonDays}`,
      { token }
    );
  },

  getBusinessInsights(token: string, orgId: string): Promise<MobileBusinessInsightsResponse> {
    return mobileRequestJson<MobileBusinessInsightsResponse>(`/ai/business-insights/${orgId}`, {
      token,
    });
  },
};

