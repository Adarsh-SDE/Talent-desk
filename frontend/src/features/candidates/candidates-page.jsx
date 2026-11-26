import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Clock3, Pencil, Plus, Search, Trash2, UsersRound } from "lucide-react";
import { Link } from "react-router";
import { toast } from "sonner";
import { Can } from "@/app/guards/require-auth";
import {
  deleteCandidate,
  listCandidates,
  listJobs,
  moveStage,
} from "@/api/endpoints";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { EmptyState, ErrorState, LoadingState } from "@/components/async-state";
import { CandidateModal, HistoryModal } from "@/features/candidates/job-detail";
import { CANDIDATE_STAGES, STAGE_COLORS } from "@/lib/constants";
import { queryKeys } from "@/lib/query-keys";
import { useDebouncedValue } from "@/lib/use-debounced-value";

const PAGE_SIZE = 10;

export function CandidatesPage() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState("");
  const [jobId, setJobId] = useState("");
  const [stage, setStage] = useState("");
  const [page, setPage] = useState(1);
  const [showCreate, setShowCreate] = useState(false);
  const [editing, setEditing] = useState(null);
  const [historyId, setHistoryId] = useState(null);
  const debouncedSearch = useDebouncedValue(search);
  const params = useMemo(
    () => ({
      search: debouncedSearch || undefined,
      job_id: jobId ? Number(jobId) : undefined,
      stage: stage || undefined,
      page,
      page_size: PAGE_SIZE,
    }),
    [debouncedSearch, jobId, stage, page],
  );
  const jobs = useQuery({
    queryKey: queryKeys.jobs.list({ page: 1, page_size: 100 }),
    queryFn: () => listJobs({ page: 1, page_size: 100 }),
  });
  const candidates = useQuery({
    queryKey: queryKeys.candidates.list(params),
    queryFn: () => listCandidates(params),
    placeholderData: (previous) => previous,
  });
  const refresh = () => {
    queryClient.invalidateQueries({ queryKey: queryKeys.candidates.all });
    queryClient.invalidateQueries({ queryKey: queryKeys.jobs.all });
  };
  const remove = useMutation({
    mutationFn: deleteCandidate,
    onSuccess: () => {
      toast.success("Candidate deleted");
      refresh();
    },
    onError: (error) => toast.error(error.message),
  });
  const transition = useMutation({
    mutationFn: ({ id, to_stage }) => moveStage(id, to_stage),
    onSuccess: () => {
      toast.success("Candidate stage updated");
      refresh();
    },
    onError: (error) => toast.error(error.message),
  });
  const jobById = new Map((jobs.data?.items ?? []).map((job) => [job.id, job]));

  function updateFilter(setter, value) {
    setter(value);
    setPage(1);
  }

  return (
    <div className="space-y-7">
      <header className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="mb-2 text-xs font-semibold tracking-[0.18em] text-[#398dc0] uppercase">
            Talent pipeline
          </p>
          <h1 className="text-3xl font-semibold tracking-[-0.04em]">
            Candidates<span className="text-[#56aae0]">.</span>
          </h1>
          <p className="mt-2 text-sm text-stone-500">
            Review people across every role and keep each hiring stage current.
          </p>
        </div>
        <Can role="recruiter">
          <Button
            disabled={jobs.isLoading || !jobs.data?.items?.length}
            onClick={() => setShowCreate(true)}
          >
            <Plus size={16} /> Add candidate
          </Button>
        </Can>
      </header>

      <section
        className="grid gap-4 sm:grid-cols-3"
        aria-label="Candidate overview"
      >
        <Metric
          label="Matching candidates"
          value={candidates.isLoading ? "—" : (candidates.data?.total ?? 0)}
          note="Based on the current filters"
        />
        <Metric
          label="Roles"
          value={jobs.isLoading ? "—" : (jobs.data?.total ?? 0)}
          note="Available hiring pipelines"
        />
        <Metric
          label="Current stage"
          value={stage || "All stages"}
          note="Use the filters to narrow this list"
        />
      </section>

      <section className="overflow-hidden rounded-3xl border border-stone-200 bg-white shadow-sm">
        <div className="flex flex-col justify-between gap-3 border-b border-stone-100 p-5 lg:flex-row lg:items-center">
          <div>
            <h2 className="font-semibold">Candidate directory</h2>
            <p className="mt-1 text-xs text-stone-500">
              Search by name or email, then filter by role or stage.
            </p>
          </div>
          <div className="grid gap-2 sm:grid-cols-3">
            <label className="relative">
              <span className="sr-only">Search candidates</span>
              <Search
                size={16}
                className="absolute top-1/2 left-3 -translate-y-1/2 text-stone-400"
              />
              <Input
                value={search}
                onChange={(event) =>
                  updateFilter(setSearch, event.target.value)
                }
                placeholder="Search candidates"
                className="pl-9"
              />
            </label>
            <label>
              <span className="sr-only">Filter by job</span>
              <select
                value={jobId}
                onChange={(event) => updateFilter(setJobId, event.target.value)}
                className="h-11 w-full rounded-xl border border-stone-200 bg-white px-3 text-sm"
              >
                <option value="">All roles</option>
                {(jobs.data?.items ?? []).map((job) => (
                  <option key={job.id} value={job.id}>
                    {job.title}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span className="sr-only">Filter by stage</span>
              <select
                value={stage}
                onChange={(event) => updateFilter(setStage, event.target.value)}
                className="h-11 w-full rounded-xl border border-stone-200 bg-white px-3 text-sm"
              >
                <option value="">All stages</option>
                {CANDIDATE_STAGES.map((item) => (
                  <option key={item}>{item}</option>
                ))}
              </select>
            </label>
          </div>
        </div>

        {jobs.isError ? (
          <div className="p-5">
            <ErrorState error={jobs.error} onRetry={() => jobs.refetch()} />
          </div>
        ) : candidates.isPending ? (
          <LoadingState label="Loading candidates…" />
        ) : candidates.isError ? (
          <div className="p-5">
            <ErrorState
              error={candidates.error}
              onRetry={() => candidates.refetch()}
            />
          </div>
        ) : candidates.data.items.length === 0 ? (
          <div className="p-5">
            <EmptyState title="No candidates found">
              Add a candidate from an existing role or adjust the filters.
              {!jobs.isLoading && !jobs.data?.items?.length && (
                <span>
                  {" "}
                  <Link
                    to="/jobs"
                    className="font-semibold text-sky-800 underline"
                  >
                    Create a job first.
                  </Link>
                </span>
              )}
            </EmptyState>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[900px] text-left text-sm">
              <thead className="bg-stone-50 text-xs text-stone-500">
                <tr>
                  <th className="px-5 py-3">Candidate</th>
                  <th className="px-4 py-3">Role</th>
                  <th className="px-4 py-3">Notice</th>
                  <th className="px-4 py-3">Expected CTC</th>
                  <th className="px-4 py-3">Stage</th>
                  <th className="px-4 py-3">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-stone-100">
                {candidates.data.items.map((person) => (
                  <tr key={person.id} className="hover:bg-stone-50/60">
                    <td className="px-5 py-4">
                      <p className="font-semibold">{person.name}</p>
                      <a
                        className="mt-1 block text-xs text-stone-500 hover:underline"
                        href={`mailto:${person.email}`}
                      >
                        {person.email}
                      </a>
                    </td>
                    <td className="px-4 py-4">
                      <Link
                        to={`/jobs/${person.job_id}`}
                        className="font-medium text-[#135b8d] hover:underline"
                      >
                        {jobById.get(person.job_id)?.title ?? "View role"}
                      </Link>
                    </td>
                    <td className="px-4 py-4">{person.notice_days} days</td>
                    <td className="px-4 py-4">
                      {person.expected_ctc == null
                        ? "—"
                        : new Intl.NumberFormat(undefined, {
                            style: "currency",
                            currency: "USD",
                            maximumFractionDigits: 0,
                          }).format(person.expected_ctc)}
                    </td>
                    <td className="px-4 py-4">
                      <span
                        className={`rounded-full px-2.5 py-1 text-[11px] font-semibold ${STAGE_COLORS[person.stage]}`}
                      >
                        {person.stage}
                      </span>
                    </td>
                    <td className="px-4 py-4">
                      <div className="flex flex-wrap items-center gap-1">
                        <Can role="recruiter">
                          <select
                            aria-label={`Move ${person.name} to stage`}
                            disabled={transition.isPending}
                            value=""
                            onChange={(event) =>
                              event.target.value &&
                              transition.mutate({
                                id: person.id,
                                to_stage: event.target.value,
                              })
                            }
                            className="h-9 max-w-36 rounded-lg border border-stone-200 px-2 text-xs"
                          >
                            <option value="">Move to…</option>
                            {CANDIDATE_STAGES.filter(
                              (value) => value !== person.stage,
                            ).map((value) => (
                              <option key={value}>{value}</option>
                            ))}
                          </select>
                          <button
                            aria-label={`Edit ${person.name}`}
                            onClick={() => setEditing(person)}
                            className="rounded-lg p-2 text-stone-500 hover:bg-stone-100"
                          >
                            <Pencil size={15} />
                          </button>
                          <button
                            aria-label={`Delete ${person.name}`}
                            onClick={() =>
                              window.confirm(`Delete ${person.name}?`) &&
                              remove.mutate(person.id)
                            }
                            className="rounded-lg p-2 text-rose-700 hover:bg-rose-50"
                          >
                            <Trash2 size={15} />
                          </button>
                        </Can>
                        <button
                          aria-label={`History for ${person.name}`}
                          onClick={() => setHistoryId(person.id)}
                          className="inline-flex items-center gap-1 rounded-lg px-2 py-2 text-xs text-stone-600 hover:bg-stone-100"
                        >
                          <Clock3 size={14} /> History
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {candidates.data && candidates.data.total > PAGE_SIZE && (
          <div className="flex items-center justify-between border-t border-stone-100 px-5 py-4 text-xs text-stone-500">
            <span>
              {candidates.data.total} candidates · page {page} of{" "}
              {Math.ceil(candidates.data.total / PAGE_SIZE)}
            </span>
            <div className="flex gap-2">
              <Button
                variant="secondary"
                className="h-9 min-h-9"
                disabled={page <= 1}
                onClick={() => setPage(page - 1)}
              >
                Previous
              </Button>
              <Button
                variant="secondary"
                className="h-9 min-h-9"
                disabled={page * PAGE_SIZE >= candidates.data.total}
                onClick={() => setPage(page + 1)}
              >
                Next
              </Button>
            </div>
          </div>
        )}
      </section>

      {showCreate && (
        <CandidateModal
          jobs={jobs.data?.items ?? []}
          onClose={() => setShowCreate(false)}
          onSaved={() => {
            setShowCreate(false);
            setPage(1);
            refresh();
          }}
        />
      )}
      {editing && (
        <CandidateModal
          jobs={jobs.data?.items ?? []}
          jobId={editing.job_id}
          candidate={editing}
          onClose={() => setEditing(null)}
          onSaved={() => {
            setEditing(null);
            refresh();
          }}
        />
      )}
      {historyId && (
        <HistoryModal
          candidateId={historyId}
          onClose={() => setHistoryId(null)}
        />
      )}
    </div>
  );
}

function Metric({ label, value, note }) {
  return (
    <article className="rounded-2xl border border-stone-200 bg-white p-4">
      <div className="flex items-center gap-2 text-xs text-stone-500">
        <UsersRound size={15} className="text-sky-700" /> {label}
      </div>
      <p className="mt-2 text-2xl font-semibold">{value}</p>
      <p className="mt-1 text-[11px] text-stone-400">{note}</p>
    </article>
  );
}
