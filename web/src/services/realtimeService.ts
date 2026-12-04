import { getApiBaseUrl, requestJson } from "./apiClient";

export type WsConnectionStatus = "disconnected" | "connecting" | "connected" | "reconnecting";

export interface RealtimeFinancialEvent {
  type: "financial_event";
  event_id: string;
  event_type: string;
  source: "synthetic" | "sandbox" | "user" | string;
  organization_id: string | null;
  transaction_id: string | null;
  occurred_at: string;
}

export interface EventInboxItem {
  id: string;
  source: string;
  external_event_id: string;
  event_type: string;
  amount_minor: number;
  currency: string;
  category: string;
  status: string;
  error_message: string | null;
  transaction_id: string | null;
  occurred_at: string;
  received_at: string;
}

export function buildWsUrl(channel: "dashboard" | "transactions", ticket: string): string {
  const httpBase = getApiBaseUrl().replace(/\/+$/, "");
  const wsBase = httpBase.replace(/^http/, "ws");
  return `${wsBase}/ws/${channel}?ticket=${encodeURIComponent(ticket)}`;
}

export const realtimeService = {
  requestWsTicket(token: string): Promise<{ ticket: string; expires_in_seconds: number }> {
    return requestJson<{ ticket: string; expires_in_seconds: number }>("/auth/ws-ticket", {
      method: "POST",
      token,
    });
  },

  listEventHistory(token: string, organizationId?: string | null): Promise<EventInboxItem[]> {
    const qs = organizationId ? `?organization_id=${encodeURIComponent(organizationId)}` : "";
    return requestJson<EventInboxItem[]>(`/events/history${qs}`, { token });
  },

  ingestEvent(token: string, payload: Record<string, unknown>): Promise<EventInboxItem> {
    return requestJson<EventInboxItem>("/events/ingest", {
      method: "POST",
      token,
      body: payload,
    });
  },
};

