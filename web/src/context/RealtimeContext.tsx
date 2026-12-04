import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { useAuth } from "./AuthContext";
import {
  buildWsUrl,
  realtimeService,
  type RealtimeFinancialEvent,
  type WsConnectionStatus,
} from "../services/realtimeService";

interface RealtimeContextValue {
  status: WsConnectionStatus;
  lastEvent: RealtimeFinancialEvent | null;
  recentEvents: RealtimeFinancialEvent[];
  eventVersion: number;
}

const RealtimeContext = createContext<RealtimeContextValue>({
  status: "disconnected",
  lastEvent: null,
  recentEvents: [],
  eventVersion: 0,
});

export function RealtimeProvider({ children }: { children: ReactNode }) {
  const { isAuthenticated, accessToken } = useAuth();
  const [status, setStatus] = useState<WsConnectionStatus>("disconnected");
  const [lastEvent, setLastEvent] = useState<RealtimeFinancialEvent | null>(null);
  const [recentEvents, setRecentEvents] = useState<RealtimeFinancialEvent[]>([]);
  const [eventVersion, setEventVersion] = useState(0);

  const retryCountRef = useRef(0);

  useEffect(() => {
    if (!isAuthenticated || !accessToken) {
      setStatus("disconnected");
      setLastEvent(null);
      setRecentEvents([]);
      return;
    }

    let cancelled = false;
    let activeSocket: WebSocket | null = null;
    let reconnectTimer: number | null = null;
    let heartbeatTimer: number | null = null;

    const cleanupTimers = () => {
      if (reconnectTimer !== null) {
        window.clearTimeout(reconnectTimer);
        reconnectTimer = null;
      }
      if (heartbeatTimer !== null) {
        window.clearInterval(heartbeatTimer);
        heartbeatTimer = null;
      }
    };

    const connect = async (isReconnect: boolean) => {
      if (cancelled) return;
      setStatus(isReconnect ? "reconnecting" : "connecting");

      try {
        const { ticket } = await realtimeService.requestWsTicket(accessToken);
        if (cancelled) return;

        const ws = new WebSocket(buildWsUrl("transactions", ticket));
        activeSocket = ws;

        ws.onopen = () => {
          if (cancelled) {
            ws.close();
            return;
          }
          retryCountRef.current = 0;
          setStatus("connected");
          heartbeatTimer = window.setInterval(() => {
            if (ws.readyState === WebSocket.OPEN) {
              ws.send("ping");
            }
          }, 25000);
        };

        ws.onmessage = (event) => {
          try {
            const data = JSON.parse(String(event.data)) as { type?: string };
            if (data.type === "financial_event") {
              const evt = data as unknown as RealtimeFinancialEvent;
              setLastEvent(evt);
              setRecentEvents((prev) => [evt, ...prev].slice(0, 15));
              setEventVersion((v) => v + 1);
            }
          } catch {
            // Ignore malformed frame
          }
        };

        ws.onclose = () => {
          cleanupTimers();
          if (cancelled) {
            setStatus("disconnected");
            return;
          }
          setStatus("reconnecting");
          const delayMs = Math.min(15000, 1000 * 2 ** retryCountRef.current);
          retryCountRef.current += 1;
          reconnectTimer = window.setTimeout(() => {
            void connect(true);
          }, delayMs);
        };

        ws.onerror = () => {
          // Let onclose handle bounded reconnection cleanly
        };
      } catch {
        if (cancelled) return;
        setStatus("reconnecting");
        const delayMs = Math.min(15000, 1000 * 2 ** retryCountRef.current);
        retryCountRef.current += 1;
        reconnectTimer = window.setTimeout(() => {
          void connect(true);
        }, delayMs);
      }
    };

    void connect(false);

    return () => {
      cancelled = true;
      cleanupTimers();
      if (activeSocket) {
        activeSocket.close();
      }
    };
  }, [isAuthenticated, accessToken]);

  const value = useMemo<RealtimeContextValue>(
    () => ({ status, lastEvent, recentEvents, eventVersion }),
    [status, lastEvent, recentEvents, eventVersion]
  );

  return <RealtimeContext.Provider value={value}>{children}</RealtimeContext.Provider>;
}

export function useRealtime(): RealtimeContextValue {
  return useContext(RealtimeContext);
}

