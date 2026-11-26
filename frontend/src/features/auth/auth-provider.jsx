import { useCallback, useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import { setAccessToken, setUnauthorizedHandler } from "@/api/auth-store";
import { getMe, login as loginRequest } from "@/api/endpoints";
import { AuthContext } from "@/app/auth-context";
import { TOKEN_KEY } from "@/lib/constants";

/** Provides sign-in state and restores the saved tab session. */
export function AuthProvider({ children, router }) {
  const [user, setUser] = useState(null);
  const [isReady, setIsReady] = useState(
    () => !sessionStorage.getItem(TOKEN_KEY),
  );

  const clearSession = useCallback(() => {
    sessionStorage.removeItem(TOKEN_KEY);
    setAccessToken(null);
    setUser(null);
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      clearSession();
      toast.error("Your session has expired. Please sign in again.", {
        id: "session-expired",
      });
      void router.navigate("/login", { replace: true });
    });

    const storedToken = sessionStorage.getItem(TOKEN_KEY);
    if (!storedToken) {
      return () => setUnauthorizedHandler(null);
    }

    setAccessToken(storedToken);
    getMe()
      .then(setUser)
      .catch(clearSession)
      .finally(() => setIsReady(true));

    return () => setUnauthorizedHandler(null);
  }, [clearSession, router]);

  const login = useCallback(
    async (email, password) => {
      const result = await loginRequest(email, password);
      sessionStorage.setItem(TOKEN_KEY, result.access_token);
      setAccessToken(result.access_token);
      try {
        const profile = await getMe();
        setUser(profile);
      } catch (error) {
        clearSession();
        throw error;
      }
    },
    [clearSession],
  );

  const logout = useCallback(() => {
    clearSession();
    toast.success("You have been signed out.");
    void router.navigate("/login", { replace: true });
  }, [clearSession, router]);

  const value = useMemo(
    () => ({ user, isReady, login, logout }),
    [user, isReady, login, logout],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
