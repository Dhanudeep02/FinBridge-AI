import { useEffect, useRef, useState } from "react";
import { useAuth } from "../../context/AuthContext";
import type { SupportedLanguage } from "../../types/auth";

interface GoogleAccountsIdApi {
  initialize: (config: {
    client_id: string;
    callback: (response: { credential?: string }) => void;
  }) => void;
  renderButton: (
    parent: HTMLElement,
    options: {
      theme?: "outline" | "filled_blue";
      size?: "large" | "medium";
      text?: "signin_with" | "signup_with" | "continue_with";
      width?: number;
    }
  ) => void;
}

declare global {
  interface Window {
    google?: {
      accounts?: {
        id?: GoogleAccountsIdApi;
      };
    };
  }
}

interface GoogleSignInButtonProps {
  mode: "login" | "register";
  preferredLanguage?: SupportedLanguage;
  onSuccess: () => void;
  onError: (message: string) => void;
}

const GIS_SCRIPT_URL = "https://accounts.google.com/gsi/client";

export function GoogleSignInButton({
  mode,
  preferredLanguage = "en",
  onSuccess,
  onError,
}: GoogleSignInButtonProps) {
  const { loginWithGoogle } = useAuth();
  const googleButtonRef = useRef<HTMLDivElement | null>(null);
  const clientId = (import.meta.env.VITE_GOOGLE_CLIENT_ID as string | undefined)?.trim() || "";

  const [busy, setBusy] = useState(false);
  const [gsiReady, setGsiReady] = useState(false);
  const [setupNote, setSetupNote] = useState<string | null>(null);

  useEffect(() => {
    if (!clientId) return;
    let cancelled = false;

    const initGis = () => {
      const api = window.google?.accounts?.id;
      if (cancelled || !api || !googleButtonRef.current) return;

      api.initialize({
        client_id: clientId,
        callback: async (response) => {
          if (!response.credential) {
            onError("Google sign-in did not return an ID token.");
            return;
          }
          setBusy(true);
          try {
            await loginWithGoogle(response.credential, preferredLanguage);
            onSuccess();
          } catch (err) {
            onError(err instanceof Error ? err.message : "Google sign-in failed.");
          } finally {
            setBusy(false);
          }
        },
      });
      googleButtonRef.current.innerHTML = "";
      api.renderButton(googleButtonRef.current, {
        theme: "outline",
        size: "large",
        text: mode === "register" ? "continue_with" : "signin_with",
        width: 360,
      });
      setGsiReady(true);
    };

    if (window.google?.accounts?.id) {
      initGis();
      return () => {
        cancelled = true;
      };
    }

    const existingScript = document.querySelector<HTMLScriptElement>(
      `script[src="${GIS_SCRIPT_URL}"]`
    );
    if (existingScript) {
      existingScript.addEventListener("load", initGis, { once: true });
      return () => {
        cancelled = true;
      };
    }

    const script = document.createElement("script");
    script.src = GIS_SCRIPT_URL;
    script.async = true;
    script.defer = true;
    script.onload = initGis;
    script.onerror = () => {
      if (!cancelled) {
        setSetupNote("Unable to load Google Sign-In script cleanly. Check network/ad-blocker.");
      }
    };
    document.head.appendChild(script);

    return () => {
      cancelled = true;
    };
  }, [clientId, mode, preferredLanguage, loginWithGoogle, onSuccess, onError]);

  function handleFallbackClick() {
    if (!clientId) {
      setSetupNote(
        "Set VITE_GOOGLE_CLIENT_ID in web/.env and GOOGLE_CLIENT_ID in backend/.env to enable live Google Sign-In."
      );
      return;
    }
    setSetupNote("Google Sign-In is still initializing. Please try again in a moment.");
  }

  return (
    <div className="fb-auth-oauth-block">
      <div className="fb-auth-divider" aria-hidden="true">
        <span>or</span>
      </div>

      {clientId ? <div ref={googleButtonRef} className="fb-google-gis-host" /> : null}

      {!clientId || !gsiReady ? (
        <button
          type="button"
          className="fb-google-btn"
          disabled={busy}
          onClick={handleFallbackClick}
        >
          <svg
            aria-hidden="true"
            width="18"
            height="18"
            viewBox="0 0 24 24"
            className="fb-google-icon"
          >
            <path
              fill="#4285F4"
              d="M23.745 12.27c0-.7-.06-1.4-.19-2.07H12v4.51h6.6c-.29 1.52-1.14 2.82-2.4 3.68v3.05h3.88c2.27-2.09 3.665-5.17 3.665-9.17Z"
            />
            <path
              fill="#34A853"
              d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.88-3.05c-1.08.72-2.45 1.16-4.05 1.16-3.12 0-5.77-2.11-6.72-4.96H1.29v3.14C3.26 21.3 7.31 24 12 24Z"
            />
            <path
              fill="#FBBC05"
              d="M5.28 14.24c-.24-.72-.38-1.49-.38-2.24s.14-1.52.38-2.24V6.62H1.29C.47 8.24 0 10.06 0 12s.47 3.76 1.29 5.38l3.99-3.14Z"
            />
            <path
              fill="#EA4335"
              d="M12 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C17.95 1.19 15.24 0 12 0 7.31 0 3.26 2.7 1.29 6.62l3.99 3.14c.95-2.85 3.6-4.96 6.72-4.96Z"
            />
          </svg>
          <span>{busy ? "Signing in with Google..." : "Login with Google"}</span>
        </button>
      ) : null}

      {setupNote ? (
        <p className="fb-helper-text fb-oauth-note" role="status">
          {setupNote}
        </p>
      ) : null}
    </div>
  );
}
