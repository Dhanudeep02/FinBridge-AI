import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Card } from "../components/common/Card";
import { StatusBadge } from "../components/common/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { authService } from "../services/authService";
import type {
  BusinessInvitation,
  Organization,
  OrganizationMember,
  SupportedLanguage,
} from "../types/auth";

export function ProfilePage() {
  const { user, accessToken, refreshProfile } = useAuth();

  const [fullName, setFullName] = useState(user?.full_name ?? "");
  const [phone, setPhone] = useState(user?.phone ?? "");
  const [language, setLanguage] = useState<SupportedLanguage>(
    (user?.preferred_language as SupportedLanguage) ?? "en"
  );
  const [profileNotice, setProfileNotice] = useState<string | null>(null);
  const [profileError, setProfileError] = useState<string | null>(null);

  const [orgs, setOrgs] = useState<Organization[]>([]);
  const [myInvites, setMyInvites] = useState<BusinessInvitation[]>([]);
  const [orgName, setOrgName] = useState("");
  const [businessType, setBusinessType] = useState("retail");
  const [orgError, setOrgError] = useState<string | null>(null);

  const [selectedOrgId, setSelectedOrgId] = useState<string | null>(null);
  const [members, setMembers] = useState<OrganizationMember[]>([]);
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteRole, setInviteRole] = useState<"manager" | "staff">("staff");
  const [createdInviteToken, setCreatedInviteToken] = useState<string | null>(null);
  const [copiedToken, setCopiedToken] = useState(false);
  const [teamError, setTeamError] = useState<string | null>(null);

  useEffect(() => {
    if (user) {
      setFullName(user.full_name);
      setPhone(user.phone ?? "");
      setLanguage((user.preferred_language as SupportedLanguage) ?? "en");
    }
  }, [user]);

  const loadWorkspaceData = useCallback(async () => {
    if (!accessToken) return;
    try {
      const [orgList, inviteList] = await Promise.all([
        authService.listOrganizations(accessToken),
        authService.listMyInvitations(accessToken),
      ]);
      setOrgs(orgList);
      setMyInvites(inviteList);
      if (orgList.length > 0 && !selectedOrgId) {
        setSelectedOrgId(orgList[0].id);
      }
    } catch {
      // Handled gracefully in UI
    }
  }, [accessToken, selectedOrgId]);

  useEffect(() => {
    void loadWorkspaceData();
  }, [loadWorkspaceData]);

  const selectedOrg = orgs.find((o) => o.id === selectedOrgId) ?? null;

  const loadMembers = useCallback(async () => {
    if (!accessToken || !selectedOrg) {
      setMembers([]);
      return;
    }
    if (!selectedOrg.caller_permissions.includes("members:read")) {
      setMembers([]);
      return;
    }
    try {
      const list = await authService.listOrgMembers(accessToken, selectedOrg.id);
      setMembers(list);
    } catch {
      setMembers([]);
    }
  }, [accessToken, selectedOrg]);

  useEffect(() => {
    void loadMembers();
  }, [loadMembers]);

  async function handleProfileSave(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!accessToken) return;
    setProfileNotice(null);
    setProfileError(null);
    try {
      await authService.updateProfile(accessToken, {
        full_name: fullName,
        phone: phone.trim() || null,
      });
      await authService.updateLanguage(accessToken, language);
      await refreshProfile();
      setProfileNotice("Profile and language preferences saved.");
    } catch (err) {
      setProfileError(err instanceof Error ? err.message : "Could not update profile");
    }
  }

  async function handleCreateOrg(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!accessToken) return;
    setOrgError(null);
    try {
      const created = await authService.createOrganization(accessToken, {
        name: orgName,
        business_type: businessType,
        currency: "INR",
      });
      setOrgName("");
      setSelectedOrgId(created.id);
      await Promise.all([loadWorkspaceData(), refreshProfile()]);
    } catch (err) {
      setOrgError(err instanceof Error ? err.message : "Failed to create organization");
    }
  }

  async function handleAcceptInvite(invitationId: string) {
    if (!accessToken) return;
    setOrgError(null);
    try {
      const joined = await authService.acceptInvitation(accessToken, { invitation_id: invitationId });
      setSelectedOrgId(joined.id);
      await Promise.all([loadWorkspaceData(), refreshProfile()]);
    } catch (err) {
      setOrgError(err instanceof Error ? err.message : "Could not accept invitation");
    }
  }

  async function handleInviteStaff(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!accessToken || !selectedOrg) return;
    setTeamError(null);
    setCreatedInviteToken(null);
    setCopiedToken(false);
    try {
      const inv = await authService.inviteStaff(accessToken, selectedOrg.id, {
        email: inviteEmail,
        role: inviteRole,
      });
      setInviteEmail("");
      setCreatedInviteToken(inv.invite_token ?? null);
    } catch (err) {
      setTeamError(err instanceof Error ? err.message : "Invitation failed");
    }
  }

  async function handleRoleChange(memberId: string, role: "manager" | "staff") {
    if (!accessToken || !selectedOrg) return;
    setTeamError(null);
    try {
      await authService.updateMemberRole(accessToken, selectedOrg.id, memberId, role);
      await loadMembers();
    } catch (err) {
      setTeamError(err instanceof Error ? err.message : "Failed to update role");
    }
  }

  return (
    <div className="fb-grid">
      <Card
        title="My Profile & Preferences"
        subtitle={user ? `Role: ${user.platform_role.toUpperCase()} • ${user.email}` : undefined}
      >
        <form onSubmit={(e) => void handleProfileSave(e)} className="fb-form">
          <label className="fb-field">
            <span>Full Name</span>
            <input
              type="text"
              required
              minLength={2}
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
            />
          </label>

          <label className="fb-field">
            <span>Phone</span>
            <input
              type="tel"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              placeholder="+919876543210"
            />
          </label>

          <label className="fb-field">
            <span>Preferred Language</span>
            <select
              value={language}
              onChange={(e) => setLanguage(e.target.value as SupportedLanguage)}
            >
              <option value="en">English</option>
              <option value="hi">Hindi</option>
              <option value="te">Telugu</option>
            </select>
          </label>

          {profileNotice ? <p className="fb-success-text">{profileNotice}</p> : null}
          {profileError ? <p className="fb-error-text">{profileError}</p> : null}

          <button type="submit" className="fb-button">
            Save Profile
          </button>
        </form>
      </Card>

      <Card
        title="Organizations & Staff Access"
        subtitle="Create a business or accept a staff/manager invitation"
      >
        {myInvites.length > 0 ? (
          <div className="fb-section-block">
            <h3 className="fb-subheading">Pending Invitations</h3>
            <ul className="fb-module-list">
              {myInvites.map((inv) => (
                <li key={inv.id} className="fb-module-item fb-row-between fb-row-wrap">
                  <div className="fb-stack-xs">
                    <strong>{inv.organization_name ?? "Organization"}</strong>
                    <span>Role: {inv.role}</span>
                  </div>
                  <button
                    type="button"
                    className="fb-button"
                    onClick={() => void handleAcceptInvite(inv.id)}
                  >
                    Accept
                  </button>
                </li>
              ))}
            </ul>
          </div>
        ) : null}

        <form onSubmit={(e) => void handleCreateOrg(e)} className="fb-form">
          <label className="fb-field">
            <span>New Organization Name</span>
            <input
              type="text"
              required
              minLength={2}
              value={orgName}
              onChange={(e) => setOrgName(e.target.value)}
              placeholder="Sri Lakshmi Traders"
            />
          </label>
          <label className="fb-field">
            <span>Business Type</span>
            <input
              type="text"
              required
              minLength={2}
              value={businessType}
              onChange={(e) => setBusinessType(e.target.value)}
            />
          </label>
          {orgError ? <p className="fb-error-text">{orgError}</p> : null}
          <button type="submit" className="fb-button">
            Create Organization
          </button>
        </form>

        {orgs.length > 0 ? (
          <div className="fb-section-block">
            <h3 className="fb-subheading">My Organizations</h3>
            <ul className="fb-module-list">
              {orgs.map((org) => (
                <li key={org.id} className="fb-module-item fb-row-between fb-row-wrap">
                  <div className="fb-stack-xs">
                    <strong>{org.name}</strong>
                    <span>
                      {org.business_type} • {org.currency}
                    </span>
                  </div>
                  <div className="fb-row-gap">
                    <StatusBadge tone="neutral" label={org.caller_role ?? "member"} />
                    <button
                      type="button"
                      className="fb-button fb-button--secondary"
                      onClick={() => setSelectedOrgId(org.id)}
                    >
                      Manage
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          </div>
        ) : null}
      </Card>

      {selectedOrg ? (
        <Card
          title={`Workspace: ${selectedOrg.name}`}
          subtitle={`Your role: ${selectedOrg.caller_role} • Permissions: ${selectedOrg.caller_permissions.join(", ")}`}
        >
          {selectedOrg.caller_permissions.includes("members:invite") ? (
            <form onSubmit={(e) => void handleInviteStaff(e)} className="fb-form">
              <label className="fb-field">
                <span>Invite Staff / Manager Email</span>
                <input
                  type="email"
                  required
                  value={inviteEmail}
                  onChange={(e) => setInviteEmail(e.target.value)}
                  placeholder="staff@example.com"
                />
              </label>
              <label className="fb-field">
                <span>Role</span>
                <select
                  value={inviteRole}
                  onChange={(e) => setInviteRole(e.target.value as "manager" | "staff")}
                >
                  <option value="staff">Business Staff</option>
                  <option value="manager">Business Manager</option>
                </select>
              </label>
              <button type="submit" className="fb-button">
                Send Invitation
              </button>
            </form>
          ) : null}

          {createdInviteToken ? (
            <div className="fb-invite-token-box">
              <div className="fb-row-between fb-row-wrap">
                <span className="fb-success-text">Invitation created. Dev invite token:</span>
                <button
                  type="button"
                  className="fb-button fb-button--secondary"
                  onClick={() => {
                    void navigator.clipboard?.writeText(createdInviteToken);
                    setCopiedToken(true);
                  }}
                >
                  {copiedToken ? "Copied!" : "Copy Token"}
                </button>
              </div>
              <code className="fb-break-all">{createdInviteToken}</code>
            </div>
          ) : null}
          {teamError ? <p className="fb-error-text">{teamError}</p> : null}

          {members.length > 0 ? (
            <ul className="fb-module-list fb-section-block">
              {members.map((member) => (
                <li key={member.id} className="fb-module-item fb-row-between fb-row-wrap">
                  <div className="fb-stack-xs">
                    <strong>{member.full_name}</strong>
                    <span>
                      {member.email} • Role: {member.role}
                    </span>
                  </div>
                  {selectedOrg.caller_permissions.includes("members:update") &&
                  member.role !== "owner" ? (
                    <div className="fb-row-gap">
                      <button
                        type="button"
                        className="fb-button fb-button--secondary"
                        onClick={() =>
                          void handleRoleChange(
                            member.id,
                            member.role === "staff" ? "manager" : "staff"
                          )
                        }
                      >
                        Switch to {member.role === "staff" ? "Manager" : "Staff"}
                      </button>
                    </div>
                  ) : null}
                </li>
              ))}
            </ul>
          ) : null}
        </Card>
      ) : null}
    </div>
  );
}

