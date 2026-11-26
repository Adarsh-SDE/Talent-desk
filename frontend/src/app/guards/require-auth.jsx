import { Navigate, Outlet, useLocation } from "react-router";
import { useAuth } from "@/app/auth-context";
export function RequireAuth() {
  const { isReady, user } = useAuth();
  const location = useLocation();
  if (!isReady) {
    return (
      <div className="grid min-h-svh place-items-center text-sm text-stone-500">
        Restoring your workspace…
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace state={{ from: location }} />;
  return <Outlet />;
}
export function Can({ role, children }) {
  const { user } = useAuth();
  return user?.role === role ? children : null;
}
