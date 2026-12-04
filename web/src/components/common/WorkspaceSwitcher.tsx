import { useAuth } from "../../context/AuthContext";

export function WorkspaceSwitcher() {
  const { memberships, activeOrgId, setActiveOrgId } = useAuth();

  if (memberships.length === 0) {
    return (
      <span className="fb-workspace-pill" aria-label="Active workspace">
        Personal Account
      </span>
    );
  }

  return (
    <label className="fb-workspace-switcher">
      <span className="fb-sr-only">Active Workspace</span>
      <select
        aria-label="Active workspace"
        value={activeOrgId ?? ""}
        onChange={(e) => setActiveOrgId(e.target.value || null)}
      >
        <option value="">Personal Account</option>
        {memberships.map((m) => (
          <option key={m.organization_id} value={m.organization_id}>
            {m.organization_name} ({m.role})
          </option>
        ))}
      </select>
    </label>
  );
}

