import { render } from "@testing-library/react";
import { createMemoryRouter } from "react-router";
import { AppProviders } from "@/app/providers";
import { RequireAuth } from "@/app/guards/require-auth";
import { AppShell } from "@/app/layout/app-shell";
import { LoginPage } from "@/features/auth/login-page";

export function renderApp(initialPath = "/login") {
  const router = createMemoryRouter(
    [
      { path: "/login", element: <LoginPage /> },
      {
        path: "/",
        element: <RequireAuth />,
        children: [
          {
            element: <AppShell />,
            children: [{ path: "jobs", element: <p>Signed-in workspace</p> }],
          },
        ],
      },
    ],
    { initialEntries: [initialPath] },
  );
  return render(<AppProviders router={router} />);
}
