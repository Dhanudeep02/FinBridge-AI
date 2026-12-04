import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { mobileAuthService } from "../services/authService";
import { clearTokens, loadTokens, saveTokens } from "../services/tokenStorage";
import type {
  AuthTokenResponse,
  MembershipSummary,
  SupportedLanguage,
  UserProfile,
} from "../types/auth";

interface MobileAuthContextValue {
  user: UserProfile | null;
  memberships: MembershipSummary[];
  accessToken: string | null;
  loading: boolean;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: {
    full_name: string;
    email: string;
    password: string;
    phone?: string;
    preferred_language?: SupportedLanguage;
  }) => Promise<void>;
  logout: () => Promise<void>;
  refreshProfile: () => Promise<void>;
}

const MobileAuthContext = createContext<MobileAuthContextValue | null>(null);

export function MobileAuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [memberships, setMemberships] = useState<MembershipSummary[]>([]);
  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [refreshToken, setRefreshToken] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  const applyTokens = useCallback(async (tokens: AuthTokenResponse | null) => {
    if (!tokens) {
      await clearTokens();
      setAccessToken(null);
      setRefreshToken(null);
      setUser(null);
      setMemberships([]);
      return;
    }
    await saveTokens({ accessToken: tokens.access_token, refreshToken: tokens.refresh_token });
    setAccessToken(tokens.access_token);
    setRefreshToken(tokens.refresh_token);
    setUser(tokens.user);
  }, []);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const stored = await loadTokens();
        if (!stored || !active) {
          return;
        }
        try {
          const me = await mobileAuthService.getMe(stored.accessToken);
          if (!active) return;
          setAccessToken(stored.accessToken);
          setRefreshToken(stored.refreshToken);
          setUser(me.user);
          setMemberships(me.memberships);
        } catch {
          const rotated = await mobileAuthService.refresh(stored.refreshToken);
          if (!active) return;
          await applyTokens(rotated);
          const me = await mobileAuthService.getMe(rotated.access_token);
          if (!active) return;
          setMemberships(me.memberships);
        }
      } catch {
        if (active) {
          await applyTokens(null);
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    })();

    return () => {
      active = false;
    };
  }, [applyTokens]);

  const refreshProfile = useCallback(async () => {
    if (!accessToken) return;
    const me = await mobileAuthService.getMe(accessToken);
    setUser(me.user);
    setMemberships(me.memberships);
  }, [accessToken]);

  const login = useCallback(
    async (email: string, password: string) => {
      const tokens = await mobileAuthService.login({ email, password });
      await applyTokens(tokens);
      const me = await mobileAuthService.getMe(tokens.access_token);
      setUser(me.user);
      setMemberships(me.memberships);
    },
    [applyTokens]
  );

  const register = useCallback(
    async (payload: {
      full_name: string;
      email: string;
      password: string;
      phone?: string;
      preferred_language?: SupportedLanguage;
    }) => {
      const tokens = await mobileAuthService.register(payload);
      await applyTokens(tokens);
      setMemberships([]);
    },
    [applyTokens]
  );

  const logout = useCallback(async () => {
    const currentAccess = accessToken;
    const currentRefresh = refreshToken;
    await applyTokens(null);
    if (currentAccess) {
      try {
        await mobileAuthService.logout(currentAccess, currentRefresh);
      } catch {
        // Already cleared from SecureStore
      }
    }
  }, [accessToken, refreshToken, applyTokens]);

  const value = useMemo<MobileAuthContextValue>(
    () => ({
      user,
      memberships,
      accessToken,
      loading,
      isAuthenticated: Boolean(user && accessToken),
      login,
      register,
      logout,
      refreshProfile,
    }),
    [user, memberships, accessToken, loading, login, register, logout, refreshProfile]
  );

  return <MobileAuthContext.Provider value={value}>{children}</MobileAuthContext.Provider>;
}

export function useMobileAuth(): MobileAuthContextValue {
  const ctx = useContext(MobileAuthContext);
  if (!ctx) {
    throw new Error("useMobileAuth must be used inside MobileAuthProvider");
  }
  return ctx;
}

