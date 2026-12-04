import { getApiBaseUrl } from "./healthService";
import type {
  AuthTokenResponse,
  BusinessInvitation,
  CurrentUserResponse,
  Organization,
  SupportedLanguage,
  UserProfile,
} from "../types/auth";

export class MobileApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

interface RequestOptions {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  token?: string | null;
  baseUrl?: string;
  fetchImpl?: typeof fetch;
}

export async function mobileRequestJson<T>(
  path: string,
  options: RequestOptions = {}
): Promise<T> {
  const fetchFn = options.fetchImpl ?? fetch;
  const headers: Record<string, string> = {
    Accept: "application/json",
  };
  if (options.body !== undefined) {
    headers["Content-Type"] = "application/json";
  }
  if (options.token) {
    headers.Authorization = `Bearer ${options.token}`;
  }

  const response = await fetchFn(`${getApiBaseUrl(options.baseUrl)}${path}`, {
    method: options.method ?? "GET",
    headers,
    body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
  });

  if (!response.ok) {
    let message = `Request failed with HTTP ${response.status}`;
    try {
      const errBody = (await response.json()) as { detail?: string | { msg?: string }[] };
      if (typeof errBody.detail === "string") {
        message = errBody.detail;
      } else if (Array.isArray(errBody.detail) && errBody.detail[0]?.msg) {
        message = errBody.detail[0].msg;
      }
    } catch {
      // Keep fallback status message
    }
    throw new MobileApiError(response.status, message);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export const mobileAuthService = {
  register(
    payload: {
      full_name: string;
      email: string;
      password: string;
      phone?: string;
      preferred_language?: SupportedLanguage;
    },
    fetchImpl?: typeof fetch,
    baseUrl?: string
  ): Promise<AuthTokenResponse> {
    return mobileRequestJson<AuthTokenResponse>("/auth/register", {
      method: "POST",
      body: payload,
      fetchImpl,
      baseUrl,
    });
  },

  login(
    payload: { email: string; password: string },
    fetchImpl?: typeof fetch,
    baseUrl?: string
  ): Promise<AuthTokenResponse> {
    return mobileRequestJson<AuthTokenResponse>("/auth/login", {
      method: "POST",
      body: payload,
      fetchImpl,
      baseUrl,
    });
  },

  refresh(refreshToken: string): Promise<AuthTokenResponse> {
    return mobileRequestJson<AuthTokenResponse>("/auth/refresh", {
      method: "POST",
      body: { refresh_token: refreshToken },
    });
  },

  logout(accessToken: string, refreshToken?: string | null): Promise<void> {
    return mobileRequestJson<void>("/auth/logout", {
      method: "POST",
      token: accessToken,
      body: refreshToken ? { refresh_token: refreshToken } : {},
    });
  },

  getMe(accessToken: string): Promise<CurrentUserResponse> {
    return mobileRequestJson<CurrentUserResponse>("/auth/me", { token: accessToken });
  },

  updateProfile(
    accessToken: string,
    payload: { full_name: string; phone: string | null }
  ): Promise<UserProfile> {
    return mobileRequestJson<UserProfile>("/users/profile", {
      method: "PUT",
      token: accessToken,
      body: payload,
    });
  },

  updateLanguage(accessToken: string, preferred_language: SupportedLanguage): Promise<UserProfile> {
    return mobileRequestJson<UserProfile>("/users/language", {
      method: "PUT",
      token: accessToken,
      body: { preferred_language },
    });
  },

  listOrganizations(accessToken: string): Promise<Organization[]> {
    return mobileRequestJson<Organization[]>("/organizations", { token: accessToken });
  },

  createOrganization(
    accessToken: string,
    payload: { name: string; business_type: string; currency: string }
  ): Promise<Organization> {
    return mobileRequestJson<Organization>("/organizations", {
      method: "POST",
      token: accessToken,
      body: payload,
    });
  },

  listMyInvitations(accessToken: string): Promise<BusinessInvitation[]> {
    return mobileRequestJson<BusinessInvitation[]>("/organizations/invitations/mine", {
      token: accessToken,
    });
  },

  acceptInvitation(accessToken: string, invitationId: string): Promise<Organization> {
    return mobileRequestJson<Organization>("/organizations/invitations/accept", {
      method: "POST",
      token: accessToken,
      body: { invitation_id: invitationId },
    });
  },
};

