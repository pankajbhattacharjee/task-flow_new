import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "../services/api.js";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [authLoading, setAuthLoading] = useState(true);
  const [authError, setAuthError] = useState("");

  useEffect(() => {
    let active = true;
    api.me()
      .then((account) => {
        if (active) setUser(account);
      })
      .catch((reason) => {
        if (active && reason.status !== 401) {
          setAuthError("Couldn't verify your session. Check your connection and try again.");
        }
      })
      .finally(() => {
        if (active) setAuthLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const authenticate = useCallback(async (mode, credentials) => {
    setAuthError("");
    const account = mode === "register"
      ? await api.register(credentials)
      : await api.login(credentials);
    setUser(account);
    return account;
  }, []);

  const signOut = useCallback(async () => {
    await api.logout();
    setUser(null);
    setAuthError("");
  }, []);

  const expireSession = useCallback(() => {
    setAuthError("Your session expired. Please sign in again.");
    setUser(null);
  }, []);

  const clearAuthError = useCallback(() => setAuthError(""), []);

  return (
    <AuthContext.Provider
      value={{
        user,
        authLoading,
        authError,
        authenticate,
        signOut,
        expireSession,
        clearAuthError,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider.");
  }
  return context;
}
