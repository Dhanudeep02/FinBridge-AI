import { NavLink } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import { NavIcon } from "../common/Icons";

interface SidebarProps {
  open: boolean;
  onClose: () => void;
}

const NAV_ITEMS = [
  { to: "/", label: "Overview", icon: "dashboard" as const },
  { to: "/payments", label: "Digital Payments", icon: "payments" as const },
  { to: "/finance", label: "Financial Management", icon: "finance" as const },
  { to: "/expenses", label: "Expense Tracking", icon: "expenses" as const },
  { to: "/business", label: "Business Automation", icon: "business" as const },
  { to: "/inclusion", label: "Financial Inclusion", icon: "inclusion" as const },
  { to: "/ai-insights", label: "AI Insights", icon: "ai" as const },
  { to: "/transactions", label: "Transaction History", icon: "transactions" as const },
  { to: "/reports", label: "Reports", icon: "reports" as const },
  { to: "/profile", label: "User Profile", icon: "profile" as const },
  { to: "/settings", label: "Settings", icon: "settings" as const },
];

export function Sidebar({ open, onClose }: SidebarProps) {
  const { user } = useAuth();

  return (
    <aside
      className={`fb-sidebar ${open ? "fb-sidebar--open" : ""}`}
      aria-label="Sidebar navigation"
    >
      <div className="fb-sidebar-header">
        <span className="fb-brand">FinBridge AI</span>
        <span className="fb-sidebar-sub">Unified FinTech</span>
      </div>

      <nav className="fb-sidebar-nav">
        {NAV_ITEMS.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === "/"}
            onClick={onClose}
            className={({ isActive }) =>
              `fb-sidebar-link ${isActive ? "fb-sidebar-link--active" : ""}`
            }
          >
            <NavIcon name={item.icon} />
            <span>{item.label}</span>
          </NavLink>
        ))}

        {user?.platform_role === "admin" ? (
          <NavLink
            to="/admin"
            onClick={onClose}
            className={({ isActive }) =>
              `fb-sidebar-link ${isActive ? "fb-sidebar-link--active" : ""}`
            }
          >
            <NavIcon name="admin" />
            <span>Administration</span>
          </NavLink>
        ) : null}
      </nav>
    </aside>
  );
}

