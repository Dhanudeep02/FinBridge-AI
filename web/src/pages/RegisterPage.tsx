import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { GoogleSignInButton } from "../components/auth/GoogleSignInButton";
import { Card } from "../components/common/Card";
import { useAuth } from "../context/AuthContext";
import type { SupportedLanguage } from "../types/auth";

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [preferredLanguage, setPreferredLanguage] = useState<SupportedLanguage>("en");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await register({
        full_name: fullName,
        email,
        password,
        phone: phone.trim() || undefined,
        preferred_language: preferredLanguage,
      });
      navigate("/profile", { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="fb-auth-container">
      <Card title="Create your FinBridge AI account" subtitle="Use at least 8 characters with letters and numbers">
        <form onSubmit={(e) => void handleSubmit(e)} className="fb-form">
          <label className="fb-field">
            <span>Full Name</span>
            <input
              type="text"
              required
              minLength={2}
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Asha Devi"
            />
          </label>

          <label className="fb-field">
            <span>Email</span>
            <input
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="asha@example.com"
            />
          </label>

          <label className="fb-field">
            <span>Phone (Optional)</span>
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
              value={preferredLanguage}
              onChange={(e) => setPreferredLanguage(e.target.value as SupportedLanguage)}
            >
              <option value="en">English</option>
              <option value="hi">Hindi</option>
              <option value="te">Telugu</option>
            </select>
          </label>

          <label className="fb-field">
            <span>Password</span>
            <input
              type="password"
              required
              minLength={8}
              autoComplete="new-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Minimum 8 chars (letters + digits)"
            />
          </label>

          {error ? (
            <p className="fb-error-text" role="alert">
              {error}
            </p>
          ) : null}

          <button type="submit" className="fb-button" disabled={submitting}>
            {submitting ? "Creating account..." : "Register"}
          </button>
        </form>

        <GoogleSignInButton
          mode="register"
          preferredLanguage={preferredLanguage}
          onSuccess={() => navigate("/profile", { replace: true })}
          onError={setError}
        />

        <p className="fb-helper-text">
          Already registered? <Link to="/login">Sign in</Link>
        </p>
      </Card>
    </div>
  );
}

