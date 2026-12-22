import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import api from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const raw = localStorage.getItem("bitguard_user");
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  });
  const [token, setToken] = useState(() => localStorage.getItem("bitguard_token"));
  const [loading, setLoading] = useState(Boolean(localStorage.getItem("bitguard_token")));

  const logout = useCallback(() => {
    localStorage.removeItem("bitguard_token");
    localStorage.removeItem("bitguard_user");
    setToken(null);
    setUser(null);
  }, []);

  useEffect(() => {
    let active = true;
    const verifyToken = async () => {
      if (!token) {
        setLoading(false);
        return;
      }
      try {
        const res = await api.get("/api/auth/me");
        if (active) {
          setUser(res.data);
          localStorage.setItem("bitguard_user", JSON.stringify(res.data));
        }
      } catch {
        if (active) logout();
      } finally {
        if (active) setLoading(false);
      }
    };
    verifyToken();
    return () => {
      active = false;
    };
  }, [token, logout]);

  const login = async (email, password) => {
    const res = await api.post("/api/auth/login", { email, password });
    const { access_token, user: userProfile } = res.data;
    localStorage.setItem("bitguard_token", access_token);
    localStorage.setItem("bitguard_user", JSON.stringify(userProfile));
    setToken(access_token);
    setUser(userProfile);
    return userProfile;
  };

  const register = async ({ username, email, full_name, password }) => {
    const res = await api.post("/api/auth/register", {
      username,
      email,
      full_name,
      password,
    });
    return res.data;
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: Boolean(token && user),
        loading,
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
