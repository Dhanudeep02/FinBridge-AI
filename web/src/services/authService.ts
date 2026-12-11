import { requestJson } from "./apiClient";
import type {
  AuditLogEntry,
  AuthTokenResponse,
  BusinessInvitation,
  CurrentUserResponse,
  Organization,
  OrganizationMember,
  SupportedLanguage,
  UserProfile,
} from "../types/auth";

export interface RegisterInput {
  full_name: string;
  email: string;
  password: string;
  phone?: string;
  preferred_language?: SupportedLanguage;
}

export interface LoginInput {
  email: string;
  password: string;
}

export const authService = {
  register(input: RegisterInput): Promise<AuthTokenResponse> {
    return requestJson<AuthTokenResponse>("/auth/register", { method: "POST", body: input });
  },

  login(input: LoginInput): Promise<AuthTokenResponse> {
    return requestJson<AuthTokenResponse>("/auth/login", { method: "POST", body: input });
  },

  loginWithGoogle(input: {
    id_token: string;
    preferred_language?: SupportedLanguage;
  }): Promise<AuthTokenResponse> {
    return requestJson<AuthTokenResponse>("/auth/google", { method: "POST", body: input });
  },

  refresh(refreshToken: string): Promise<AuthTokenResponse> {
    return requestJson<AuthTokenResponse>("/auth/refresh", {
      method: "POST",
      body: { refresh_token: refreshToken },
    });
  },

  logout(accessToken: string, refreshToken?: string | null): Promise<void> {
    return requestJson<void>("/auth/logout", {
      method: "POST",
      token: accessToken,
      body: refreshToken ? { refresh_token: refreshToken } : {},
    });
  },

  getMe(accessToken: string): Promise<CurrentUserResponse> {
    return requestJson<CurrentUserResponse>("/auth/me", { token: accessToken });
  },

  updateProfile(
    accessToken: string,
    payload: { full_name: string; phone: string | null }
  ): Promise<UserProfile> {
    return requestJson<UserProfile>("/users/profile", {
      method: "PUT",
      token: accessToken,
      body: payload,
    });
  },

  updateLanguage(accessToken: string, preferredLanguage: SupportedLanguage): Promise<UserProfile> {
    return requestJson<UserProfile>("/users/language", {
      method: "PUT",
      token: accessToken,
      body: { preferred_language: preferredLanguage },
    });
  },

  listOrganizations(accessToken: string): Promise<Organization[]> {
    return requestJson<Organization[]>("/organizations", { token: accessToken });
  },

  createOrganization(
    accessToken: string,
    payload: { name: string; business_type: string; currency: string }
  ): Promise<Organization> {
    return requestJson<Organization>("/organizations", {
      method: "POST",
      token: accessToken,
      body: payload,
    });
  },

  listMyInvitations(accessToken: string): Promise<BusinessInvitation[]> {
    return requestJson<BusinessInvitation[]>("/organizations/invitations/mine", {
      token: accessToken,
    });
  },

  acceptInvitation(
    accessToken: string,
    payload: { invitation_id?: string; invite_token?: string }
  ): Promise<Organization> {
    return requestJson<Organization>("/organizations/invitations/accept", {
      method: "POST",
      token: accessToken,
      body: payload,
    });
  },

  inviteStaff(
    accessToken: string,
    orgId: string,
    payload: { email: string; role: "manager" | "staff" }
  ): Promise<BusinessInvitation> {
    return requestJson<BusinessInvitation>(`/organizations/${orgId}/invitations`, {
      method: "POST",
      token: accessToken,
      body: payload,
    });
  },

  listOrgMembers(accessToken: string, orgId: string): Promise<OrganizationMember[]> {
    return requestJson<OrganizationMember[]>(`/organizations/${orgId}/members`, {
      token: accessToken,
    });
  },

  updateMemberRole(
    accessToken: string,
    orgId: string,
    memberId: string,
    role: "manager" | "staff"
  ): Promise<OrganizationMember> {
    return requestJson<OrganizationMember>(`/organizations/${orgId}/members/${memberId}`, {
      method: "PUT",
      token: accessToken,
      body: { role },
    });
  },

  removeMember(accessToken: string, orgId: string, memberId: string): Promise<void> {
    return requestJson<void>(`/organizations/${orgId}/members/${memberId}`, {
      method: "DELETE",
      token: accessToken,
    });
  },

  adminListUsers(accessToken: string): Promise<UserProfile[]> {
    return requestJson<UserProfile[]>("/admin/users", { token: accessToken });
  },

  adminUpdateUserStatus(
    accessToken: string,
    userId: string,
    isActive: boolean
  ): Promise<UserProfile> {
    return requestJson<UserProfile>(`/admin/users/${userId}/status`, {
      method: "PATCH",
      token: accessToken,
      body: { is_active: isActive },
    });
  },

  adminListAuditLogs(accessToken: string): Promise<AuditLogEntry[]> {
    return requestJson<AuditLogEntry[]>("/admin/audit-logs", { token: accessToken });
  },
};

