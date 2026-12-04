import { describe, expect, it, vi } from "vitest";
import { formatMinorInr, majorToMinor, mobileFinanceService } from "../services/financeService";

describe("mobileFinanceService", () => {
  it("converts and formats minor currency units accurately", () => {
    expect(majorToMinor("125.50")).toBe(12550);
    expect(majorToMinor("0")).toBe(0);
    expect(formatMinorInr(12550)).toBe("₹125.50");
  });

  it("calls sandbox order creation and finance summary with bearer token", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            id: "pay-1",
            provider_order_id: "sbx_ord_1",
            payment_method: "sandbox_upi",
            amount_minor: 50000,
            currency: "INR",
            payment_status: "created",
            is_sandbox: true,
            reference_note: null,
            created_at: "2026-12-04T06:00:00Z",
          }),
          { status: 201 }
        )
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            total_income_minor: 500000,
            total_expense_minor: 100000,
            net_balance_minor: 400000,
            monthly_income_minor: 500000,
            monthly_expense_minor: 100000,
            monthly_net_minor: 400000,
            active_budgets_count: 1,
            budgets_at_risk_count: 0,
          }),
          { status: 200 }
        )
      );

    const order = await mobileFinanceService.createSandboxOrder(
      "jwt-token",
      { amount_minor: 50000, payment_method: "sandbox_upi" },
      fetchMock as unknown as typeof fetch,
      "http://localhost:8000/api/v1"
    );
    expect(order.is_sandbox).toBe(true);

    const sum = await mobileFinanceService.getSummary(
      "jwt-token",
      fetchMock as unknown as typeof fetch,
      "http://localhost:8000/api/v1"
    );
    expect(sum.net_balance_minor).toBe(400000);
  });
});

