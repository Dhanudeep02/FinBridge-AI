import type { HealthStatus } from "../types/health";

const DEFAULT_BACKEND_PORT = 8081;
const DEFAULT_LAN_API_BASE_URL = `http://192.168.1.32:${DEFAULT_BACKEND_PORT}/api/v1`;

export interface ApiUrlRuntimeHints {
  platformOs?: string;
  hostUri?: string | null;
}

function detectRuntimeHints(): ApiUrlRuntimeHints {
  let platformOs: string | undefined;
  let hostUri: string | null | undefined;

  try {
    const req = (globalThis as { require?: (id: string) => unknown }).require;
    if (req) {
      const rn = req("react-native") as { Platform?: { OS?: string } };
      platformOs = rn?.Platform?.OS;
      const constants = req("expo-constants") as {
        default?: { expoConfig?: { hostUri?: string } };
        expoConfig?: { hostUri?: string };
      };
      hostUri = constants?.default?.expoConfig?.hostUri ?? constants?.expoConfig?.hostUri;
    }
  } catch {
    platformOs = typeof window !== "undefined" ? "web" : undefined;
  }

  return { platformOs, hostUri };
}

export function getApiBaseUrl(configuredUrl?: string, runtimeHints?: ApiUrlRuntimeHints): string {
  const candidate = configuredUrl ?? process.env.EXPO_PUBLIC_API_BASE_URL;
  if (candidate && candidate.trim().length > 0) {
    return candidate.trim();
  }

  const hints = runtimeHints ?? detectRuntimeHints();
  const host = hints.hostUri ? hints.hostUri.split(":")[0]?.trim() : "";
  if (host && host !== "localhost" && host !== "127.0.0.1") {
    return `http://${host}:${DEFAULT_BACKEND_PORT}/api/v1`;
  }
  return DEFAULT_LAN_API_BASE_URL;
}

export async function fetchBackendHealth(
  fetchImpl: typeof fetch = fetch,
  baseUrl?: string
): Promise<HealthStatus> {
  const url = `${getApiBaseUrl(baseUrl)}/health`;
  const response = await fetchImpl(url, {
    headers: { Accept: "application/json" },
  });

  if (!response.ok) {
    throw new Error(`Health check failed with HTTP ${response.status}`);
  }

  return (await response.json()) as HealthStatus;
}
