export interface HealthStatus {
  status: "ok" | "degraded";
  service: string;
  version: string;
  environment: string;
  database: "connected" | "disconnected" | "unconfigured";
  timestamp: string;
}

