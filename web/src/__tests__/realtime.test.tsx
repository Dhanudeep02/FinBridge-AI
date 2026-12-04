import { act, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AppRoutes } from "../App";
import { AuthProvider } from "../context/AuthContext";
import { RealtimeProvider } from "../context/RealtimeContext";

class MockWebSocket {
  static instances: MockWebSocket[] = [];
  static OPEN = 1;
  readyState = 1;
  url: string;
  onopen: (() => void) | null = null;
  onmessage: ((evt: { data: string }) => void) | null = null;
  onclose: (() => void) | null = null;
  onerror: (() => void) | null = null;
  sent: string[] = [];

  constructor(url: string) {
    this.url = url;
    MockWebSocket.instances.push(this);
  }

  send(msg: string) {
    this.sent.push(msg);
  }

  close() {
    this.readyState = 3;
    if (this.onclose) {
      this.onclose();
    }
  }
}

describe("Web Real-Time Event Processing", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
    window.sessionStorage.clear();
    MockWebSocket.instances = [];
  });

  it("connects via WS ticket, updates transactions live on synthetic event, and reconnects on close", async () => {
    window.sessionStorage.setItem("finbridge.access_token", "acc-token");
    window.sessionStorage.setItem("finbridge.refresh_token", "ref-token");

    vi.stubGlobal("WebSocket", MockWebSocket as unknown as typeof WebSocket);

    let txnCalls = 0;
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
            memberships: [],
          }),
          { status: 200 }
        );
      }
      if (url.endsWith("/auth/ws-ticket")) {
        return new Response(JSON.stringify({ ticket: "ws-ticket-1", expires_in_seconds: 30 }), {
          status: 200,
        });
      }
      if (url.includes("/payments/history")) {
        return new Response(JSON.stringify([]), { status: 200 });
      }
      if (url.includes("/payments/summary")) {
        return new Response(
          JSON.stringify({
            total_count: 0,
            captured_amount_minor: 0,
            pending_count: 0,
            failed_count: 0,
            by_method: {},
          }),
          { status: 200 }
        );
      }
      if (url.includes("/payments/transactions")) {
        txnCalls += 1;
        const rows =
          txnCalls === 1
            ? []
            : [
                {
                  id: "txn-syn-1",
                  user_id: "user-1",
                  organization_id: null,
                  amount_minor: 27500,
                  currency: "INR",
                  transaction_type: "expense",
                  category: "Food",
                  description: "[SYNTHETIC] Live stream coffee",
                  source: "synthetic",
                  status: "posted",
                  occurred_at: "2026-12-04T06:30:00Z",
                  created_at: "2026-12-04T06:30:00Z",
                },
              ];
        return new Response(JSON.stringify(rows), { status: 200 });
      }
      return new Response("{}", { status: 200 });
    });

    render(
      <MemoryRouter initialEntries={["/payments"]}>
        <AuthProvider>
          <RealtimeProvider>
            <AppRoutes />
          </RealtimeProvider>
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(MockWebSocket.instances.length).toBe(1);
    });

    const ws = MockWebSocket.instances[0];
    expect(ws.url).toContain("/ws/transactions?ticket=ws-ticket-1");

    await act(async () => {
      ws.onopen?.();
    });

    await waitFor(() => {
      expect(screen.getByText("Live WS")).toBeInTheDocument();
    });

    // Push synthetic financial_event without any manual refresh.
    await act(async () => {
      ws.onmessage?.({
        data: JSON.stringify({
          type: "financial_event",
          event_id: "syn_live_1",
          event_type: "expense.created",
          source: "synthetic",
          organization_id: null,
          transaction_id: "txn-syn-1",
          occurred_at: "2026-12-04T06:30:00Z",
        }),
      });
    });

    await waitFor(() => {
      expect(screen.getByText(/Live stream coffee/i)).toBeInTheDocument();
      expect(screen.getByText(/Recent Live Events \(1\)/i)).toBeInTheDocument();
    });

    // Simulate unexpected disconnect -> shows Reconnecting...
    await act(async () => {
      ws.onclose?.();
    });

    await waitFor(() => {
      expect(screen.getByText("Reconnecting...")).toBeInTheDocument();
    });
  });
});

