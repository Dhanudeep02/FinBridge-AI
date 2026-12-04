import { useCallback, useEffect, useState } from "react";
import { getBackendHealth } from "../services/healthService";
import type { HealthStatus } from "../types/health";

interface UseBackendHealthResult {
  health: HealthStatus | null;
  loading: boolean;
  error: string | null;
  refresh: () => void;
}

export function useBackendHealth(): UseBackendHealthResult {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [tick, setTick] = useState<number>(0);

  const refresh = useCallback(() => {
    setTick((prev) => prev + 1);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(null);

    getBackendHealth(controller.signal)
      .then((data) => {
        setHealth(data);
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === "AbortError") {
          return;
        }
        setHealth(null);
        setError(err instanceof Error ? err.message : "Unable to reach backend");
      })
      .finally(() => {
        setLoading(false);
      });

    return () => controller.abort();
  }, [tick]);

  return { health, loading, error, refresh };
}

