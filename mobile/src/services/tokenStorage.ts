import * as SecureStore from "expo-secure-store";

const ACCESS_TOKEN_KEY = "finbridge_access_token";
const REFRESH_TOKEN_KEY = "finbridge_refresh_token";

export interface StoredTokens {
  accessToken: string;
  refreshToken: string;
}

export interface SecureStoreAdapter {
  getItemAsync: (key: string) => Promise<string | null>;
  setItemAsync: (key: string, value: string) => Promise<void>;
  deleteItemAsync: (key: string) => Promise<void>;
}

const defaultAdapter: SecureStoreAdapter = {
  getItemAsync: (key) => SecureStore.getItemAsync(key),
  setItemAsync: (key, value) => SecureStore.setItemAsync(key, value),
  deleteItemAsync: (key) => SecureStore.deleteItemAsync(key),
};

export async function saveTokens(
  tokens: StoredTokens,
  adapter: SecureStoreAdapter = defaultAdapter
): Promise<void> {
  await Promise.all([
    adapter.setItemAsync(ACCESS_TOKEN_KEY, tokens.accessToken),
    adapter.setItemAsync(REFRESH_TOKEN_KEY, tokens.refreshToken),
  ]);
}

export async function loadTokens(
  adapter: SecureStoreAdapter = defaultAdapter
): Promise<StoredTokens | null> {
  const [accessToken, refreshToken] = await Promise.all([
    adapter.getItemAsync(ACCESS_TOKEN_KEY),
    adapter.getItemAsync(REFRESH_TOKEN_KEY),
  ]);
  if (!accessToken || !refreshToken) {
    return null;
  }
  return { accessToken, refreshToken };
}

export async function clearTokens(
  adapter: SecureStoreAdapter = defaultAdapter
): Promise<void> {
  await Promise.all([
    adapter.deleteItemAsync(ACCESS_TOKEN_KEY),
    adapter.deleteItemAsync(REFRESH_TOKEN_KEY),
  ]);
}

