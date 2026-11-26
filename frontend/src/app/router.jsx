import { createBrowserRouter, Navigate } from "react-router";
import { RequireAuth } from "@/app/guards/require-auth";
import { RouteErrorPage } from "@/app/guards/route-error";
import { AppShell } from "@/app/layout/app-shell";
import { ComingSoon } from "@/app/coming-soon";
import { NotFound } from "@/app/not-found";
import { LoginPage } from "@/features/auth/login-page";
import { WorkspaceHome } from "@/features/jobs/workspace-home";
export const router = createBrowserRouter([
  { path: "/login", element: <LoginPage />, errorElement: <RouteErrorPage /> },
  {
    path: "/",
    element: <RequireAuth />,
    errorElement: <RouteErrorPage />,
    children: [
      {
        element: <AppShell />,
        children: [
          { index: true, element: <Navigate to="/jobs" replace /> },
          { path: "jobs", element: <WorkspaceHome /> },
          { path: "documents", element: <ComingSoon title="Documents" /> },
          { path: "*", element: <NotFound /> },
        ],
      },
    ],
  },
]);
