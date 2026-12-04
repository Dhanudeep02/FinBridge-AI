import { Link } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import { useRealtime } from "../../context/RealtimeContext";
import { useOnlineStatus } from "../../hooks/useOnlineStatus";
import { NavIcon } from "../common/Icons";
import { StatusBadge } from "../common/StatusBadge";
import { WorkspaceSwitcher } from "../common/WorkspaceSwitcher";

interface HeaderProps {
  onToggleSidebar?: () => void;
}

export function Header({ onToggleSidebar }: HeaderProps) {
  const { isAuthenticated, user, logout } = useAuth();
  const { status: wsStatus } = useRealtime();
  const isOnline = useOnlineStatus();

  const wsTone =
    wsStatus === "connected"
      ? "success"
      : wsStatus === "reconnecting" || wsStatus === "connecting"
        ? "warning"
        : "neutral";

  const wsLabel =
    wsStatus === "connected"
      ? "Live WS"
      : wsStatus === "reconnecting"
        ? "Reconnecting..."
        : wsStatus === "connecting"
          ? "Connecting..."
          : "WS Offline";

  return (
    <header className="fb-header">
      <div className="fb-header-inner">
        <div className="fb-header-left">
          {isAuthenticated && onToggleSidebar ? (
            <button
              type="button"
              className="fb-menu-btn"
              aria-label="Toggle navigation sidebar"
              onClick={onToggleSidebar}
            >
              <NavIcon name="menu" />
            </button>
          ) : null}
          <Link to="/" className="fb-brand-link">
            <span className="fb-brand">FinBridge AI</span>
          </Link>
          <span className="fb-tagline">Integrated FinTech Ecosystem</span>
        </div>

        <nav className="fb-nav" aria-label="Main navigation">
          {!isOnline ? <StatusBadge tone="error" label="Offline" /> : null}
          {isAuthenticated ? (
            <>
              <WorkspaceSwitcher />
              <StatusBadge tone={wsTone} label={wsLabel} />
              <StatusBadge tone="success" label={user?.full_name ?? "Signed In"} />
              <button
                type="button"
                className="fb-button fb-button--secondary"
                onClick={() => void logout()}
              >
                Logout
              </button>
            </>
          ) : (
            <>
              <Link to="/" className="fb-nav-link">
                Overview
              </Link>
              <Link to="/login" className="fb-nav-link">
                Login
              </Link>
              <Link to="/register" className="fb-nav-link">
                Register
              </Link>
            </>
          )}
        </nav>
      </div>
    </header>
  );
}
