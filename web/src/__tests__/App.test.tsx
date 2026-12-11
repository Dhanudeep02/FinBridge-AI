import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import App, { AppRoutes } from "../App";
import { AuthProvider } from "../context/AuthContext";
import { getApiBaseUrl } from "../services/apiClient";
import { formatMinorInr, majorToMinor } from "../services/financeService";
import { buildWsUrl } from "../services/realtimeService";

function renderAtRoute(initialPath: string) {
  return render(
    <MemoryRouter initialEntries={[initialPath]}>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </MemoryRouter>
  );
}

describe("Web App & Financial Modules", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllEnvs();
    window.sessionStorage.clear();
  });

  it("renders FinBridge AI overview, 5 modules, and healthy backend status", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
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

    render(<App />);

    expect(screen.getByText("FinBridge AI")).toBeInTheDocument();
    expect(screen.getByText("Five Core Financial Modules")).toBeInTheDocument();
    expect(screen.getByText("Digital Payments")).toBeInTheDocument();
    expect(screen.getByText("Financial Inclusion")).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText("Healthy")).toBeInTheDocument();
    });
  });

  it("redirects unauthenticated module routes to /login", async () => {
    renderAtRoute("/finance");

    await waitFor(() => {
      expect(screen.getByText("Sign in to FinBridge AI")).toBeInTheDocument();
    });
  });

  it("allows login and navigates to protected profile", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch");
    fetchMock
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            access_token: "access.jwt.token",
            refresh_token: "refresh.opaque.token",
            token_type: "bearer",
            expires_in: 900,
            user: {
              id: "user-1",
              full_name: "Asha Devi",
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
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            user: {
              id: "user-1",
              full_name: "Asha Devi",
              email: "asha@example.com",
              phone: null,
              preferred_language: "en",
              platform_role: "user",
              is_active: true,
              created_at: "2026-12-04T06:00:00Z",
            },
            memberships: [],
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        )
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            user: {
              id: "user-1",
              full_name: "Asha Devi",
              email: "asha@example.com",
              phone: null,
              preferred_language: "en",
              platform_role: "user",
              is_active: true,
              created_at: "2026-12-04T06:00:00Z",
            },
            memberships: [],
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        )
      )
      .mockResolvedValueOnce(new Response(JSON.stringify([]), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify([]), { status: 200 }));

    renderAtRoute("/login");

    fireEvent.change(screen.getByPlaceholderText("you@example.com"), {
      target: { value: "asha@example.com" },
    });
    fireEvent.change(screen.getByPlaceholderText("Enter your password"), {
      target: { value: "Password123" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Login" }));

    await waitFor(() => {
      expect(screen.getByText("My Profile & Preferences")).toBeInTheDocument();
    });
  });

  it("converts and formats INR minor units safely", () => {
    expect(majorToMinor("500.25")).toBe(50025);
    expect(majorToMinor("-10")).toBe(0);
    expect(formatMinorInr(50000)).toContain("500.00");
  });

  it("uses centralized backend URL http://127.0.0.1:8081/api/v1 for REST and WebSockets", () => {
    expect(getApiBaseUrl()).toBe("http://127.0.0.1:8081/api/v1");
    expect(buildWsUrl("transactions", "t1")).toBe(
      "ws://127.0.0.1:8081/api/v1/ws/transactions?ticket=t1"
    );
  });

  it("renders Login with Google option on both /login and /register pages", () => {
    vi.stubEnv("VITE_GOOGLE_CLIENT_ID", "");
    renderAtRoute("/login");
    const loginGoogleBtn = screen.getByRole("button", { name: "Login with Google" });
    expect(loginGoogleBtn).toBeInTheDocument();
    fireEvent.click(loginGoogleBtn);
    expect(screen.getByText(/VITE_GOOGLE_CLIENT_ID/)).toBeInTheDocument();

    renderAtRoute("/register");
    expect(screen.getAllByRole("button", { name: "Login with Google" }).length).toBeGreaterThan(0);
  });
});
