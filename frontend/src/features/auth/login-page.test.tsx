import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it } from "vitest";
import { renderApp } from "@/test/render-app";
import { server } from "@/test/server";

const token = "test-token";

describe("login", () => {
  beforeEach(() => sessionStorage.clear());

  it("signs in and opens the protected workspace", async () => {
    server.use(
      http.post<never, never, { access_token: string; token_type: string }>(
        "/api/auth/login",
        () =>
          HttpResponse.json<{ access_token: string; token_type: string }>({
            access_token: token,
            token_type: "bearer",
          }),
      ),
      http.get<never, never, { id: number; email: string; role: string }>(
        "/api/auth/me",
        () =>
          HttpResponse.json<{ id: number; email: string; role: string }>({
            id: 1,
            email: "recruiter@example.com",
            role: "recruiter",
          }),
      ),
    );

    const user = userEvent.setup();
    renderApp();
    await user.type(
      screen.getByLabelText("Work email"),
      "recruiter@example.com",
    );
    await user.type(screen.getByLabelText("Password"), "Recruiter123!");
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByText("Signed-in workspace")).toBeInTheDocument();
    expect(sessionStorage.getItem("talentdesk.access-token")).toBe(token);
    expect(screen.getByText("recruiter@example.com")).toBeInTheDocument();
  });

  it("shows a readable error for invalid credentials", async () => {
    server.use(
      http.post<never, never, { error: { code: string; message: string } }>(
        "/api/auth/login",
        () =>
          HttpResponse.json<{ error: { code: string; message: string } }>(
            {
              error: {
                code: "invalid_credentials",
                message: "Incorrect email or password",
              },
            },
            { status: 401 },
          ),
      ),
    );

    const user = userEvent.setup();
    renderApp();
    await user.type(
      screen.getByLabelText("Work email"),
      "recruiter@example.com",
    );
    await user.type(screen.getByLabelText("Password"), "wrong-password");
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Incorrect email or password",
    );
  });

  it("restores a saved session by loading the current user", async () => {
    sessionStorage.setItem("talentdesk.access-token", token);
    server.use(
      http.get<never, never, { id: number; email: string; role: string }>(
        "/api/auth/me",
        ({ request }) => {
          expect(request.headers.get("authorization")).toBe(`Bearer ${token}`);
          return HttpResponse.json<{ id: number; email: string; role: string }>(
            { id: 2, email: "viewer@example.com", role: "viewer" },
          );
        },
      ),
    );

    renderApp("/jobs");
    await waitFor(() =>
      expect(screen.getByText("viewer@example.com")).toBeInTheDocument(),
    );
    expect(screen.getByText("Signed-in workspace")).toBeInTheDocument();
  });

  it("clears an expired session and redirects to login", async () => {
    sessionStorage.setItem("talentdesk.access-token", token);
    server.use(
      http.get<never, never, { error: { code: string; message: string } }>(
        "/api/auth/me",
        () =>
          HttpResponse.json<{ error: { code: string; message: string } }>(
            {
              error: {
                code: "unauthorized",
                message: "Invalid authentication credentials",
              },
            },
            { status: 401 },
          ),
      ),
    );

    renderApp("/jobs");
    expect(await screen.findByLabelText("Work email")).toBeInTheDocument();
    expect(sessionStorage.getItem("talentdesk.access-token")).toBeNull();
  });
});
