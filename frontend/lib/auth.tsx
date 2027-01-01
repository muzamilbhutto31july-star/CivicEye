"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

import { api, getToken, jsonBody, setToken } from "@/lib/api";
import type { CurrentUser } from "@/lib/types";

interface AuthState {
  user: CurrentUser | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: RegisterPayload) => Promise<void>;
  logout: () => void;
}

export interface RegisterPayload {
  full_name: string;
  email: string;
  password: string;
  phone?: string;
  city?: string;
  account_type?: string;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<CurrentUser | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    async function bootstrap() {
      if (!getToken()) {
        setLoading(false);
        return;
      }
      try {
        const me = await api<CurrentUser>("/api/auth/me");
        if (!cancelled) setUser(me);
      } catch {
        setToken(null);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    void bootstrap();
    return () => {
      cancelled = true;
    };
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const result = await api<{ access_token: string; user: CurrentUser }>("/api/auth/login", {
      method: "POST",
      body: jsonBody({ email, password }),
    });
    setToken(result.access_token);
    setUser(result.user);
  }, []);

  const register = useCallback(async (payload: RegisterPayload) => {
    await api("/api/auth/register", { method: "POST", body: jsonBody(payload) });
  }, []);

  const logout = useCallback(() => {
    setToken(null);
    setUser(null);
  }, []);

  const value = useMemo(
    () => ({ user, loading, login, register, logout }),
    [user, loading, login, register, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside AuthProvider");
  return context;
}

export function primaryRole(user: CurrentUser | null): string {
  if (!user || user.roles.length === 0) return "GUEST";
  const order = ["SUPER_ADMIN", "ORG_ADMIN", "STAFF", "CITIZEN"];
  for (const candidate of order) {
    if (user.roles.some((role) => role.role_name === candidate)) return candidate;
  }
  return "CITIZEN";
}

export function homePathFor(role: string): string {
  if (role === "SUPER_ADMIN") return "/admin";
  if (role === "ORG_ADMIN") return "/org";
  if (role === "STAFF") return "/staff";
  return "/dashboard";
}
