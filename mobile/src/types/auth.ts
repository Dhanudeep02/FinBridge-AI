export type SupportedLanguage = "en" | "hi" | "te";

export interface UserProfile {
  id: string;
  full_name: string;
  email: string;
  phone: string | null;
  preferred_language: SupportedLanguage | string;
  platform_role: string;
  is_active: boolean;
  created_at: string;
}

export interface MembershipSummary {
  organization_id: string;
  organization_name: string;
  role: string;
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
  caller_role: string | null;
  caller_permissions: string[];
}

export interface BusinessInvitation {
  id: string;
  organization_id: string;
  organization_name: string | null;
  invited_email: string;
  role: string;
  status: string;
}

