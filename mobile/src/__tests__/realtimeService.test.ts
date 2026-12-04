import { describe, expect, it, vi } from "vitest";
import {
  buildMobileWsUrl,
  startMobileRealtimeClient,
  type RealtimeFinancialEvent,
  type WsConnectionStatus,
} from "../services/realtimeService";

class FakeSocket {
  url: string;
  readyState = 1;
  onopen: (() => void) | null = null;
  onmessage: ((evt: { data: string }) => void) | null = null;
  onclose: (() => void) | null = null;
  onerror: (() => void) | null = null;
  closed = false;

  constructor(url: string) {
    this.url = url;
  }

  send() {}

  close() {
    this.closed = true;
    this.readyState = 3;
    this.onclose?.();
  }
}

describe("mobile realtimeService", () => {
  it("builds WS URL with ticket", () => {
    expect(buildMobileWsUrl("transactions", "t-123", "http://192.168.1.32:8081/api/v1")).toBe(
      "ws://192.168.1.32:8081/api/v1/ws/transactions?ticket=t-123"
    );
    expect(buildMobileWsUrl("transactions", "t-def")).toBe(
      "ws://192.168.1.32:8081/api/v1/ws/transactions?ticket=t-def"
    );
  });

  it("connects, receives synthetic event, reconnects on drop, and stops cleanly", async () => {
    const statuses: WsConnectionStatus[] = [];
    const events: RealtimeFinancialEvent[] = [];
    const sockets: FakeSocket[] = [];

    const stop = startMobileRealtimeClient(
      "jwt-token",
      {
        onStatusChange: (s) => statuses.push(s),
        onEvent: (e) => events.push(e),
      },
      {
        requestTicket: vi.fn().mockResolvedValue("ticket-abc"),
        createWebSocket: (url) => {
          const sock = new FakeSocket(url);
          sockets.push(sock);
          return sock as unknown as WebSocket;
        },
      }
    );

    await vi.waitFor(() => expect(sockets.length).toBe(1));
    sockets[0].onopen?.();
    expect(statuses).toContain("connected");

    sockets[0].onmessage?.({
      data: JSON.stringify({
        type: "financial_event",
        event_id: "syn_mob_1",
        event_type: "expense.created",
        source: "synthetic",
        organization_id: null,
        transaction_id: "txn-mob-1",
        occurred_at: "2026-12-04T06:40:00Z",
      }),
    });

    expect(events).toHaveLength(1);
    expect(events[0].source).toBe("synthetic");

    // Simulate unexpected drop -> enters reconnecting state.
    sockets[0].onclose?.();
    expect(statuses[statuses.length - 1]).toBe("reconnecting");

    stop();
    expect(statuses[statuses.length - 1]).toBe("disconnected");
  });
});

