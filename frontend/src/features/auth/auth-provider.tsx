import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { toast } from "sonner";
import { api, setAccessToken, setUnauthorizedHandler } from "@/api/client";
import { toApiError } from "@/api/errors";
import { AuthContext, type AuthUser } from "@/app/auth-context";

const TOKEN_KEY = "talentdesk.access-token";

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isReady, setIsReady] = useState(false);

  const clearSession = useCallback(() => {
    sessionStorage.removeItem(TOKEN_KEY);
    setAccessToken(null);
    setToken(null);
    setUser(null);
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      clearSession();
      toast.error("Your session has expired. Please sign in again.");
    });

    const storedToken = sessionStorage.getItem(TOKEN_KEY);
    if (!storedToken) {
      setIsReady(true);
      return () => setUnauthorizedHandler(null);
    }

    setAccessToken(storedToken);
    setToken(storedToken);
    void api
      .GET("/api/auth/me")
      .then(async ({ data, error, response }) => {
        if (error || !data) {
          if (response) await toApiError(response, error);
          clearSession();
        } else {
          setUser(data);
        }
        setIsReady(true);
      })
      .catch(() => {
        clearSession();
        setIsReady(true);
      });

    return () => setUnauthorizedHandler(null);
  }, [clearSession]);

  const login = useCallback(
    async (email: string, password: string) => {
      const { data, error, response } = await api.POST("/api/auth/login", {
        body: { username: email, password, scope: "" },
        bodySerializer: (body) => {
          const form = new URLSearchParams();
          for (const [key, value] of Object.entries(body)) {
            if (value !== undefined && value !== null)
              form.set(key, String(value));
          }
          return form.toString();
        },
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
      });
      if (error || !data) {
        throw response
          ? await toApiError(response, error)
          : new Error("Could not sign in");
      }

      sessionStorage.setItem(TOKEN_KEY, data.access_token);
      setAccessToken(data.access_token);
      setToken(data.access_token);

      const profile = await api.GET("/api/auth/me");
      if (profile.error || !profile.data) {
        clearSession();
        throw profile.response
          ? await toApiError(profile.response, profile.error)
          : new Error("Could not load your profile");
      }
      setUser(profile.data);
    },
    [clearSession],
  );

  const logout = useCallback(() => {
    clearSession();
    toast.success("You have been signed out.");
  }, [clearSession]);

  const value = useMemo(
    () => ({ token, user, isReady, login, logout }),
    [token, user, isReady, login, logout],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
