'use client';

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from 'react';
import { api, ApiError, type UserProfile } from './api';

// ── Types ──────────────────────────────────────────────────────

export interface AuthState {
  /** Logged-in user, or null when anonymous. */
  user: UserProfile | null;
  /** JWT access token, or null when anonymous. */
  token: string | null;
  /** True while validating a persisted token on first mount. */
  initialising: boolean;
  /** Login with email + password. Returns the created token. */
  login: (email: string, password: string) => Promise<string>;
  /** Logout – clears stored token. */
  logout: () => void;
  /** True when a user is authenticated. */
  isAuthenticated: boolean;
  /** True when the current user has the admin role. */
  isAdmin: boolean;
  /** True when the current user is at least an analyst. */
  isAnalystOrAbove: boolean;
}

const AuthContext = createContext<AuthState | null>(null);

// ── Storage helpers ─────────────────────────────────────────────

const STORAGE_KEY = 'imp_token';

function getStoredToken(): string | null {
  if (typeof window === 'undefined') return null;
  try {
    return localStorage.getItem(STORAGE_KEY);
  } catch {
    return null;
  }
}

function setStoredToken(token: string | null) {
  try {
    if (token) {
      localStorage.setItem(STORAGE_KEY, token);
    } else {
      localStorage.removeItem(STORAGE_KEY);
    }
  } catch {
    // localStorage may be unavailable
  }
}

// ── Provider ────────────────────────────────────────────────────

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<UserProfile | null>(null);
  const [initialising, setInitialising] = useState(true);

  // On mount, check for a stored token and validate it
  useEffect(() => {
    const stored = getStoredToken();
    if (!stored) {
      setInitialising(false);
      return;
    }

    // Temporarily set so api() can use it
    setToken(stored);
    api<UserProfile>('/api/auth/me', { token: stored })
      .then((profile) => {
        setUser(profile);
      })
      .catch(() => {
        // Token expired or invalid — clear
        setStoredToken(null);
        setToken(null);
      })
      .finally(() => {
        setInitialising(false);
      });
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const res = await api<{
      access_token: string;
      user: UserProfile;
    }>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });

    setStoredToken(res.access_token);
    setToken(res.access_token);
    setUser(res.user);
    return res.access_token;
  }, []);

  const logout = useCallback(() => {
    setStoredToken(null);
    setToken(null);
    setUser(null);
  }, []);

  const value = useMemo<AuthState>(
    () => ({
      user,
      token,
      initialising,
      login,
      logout,
      isAuthenticated: user !== null,
      isAdmin: user?.role === 'admin',
      isAnalystOrAbove: user?.role === 'admin' || user?.role === 'analyst',
    }),
    [user, token, initialising, login, logout]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

// ── Hook ────────────────────────────────────────────────────────

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used within an <AuthProvider>');
  }
  return ctx;
}
