/* eslint-disable react-refresh/only-export-components */
import { createBrowserRouter, Navigate } from "react-router";
import { lazy, Suspense } from "react";
import { RequireAuth } from "@/app/guards/require-auth";
import { RouteErrorPage } from "@/app/guards/route-error";
import { AppShell } from "@/app/layout/app-shell";
import { NotFound } from "@/app/not-found";
import { LoginPage } from "@/features/auth/login-page";
import { LoadingState } from "@/components/async-state";
const WorkspaceHome = lazy(() =>
  import("@/features/jobs/workspace-home").then((module) => ({
    default: module.WorkspaceHome,
  })),
);
const JobDetail = lazy(() =>
  import("@/features/candidates/job-detail").then((module) => ({
    default: module.JobDetail,
  })),
);
const CandidatesPage = lazy(() =>
  import("@/features/candidates/candidates-page").then((module) => ({
    default: module.CandidatesPage,
  })),
);
const DocumentsPage = lazy(() =>
  import("@/features/documents/documents-page").then((module) => ({
    default: module.DocumentsPage,
  })),
);

function RouteLoading({ children }) {
  return <Suspense fallback={<LoadingState />}>{children}</Suspense>;
}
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
          {
            path: "jobs",
            element: (
              <RouteLoading>
                <WorkspaceHome />
              </RouteLoading>
            ),
          },
          {
            path: "jobs/:jobId",
            element: (
              <RouteLoading>
                <JobDetail />
              </RouteLoading>
            ),
          },
          {
            path: "candidates",
            element: (
              <RouteLoading>
                <CandidatesPage />
              </RouteLoading>
            ),
          },
          {
            path: "documents",
            element: (
              <RouteLoading>
                <DocumentsPage />
              </RouteLoading>
            ),
          },
          { path: "*", element: <NotFound /> },
        ],
      },
    ],
  },
]);
