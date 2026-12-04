import { useCallback, useEffect, useState } from "react";
import { Card } from "../components/common/Card";
import { StatusBadge } from "../components/common/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { authService } from "../services/authService";
import type { AuditLogEntry, UserProfile } from "../types/auth";

export function AdminPage() {
  const { accessToken, user: currentUser } = useAuth();
  const [users, setUsers] = useState<UserProfile[]>([]);
  const [logs, setLogs] = useState<AuditLogEntry[]>([]);
  const [error, setError] = useState<string | null>(null);

  const loadAdminData = useCallback(async () => {
    if (!accessToken) return;
    setError(null);
    try {
      const [userList, auditLogs] = await Promise.all([
        authService.adminListUsers(accessToken),
        authService.adminListAuditLogs(accessToken),
      ]);
      setUsers(userList);
      setLogs(auditLogs);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load administrator data");
    }
  }, [accessToken]);

  useEffect(() => {
    void loadAdminData();
  }, [loadAdminData]);

  async function toggleUserActive(target: UserProfile) {
    if (!accessToken) return;
    try {
      await authService.adminUpdateUserStatus(accessToken, target.id, !target.is_active);
      await loadAdminData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Status update failed");
    }
  }

  return (
    <div className="fb-grid">
      <Card title="User Governance" subtitle="Administrator user status management">
        {error ? <p className="fb-error-text">{error}</p> : null}
        <ul className="fb-module-list">
          {users.map((u) => (
            <li key={u.id} className="fb-module-item fb-row-between">
              <div>
                <strong>{u.full_name}</strong>
                <span>
                  {u.email} • {u.platform_role}
                </span>
              </div>
              <div className="fb-row-gap">
                <StatusBadge
                  tone={u.is_active ? "success" : "error"}
                  label={u.is_active ? "Active" : "Disabled"}
                />
                {u.id !== currentUser?.id ? (
                  <button
                    type="button"
                    className="fb-button fb-button--secondary"
                    onClick={() => void toggleUserActive(u)}
                  >
                    {u.is_active ? "Deactivate" : "Activate"}
                  </button>
                ) : null}
              </div>
            </li>
          ))}
        </ul>
      </Card>

      <Card title="Recent Security Audit Logs" subtitle="Latest authentication and RBAC actions">
        <ul className="fb-module-list">
          {logs.map((entry) => (
            <li key={entry.id} className="fb-module-item">
              <strong>{entry.action}</strong>
              <span>
                {entry.entity_type} • {new Date(entry.created_at).toLocaleString()}
              </span>
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}

