import {
  expect,
  test,
} from "../frontend/node_modules/@playwright/test/index.mjs";
import { randomUUID } from "node:crypto";

const recruiter = {
  email: process.env.E2E_RECRUITER_EMAIL ?? "recruiter@talentdesk.dev",
  password: process.env.E2E_RECRUITER_PASSWORD ?? "Recruiter123!",
};
const viewer = {
  email: process.env.E2E_VIEWER_EMAIL ?? "viewer@talentdesk.dev",
  password: process.env.E2E_VIEWER_PASSWORD ?? "Viewer123!",
};

async function login(page, account) {
  await page.goto("/login");
  await page.getByLabel("Work email").fill(account.email);
  await page.getByLabel("Password", { exact: true }).fill(account.password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/jobs$/);
}

function acceptNextConfirmation(page) {
  page.once("dialog", (dialog) => dialog.accept());
}

function mockChat(page, getDocumentId) {
  return page.route("**/api/chat", async (route) => {
    const docId = getDocumentId();
    const frames = [
      [
        "tool_call",
        { id: "e2e-tool", name: "search_documents", status: "running" },
      ],
      [
        "tool_call",
        { id: "e2e-tool", name: "search_documents", status: "done" },
      ],
      ["token", { text: "Flexible hours are allowed under this policy. [1]" }],
      [
        "sources",
        {
          sources: [
            {
              label: "[1]",
              document_id: docId ?? 1,
              filename: "e2e-hiring-policy.txt",
              page: 1,
              chunk_index: 0,
              snippet: "Employees may use flexible hours.",
            },
          ],
        },
      ],
      ["done", {}],
    ].map(
      ([event, data]) => `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`,
    );
    await route.fulfill({
      status: 200,
      contentType: "text/event-stream; charset=utf-8",
      headers: { "Cache-Control": "no-cache", "X-Accel-Buffering": "no" },
      body: frames.join(""),
    });
  });
}

test("recruiter completes jobs, candidate history, document upload, and chat", async ({
  page,
}) => {
  let jobId;
  let documentId;
  let authToken;
  const suffix = randomUUID().slice(0, 8);
  let jobTitle = `E2E Platform Engineer ${suffix}`;
  let candidateName = `E2E Candidate ${suffix}`;
  await mockChat(page, () => documentId);
  await page.route("**/api/documents", async (route) => {
    const response = await route.fetch();
    if (route.request().method() === "POST" && response.ok()) {
      documentId = (await response.json()).id;
      await route.fulfill({ response });
    } else {
      await route.continue();
    }
  });
  await page.route("**/api/jobs", async (route) => {
    const response = await route.fetch();
    if (route.request().method() === "POST" && response.ok()) {
      jobId = (await response.json()).id;
      await route.fulfill({ response });
    } else {
      await route.continue();
    }
  });

  try {
    await login(page, recruiter);
    authToken = await page.evaluate(() =>
      sessionStorage.getItem("talentdesk.access-token"),
    );
    await page.reload();
    await expect(page.getByRole("link", { name: jobTitle })).toHaveCount(0);
    await expect(page.getByText(recruiter.email)).toBeVisible();

    await page.getByRole("button", { name: "New job" }).click();
    await page.getByLabel("Job title").fill(jobTitle);
    await page
      .getByLabel("Client", { exact: true })
      .fill("Integration Test Co");
    await page.getByLabel("Location", { exact: true }).fill("Remote");
    await page.getByRole("button", { name: "Create job" }).click();
    const jobLink = page.getByRole("link", { name: jobTitle });
    await expect(jobLink).toBeVisible();
    await page.getByRole("button", { name: `Edit ${jobTitle}` }).click();
    jobTitle = `${jobTitle} Updated`;
    await page.getByLabel("Job title").fill(jobTitle);
    await page.getByRole("button", { name: "Save changes" }).click();
    await expect(page.getByRole("link", { name: jobTitle })).toBeVisible();
    await page.getByLabel("Search jobs").fill(jobTitle);
    await page.getByRole("link", { name: jobTitle }).click();
    await expect(page.getByRole("heading", { name: jobTitle })).toBeVisible();

    await page.getByRole("button", { name: "Add candidate" }).click();
    await page.getByLabel("Full name").fill(`Duplicate ${suffix}`);
    await page.getByLabel("Email").fill("candidate02@talentdesk.dev");
    await page.getByRole("button", { name: "Save candidate" }).click();
    await expect(page.getByRole("dialog")).toContainText(
      "A candidate with that email already exists",
    );
    await page.getByRole("button", { name: "Cancel" }).click();

    await page.getByRole("button", { name: "Add candidate" }).click();
    await page.getByLabel("Full name").fill(candidateName);
    await page.getByLabel("Email").fill(`e2e-${suffix}@example.com`);
    await page.getByRole("button", { name: "Save candidate" }).click();
    await expect(page.getByText(candidateName)).toBeVisible();
    await page.getByRole("button", { name: `Edit ${candidateName}` }).click();
    candidateName = `${candidateName} Updated`;
    await page.getByLabel("Full name").fill(candidateName);
    await page.getByRole("button", { name: "Save candidate" }).click();
    await expect(page.getByText(candidateName)).toBeVisible();
    await page
      .getByLabel(`Move ${candidateName} to stage`)
      .selectOption("Screened");
    await expect(page.getByText("Candidate stage updated")).toBeVisible();
    await page.getByRole("button", { name: "History" }).click();
    await expect(page.getByRole("dialog")).toContainText("Applied → Screened");
    await expect(page.getByRole("dialog")).toContainText(recruiter.email);
    await page.getByRole("button", { name: "Close dialog" }).click();
    acceptNextConfirmation(page);
    await page.getByRole("button", { name: `Delete ${candidateName}` }).click();
    await expect(page.getByText(candidateName)).toHaveCount(0);
    await page.getByRole("link", { name: "All jobs" }).click();
    acceptNextConfirmation(page);
    const jobRow = page.getByRole("row").filter({
      has: page.getByRole("link", { name: jobTitle }),
    });
    await jobRow.getByRole("button", { name: "Delete" }).click();
    await expect(page.getByRole("link", { name: jobTitle })).toHaveCount(0);

    await page.getByRole("link", { name: "Documents" }).click();
    await page.locator('input[type="file"]').setInputFiles({
      name: "e2e-hiring-policy.txt",
      mimeType: "text/plain",
      buffer: Buffer.from(
        "Employees may use flexible hours between 8am and 8pm.",
      ),
    });
    await expect(page.getByText("e2e-hiring-policy.txt")).toBeVisible();
    await expect(page.getByText("ready", { exact: true })).toBeVisible({
      timeout: 60_000,
    });

    await page.getByRole("button", { name: "Assistant" }).click();
    await page
      .getByLabel("Message the hiring assistant")
      .fill("What does the hiring policy say about flexible hours?");
    await page.getByRole("button", { name: "Send message" }).click();
    await expect(
      page.getByText("Flexible hours are allowed under this policy."),
    ).toBeVisible();
    await page.getByText(/\[1\] e2e-hiring-policy\.txt/).click();
    await expect(
      page.getByText("Employees may use flexible hours."),
    ).toBeVisible();
    await page.getByRole("button", { name: "New conversation" }).click();
    await page.getByRole("button", { name: "Collapse assistant" }).click();

    await page.getByRole("button", { name: "Sign out" }).click();
    await expect(page.getByLabel("Work email")).toBeVisible();
  } finally {
    if (authToken) {
      const base = process.env.E2E_BASE_URL ?? "http://localhost:8080";
      const headers = { Authorization: `Bearer ${authToken}` };
      if (documentId)
        await page.request.delete(`${base}/api/documents/${documentId}`, {
          headers,
        });
      if (jobId)
        await page.request.delete(`${base}/api/jobs/${jobId}`, { headers });
    }
  }
});

test("viewer can read and chat, but cannot see or invoke write controls", async ({
  page,
}) => {
  await mockChat(page, () => null);
  await login(page, viewer);
  await expect(page.getByRole("button", { name: "New job" })).toHaveCount(0);
  const jobLink = page.getByRole("link", { name: /Python Developer/ }).first();
  await jobLink.click();
  await expect(page.getByRole("button", { name: "Add candidate" })).toHaveCount(
    0,
  );
  await page.getByRole("link", { name: "Documents" }).click();
  await expect(page.getByRole("button", { name: "Choose file" })).toHaveCount(
    0,
  );

  const result = await page.evaluate(async () => {
    const token = sessionStorage.getItem("talentdesk.access-token");
    const response = await fetch("/api/jobs", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({
        title: "Forbidden E2E",
        client_name: "Viewer",
        location: "",
        openings: 1,
        status: "Open",
      }),
    });
    return response.status;
  });
  expect(result).toBe(403);
  await page.getByRole("button", { name: "Assistant" }).click();
  await page
    .getByLabel("Message the hiring assistant")
    .fill("How many candidates are in the workspace?");
  await page.getByRole("button", { name: "Send message" }).click();
  await expect(
    page.getByText("Flexible hours are allowed under this policy."),
  ).toBeVisible();
  await page.getByRole("button", { name: "Collapse assistant" }).click();
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByLabel("Work email")).toBeVisible();
});

test("a tampered saved token redirects to login with an expiry toast", async ({
  page,
}) => {
  await login(page, recruiter);
  await page.evaluate(() =>
    sessionStorage.setItem("talentdesk.access-token", "invalid-token"),
  );
  await page.reload();
  await expect(page.getByLabel("Work email")).toBeVisible();
  await expect(
    page.getByText("Your session has expired. Please sign in again."),
  ).toBeVisible();
});
