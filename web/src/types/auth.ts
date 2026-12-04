export type SupportedLanguage = "en" | "hi" | "te";
export type PlatformRole = "user" | "admin";
export type OrgRole = "owner" | "manager" | "staff";

export interface UserProfile {
  id: string;
  full_name: string;
  email: string;
  phone: string | null;
  preferred_language: SupportedLanguage | string;
  platform_role: PlatformRole | string;
  is_active: boolean;
  created_at: string;
}

export interface MembershipSummary {
  organization_id: string;
  organization_name: string;
  role: OrgRole | string;
  permissions: string[];
}

export interface AuthTokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: UserProfile;
}

export interface CurrentUserResponse {
  user: UserProfile;
  memberships: MembershipSummary[];
}

export interface Organization {
  id: string;
  name: string;
  owner_id: string;
  business_type: string;
  currency: string;
  is_active: boolean;
  created_at: string;
  caller_role: OrgRole | string | null;
  caller_permissions: string[];
}

export interface OrganizationMember {
  id: string;
  user_id: string;
  organization_id: string;
  full_name: string;
  email: string;
  role: OrgRole | string;
  permissions: string[];
  is_active: boolean;
  created_at: string;
}

export interface BusinessInvitation {
  id: string;
  organization_id: string;
  organization_name: string | null;
  invited_email: string;
  role: string;
  status: string;
  expires_at: string;
  created_at: string;
  invite_token?: string | null;
}

export interface AuditLogEntry {
  id: string;
  actor_user_id: string | null;
  organization_id: string | null;
  action: string;
  entity_type: string;
  entity_id: string | null;
  created_at: string;
}

