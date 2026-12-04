import { fetchJson } from "./apiClient";
import type { HealthStatus } from "../types/health";

export async function getBackendHealth(signal?: AbortSignal): Promise<HealthStatus> {
  return fetchJson<HealthStatus>("/health", signal);
}

