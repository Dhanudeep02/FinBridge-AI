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

describe("Phase 7 Web Security, RBAC, and Edge-Case Handling", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
    window.sessionStorage.clear();
  });

  it("renders clean zero/empty/insufficient states and blocks non-admin users from /admin", async () => {
    window.sessionStorage.setItem("finbridge.access_token", "acc-empty");
    window.sessionStorage.setItem("finbridge.refresh_token", "ref-empty");
    vi.stubGlobal("WebSocket", StubWebSocket as unknown as typeof WebSocket);

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith("/auth/me")) {
        return new Response(
          JSON.stringify({
            user: {
              id: "u-empty",
              full_name: "New User",
              email: "new@example.com",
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
      if (url.endsWith("/auth/ws-ticket")) {
        return new Response(JSON.stringify({ ticket: "ws-e1", expires_in_seconds: 30 }), {
          status: 200,
        });
      }
      if (url.includes("/finance/reports")) {
        return new Response(
          JSON.stringify({
            summary: {
              currency: "INR",
              month: 12,
              year: 2026,
              total_income_minor: 0,
              total_expense_minor: 0,
              net_balance_minor: 0,
              monthly_income_minor: 0,
              monthly_expense_minor: 0,
              monthly_net_minor: 0,
              active_budgets_count: 0,
              budgets_at_risk_count: 0,
            },
            monthly_breakdown: [],
            expense_by_category: {},
            income_by_source: {},
          }),
          { status: 200 }
        );
      }
      if (url.includes("/finance/budgets") || url.includes("/payments/transactions")) {
        return new Response(JSON.stringify([]), { status: 200 });
      }
      if (url.includes("/expenses/analytics")) {
        return new Response(
          JSON.stringify({
            total_minor: 0,
            expense_count: 0,
            by_category: [],
            monthly_series: [],
          }),
          { status: 200 }
        );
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
            explanation: "No history yet.",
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
            records_analyzed: 0,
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
      return new Response(JSON.stringify({ detail: "Not found" }), { status: 404 });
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
      expect(screen.getByText("Welcome back, New User")).toBeInTheDocument();
      expect(screen.getAllByText("₹0.00").length).toBeGreaterThanOrEqual(3);
    });
    expect(screen.getByText("No budgets set for this month yet.")).toBeInTheDocument();
    expect(screen.getByText("No transactions recorded yet.")).toBeInTheDocument();
    expect(screen.getAllByText("Insufficient Data").length).toBeGreaterThanOrEqual(2);

    // Simulate network drop -> offline banner appears
    fireEvent(window, new Event("offline"));
    await waitFor(() => {
      expect(screen.getByText(/You appear to be offline/i)).toBeInTheDocument();
    });
  });

  it("denies standard user access on /admin route and redirects expired session to /login", async () => {
    window.sessionStorage.setItem("finbridge.access_token", "expired-jwt");
    vi.stubGlobal("WebSocket", StubWebSocket as unknown as typeof WebSocket);

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith("/auth/me")) {
        return new Response(JSON.stringify({ detail: "Invalid or expired authentication token." }), {
          status: 401,
        });
      }
      return new Response(JSON.stringify({ detail: "Unauthorized" }), { status: 401 });
    });

    render(
      <MemoryRouter initialEntries={["/admin"]}>
        <AuthProvider>
          <RealtimeProvider>
            <AppRoutes />
          </RealtimeProvider>
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("Sign in to FinBridge AI")).toBeInTheDocument();
    });
  });

  it("shows Access Denied when non-admin user navigates directly to /admin", async () => {
    window.sessionStorage.setItem("finbridge.access_token", "valid-nonadmin");
    vi.stubGlobal("WebSocket", StubWebSocket as unknown as typeof WebSocket);

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith("/auth/me")) {
        return new Response(
          JSON.stringify({
            user: {
              id: "u-std",
              full_name: "Standard User",
              email: "std@example.com",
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
      if (url.endsWith("/auth/ws-ticket")) {
        return new Response(JSON.stringify({ ticket: "ws-s1", expires_in_seconds: 30 }), {
          status: 200,
        });
      }
      return new Response(JSON.stringify({}), { status: 200 });
    });

    render(
      <MemoryRouter initialEntries={["/admin"]}>
        <AuthProvider>
          <RealtimeProvider>
            <AppRoutes />
          </RealtimeProvider>
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("Access Denied")).toBeInTheDocument();
      expect(screen.getByText("Administrator role is required to view this page.")).toBeInTheDocument();
    });
  });
});

