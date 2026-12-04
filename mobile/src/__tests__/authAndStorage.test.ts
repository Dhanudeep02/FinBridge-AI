import { describe, expect, it, vi } from "vitest";
import { mobileAuthService } from "../services/authService";
import { clearTokens, loadTokens, saveTokens, type SecureStoreAdapter } from "../services/tokenStorage";

vi.mock("expo-secure-store", () => ({
  getItemAsync: vi.fn(),
  setItemAsync: vi.fn(),
  deleteItemAsync: vi.fn(),
}));

describe("mobile tokenStorage & authService", () => {
  it("saves, loads, and clears tokens via SecureStore adapter", async () => {
    const memory = new Map<string, string>();
    const adapter: SecureStoreAdapter = {
      getItemAsync: async (key) => memory.get(key) ?? null,
      setItemAsync: async (key, value) => {
        memory.set(key, value);
      },
      deleteItemAsync: async (key) => {
        memory.delete(key);
      },
    };

    expect(await loadTokens(adapter)).toBeNull();
    await saveTokens({ accessToken: "acc-123", refreshToken: "ref-456" }, adapter);
    expect(await loadTokens(adapter)).toEqual({
      accessToken: "acc-123",
      refreshToken: "ref-456",
    });

    await clearTokens(adapter);
    expect(await loadTokens(adapter)).toBeNull();
  });

  it("sends login request and surfaces backend error detail on invalid credentials", async () => {
    const okFetch = vi.fn().mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          access_token: "acc",
          refresh_token: "ref",
          token_type: "bearer",
          expires_in: 900,
          user: {
            id: "u1",
            full_name: "Asha",
            email: "asha@example.com",
            phone: null,
            preferred_language: "en",
            platform_role: "user",
            is_active: true,
            created_at: "2026-12-04T06:00:00Z",
          },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      )
    );

    const loginRes = await mobileAuthService.login(
      { email: "asha@example.com", password: "Password123" },
      okFetch as unknown as typeof fetch,
      "http://localhost:8000/api/v1"
    );
    expect(loginRes.access_token).toBe("acc");

    const badFetch = vi.fn().mockResolvedValueOnce(
      new Response(JSON.stringify({ detail: "Invalid email or password." }), { status: 401 })
    );

    await expect(
      mobileAuthService.login(
        { email: "asha@example.com", password: "Wrong" },
        badFetch as unknown as typeof fetch,
        "http://localhost:8000/api/v1"
      )
    ).rejects.toThrow("Invalid email or password.");
  });
});

