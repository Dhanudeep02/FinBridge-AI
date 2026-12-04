import { useEffect, useState, type FormEvent } from "react";
import { Card } from "../components/common/Card";
import { StatusBadge } from "../components/common/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { useRealtime } from "../context/RealtimeContext";
import { useOnlineStatus } from "../hooks/useOnlineStatus";
import { getApiBaseUrl } from "../services/apiClient";
import { authService } from "../services/authService";
import type { SupportedLanguage } from "../types/auth";

export function SettingsPage() {
  const { user, accessToken, refreshProfile, logout } = useAuth();
  const { status: wsStatus } = useRealtime();
  const isOnline = useOnlineStatus();

  const [language, setLanguage] = useState<SupportedLanguage>(
    (user?.preferred_language as SupportedLanguage) ?? "en"
  );
  const [highContrast, setHighContrast] = useState<boolean>(
    () => document.documentElement.dataset.contrast === "high"
  );
  const [largeText, setLargeText] = useState<boolean>(
    () => document.documentElement.dataset.textScale === "large"
  );
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (user?.preferred_language) {
      setLanguage(user.preferred_language as SupportedLanguage);
    }
  }, [user]);

  function applyAccessibility(nextContrast: boolean, nextLarge: boolean) {
    document.documentElement.dataset.contrast = nextContrast ? "high" : "normal";
    document.documentElement.dataset.textScale = nextLarge ? "large" : "normal";
  }

  async function handleSaveSettings(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!accessToken) return;
    setNotice(null);
    setError(null);
    try {
      await authService.updateLanguage(accessToken, language);
      applyAccessibility(highContrast, largeText);
      await refreshProfile();
      setNotice("Preferences saved.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save settings");
    }
  }

  return (
    <div className="fb-stack">
      <h1 className="fb-page-title">Settings &amp; Accessibility</h1>

      <div className="fb-grid">
        <Card title="Language & Display Preferences" subtitle="Configure accessibility and localization">
          <form onSubmit={(e) => void handleSaveSettings(e)} className="fb-form">
            <label className="fb-field">
              <span>Preferred Language</span>
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value as SupportedLanguage)}
              >
                <option value="en">English</option>
                <option value="hi">Hindi (हिन्दी)</option>
                <option value="te">Telugu (తెలుగు)</option>
              </select>
            </label>

            <label className="fb-checkbox-row">
              <input
                type="checkbox"
                checked={highContrast}
                onChange={(e) => {
                  setHighContrast(e.target.checked);
                  applyAccessibility(e.target.checked, largeText);
                }}
              />
              <span>High-Contrast Mode</span>
            </label>

            <label className="fb-checkbox-row">
              <input
                type="checkbox"
                checked={largeText}
                onChange={(e) => {
                  setLargeText(e.target.checked);
                  applyAccessibility(highContrast, e.target.checked);
                }}
              />
              <span>Larger Readable Typography</span>
            </label>

            {notice ? <p className="fb-success-text">{notice}</p> : null}
            {error ? <p className="fb-error-text">{error}</p> : null}

            <button type="submit" className="fb-button">
              Save Preferences
            </button>
          </form>
        </Card>

        <Card title="Connectivity & Session Diagnostics" subtitle="Shared backend & real-time WebSocket status">
          <dl className="fb-meta-list">
            <div>
              <dt>Network</dt>
              <dd>
                <StatusBadge tone={isOnline ? "success" : "error"} label={isOnline ? "Online" : "Offline"} />
              </dd>
            </div>
            <div>
              <dt>WebSocket</dt>
              <dd>
                <StatusBadge
                  tone={wsStatus === "connected" ? "success" : "warning"}
                  label={wsStatus}
                />
              </dd>
            </div>
            <div>
              <dt>API Base URL</dt>
              <dd>{getApiBaseUrl()}</dd>
            </div>
            <div>
              <dt>Account Role</dt>
              <dd>{user?.platform_role.toUpperCase()}</dd>
            </div>
          </dl>

          <div className="fb-section-block">
            <button
              type="button"
              className="fb-button fb-button--secondary"
              onClick={() => void logout()}
            >
              Sign Out of This Session
            </button>
          </div>
        </Card>
      </div>
    </div>
  );
}

