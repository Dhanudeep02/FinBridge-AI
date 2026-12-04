import { mobileRequestJson } from "./authService";
import { getApiBaseUrl } from "./healthService";

export type WsConnectionStatus = "disconnected" | "connecting" | "connected" | "reconnecting";

export interface RealtimeFinancialEvent {
  type: "financial_event";
  event_id: string;
  event_type: string;
  source: string;
  organization_id: string | null;
  transaction_id: string | null;
  occurred_at: string;
}

export function buildMobileWsUrl(
  channel: "dashboard" | "transactions",
  ticket: string,
  baseUrl?: string
): string {
  const httpBase = getApiBaseUrl(baseUrl).replace(/\/+$/, "");
  const wsBase = httpBase.replace(/^http/, "ws");
  return `${wsBase}/ws/${channel}?ticket=${encodeURIComponent(ticket)}`;
}

export async function requestMobileWsTicket(
  accessToken: string,
  fetchImpl?: typeof fetch,
  baseUrl?: string
): Promise<string> {
  const res = await mobileRequestJson<{ ticket: string }>("/auth/ws-ticket", {
    method: "POST",
    token: accessToken,
    fetchImpl,
    baseUrl,
  });
  return res.ticket;
}

export interface RealtimeClientCallbacks {
  onStatusChange: (status: WsConnectionStatus) => void;
  onEvent: (event: RealtimeFinancialEvent) => void;
}

export interface RealtimeClientDeps {
  requestTicket?: (token: string) => Promise<string>;
  createWebSocket?: (url: string) => WebSocket;
  baseUrl?: string;
}

export function startMobileRealtimeClient(
  accessToken: string,
  callbacks: RealtimeClientCallbacks,
  deps: RealtimeClientDeps = {}
): () => void {
  let cancelled = false;
  let activeSocket: WebSocket | null = null;
  let reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  let heartbeatTimer: ReturnType<typeof setInterval> | null = null;
  let retryCount = 0;

  const getTicket = deps.requestTicket ?? ((tok: string) => requestMobileWsTicket(tok, undefined, deps.baseUrl));
  const makeWs = deps.createWebSocket ?? ((url: string) => new WebSocket(url));

  const clearTimers = () => {
    if (reconnectTimer !== null) {
      clearTimeout(reconnectTimer);
      reconnectTimer = null;
    }
    if (heartbeatTimer !== null) {
      clearInterval(heartbeatTimer);
      heartbeatTimer = null;
    }
  };

  const scheduleReconnect = () => {
    if (cancelled) {
      callbacks.onStatusChange("disconnected");
      return;
    }
    callbacks.onStatusChange("reconnecting");
    const delayMs = Math.min(15000, 1000 * 2 ** retryCount);
    retryCount += 1;
    reconnectTimer = setTimeout(() => {
      void connect(true);
    }, delayMs);
  };

  const connect = async (isReconnect: boolean) => {
    if (cancelled) return;
    callbacks.onStatusChange(isReconnect ? "reconnecting" : "connecting");
    try {
      const ticket = await getTicket(accessToken);
      if (cancelled) return;

      const ws = makeWs(buildMobileWsUrl("transactions", ticket, deps.baseUrl));
      activeSocket = ws;

      ws.onopen = () => {
        if (cancelled) {
          ws.close();
          return;
        }
        retryCount = 0;
        callbacks.onStatusChange("connected");
        heartbeatTimer = setInterval(() => {
          if (ws.readyState === 1) {
            ws.send("ping");
          }
        }, 25000);
      };

      ws.onmessage = (evt) => {
        try {
          const parsed = JSON.parse(String(evt.data)) as { type?: string };
          if (parsed.type === "financial_event") {
            callbacks.onEvent(parsed as unknown as RealtimeFinancialEvent);
          }
        } catch {
          // Ignore invalid frame
        }
      };

      ws.onclose = () => {
        clearTimers();
        scheduleReconnect();
      };

      ws.onerror = () => {
        // Reconnection handled cleanly via onclose
      };
    } catch {
      scheduleReconnect();
    }
  };

  void connect(false);

  return () => {
    cancelled = true;
    clearTimers();
    if (activeSocket) {
      activeSocket.close();
    }
    callbacks.onStatusChange("disconnected");
  };
}

