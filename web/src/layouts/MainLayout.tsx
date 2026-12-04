import { useState, type ReactNode } from "react";
import { useAuth } from "../context/AuthContext";
import { useOnlineStatus } from "../hooks/useOnlineStatus";
import { Header } from "../components/layout/Header";
import { Sidebar } from "../components/layout/Sidebar";

interface MainLayoutProps {
  children: ReactNode;
}

export function MainLayout({ children }: MainLayoutProps) {
  const { isAuthenticated } = useAuth();
  const isOnline = useOnlineStatus();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  return (
    <div className={`fb-shell ${isAuthenticated ? "fb-shell--with-sidebar" : ""}`}>
      {isAuthenticated ? (
        <Sidebar open={sidebarOpen} onClose={() => setSidebarOpen(false)} />
      ) : null}
      <div className="fb-shell-content">
        <Header onToggleSidebar={() => setSidebarOpen((prev) => !prev)} />
        {!isOnline ? (
          <div className="fb-offline-banner" role="status">
            You appear to be offline. Live updates and new submissions will fail until connectivity returns.
          </div>
        ) : null}
        <main className="fb-main">{children}</main>
      </div>
    </div>
  );
}
