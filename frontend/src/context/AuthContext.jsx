import React, { createContext, useContext, useState, useEffect, useCallback, useRef } from "react";

const AuthContext = createContext(null);

const API_BASE = "http://127.0.0.1:8000";

// In-memory module-level token cache for global fetch interceptor (never stored in localStorage)
let currentAccessToken = null;

// Clean up any residual tokens from previous sessions/versions
try {
  localStorage.removeItem("codeguard_auth_token");
  localStorage.removeItem("codeguard_user");
} catch {
  // Graceful no-op if localStorage is restricted
}

export function AuthProvider({ children }) {
  // Short-lived access token and user state held STRICTLY in React memory
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Synchronize module variable with React state
  const setSession = useCallback((newToken, newUser) => {
    currentAccessToken = newToken || null;
    setToken(newToken || null);
    setUser(newUser || null);
  }, []);

  // Silent session refresh using HttpOnly refresh cookie
  const refreshSession = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/auth/refresh`, {
        method: "POST",
        headers: {
          "X-Requested-With": "XMLHttpRequest",
        },
        credentials: "include",
      });

      if (res.ok) {
        const data = await res.json();
        setSession(data.access_token, data.user);
        return data.access_token;
      } else {
        setSession(null, null);
        return null;
      }
    } catch (err) {
      console.warn("Session refresh request failed:", err);
      setSession(null, null);
      return null;
    }
  }, [setSession]);

  // Global fetch enhancement: automatic Bearer injection & silent refresh on 401
  useEffect(() => {
    const originalFetch = window.fetch;
    window.fetch = async function (input, init = {}) {
      const url = typeof input === "string" ? input : input?.url || "";
      const isInternalApi =
        url.startsWith("http://127.0.0.1:8000") ||
        url.startsWith("http://localhost:8000") ||
        url.startsWith("/api") ||
        url.startsWith("/auth") ||
        url.startsWith("/history") ||
        url.startsWith("/projects") ||
        url.startsWith("/recommendations") ||
        url.startsWith("/refactor") ||
        url.startsWith("/verify") ||
        url.startsWith("/analyze");

      if (isInternalApi) {
        init.headers = {
          "X-Requested-With": "XMLHttpRequest",
          ...(init.headers || {}),
        };
        if (currentAccessToken) {
          init.headers["Authorization"] = `Bearer ${currentAccessToken}`;
        }
      }
      init.credentials = init.credentials || "include";

      const response = await originalFetch.call(window, input, init);

      // Handle token expiration: if 401 occurs on internal authenticated endpoints, attempt silent refresh
      const isAuthEndpoint =
        url.includes("/auth/login") ||
        url.includes("/auth/register") ||
        url.includes("/auth/refresh");

      if (response.status === 401 && isInternalApi && !isAuthEndpoint && currentAccessToken) {
        try {
          const refreshRes = await originalFetch.call(window, `${API_BASE}/auth/refresh`, {
            method: "POST",
            headers: {
              "X-Requested-With": "XMLHttpRequest",
            },
            credentials: "include",
          });

          if (refreshRes.ok) {
            const data = await refreshRes.json();
            currentAccessToken = data.access_token;
            setToken(data.access_token);
            setUser(data.user);

            // Retry original request with newly refreshed access token
            init.headers = {
              ...(init.headers || {}),
              Authorization: `Bearer ${data.access_token}`,
            };
            return originalFetch.call(window, input, init);
          } else {
            // Refresh failed or revoked
            currentAccessToken = null;
            setToken(null);
            setUser(null);
          }
        } catch (refreshErr) {
          console.warn("Silent refresh attempt failed:", refreshErr);
          currentAccessToken = null;
          setToken(null);
          setUser(null);
        }
      }

      return response;
    };

    return () => {
      window.fetch = originalFetch;
    };
  }, []);

  // Restore session on mount via HttpOnly refresh cookie
  const checkAuth = useCallback(async () => {
    try {
      await refreshSession();
    } catch (err) {
      console.warn("Session restoration check failed:", err);
      setSession(null, null);
    } finally {
      setLoading(false);
    }
  }, [refreshSession, setSession]);

  useEffect(() => {
    checkAuth();
  }, [checkAuth]);

  const login = async (email, password) => {
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/auth/login`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Requested-With": "XMLHttpRequest",
        },
        credentials: "include",
        body: JSON.stringify({ email, password }),
      });

      const data = await res.json();
      if (!res.ok) {
        const errMsg = data.detail || "Authentication failed. Please check your credentials.";
        setError(errMsg);
        throw new Error(errMsg);
      }

      setSession(data.access_token, data.user);
      return data;
    } catch (err) {
      setError(err.message);
      throw err;
    }
  };

  const register = async (email, password, fullName, adminSetupToken) => {
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/auth/register`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Requested-With": "XMLHttpRequest",
        },
        credentials: "include",
        body: JSON.stringify({
          email,
          password,
          full_name: fullName || null,
          admin_setup_token: adminSetupToken || null,
        }),
      });

      const data = await res.json();
      if (!res.ok) {
        const errMsg = data.detail || "Registration failed. Please check your inputs.";
        setError(errMsg);
        throw new Error(errMsg);
      }

      setSession(data.access_token, data.user);
      return data;
    } catch (err) {
      setError(err.message);
      throw err;
    }
  };

  const logout = async () => {
    try {
      await fetch(`${API_BASE}/auth/logout`, {
        method: "POST",
        headers: {
          "X-Requested-With": "XMLHttpRequest",
        },
        credentials: "include",
      });
    } catch (err) {
      console.warn("Logout request error:", err);
    } finally {
      setSession(null, null);
      setError(null);
    }
  };

  const value = {
    user,
    token,
    loading,
    error,
    isAuthenticated: Boolean(user && token),
    login,
    register,
    logout,
    checkAuth,
    refreshSession,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
