import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { authService, type LoginInput, type RegisterInput } from "../services/authService";
import type {
  AuthTokenResponse,
  MembershipSummary,
  SupportedLanguage,
  UserProfile,
} from "../types/auth";

const ACCESS_KEY = "finbridge.access_token";
const REFRESH_KEY = "finbridge.refresh_token";

interface AuthContextValue {
  user: UserProfile | null;
  memberships: MembershipSummary[];
  activeOrgId: string | null;
  setActiveOrgId: (orgId: string | null) => void;
  accessToken: string | null;
  loading: boolean;
  isAuthenticated: boolean;
  login: (input: LoginInput) => Promise<void>;
  loginWithGoogle: (idToken: string, preferredLanguage?: SupportedLanguage) => Promise<void>;
  register: (input: RegisterInput) => Promise<void>;
  logout: () => Promise<void>;
  refreshProfile: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

function readStorage(key: string): string | null {
  try {
    return window.sessionStorage.getItem(key);
  } catch {
    return null;
  }
}

function writeStorage(key: string, value: string | null): void {
  try {
    if (value === null) {
      window.sessionStorage.removeItem(key);
    } else {
      window.sessionStorage.setItem(key, value);
    }
  } catch {
    // Ignore storage unavailability
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [accessToken, setAccessToken] = useState<string | null>(() => readStorage(ACCESS_KEY));
  const [refreshToken, setRefreshToken] = useState<string | null>(() => readStorage(REFRESH_KEY));
  const [user, setUser] = useState<UserProfile | null>(null);
  const [memberships, setMemberships] = useState<MembershipSummary[]>([]);
  const [activeOrgId, setActiveOrgId] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(() => Boolean(readStorage(ACCESS_KEY)));

  const persistSession = useCallback((tokens: AuthTokenResponse | null) => {
    if (!tokens) {
      writeStorage(ACCESS_KEY, null);
      writeStorage(REFRESH_KEY, null);
      setAccessToken(null);
      setRefreshToken(null);
      setUser(null);
      setMemberships([]);
      setActiveOrgId(null);
      return;
    }
    writeStorage(ACCESS_KEY, tokens.access_token);
    writeStorage(REFRESH_KEY, tokens.refresh_token);
    setAccessToken(tokens.access_token);
    setRefreshToken(tokens.refresh_token);
    setUser(tokens.user);
  }, []);

  const refreshProfile = useCallback(async () => {
    if (!accessToken) {
      setLoading(false);
      return;
    }
    setLoading(true);
    try {
      const me = await authService.getMe(accessToken);
      setUser(me.user);
      setMemberships(me.memberships);
    } catch {
      if (refreshToken) {
        try {
          const rotated = await authService.refresh(refreshToken);
          persistSession(rotated);
          const me = await authService.getMe(rotated.access_token);
          setUser(me.user);
          setMemberships(me.memberships);
          return;
        } catch {
          persistSession(null);
        }
      } else {
        persistSession(null);
      }
    } finally {
      setLoading(false);
    }
  }, [accessToken, refreshToken, persistSession]);

  useEffect(() => {
    if (accessToken) {
      void refreshProfile();
    } else {
      setLoading(false);
    }
  }, [accessToken, refreshProfile]);

  const login = useCallback(
    async (input: LoginInput) => {
      const tokens = await authService.login(input);
      persistSession(tokens);
      const me = await authService.getMe(tokens.access_token);
      setUser(me.user);
      setMemberships(me.memberships);
    },
    [persistSession]
  );

  const loginWithGoogle = useCallback(
    async (idToken: string, preferredLanguage: SupportedLanguage = "en") => {
      const tokens = await authService.loginWithGoogle({
        id_token: idToken,
        preferred_language: preferredLanguage,
      });
      persistSession(tokens);
      const me = await authService.getMe(tokens.access_token);
      setUser(me.user);
      setMemberships(me.memberships);
    },
    [persistSession]
  );

  const register = useCallback(
    async (input: RegisterInput) => {
      const tokens = await authService.register(input);
      persistSession(tokens);
      setMemberships([]);
    },
    [persistSession]
  );

  const logout = useCallback(async () => {
    const currentAccess = accessToken;
    const currentRefresh = refreshToken;
    persistSession(null);
    if (currentAccess) {
      try {
        await authService.logout(currentAccess, currentRefresh);
      } catch {
        // Session already cleared locally
      }
    }
  }, [accessToken, refreshToken, persistSession]);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      memberships,
      activeOrgId,
      setActiveOrgId,
      accessToken,
      loading,
      isAuthenticated: Boolean(user && accessToken),
      login,
      loginWithGoogle,
      register,
      logout,
      refreshProfile,
    }),
    [
      user,
      memberships,
      activeOrgId,
      accessToken,
      loading,
      login,
      loginWithGoogle,
      register,
      logout,
      refreshProfile,
    ]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}

