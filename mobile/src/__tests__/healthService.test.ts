import { describe, expect, it, vi } from "vitest";
import { fetchBackendHealth, getApiBaseUrl } from "../services/healthService";

describe("mobile healthService", () => {
  it("resolves physical LAN Wi-Fi IPv4 fallback and Expo hostUri dynamically", () => {
    expect(getApiBaseUrl("")).toBe("http://192.168.1.32:8081/api/v1");
    expect(getApiBaseUrl("", { platformOs: "android", hostUri: "192.168.1.25:8082" })).toBe(
      "http://192.168.1.25:8081/api/v1"
    );
    expect(getApiBaseUrl("http://192.168.1.32:8081/api/v1")).toBe("http://192.168.1.32:8081/api/v1");
  });

  it("fetches parsed health status from backend", async () => {
    const mockFetch = vi.fn().mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          status: "ok",
          service: "FinBridge AI API",
          version: "0.1.0",
          environment: "development",
          database: "connected",
          timestamp: "2026-12-04T06:00:00Z",
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      )
    );

    const result = await fetchBackendHealth(mockFetch as unknown as typeof fetch, "http://192.168.1.32:8081/api/v1");
    expect(mockFetch).toHaveBeenCalledWith("http://192.168.1.32:8081/api/v1/health", {
      headers: { Accept: "application/json" },
    });
    expect(result.status).toBe("ok");
    expect(result.database).toBe("connected");
  });
});
