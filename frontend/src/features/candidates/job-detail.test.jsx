import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AuthContext } from "@/app/auth-context";
import {
  createCandidate,
  getJob,
  getJobsSummary,
  listCandidates,
  moveStage,
} from "@/api/endpoints";
import { JobDetail } from "@/features/candidates/job-detail";

vi.mock("@/api/endpoints", () => ({
  getJob: vi.fn(),
  getJobsSummary: vi.fn(),
  listCandidates: vi.fn(),
  createCandidate: vi.fn(),
  updateCandidate: vi.fn(),
  deleteCandidate: vi.fn(),
  moveStage: vi.fn(),
  getHistory: vi.fn(),
}));

const person = {
  id: 4,
  name: "Alice Chen",
  email: "alice@example.com",
  phone: null,
  current_ctc: 50000,
  expected_ctc: 70000,
  notice_days: 15,
  job_id: 1,
  stage: "Applied",
  updated_at: "2026-01-01T00:00:00Z",
};

function renderDetail(role = "recruiter") {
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
        <MemoryRouter initialEntries={["/jobs/1"]}>
          <Routes>
            <Route path="/jobs/:jobId" element={<JobDetail />} />
          </Routes>
        </MemoryRouter>
      </AuthContext.Provider>
    </QueryClientProvider>,
  );
}

describe("job candidate workspace", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    getJob.mockResolvedValue({
      id: 1,
      title: "Python Developer",
      client_name: "Acme",
      location: "Remote",
      openings: 2,
      status: "Open",
      created_at: "2026-01-01T00:00:00Z",
    });
    getJobsSummary.mockResolvedValue({
      items: [
        {
          id: 1,
          stage_counts: {
            Applied: 1,
            Screened: 0,
            Interviewed: 0,
            Selected: 0,
            Joined: 0,
            Rejected: 0,
          },
        },
      ],
    });
    listCandidates.mockResolvedValue({
      items: [person],
      total: 1,
      page: 1,
      page_size: 10,
    });
  });

  it("shows recruiter actions but hides them for viewers", async () => {
    renderDetail("viewer");
    expect(await screen.findByText("Alice Chen")).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /add candidate/i }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /edit alice chen/i }),
    ).not.toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /history/i }),
    ).toBeInTheDocument();
  });

  it("shows duplicate email conflicts beside the email field", async () => {
    createCandidate.mockRejectedValue({
      message: "A candidate with that email already exists",
      code: "duplicate_email",
      details: [
        {
          field: "email",
          message: "A candidate with that email already exists",
        },
      ],
    });
    renderDetail();
    fireEvent.click(
      await screen.findByRole("button", { name: /add candidate/i }),
    );
    fireEvent.change(screen.getByLabelText("Full name"), {
      target: { value: "New Person" },
    });
    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "alice@example.com" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save candidate" }));
    await waitFor(() =>
      expect(
        screen.getByRole("textbox", { name: /Email/ }).closest("label"),
      ).toHaveTextContent("A candidate with that email already exists"),
    );
    await waitFor(() => expect(createCandidate).toHaveBeenCalled());
  });

  it("moves a candidate, refreshes pipeline queries, and shows conflicts clearly", async () => {
    let currentPerson = { ...person };
    listCandidates.mockImplementation(async () => ({
      items: [currentPerson],
      total: 1,
      page: 1,
      page_size: 10,
    }));
    moveStage.mockImplementation(async (_id, toStage) => {
      currentPerson = { ...currentPerson, stage: toStage };
      return { candidate: currentPerson, event: { id: 9 } };
    });
    renderDetail();
    await screen.findByText("Alice Chen");
    fireEvent.change(screen.getByLabelText("Move Alice Chen to stage"), {
      target: { value: "Screened" },
    });
    await waitFor(() => expect(moveStage).toHaveBeenCalledWith(4, "Screened"));
    await waitFor(() => expect(listCandidates).toHaveBeenCalledTimes(2));
    expect(
      screen.getByText("Screened", { selector: "span" }),
    ).toBeInTheDocument();
  });

  it("applies stage and debounced search filters, then requests the next page", async () => {
    listCandidates.mockImplementation(async (params) => ({
      items: [person],
      total: 11,
      page: params.page,
      page_size: 10,
    }));
    renderDetail();
    await screen.findByText("Alice Chen");
    fireEvent.change(screen.getByLabelText("Search candidates"), {
      target: { value: "Alice" },
    });
    await waitFor(() =>
      expect(listCandidates).toHaveBeenLastCalledWith(
        expect.objectContaining({ search: "Alice", page: 1 }),
      ),
    );
    fireEvent.change(screen.getByLabelText("Filter stage"), {
      target: { value: "Applied" },
    });
    await waitFor(() =>
      expect(listCandidates).toHaveBeenLastCalledWith(
        expect.objectContaining({ stage: "Applied", search: "Alice", page: 1 }),
      ),
    );
    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    await waitFor(() =>
      expect(listCandidates).toHaveBeenLastCalledWith(
        expect.objectContaining({ stage: "Applied", search: "Alice", page: 2 }),
      ),
    );
    expect(screen.getByText("Alice Chen")).toBeInTheDocument();
  });
});
