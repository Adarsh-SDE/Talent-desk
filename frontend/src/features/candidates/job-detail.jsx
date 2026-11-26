import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Clock3, Pencil, Plus, Search, Trash2 } from "lucide-react";
import { Link, useParams } from "react-router";
import { toast } from "sonner";
import { Can } from "@/app/guards/require-auth";
import {
  getHistory,
  getJob,
  getJobsSummary,
  listCandidates,
  moveStage,
  createCandidate,
  updateCandidate,
  deleteCandidate,
} from "@/api/endpoints";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  EmptyState,
  ErrorState,
  LoadingState,
  Modal,
} from "@/components/async-state";
import { CANDIDATE_STAGES, STAGE_COLORS } from "@/lib/constants";
import { candidateSchema } from "@/lib/schemas";
import { queryKeys } from "@/lib/query-keys";
import { useDebouncedValue } from "@/lib/use-debounced-value";

const PAGE_SIZE = 10;

export function JobDetail() {
  const { jobId: idText } = useParams();
  const jobId = Number(idText);
  const qc = useQueryClient();
  const [stage, setStage] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [editing, setEditing] = useState(null);
  const [historyId, setHistoryId] = useState(null);
  const [showCreate, setShowCreate] = useState(false);
  const debouncedSearch = useDebouncedValue(search);
  const params = useMemo(
    () => ({
      job_id: jobId,
      stage: stage || undefined,
      search: debouncedSearch || undefined,
      page,
      page_size: PAGE_SIZE,
    }),
    [jobId, stage, debouncedSearch, page],
  );
  const job = useQuery({
    queryKey: queryKeys.jobs.detail(jobId),
    queryFn: () => getJob(jobId),
    enabled: Number.isInteger(jobId) && jobId > 0,
  });
  const summary = useQuery({
    queryKey: queryKeys.jobs.summary({}),
    queryFn: () => getJobsSummary(),
  });
  const candidates = useQuery({
    queryKey: queryKeys.candidates.list(params),
    queryFn: () => listCandidates(params),
    placeholderData: (previous) => previous,
  });
  const refresh = () => {
    qc.invalidateQueries({ queryKey: queryKeys.candidates.all });
    qc.invalidateQueries({ queryKey: queryKeys.jobs.all });
    qc.invalidateQueries({ queryKey: queryKeys.jobs.detail(jobId) });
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
  const summaryJob = summary.data?.items?.find((item) => item.id === jobId);

  if (job.isPending) return <LoadingState label="Loading job…" />;
  if (job.isError)
    return <ErrorState error={job.error} onRetry={() => job.refetch()} />;
  if (!job.data)
    return (
      <EmptyState title="Job not found">
        <Link to="/jobs" className="text-sky-800 underline">
          Back to jobs
        </Link>
      </EmptyState>
    );

  return (
    <div className="space-y-6">
      <Link
        to="/jobs"
        className="inline-flex items-center gap-2 text-sm font-medium text-stone-500 hover:text-stone-900"
      >
        <ArrowLeft size={16} /> All jobs
      </Link>
      <header className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="text-xs font-semibold tracking-[0.15em] text-sky-800 uppercase">
            {job.data.client_name} · {job.data.location || "Location not set"}
          </p>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight">
            {job.data.title}
          </h1>
          <p className="mt-2 text-sm text-stone-500">
            {job.data.openings} opening{job.data.openings === 1 ? "" : "s"} ·{" "}
            {job.data.status}
          </p>
        </div>
        <Can role="recruiter">
          <Button onClick={() => setShowCreate(true)}>
            <Plus size={16} /> Add candidate
          </Button>
        </Can>
      </header>
      <section
        className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6"
        aria-label="Candidate stages"
      >
        {CANDIDATE_STAGES.map((item) => (
          <article
            key={item}
            className="rounded-2xl border border-stone-200 bg-white p-4"
          >
            <p className="text-[11px] text-stone-500">{item}</p>
            <p className="mt-2 text-xl font-semibold">
              {summaryJob?.stage_counts?.[item] ?? "—"}
            </p>
          </article>
        ))}
      </section>
      <section className="overflow-hidden rounded-3xl border border-stone-200 bg-white shadow-sm">
        <div className="flex flex-col justify-between gap-3 border-b border-stone-100 p-5 sm:flex-row sm:items-center">
          <div>
            <h2 className="font-semibold">Candidates</h2>
            <p className="mt-1 text-xs text-stone-500">
              Move candidates through the hiring pipeline.
            </p>
          </div>
          <div className="flex flex-col gap-2 sm:flex-row">
            <label className="relative">
              <span className="sr-only">Search candidates</span>
              <Search
                size={16}
                className="absolute top-1/2 left-3 -translate-y-1/2 text-stone-400"
              />
              <Input
                value={search}
                onChange={(event) => {
                  setSearch(event.target.value);
                  setPage(1);
                }}
                placeholder="Name or email…"
                className="pl-9 sm:w-56"
              />
            </label>
            <label>
              <span className="sr-only">Filter stage</span>
              <select
                value={stage}
                onChange={(event) => {
                  setStage(event.target.value);
                  setPage(1);
                }}
                className="h-11 w-full rounded-xl border border-stone-200 bg-white px-3 text-sm sm:w-40"
              >
                <option value="">All stages</option>
                {CANDIDATE_STAGES.map((item) => (
                  <option key={item}>{item}</option>
                ))}
              </select>
            </label>
          </div>
        </div>
        {candidates.isPending ? (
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
            <EmptyState title="No candidates here yet">
              Add a candidate or change the filters to see other people.
            </EmptyState>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[800px] text-left text-sm">
              <thead className="bg-stone-50 text-xs text-stone-500">
                <tr>
                  <th className="px-5 py-3">Candidate</th>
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
                      <div className="flex flex-wrap items-center gap-2">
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
                          onClick={() => setHistoryId(person.id)}
                          className="inline-flex items-center gap-1 rounded-lg px-2 py-2 text-xs font-medium text-stone-600 hover:bg-stone-100"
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
          jobId={jobId}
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
          jobId={jobId}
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

export function CandidateModal({ jobId, candidate, jobs, onClose, onSaved }) {
  const [fields, setFields] = useState({
    name: candidate?.name ?? "",
    email: candidate?.email ?? "",
    phone: candidate?.phone ?? "",
    current_ctc: candidate?.current_ctc ?? "",
    expected_ctc: candidate?.expected_ctc ?? "",
    notice_days: candidate?.notice_days ?? 0,
    job_id: candidate?.job_id ?? jobId ?? jobs?.[0]?.id ?? "",
    stage: candidate?.stage ?? "Applied",
  });
  const [error, setError] = useState("");
  const [fieldErrors, setFieldErrors] = useState({});
  const mutation = useMutation({
    mutationFn: (payload) =>
      candidate
        ? updateCandidate(candidate.id, payload)
        : createCandidate(payload),
    onSuccess: () => {
      toast.success(candidate ? "Candidate updated" : "Candidate added");
      onSaved();
    },
    onError: (reason) => {
      setFieldErrors(
        Object.fromEntries(
          (reason.details ?? []).map((item) => [item.field, item.message]),
        ),
      );
      setError(reason.details?.length ? "" : reason.message);
      if (reason.code === "duplicate_email")
        toast.error("That email already belongs to another candidate");
    },
  });
  function submit(event) {
    event.preventDefault();
    const parsed = candidateSchema.safeParse({
      ...fields,
      current_ctc: fields.current_ctc === "" ? null : fields.current_ctc,
      expected_ctc: fields.expected_ctc === "" ? null : fields.expected_ctc,
      phone: fields.phone || null,
    });
    if (!parsed.success) {
      setError("Check the highlighted form values.");
      setFieldErrors(
        Object.fromEntries(
          parsed.error.issues.map((issue) => [
            String(issue.path[0]),
            issue.message,
          ]),
        ),
      );
      return;
    }
    const values = parsed.data;
    if (candidate) {
      delete values.stage;
      mutation.mutate(values);
    } else mutation.mutate(values);
  }
  const change = (key) => (event) =>
    setFields((current) => ({ ...current, [key]: event.target.value }));
  return (
    <Modal
      title={candidate ? "Edit candidate" : "Add a candidate"}
      onClose={onClose}
    >
      <form onSubmit={submit} className="grid gap-4 sm:grid-cols-2">
        <Field label="Full name" error={fieldErrors.name}>
          <Input
            autoFocus
            required
            value={fields.name}
            onChange={change("name")}
          />
        </Field>
        <Field label="Email" error={fieldErrors.email}>
          <Input
            type="email"
            required
            value={fields.email}
            aria-invalid={Boolean(fieldErrors.email)}
            onChange={change("email")}
          />
        </Field>
        <Field label="Phone" error={fieldErrors.phone}>
          <Input value={fields.phone} onChange={change("phone")} />
        </Field>
        <Field label="Notice days" error={fieldErrors.notice_days}>
          <Input
            type="number"
            min="0"
            max="365"
            value={fields.notice_days}
            onChange={change("notice_days")}
          />
        </Field>
        <Field label="Current CTC" error={fieldErrors.current_ctc}>
          <Input
            type="number"
            min="0"
            step="0.01"
            value={fields.current_ctc}
            onChange={change("current_ctc")}
          />
        </Field>
        <Field label="Expected CTC" error={fieldErrors.expected_ctc}>
          <Input
            type="number"
            min="0"
            step="0.01"
            value={fields.expected_ctc}
            onChange={change("expected_ctc")}
          />
        </Field>
        {!candidate && !jobs && (
          <Field label="Starting stage">
            <select
              value={fields.stage}
              onChange={change("stage")}
              className="h-11 w-full rounded-xl border border-stone-200 bg-white px-3 text-sm"
            >
              {CANDIDATE_STAGES.map((item) => (
                <option key={item}>{item}</option>
              ))}
            </select>
          </Field>
        )}
        {jobs && jobs.length > 0 && (
          <Field label="Job">
            <select
              required
              value={fields.job_id}
              onChange={change("job_id")}
              className="h-11 w-full rounded-xl border border-stone-200 bg-white px-3 text-sm"
            >
              {jobs.map((job) => (
                <option key={job.id} value={job.id}>
                  {job.title}
                </option>
              ))}
            </select>
          </Field>
        )}
        {error && (
          <p role="alert" className="text-sm text-rose-700 sm:col-span-2">
            {error}
          </p>
        )}
        <div className="flex justify-end gap-2 sm:col-span-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button disabled={mutation.isPending}>
            {mutation.isPending ? "Saving…" : "Save candidate"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}

export function HistoryModal({ candidateId, onClose }) {
  const history = useQuery({
    queryKey: queryKeys.candidates.history(candidateId),
    queryFn: () => getHistory(candidateId),
  });
  return (
    <Modal title="Stage history" onClose={onClose}>
      {history.isPending ? (
        <LoadingState label="Loading history…" />
      ) : history.isError ? (
        <ErrorState error={history.error} onRetry={() => history.refetch()} />
      ) : history.data.items.length === 0 ? (
        <EmptyState title="No history yet">
          Stage changes will appear here.
        </EmptyState>
      ) : (
        <ol className="relative space-y-4 border-l border-stone-200 pl-5">
          {history.data.items.map((event) => (
            <li key={event.id} className="relative">
              <span className="absolute top-1.5 -left-[25px] size-2.5 rounded-full bg-sky-600" />
              <p className="text-sm font-semibold">
                {event.from_stage ?? "Created"} → {event.to_stage}
              </p>
              <p className="mt-1 text-xs text-stone-500">
                {new Date(event.created_at).toLocaleString()} ·{" "}
                {event.changed_by.email}
              </p>
            </li>
          ))}
        </ol>
      )}
    </Modal>
  );
}
function Field({ label, children, error }) {
  return (
    <label className="block space-y-1.5 text-xs font-semibold text-stone-700">
      {label}
      {children}
      {error && (
        <span role="alert" className="block font-normal text-rose-700">
          {error}
        </span>
      )}
    </label>
  );
}
