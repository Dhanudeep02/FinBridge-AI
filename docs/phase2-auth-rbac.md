# Phase 2 — Authentication, User Management & RBAC

## Implemented Scope
- **Identity & Auth**: Argon2id password hashing (`pwdlib[argon2]`), short-lived HS256 JWT access tokens, rotating SHA-256 hashed refresh tokens with replay theft detection, `/api/v1/auth/{register,login,refresh,logout,me}`.
- **User Profiles & Language**: `/api/v1/users/{profile,language}` supporting `en`, `hi`, `te`.
- **Organizations & Dual-Context RBAC**:
  - `owner`, `manager`, `staff` organization roles with explicit permission resolution (`backend/app/modules/organizations/permissions.py`).
  - Strict cross-organization isolation (`get_org_context`, `require_org_permission`).
  - Email-bound staff/manager invitations (`/organizations/{org_id}/invitations`, `/organizations/invitations/mine`, `/organizations/invitations/accept`).
- **Administrator Governance**: `/api/v1/admin/{users,audit-logs,organizations/{org_id}/members}` restricted to `platform_role == "admin"` (never self-assignable via registration).
- **Web & Mobile**: Login, Registration, Profile/Workspace management, protected routes (`ProtectedRoute`), and `expo-secure-store` token persistence on mobile.

