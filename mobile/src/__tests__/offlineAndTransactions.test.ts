import { afterEach, describe, expect, it, vi } from "vitest";

vi.mock("expo-secure-store", () => ({
  getItemAsync: vi.fn(),
  setItemAsync: vi.fn(),
  deleteItemAsync: vi.fn(),
}));

import { mobileFinanceService } from "../services/financeService";
import {
  enqueueOfflineExpense,
  flushOfflineQueue,
  getOfflineQueue,
} from "../services/offlineQueue";
import type { SecureStoreAdapter } from "../services/tokenStorage";

function createMemoryAdapter(): SecureStoreAdapter {
  const store = new Map<string, string>();
  return {
    async getItemAsync(key: string) {
      return store.get(key) ?? null;
    },
    async setItemAsync(key: string, value: string) {
      store.set(key, value);
    },
    async deleteItemAsync(key: string) {
      store.delete(key);
    },
  };
}

describe("Phase 6 Mobile Offline Queue & Transaction History", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("enqueues offline expenses and flushes only successfully synced drafts", async () => {
    const adapter = createMemoryAdapter();
    expect(await getOfflineQueue(adapter)).toEqual([]);

    await enqueueOfflineExpense(
      {
        amount_minor: 25000,
        category_name: "Food",
        description: "Tea Stall",
        payment_method: "upi",
      },
      adapter
    );
    await enqueueOfflineExpense(
      {
        amount_minor: 80000,
        category_name: "Transport",
        description: "Auto Fare",
        payment_method: "cash",
      },
      adapter
    );

    const queued = await getOfflineQueue(adapter);
    expect(queued).toHaveLength(2);

    const partialResult = await flushOfflineQueue(async (draft) => {
      if (draft.description === "Auto Fare") {
        throw new Error("Network unavailable");
      }
      return { ok: true };
    }, adapter);

    expect(partialResult.synced).toBe(1);
    expect(partialResult.remaining).toHaveLength(1);
    expect(partialResult.remaining[0].description).toBe("Auto Fare");

    const finalResult = await flushOfflineQueue(async () => ({ ok: true }), adapter);
    expect(finalResult.synced).toBe(1);
    expect(finalResult.remaining).toEqual([]);
    expect(await getOfflineQueue(adapter)).toEqual([]);
  });

  it("queries filtered transaction history from shared payments/transactions API", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify([
          {
            id: "txn-101",
            user_id: "user-1",
            organization_id: null,
            transaction_type: "expense",
            category: "Food",
            description: "Kirana Store",
            amount_minor: 45000,
            currency: "INR",
            source: "user",
            occurred_at: "2026-12-04T08:00:00Z",
          },
        ]),
        { status: 200 }
      )
    );

    const items = await mobileFinanceService.searchTransactions("jwt-123", {
      transaction_type: "expense",
      search: "Kirana",
    });

    expect(items).toHaveLength(1);
    expect(items[0].description).toBe("Kirana Store");
    expect(fetchSpy).toHaveBeenCalledTimes(1);
    const [calledUrl, init] = fetchSpy.mock.calls[0];
    expect(String(calledUrl)).toContain("/payments/transactions?transaction_type=expense&search=Kirana");
    expect((init?.headers as Record<string, string>).Authorization).toBe("Bearer jwt-123");
  });

  it("recovers cleanly from corrupted offline queue JSON and surfaces HTTP 401 on expired tokens", async () => {
    const adapter = createMemoryAdapter();
    await adapter.setItemAsync("finbridge_offline_expense_queue", "{not-valid-json");
    expect(await getOfflineQueue(adapter)).toEqual([]);

    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ detail: "Invalid or expired authentication token." }), {
        status: 401,
      })
    );

    await expect(mobileFinanceService.searchTransactions("expired-jwt")).rejects.toThrow(
      "Invalid or expired authentication token."
    );
  });
});

