import type { ReactNode } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import { Card } from "../common/Card";

interface ProtectedRouteProps {
  children: ReactNode;
  requiredPlatformRole?: "admin";
}

export function ProtectedRoute({ children, requiredPlatformRole }: ProtectedRouteProps) {
  const { isAuthenticated, loading, user } = useAuth();
  const location = useLocation();

  if (loading && !isAuthenticated) {
    return (
      <Card title="Checking session">
        <p>Validating authentication status...</p>
      </Card>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }

  if (requiredPlatformRole && user?.platform_role !== requiredPlatformRole) {
    return (
      <Card title="Access Denied" subtitle="Insufficient permissions">
        <p className="fb-error-text">Administrator role is required to view this page.</p>
      </Card>
    );
  }

  return <>{children}</>;
}

