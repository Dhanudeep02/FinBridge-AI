import * as SecureStore from "expo-secure-store";
import type { SecureStoreAdapter } from "./tokenStorage";

const OFFLINE_QUEUE_KEY = "finbridge_offline_expense_queue";

export interface OfflineExpenseDraft {
  localId: string;
  amount_minor: number;
  category_name: string;
  description: string;
  payment_method: string;
  createdAt: string;
}

const defaultAdapter: SecureStoreAdapter = {
  getItemAsync: (key) => SecureStore.getItemAsync(key),
  setItemAsync: (key, value) => SecureStore.setItemAsync(key, value),
  deleteItemAsync: (key) => SecureStore.deleteItemAsync(key),
};

export async function getOfflineQueue(
  adapter: SecureStoreAdapter = defaultAdapter
): Promise<OfflineExpenseDraft[]> {
  try {
    const raw = await adapter.getItemAsync(OFFLINE_QUEUE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? (parsed as OfflineExpenseDraft[]) : [];
  } catch {
    return [];
  }
}

export async function enqueueOfflineExpense(
  draft: Omit<OfflineExpenseDraft, "localId" | "createdAt">,
  adapter: SecureStoreAdapter = defaultAdapter
): Promise<OfflineExpenseDraft[]> {
  const current = await getOfflineQueue(adapter);
  const next: OfflineExpenseDraft[] = [
    ...current,
    {
      ...draft,
      localId: `off_${Date.now()}_${current.length}`,
      createdAt: new Date().toISOString(),
    },
  ];
  await adapter.setItemAsync(OFFLINE_QUEUE_KEY, JSON.stringify(next));
  return next;
}

export async function flushOfflineQueue(
  submitter: (draft: OfflineExpenseDraft) => Promise<unknown>,
  adapter: SecureStoreAdapter = defaultAdapter
): Promise<{ synced: number; remaining: OfflineExpenseDraft[] }> {
  const queue = await getOfflineQueue(adapter);
  if (queue.length === 0) {
    return { synced: 0, remaining: [] };
  }

  let synced = 0;
  const remaining: OfflineExpenseDraft[] = [];

  for (const item of queue) {
    try {
      await submitter(item);
      synced += 1;
    } catch {
      remaining.push(item);
    }
  }

  if (remaining.length === 0) {
    await adapter.deleteItemAsync(OFFLINE_QUEUE_KEY);
  } else {
    await adapter.setItemAsync(OFFLINE_QUEUE_KEY, JSON.stringify(remaining));
  }

  return { synced, remaining };
}

