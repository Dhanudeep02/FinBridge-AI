import { useState, type FormEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { GoogleSignInButton } from "../components/auth/GoogleSignInButton";
import { Card } from "../components/common/Card";
import { useAuth } from "../context/AuthContext";

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const redirectTo =
    (location.state as { from?: string } | null)?.from && (location.state as { from?: string }).from !== "/login"
      ? (location.state as { from: string }).from
      : "/profile";

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login({ email, password });
      navigate(redirectTo, { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="fb-auth-container">
      <Card title="Sign in to FinBridge AI" subtitle="Access your personal and organization workspaces">
        <form onSubmit={(e) => void handleSubmit(e)} className="fb-form">
          <label className="fb-field">
            <span>Email</span>
            <input
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
            />
          </label>

          <label className="fb-field">
            <span>Password</span>
            <input
              type="password"
              required
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter your password"
            />
          </label>

          {error ? (
            <p className="fb-error-text" role="alert">
              {error}
            </p>
          ) : null}

          <button type="submit" className="fb-button" disabled={submitting}>
            {submitting ? "Signing in..." : "Login"}
          </button>
        </form>

        <GoogleSignInButton
          mode="login"
          onSuccess={() => navigate(redirectTo, { replace: true })}
          onError={setError}
        />

        <p className="fb-helper-text">
          New to FinBridge AI? <Link to="/register">Create an account</Link>
        </p>
      </Card>
    </div>
  );
}

