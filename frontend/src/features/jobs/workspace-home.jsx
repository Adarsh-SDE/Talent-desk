import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  BriefcaseBusiness,
  ChevronLeft,
  ChevronRight,
  Pencil,
  Plus,
  Search,
  UsersRound,
} from "lucide-react";
import { Link } from "react-router";
import { toast } from "sonner";
import { Can } from "@/app/guards/require-auth";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  EmptyState,
  ErrorState,
  LoadingState,
  Modal,
} from "@/components/async-state";
import {
  createJob,
  deleteJob,
  getJobsSummary,
  listJobs,
  updateJob,
} from "@/api/endpoints";
import { CANDIDATE_STAGES, JOB_STATUSES } from "@/lib/constants";
import { queryKeys } from "@/lib/query-keys";
import { useDebouncedValue } from "@/lib/use-debounced-value";
import { jobSchema } from "@/lib/schemas";

const PAGE_SIZE = 10;

export function WorkspaceHome() {
  const queryClient = useQueryClient();
  const [status, setStatus] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [showCreate, setShowCreate] = useState(false);
  const [editing, setEditing] = useState(null);
  const debouncedSearch = useDebouncedValue(search);
  const params = useMemo(
    () => ({
      status: status || undefined,
      search: debouncedSearch || undefined,
      page,
      page_size: PAGE_SIZE,
    }),
    [status, debouncedSearch, page],
  );
  const list = useQuery({
    queryKey: queryKeys.jobs.list(params),
    queryFn: () => listJobs(params),
    placeholderData: (previous) => previous,
  });
  const summary = useQuery({
    queryKey: queryKeys.jobs.summary({}),
    queryFn: () => getJobsSummary(),
  });
  const remove = useMutation({
    mutationFn: deleteJob,
    onSuccess: () => {
      toast.success("Job deleted");
      queryClient.invalidateQueries({ queryKey: queryKeys.jobs.all });
    },
    onError: (error) =>
      toast.error(error.message || "Could not delete the job"),
  });
  const totalCandidates =
    summary.data?.items?.reduce(
      (sum, item) =>
        sum +
        Object.values(item.stage_counts).reduce(
          (subtotal, count) => subtotal + count,
          0,
        ),
      0,
    ) ?? 0;
  const summaryById = new Map(
    (summary.data?.items ?? []).map((item) => [item.id, item]),
  );
  const openJobs =
    summary.data?.items?.filter((item) => item.status === "Open").length ?? 0;

  function applyStatus(value) {
    setStatus(value);
    setPage(1);
  }
  function applySearch(value) {
    setSearch(value);
    setPage(1);
  }
  const confirmDelete = (job) => {
    if (
      window.confirm(
        `Delete “${job.title}”? Its candidates will also be removed.`,
      )
    )
      remove.mutate(job.id);
  };

  return (
    <div className="space-y-7">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="mb-2 text-xs font-semibold tracking-[0.18em] text-[#5e8b73] uppercase">
            Your workspace
          </p>
          <h1 className="text-3xl font-semibold tracking-[-0.04em]">
            Hiring overview<span className="text-[#6ea386]">.</span>
          </h1>
          <p className="mt-2 text-sm text-stone-500">
            Roles and candidate pipelines at a glance.
          </p>
        </div>
        <Can role="recruiter">
          <Button onClick={() => setShowCreate(true)}>
            <Plus size={16} /> New job
          </Button>
        </Can>
      </div>

      <section
        className="grid gap-4 sm:grid-cols-3"
        aria-label="Hiring overview"
      >
        <Metric
          icon={<BriefcaseBusiness size={17} />}
          label="Open roles"
          value={summary.isLoading ? "—" : openJobs}
          note="Currently accepting candidates"
        />
        <Metric
          icon={<UsersRound size={17} />}
          label="Candidates"
          value={summary.isLoading ? "—" : totalCandidates}
          note="Across matching roles"
        />
        <Metric
          icon={<BriefcaseBusiness size={17} />}
          label="All roles"
          value={summary.isLoading ? "—" : (summary.data?.items?.length ?? 0)}
          note="Open, paused and closed"
        />
      </section>

      <section className="overflow-hidden rounded-3xl border border-stone-200/80 bg-white shadow-sm">
        <div className="flex flex-col gap-4 border-b border-stone-100 px-5 py-5 sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <div>
            <h2 className="text-base font-semibold">Jobs</h2>
            <p className="mt-1 text-xs text-stone-500">
              Review roles and candidate stages.
            </p>
          </div>
          <div className="flex flex-col gap-2 sm:flex-row">
            <label className="relative">
              <span className="sr-only">Search jobs</span>
              <Search
                size={16}
                className="absolute top-1/2 left-3 -translate-y-1/2 text-stone-400"
              />
              <Input
                value={search}
                onChange={(event) => applySearch(event.target.value)}
                placeholder="Search jobs…"
                className="pl-9 sm:w-56"
              />
            </label>
            <label>
              <span className="sr-only">Filter by job status</span>
              <select
                value={status}
                onChange={(event) => applyStatus(event.target.value)}
                className="h-11 w-full rounded-xl border border-stone-200 bg-white px-3 text-sm sm:w-36"
              >
                <option value="">All statuses</option>
                {JOB_STATUSES.map((item) => (
                  <option key={item}>{item}</option>
                ))}
              </select>
            </label>
          </div>
        </div>
        {list.isPending ? (
          <LoadingState label="Loading jobs…" />
        ) : list.isError ? (
          <div className="p-5">
            <ErrorState error={list.error} onRetry={() => list.refetch()} />
          </div>
        ) : list.data.items.length === 0 ? (
          <div className="p-5">
            <EmptyState title="No jobs found">
              Create your first job or adjust the search and status filters.
            </EmptyState>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[760px] text-left text-sm">
              <thead className="bg-stone-50/80 text-[11px] tracking-wide text-stone-500 uppercase">
                <tr>
                  <th className="px-6 py-3 font-semibold">Role</th>
                  <th className="px-4 py-3 font-semibold">Status</th>
                  <th className="px-4 py-3 font-semibold">Candidates</th>
                  {CANDIDATE_STAGES.map((stage) => (
                    <th
                      key={stage}
                      className="px-3 py-3 text-center font-semibold"
                    >
                      {stage}
                    </th>
                  ))}
                  <th className="px-4 py-3" />
                </tr>
              </thead>
              <tbody className="divide-y divide-stone-100">
                {list.data.items.map((job) => (
                  <tr key={job.id} className="hover:bg-stone-50/60">
                    <td className="px-6 py-4">
                      <Link
                        to={`/jobs/${job.id}`}
                        className="font-semibold text-[#245b45] hover:underline"
                      >
                        {job.title}
                      </Link>
                      <p className="mt-1 text-xs text-stone-500">
                        {job.client_name} · {job.location || "Location not set"}
                      </p>
                    </td>
                    <td className="px-4 py-4">
                      <StatusPill status={job.status} />
                    </td>
                    <td className="px-4 py-4 font-semibold">
                      {Object.values(
                        summaryById.get(job.id)?.stage_counts ?? {},
                      ).reduce((sum, count) => sum + count, 0)}
                    </td>
                    {CANDIDATE_STAGES.map((stage) => (
                      <td
                        key={stage}
                        className="px-3 py-4 text-center text-xs text-stone-600"
                      >
                        {summaryById.get(job.id)?.stage_counts?.[stage] ?? 0}
                      </td>
                    ))}
                    <td className="px-4 py-4 text-right">
                      <Can role="recruiter">
                        <div className="flex justify-end gap-2">
                          <button
                            type="button"
                            aria-label={`Edit ${job.title}`}
                            onClick={() => setEditing(job)}
                            className="rounded-lg p-2 text-stone-500 hover:bg-stone-100"
                          >
                            <Pencil size={15} />
                          </button>
                          <button
                            type="button"
                            disabled={remove.isPending}
                            onClick={() => confirmDelete(job)}
                            className="text-xs font-medium text-rose-700 hover:underline"
                          >
                            Delete
                          </button>
                        </div>
                      </Can>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {list.data && list.data.total > PAGE_SIZE && (
          <div className="flex items-center justify-between border-t border-stone-100 px-5 py-4 text-xs text-stone-500">
            <span>
              Page {list.data.page} of{" "}
              {Math.max(1, Math.ceil(list.data.total / PAGE_SIZE))} ·{" "}
              {list.data.total} roles
            </span>
            <div className="flex gap-2">
              <Button
                variant="secondary"
                className="h-9 min-h-9 px-3"
                disabled={page <= 1}
                onClick={() => setPage((value) => value - 1)}
              >
                <ChevronLeft size={15} /> Previous
              </Button>
              <Button
                variant="secondary"
                className="h-9 min-h-9 px-3"
                disabled={page * PAGE_SIZE >= list.data.total}
                onClick={() => setPage((value) => value + 1)}
              >
                Next <ChevronRight size={15} />
              </Button>
            </div>
          </div>
        )}
      </section>
      {showCreate && (
        <CreateJobModal
          onClose={() => setShowCreate(false)}
          onCreated={() => {
            setShowCreate(false);
            setPage(1);
            queryClient.invalidateQueries({ queryKey: queryKeys.jobs.all });
          }}
        />
      )}
      {editing && (
        <CreateJobModal
          job={editing}
          onClose={() => setEditing(null)}
          onCreated={() => {
            setEditing(null);
            queryClient.invalidateQueries({ queryKey: queryKeys.jobs.all });
          }}
        />
      )}
    </div>
  );
}

function Metric({ icon, label, value, note }) {
  return (
    <article className="rounded-2xl border border-stone-200/80 bg-white p-5 shadow-sm">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-stone-500">{label}</span>
        <span className="grid size-8 place-items-center rounded-lg bg-[#edf5ef] text-[#43805e]">
          {icon}
        </span>
      </div>
      <p className="mt-4 text-2xl font-semibold tracking-[-0.03em]">{value}</p>
      <p className="mt-1 text-[11px] text-stone-400">{note}</p>
    </article>
  );
}
function StatusPill({ status }) {
  return (
    <span
      className={`rounded-full px-2.5 py-1 text-[11px] font-semibold ${status === "Open" ? "bg-emerald-100 text-emerald-800" : status === "Closed" ? "bg-stone-100 text-stone-600" : "bg-amber-100 text-amber-800"}`}
    >
      {status}
    </span>
  );
}

function CreateJobModal({ job, onClose, onCreated }) {
  const [form, setForm] = useState({
    title: job?.title ?? "",
    client_name: job?.client_name ?? "",
    location: job?.location ?? "",
    openings: job?.openings ?? 1,
    status: job?.status ?? "Open",
  });
  const [error, setError] = useState("");
  const mutation = useMutation({
    mutationFn: (payload) =>
      job ? updateJob(job.id, payload) : createJob(payload),
    onSuccess: () => {
      toast.success(job ? "Job updated" : "Job created");
      onCreated();
    },
    onError: (reason) => setError(reason.message),
  });
  function submit(event) {
    event.preventDefault();
    const parsed = jobSchema.safeParse(form);
    if (!parsed.success) {
      setError(parsed.error.issues[0]?.message || "Check the form.");
      return;
    }
    setError("");
    mutation.mutate(parsed.data);
  }
  return (
    <Modal title={job ? "Edit job" : "Create a job"} onClose={onClose}>
      <form onSubmit={submit} className="space-y-4">
        <Field label="Job title">
          <Input
            required
            maxLength={200}
            autoFocus
            value={form.title}
            onChange={(event) =>
              setForm({ ...form, title: event.target.value })
            }
          />
        </Field>
        <Field label="Client">
          <Input
            required
            maxLength={200}
            value={form.client_name}
            onChange={(event) =>
              setForm({ ...form, client_name: event.target.value })
            }
          />
        </Field>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Location">
            <Input
              value={form.location}
              onChange={(event) =>
                setForm({ ...form, location: event.target.value })
              }
            />
          </Field>
          <Field label="Openings">
            <Input
              type="number"
              min="1"
              max="1000"
              value={form.openings}
              onChange={(event) =>
                setForm({ ...form, openings: event.target.value })
              }
            />
          </Field>
        </div>
        <Field label="Status">
          <select
            value={form.status}
            onChange={(event) =>
              setForm({ ...form, status: event.target.value })
            }
            className="h-11 w-full rounded-xl border border-stone-200 bg-white px-3 text-sm"
          >
            {JOB_STATUSES.map((item) => (
              <option key={item}>{item}</option>
            ))}
          </select>
        </Field>
        {error && (
          <p role="alert" className="text-sm text-rose-700">
            {error}
          </p>
        )}
        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button disabled={mutation.isPending}>
            {mutation.isPending
              ? "Saving…"
              : job
                ? "Save changes"
                : "Create job"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
function Field({ label, children }) {
  return (
    <label className="block space-y-1.5 text-xs font-semibold text-stone-700">
      {label}
      {children}
    </label>
  );
}
