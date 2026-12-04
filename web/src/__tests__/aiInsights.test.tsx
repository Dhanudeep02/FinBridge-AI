import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AppRoutes } from "../App";
import { AuthProvider } from "../context/AuthContext";

describe("AI Insights Page", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    window.sessionStorage.clear();
  });

  it("displays insufficient data messages, enforces personal isolation, formats evaluation metrics in INR, and runs classification", async () => {
    window.sessionStorage.setItem("finbridge.access_token", "acc-token");
    window.sessionStorage.setItem("finbridge.refresh_token", "ref-token");

    let businessInsightsRequested = false;

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith("/auth/me")) {
        return new Response(
          JSON.stringify({
            user: {
              id: "user-1",
              full_name: "Asha Devi",
              email: "asha@example.com",
              phone: null,
              preferred_language: "en",
              platform_role: "user",
              is_active: true,
              created_at: "2026-12-04T06:00:00Z",
            },
            // Even when user owns an organization, Personal Account is active by default (activeOrgId=null).
            memberships: [
              {
                organization_id: "org-99",
                organization_name: "Smart Kirana",
                role: "owner",
                permissions: ["org:read", "operations:manage"],
              },
            ],
          }),
          { status: 200 }
        );
      }
      if (url.includes("/ai/business-insights")) {
        businessInsightsRequested = true;
        return new Response("{}", { status: 200 });
      }
      if (url.includes("/ai/anomaly-alerts")) {
        return new Response(
          JSON.stringify({
            insufficient_data: true,
            message:
              "Insufficient history for reliable anomaly detection: 1 expense(s) recorded, minimum 5 required.",
            records_analyzed: 1,
            min_records_required: 5,
            method_used: "insufficient_data",
            model_version: "1.0.0",
            predicted_at: "2026-12-04T07:00:00Z",
            alerts: [],
            disclaimer: "Assistive analytics only.",
          }),
          { status: 200 }
        );
      }
      if (url.includes("/ai/expense-forecast")) {
        return new Response(
          JSON.stringify({
            insufficient_data: true,
            message:
              "Insufficient historical data for expense forecasting: 2 day(s) available, minimum 14 days required.",
            horizon_days: 30,
            days_available: 2,
            min_days_required: 14,
            predicted_total_minor: null,
            lower_bound_minor: null,
            upper_bound_minor: null,
            daily_average_minor: null,
            top_categories: [],
            explanation: "Record expenses across at least 14 days to unlock reliable trend forecasts.",
            model_version: "1.0.0",
            predicted_at: "2026-12-04T07:00:00Z",
            disclaimer: "Assistive analytics only.",
          }),
          { status: 200 }
        );
      }
      if (url.includes("/ai/cashflow-forecast")) {
        return new Response(
          JSON.stringify({
            insufficient_data: true,
            message:
              "Insufficient history for cash-flow analysis: 2 day(s) available, minimum 14 days required.",
            horizon_days: 30,
            days_available: 2,
            min_days_required: 14,
            projected_income_minor: null,
            projected_expense_minor: null,
            projected_net_minor: null,
            confidence_note: "Collect at least 14 days of income/expense records.",
            explanation: "Short history.",
            model_version: "1.0.0",
            predicted_at: "2026-12-04T07:00:00Z",
            disclaimer: "Assistive analytics only.",
          }),
          { status: 200 }
        );
      }
      if (url.includes("/ai/spending-insights")) {
        return new Response(
          JSON.stringify({
            insufficient_data: false,
            message: "Analyzed 2 expense(s) and 1 active budget(s) for 12/2026.",
            month: 12,
            year: 2026,
            records_analyzed: 2,
            recommendations: [
              {
                category: "Food",
                recommendation_type: "over_budget",
                spent_minor: 65000,
                current_limit_minor: 50000,
                utilization_pct: 130.0,
                suggested_limit_minor: 80000,
                reason: "Spending is at 130.0% of your 12/2026 limit.",
              },
            ],
            model_version: "1.0.0",
            predicted_at: "2026-12-04T07:00:00Z",
            generated_at: "2026-12-04T07:00:00Z",
            disclaimer: "Assistive analytics only.",
          }),
          { status: 200 }
        );
      }
      if (url.includes("/ai/model-status")) {
        return new Response(
          JSON.stringify({
            model_version: "1.0.0",
            models: {
              expense_classifier: { model_version: "1.0.0", macro_f1: 1.0 },
              expense_forecaster: {
                model_version: "1.0.0",
                mae_minor: 17715.69,
                rmse_minor: 38439.25,
                cv_splits: 4,
              },
            },
            limitations: ["Trained on synthetic templates."],
          }),
          { status: 200 }
        );
      }
      if (url.includes("/ai/classify-expense")) {
        return new Response(
          JSON.stringify({
            predicted_category: "Utilities",
            confidence: 0.91,
            classification_source: "ml",
            explanation: "TF-IDF + Logistic Regression matched tokens ['broadband', 'wifi'] to 'Utilities'.",
            top_candidates: [{ category: "Utilities", confidence: 0.91 }],
            model_version: "1.0.0",
            predicted_at: "2026-12-04T07:00:00Z",
            disclaimer: "Assistive analytics only.",
          }),
          { status: 200 }
        );
      }
      if (url.includes("/expenses/categories")) {
        return new Response(
          JSON.stringify([
            {
              id: null,
              name: "Utilities",
              slug: "utilities",
              color_hex: "#0d9488",
              is_system: true,
              organization_id: null,
            },
            {
              id: null,
              name: "Food",
              slug: "food",
              color_hex: "#2563eb",
              is_system: true,
              organization_id: null,
            },
          ]),
          { status: 200 }
        );
      }
      if (url.includes("/expenses")) {
        return new Response(
          JSON.stringify([
            {
              id: "exp-1",
              transaction_id: "t-1",
              user_id: "user-1",
              organization_id: null,
              category_id: null,
              category_name: "Food",
              merchant_name: "Kirana",
              description: "Daily Groceries",
              amount_minor: 25000,
              currency: "INR",
              payment_method: "sandbox_upi",
              classification_source: "ml",
              confidence_score: 0.9,
              user_corrected: false,
              incurred_at: "2026-12-04T06:30:00Z",
              created_at: "2026-12-04T06:30:00Z",
              updated_at: "2026-12-04T06:30:00Z",
            },
          ]),
          { status: 200 }
        );
      }
      return new Response("{}", { status: 200 });
    });

    render(
      <MemoryRouter initialEntries={["/ai-insights"]}>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getAllByText("Insufficient Data").length).toBeGreaterThanOrEqual(3);
    });

    // Issue #3: Personal Account does NOT call /ai/business-insights and shows context banner
    expect(businessInsightsRequested).toBe(false);
    expect(
      screen.getByText(/Personal Account is active\. Switch to a Business workspace/i)
    ).toBeInTheDocument();

    // Issue #1: Clean formatted INR evaluation metrics without raw JSON strings
    expect(screen.getByText("₹177.16")).toBeInTheDocument();
    expect(screen.getByText("₹384.39")).toBeInTheDocument();
    expect(screen.queryByText(/17715\.69/)).not.toBeInTheDocument();

    // Issue #2: Stacked spacing container separating title + amount from Current metadata
    const metaBlock = screen.getByText(/Current: Food • Source: ml/i).closest(".fb-expense-review-meta");
    expect(metaBlock).not.toBeNull();

    // Issue #5: Budget Recommendations widget & standardized footer
    expect(screen.getByText("Budget Recommendations")).toBeInTheDocument();
    expect(screen.getByText("OVER BUDGET")).toBeInTheDocument();
    expect(screen.getAllByText(/Model v1\.0\.0/).length).toBeGreaterThanOrEqual(3);

    fireEvent.click(screen.getByRole("button", { name: "Classify Expense" }));

    await waitFor(() => {
      expect(screen.getByText("Predicted: Utilities")).toBeInTheDocument();
      expect(screen.getByText(/91% confidence/i)).toBeInTheDocument();
    });
  });
});
