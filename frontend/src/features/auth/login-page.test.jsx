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
      http.post("/api/auth/login", () =>
        HttpResponse.json({
          access_token: token,
          token_type: "bearer",
        }),
      ),
      http.get("/api/auth/me", () =>
        HttpResponse.json({
          id: 1,
          email: "recruiter@talentdesk.dev",
          role: "recruiter",
        }),
      ),
    );
    const user = userEvent.setup();
    renderApp();
    await user.type(
      screen.getByLabelText("Work email"),
      "recruiter@talentdesk.dev",
    );
    await user.type(screen.getByLabelText("Password"), "Recruiter123!");
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByText("Signed-in workspace")).toBeInTheDocument();
    expect(sessionStorage.getItem("talentdesk.access-token")).toBe(token);
    expect(screen.getByText("recruiter@talentdesk.dev")).toBeInTheDocument();
  });
  it("shows a readable error for invalid credentials", async () => {
    server.use(
      http.post("/api/auth/login", () =>
        HttpResponse.json(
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
      "recruiter@talentdesk.dev",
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
      http.get("/api/auth/me", ({ request }) => {
        expect(request.headers.get("authorization")).toBe(`Bearer ${token}`);
        return HttpResponse.json({
          id: 2,
          email: "viewer@talentdesk.dev",
          role: "viewer",
        });
      }),
    );
    renderApp("/jobs");
    await waitFor(() =>
      expect(screen.getByText("viewer@talentdesk.dev")).toBeInTheDocument(),
    );
    expect(screen.getByText("Signed-in workspace")).toBeInTheDocument();
  });
  it("clears an expired session and redirects to login", async () => {
    sessionStorage.setItem("talentdesk.access-token", token);
    server.use(
      http.get("/api/auth/me", () =>
        HttpResponse.json(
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
    expect(
      await screen.findAllByText(
        "Your session has expired. Please sign in again.",
      ),
    ).toHaveLength(1);
  });
});
