import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AppRoutes } from "../App";
import { AuthProvider } from "../context/AuthContext";
import { RealtimeProvider } from "../context/RealtimeContext";

class StubWebSocket {
  static OPEN = 1;
  readyState = 1;
  onopen: (() => void) | null = null;
  onmessage: ((evt: { data: string }) => void) | null = null;
  onclose: (() => void) | null = null;
  onerror: (() => void) | null = null;
  close() {
    this.readyState = 3;
  }
}

describe("Phase 6 Web FinTech Dashboard & End-to-End Journey", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
    window.sessionStorage.clear();
    document.documentElement.dataset.contrast = "normal";
    document.documentElement.dataset.textScale = "normal";
  });

  it("renders sidebar navigation, Overview Dashboard metrics, Transactions, Reports, and Settings", async () => {
    window.sessionStorage.setItem("finbridge.access_token", "acc-token");
    window.sessionStorage.setItem("finbridge.refresh_token", "ref-token");
    vi.stubGlobal("WebSocket", StubWebSocket as unknown as typeof WebSocket);

    const languageRequests: string[] = [];

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.endsWith("/auth/me")) {
        return new Response(
          JSON.stringify({
            user: {
              id: "user-1",
              full_name: "Priya Nair",
              email: "priya@example.com",
              phone: null,
              preferred_language: "en",
              platform_role: "user",
              is_active: true,
              created_at: "2026-12-04T06:00:00Z",
            },
            memberships: [],
          }),
          { status: 200 }
        );
      }
      if (url.endsWith("/auth/me")) {
        return new Response(
          JSON.stringify({
            user: {
              id: "user-9",
              full_name: "Rohan Kumar",
              email: "rohan@example.com",
              phone: null,
              preferred_language: "en",
              platform_role: "user",
              is_active: true,
              created_at: "2026-12-04T06:00:00Z",
            },
            memberships: [],
          }),
          { status: 200 }
        );
      }
      if (url.includes("/organizations")) {
        return new Response(JSON.stringify([]), { status: 200 });
      }
      if (url.endsWith("/auth/ws-ticket")) {
        return new Response(JSON.stringify({ ticket: "t1", expires_in_seconds: 30 }), { status: 200 });
      }
      if (url.includes("/finance/reports")) {
        return new Response(
          JSON.stringify({
            summary: {
              currency: "INR",
              month: 12,
              year: 2026,
              total_income_minor: 500000,
              total_expense_minor: 125000,
              net_balance_minor: 375000,
              monthly_income_minor: 500000,
              monthly_expense_minor: 125000,
              monthly_net_minor: 375000,
              active_budgets_count: 1,
              budgets_at_risk_count: 0,
            },
            monthly_breakdown: [
              {
                month_key: "2026-12",
                label: "Dec 2026",
                income_minor: 500000,
                expense_minor: 125000,
                net_minor: 375000,
              },
            ],
            expense_by_category: { Food: 125000 },
            income_by_source: { Salary: 500000 },
          }),
          { status: 200 }
        );
      }
      if (url.includes("/finance/budgets")) {
        return new Response(
          JSON.stringify([
            {
              id: "bud-1",
              user_id: "user-1",
              organization_id: null,
              category: "Food",
              monthly_limit_minor: 200000,
              alert_threshold_pct: 80,
              currency: "INR",
              month: 12,
              year: 2026,
              spent_minor: 125000,
              remaining_minor: 75000,
              utilization_pct: 62.5,
              status: "ok",
              created_at: "2026-12-01T00:00:00Z",
            },
          ]),
          { status: 200 }
        );
      }
      if (url.includes("/expenses/analytics")) {
        return new Response(
          JSON.stringify({
            total_minor: 125000,
            expense_count: 1,
            by_category: [{ category_name: "Food", total_minor: 125000, count: 1 }],
            monthly_series: [{ month_key: "2026-12", label: "Dec 2026", total_minor: 125000 }],
          }),
          { status: 200 }
        );
      }
      if (url.includes("/payments/transactions")) {
        const allTxns = [
          {
            id: "txn-1",
            user_id: "user-1",
            organization_id: null,
            transaction_type: "expense",
            category: "Food",
            description: "Kirana Supply",
            amount_minor: 125000,
            currency: "INR",
            source: "user",
            occurred_at: "2026-12-04T08:00:00Z",
          },
          {
            id: "txn-2",
            user_id: "user-1",
            organization_id: null,
            transaction_type: "income",
            category: "Salary",
            description: "Monthly Payout",
            amount_minor: 500000,
            currency: "INR",
            source: "synthetic",
            occurred_at: "2026-12-03T08:00:00Z",
          },
        ];
        if (url.includes("transaction_type=income")) {
          return new Response(JSON.stringify([allTxns[1]]), { status: 200 });
        }
        return new Response(JSON.stringify(allTxns), { status: 200 });
      }
      if (url.includes("/ai/expense-forecast")) {
        return new Response(
          JSON.stringify({
            insufficient_data: false,
            message: "30-day expense projection calculated from recorded history.",
            horizon_days: 30,
            days_available: 14,
            min_days_required: 3,
            predicted_total_minor: 210000,
            lower_bound_minor: 180000,
            upper_bound_minor: 240000,
            daily_average_minor: 7000,
            top_categories: [{ category: "Food", total_minor: 125000 }],
            explanation: "Rolling average across recorded expenses.",
            model_version: "stats-v1",
            predicted_at: "2026-12-04T09:00:00Z",
            disclaimer: "Statistical estimate only.",
          }),
          { status: 200 }
        );
      }
      if (url.includes("/ai/anomaly-alerts")) {
        return new Response(
          JSON.stringify({
            insufficient_data: true,
            message: "At least 5 expense records are needed for anomaly detection.",
            records_analyzed: 1,
            min_records_required: 5,
            method_used: "isolation_forest",
            model_version: "iforest-v1",
            predicted_at: "2026-12-04T09:00:00Z",
            alerts: [],
            disclaimer: "Advisory review only.",
          }),
          { status: 200 }
        );
      }
      if (url.endsWith("/users/language") && init?.method === "PUT") {
        languageRequests.push(String(init.body));
        return new Response(
          JSON.stringify({
            id: "user-1",
            full_name: "Priya Nair",
            email: "priya@example.com",
            phone: null,
            preferred_language: "hi",
            platform_role: "user",
            is_active: true,
            created_at: "2026-12-04T06:00:00Z",
          }),
          { status: 200 }
        );
      }
      return new Response(JSON.stringify({ detail: `Unhandled ${url}` }), { status: 404 });
    });

    render(
      <MemoryRouter initialEntries={["/dashboard"]}>
        <AuthProvider>
          <RealtimeProvider>
            <AppRoutes />
          </RealtimeProvider>
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("Welcome back, Priya Nair")).toBeInTheDocument();
      expect(screen.getAllByText("₹5,000.00").length).toBeGreaterThan(0);
    });

    expect(screen.getAllByText("₹3,750.00").length).toBeGreaterThan(0);
    expect(screen.getByText(/Kirana Supply/)).toBeInTheDocument();
    expect(screen.getAllByText(/₹2,100\.00/).length).toBeGreaterThan(0);
    expect(screen.getByText("Insufficient Data")).toBeInTheDocument();

    // Navigate via Sidebar to Transaction History
    fireEvent.click(screen.getByRole("link", { name: /Transaction History/i }));
    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Transaction History" })).toBeInTheDocument();
    });
    expect(screen.getByText("Monthly Payout")).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Filter by transaction type"), {
      target: { value: "income" },
    });
    await waitFor(() => {
      expect(screen.queryByText("Kirana Supply")).not.toBeInTheDocument();
      expect(screen.getByText("Monthly Payout")).toBeInTheDocument();
    });

    // Navigate via Sidebar to Financial Reports
    fireEvent.click(screen.getByRole("link", { name: /Reports/i }));
    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Financial Reports" })).toBeInTheDocument();
    });
    expect(screen.getByRole("button", { name: "Export Monthly CSV" })).not.toBeDisabled();

    // Navigate via Sidebar to Settings
    fireEvent.click(screen.getByRole("link", { name: /Settings/i }));
    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Settings & Accessibility" })).toBeInTheDocument();
    });

    fireEvent.click(screen.getByLabelText("High-Contrast Mode"));
    expect(document.documentElement.dataset.contrast).toBe("high");

    fireEvent.change(screen.getByLabelText("Preferred Language"), { target: { value: "hi" } });
    fireEvent.click(screen.getByRole("button", { name: "Save Preferences" }));
    await waitFor(() => {
      expect(screen.getByText("Preferences saved.")).toBeInTheDocument();
    });
    expect(languageRequests[0]).toContain('"preferred_language":"hi"');
  });

  it("supports complete Web journey: register -> add income -> add expense -> overview totals", async () => {
    vi.stubGlobal("WebSocket", StubWebSocket as unknown as typeof WebSocket);

    const incomeItems: Array<Record<string, unknown>> = [];
    const expenseItems: Array<Record<string, unknown>> = [];

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = String(input);
      const method = init?.method ?? "GET";

      if (url.endsWith("/auth/register") && method === "POST") {
        return new Response(
          JSON.stringify({
            access_token: "new-acc",
            refresh_token: "new-ref",
            token_type: "bearer",
            user: {
              id: "user-9",
              full_name: "Rohan Kumar",
              email: "rohan@example.com",
              phone: null,
              preferred_language: "en",
              platform_role: "user",
              is_active: true,
              created_at: "2026-12-04T06:00:00Z",
            },
            memberships: [],
          }),
          { status: 201 }
        );
      }
      if (url.endsWith("/auth/me")) {
        return new Response(
          JSON.stringify({
            user: {
              id: "user-9",
              full_name: "Rohan Kumar",
              email: "rohan@example.com",
              phone: null,
              preferred_language: "en",
              platform_role: "user",
              is_active: true,
              created_at: "2026-12-04T06:00:00Z",
            },
            memberships: [],
          }),
          { status: 200 }
        );
      }
      if (url.includes("/organizations")) {
        return new Response(JSON.stringify([]), { status: 200 });
      }
      if (url.endsWith("/auth/ws-ticket")) {
        return new Response(JSON.stringify({ ticket: "ws-9", expires_in_seconds: 30 }), { status: 200 });
      }
      if (url.endsWith("/finance/income") && method === "POST") {
        const body = JSON.parse(String(init?.body)) as {
          title: string;
          income_source: string;
          amount_minor: number;
        };
        const record = {
          id: "inc-1",
          transaction_id: "t-inc-1",
          user_id: "user-9",
          organization_id: null,
          title: body.title,
          income_source: body.income_source,
          amount_minor: body.amount_minor,
          currency: "INR",
          notes: null,
          received_at: "2026-12-04T09:00:00Z",
          created_at: "2026-12-04T09:00:00Z",
        };
        incomeItems.push(record);
        return new Response(JSON.stringify(record), { status: 201 });
      }
      if (url.includes("/finance/income") && method === "GET") {
        return new Response(JSON.stringify(incomeItems), { status: 200 });
      }
      if (url.endsWith("/expenses") && method === "POST") {
        const body = JSON.parse(String(init?.body)) as {
          description: string;
          category_name: string;
          amount_minor: number;
          payment_method: string;
        };
        const record = {
          id: "exp-1",
          transaction_id: "t-exp-1",
          user_id: "user-9",
          organization_id: null,
          category_id: null,
          category_name: body.category_name,
          merchant_name: null,
          description: body.description,
          amount_minor: body.amount_minor,
          currency: "INR",
          payment_method: body.payment_method,
          incurred_at: "2026-12-04T09:05:00Z",
          created_at: "2026-12-04T09:05:00Z",
        };
        expenseItems.push(record);
        return new Response(JSON.stringify(record), { status: 201 });
      }
      if (url.includes("/expenses/categories")) {
        return new Response(
          JSON.stringify([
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
      if (url.includes("/expenses/analytics")) {
        const total = expenseItems.reduce((acc, e) => acc + Number(e.amount_minor), 0);
        return new Response(
          JSON.stringify({
            total_minor: total,
            expense_count: expenseItems.length,
            by_category:
              total > 0
                ? [{ category_name: "Food", total_minor: total, count: expenseItems.length }]
                : [],
            monthly_series:
              total > 0
                ? [{ month_key: "2026-12", label: "Dec 2026", total_minor: total }]
                : [],
          }),
          { status: 200 }
        );
      }
      if (url.includes("/expenses") && method === "GET") {
        return new Response(JSON.stringify(expenseItems), { status: 200 });
      }
      if (url.includes("/finance/budgets")) {
        return new Response(JSON.stringify([]), { status: 200 });
      }
      if (url.includes("/finance/summary") || url.includes("/finance/reports")) {
        const inc = incomeItems.reduce((acc, i) => acc + Number(i.amount_minor), 0);
        const exp = expenseItems.reduce((acc, e) => acc + Number(e.amount_minor), 0);
        const summary = {
          currency: "INR",
          month: 12,
          year: 2026,
          total_income_minor: inc,
          total_expense_minor: exp,
          net_balance_minor: inc - exp,
          monthly_income_minor: inc,
          monthly_expense_minor: exp,
          monthly_net_minor: inc - exp,
          active_budgets_count: 0,
          budgets_at_risk_count: 0,
        };
        if (url.includes("/finance/summary")) {
          return new Response(JSON.stringify(summary), { status: 200 });
        }
        return new Response(
          JSON.stringify({
            summary,
            monthly_breakdown: [],
            expense_by_category: exp > 0 ? { Food: exp } : {},
            income_by_source: inc > 0 ? { Freelance: inc } : {},
          }),
          { status: 200 }
        );
      }
      if (url.includes("/payments/transactions")) {
        return new Response(JSON.stringify([]), { status: 200 });
      }
      if (url.includes("/ai/expense-forecast")) {
        return new Response(
          JSON.stringify({
            insufficient_data: true,
            message: "Need at least 3 days of expenses.",
            horizon_days: 30,
            days_available: 0,
            min_days_required: 3,
            predicted_total_minor: null,
            lower_bound_minor: null,
            upper_bound_minor: null,
            daily_average_minor: null,
            top_categories: [],
            explanation: "Insufficient history.",
            model_version: "stats-v1",
            predicted_at: "2026-12-04T09:00:00Z",
            disclaimer: "Statistical estimate only.",
          }),
          { status: 200 }
        );
      }
      if (url.includes("/ai/anomaly-alerts")) {
        return new Response(
          JSON.stringify({
            insufficient_data: true,
            message: "Need at least 5 expense records.",
            records_analyzed: expenseItems.length,
            min_records_required: 5,
            method_used: "isolation_forest",
            model_version: "iforest-v1",
            predicted_at: "2026-12-04T09:00:00Z",
            alerts: [],
            disclaimer: "Advisory review only.",
          }),
          { status: 200 }
        );
      }
      return new Response(JSON.stringify({ detail: `Unhandled ${url}` }), { status: 404 });
    });

    render(
      <MemoryRouter initialEntries={["/register"]}>
        <AuthProvider>
          <RealtimeProvider>
            <AppRoutes />
          </RealtimeProvider>
        </AuthProvider>
      </MemoryRouter>
    );

    fireEvent.change(screen.getByLabelText("Full Name"), { target: { value: "Rohan Kumar" } });
    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "rohan@example.com" },
    });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "SecurePass2026!" } });
    fireEvent.click(screen.getByRole("button", { name: "Register" }));

    await waitFor(() => {
      expect(screen.getByText("Organizations & Staff Access")).toBeInTheDocument();
    });

    // Add Income via Sidebar -> Financial Management
    fireEvent.click(screen.getByRole("link", { name: /Financial Management/i }));
    await waitFor(() => {
      expect(screen.getByText("Record Income")).toBeInTheDocument();
    });

    const titleInputs = screen.getAllByLabelText("Title");
    fireEvent.change(titleInputs[0], { target: { value: "Consulting Retainer" } });
    fireEvent.change(screen.getByLabelText("Source"), { target: { value: "freelance" } });
    fireEvent.change(screen.getAllByLabelText("Amount (INR)")[0], { target: { value: "3000" } });
    fireEvent.click(screen.getByRole("button", { name: "Add Income" }));

    await waitFor(() => {
      expect(screen.getByText("Income recorded and balance summary updated.")).toBeInTheDocument();
    });

    // Add Expense via Sidebar -> Expense Tracking
    fireEvent.click(screen.getByRole("link", { name: /Expense Tracking/i }));
    await waitFor(() => {
      expect(screen.getByRole("button", { name: "Add Expense" })).toBeInTheDocument();
    });
    fireEvent.change(screen.getByLabelText("Description"), { target: { value: "Team Lunch" } });
    fireEvent.change(screen.getByLabelText("Amount (INR)"), { target: { value: "450" } });
    fireEvent.click(screen.getByRole("button", { name: "Add Expense" }));

    await waitFor(() => {
      expect(screen.getByText("Expense added.")).toBeInTheDocument();
    });

    // Verify Overview Dashboard calculates exact net balance ₹2,550.00
    fireEvent.click(screen.getByRole("link", { name: /^Overview$/i }));
    await waitFor(() => {
      expect(screen.getByText("Welcome back, Rohan Kumar")).toBeInTheDocument();
      expect(screen.getAllByText("₹3,000.00").length).toBeGreaterThan(0);
      expect(screen.getAllByText("₹450.00").length).toBeGreaterThan(0);
      expect(screen.getAllByText("₹2,550.00").length).toBeGreaterThan(0);
    });
  });
});

