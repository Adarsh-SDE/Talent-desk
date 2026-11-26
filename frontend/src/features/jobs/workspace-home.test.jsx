import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AuthContext } from "@/app/auth-context";
import { listJobs, getJobsSummary } from "@/api/endpoints";
import { WorkspaceHome } from "@/features/jobs/workspace-home";

vi.mock("@/api/endpoints", () => ({
  listJobs: vi.fn(),
  getJobsSummary: vi.fn(),
  createJob: vi.fn(),
  deleteJob: vi.fn(),
  updateJob: vi.fn(),
}));

function renderWorkspace(role = "recruiter") {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <AuthContext.Provider
        value={{
          user: { id: 1, email: "test@talentdesk.dev", role },
          isReady: true,
          logout: vi.fn(),
        }}
      >
        <MemoryRouter>
          <WorkspaceHome />
        </MemoryRouter>
      </AuthContext.Provider>
    </QueryClientProvider>,
  );
}

const job = {
  id: 1,
  title: "Python Developer",
  client_name: "Acme",
  location: "Remote",
  openings: 2,
  status: "Open",
  total_candidates: 3,
  applied: 1,
  screened: 1,
  interviewed: 1,
  selected: 0,
  joined: 0,
  rejected: 0,
};

describe("jobs workspace", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    listJobs.mockResolvedValue({
      items: [job],
      total: 1,
      page: 1,
      page_size: 10,
    });
    getJobsSummary.mockResolvedValue({
      items: [
        {
          ...job,
          stage_counts: {
            Applied: 1,
            Screened: 1,
            Interviewed: 1,
            Selected: 0,
            Joined: 0,
            Rejected: 0,
          },
        },
      ],
    });
  });

  it("renders job stage counts and hides write controls from viewers", async () => {
    renderWorkspace("viewer");
    expect(
      await screen.findByRole("link", { name: "Python Developer" }),
    ).toBeInTheDocument();
    expect(screen.getAllByText("1", { selector: "td" })).toHaveLength(3);
    expect(
      screen.queryByRole("button", { name: /new job/i }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /edit python developer/i }),
    ).not.toBeInTheDocument();
  });

  it("filters by status and keeps the previous page data while refreshing", async () => {
    renderWorkspace();
    await screen.findByRole("link", { name: "Python Developer" });
    fireEvent.change(screen.getByLabelText("Filter by job status"), {
      target: { value: "Open" },
    });
    await waitFor(() =>
      expect(listJobs).toHaveBeenLastCalledWith(
        expect.objectContaining({ status: "Open", page: 1 }),
      ),
    );
    expect(
      screen.getByRole("link", { name: "Python Developer" }),
    ).toBeInTheDocument();
  });
});
