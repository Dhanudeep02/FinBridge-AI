import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { useMobileAuth } from "./AuthContext";
import {
  startMobileRealtimeClient,
  type RealtimeFinancialEvent,
  type WsConnectionStatus,
} from "../services/realtimeService";

interface MobileRealtimeContextValue {
  status: WsConnectionStatus;
  lastEvent: RealtimeFinancialEvent | null;
  recentEvents: RealtimeFinancialEvent[];
  eventVersion: number;
}

const MobileRealtimeContext = createContext<MobileRealtimeContextValue>({
  status: "disconnected",
  lastEvent: null,
  recentEvents: [],
  eventVersion: 0,
});

export function MobileRealtimeProvider({ children }: { children: ReactNode }) {
  const { isAuthenticated, accessToken } = useMobileAuth();
  const [status, setStatus] = useState<WsConnectionStatus>("disconnected");
  const [lastEvent, setLastEvent] = useState<RealtimeFinancialEvent | null>(null);
  const [recentEvents, setRecentEvents] = useState<RealtimeFinancialEvent[]>([]);
  const [eventVersion, setEventVersion] = useState(0);

  useEffect(() => {
    if (!isAuthenticated || !accessToken) {
      setStatus("disconnected");
      setLastEvent(null);
      setRecentEvents([]);
      return;
    }

    return startMobileRealtimeClient(accessToken, {
      onStatusChange: setStatus,
      onEvent: (evt) => {
        setLastEvent(evt);
        setRecentEvents((prev) => [evt, ...prev].slice(0, 10));
        setEventVersion((v) => v + 1);
      },
    });
  }, [isAuthenticated, accessToken]);

  const value = useMemo<MobileRealtimeContextValue>(
    () => ({ status, lastEvent, recentEvents, eventVersion }),
    [status, lastEvent, recentEvents, eventVersion]
  );

  return <MobileRealtimeContext.Provider value={value}>{children}</MobileRealtimeContext.Provider>;
}

export function useMobileRealtime(): MobileRealtimeContextValue {
  return useContext(MobileRealtimeContext);
}

