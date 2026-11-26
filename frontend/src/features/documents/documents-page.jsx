import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  ChevronLeft,
  ChevronRight,
  FileText,
  LoaderCircle,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { useRef, useState } from "react";
import { toast } from "sonner";
import { Can } from "@/app/guards/require-auth";
import { deleteDocument, listDocuments, uploadDocument } from "@/api/endpoints";
import { Button } from "@/components/ui/button";
import { EmptyState, ErrorState, LoadingState } from "@/components/async-state";
import { queryKeys } from "@/lib/query-keys";
import { shouldPollDocuments } from "@/features/documents/polling";

const MAX_FILE_SIZE =
  Number(import.meta.env.VITE_MAX_UPLOAD_MB || 10) * 1024 * 1024;
const PAGE_SIZE = 10;

export function DocumentsPage() {
  const qc = useQueryClient();
  const fileInput = useRef(null);
  const [dragging, setDragging] = useState(false);
  const [page, setPage] = useState(1);
  const documents = useQuery({
    queryKey: queryKeys.documents.list({ page: 1, page_size: 100 }),
    queryFn: () => listDocuments({ page: 1, page_size: 100 }),
    refetchInterval: shouldPollDocuments,
  });
  const upload = useMutation({
    mutationFn: uploadDocument,
    onSuccess: () => {
      toast.success("Document uploaded; processing has started");
      qc.invalidateQueries({ queryKey: queryKeys.documents.all });
    },
    onError: (error) => toast.error(error.message || "Upload failed"),
  });
  const remove = useMutation({
    mutationFn: deleteDocument,
    onSuccess: () => {
      toast.success("Document deleted");
      if (page > 1 && documents.data?.items.length === 1) setPage(page - 1);
      qc.invalidateQueries({ queryKey: queryKeys.documents.all });
    },
    onError: (error) => toast.error(error.message),
  });

  function selectFile(file) {
    if (!file) return;
    if (!/\.(pdf|txt)$/i.test(file.name)) {
      toast.error("Choose a PDF or TXT file");
      return;
    }
    if (file.size > MAX_FILE_SIZE) {
      toast.error(
        `File must be smaller than ${Math.floor(MAX_FILE_SIZE / 1024 / 1024)} MB`,
      );
      return;
    }
    upload.mutate(file);
  }
  function confirmDelete(doc) {
    if (window.confirm(`Delete ${doc.filename}?`)) remove.mutate(doc.id);
  }
  const pageItems =
    documents.data?.items.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE) ?? [];

  return (
    <div className="space-y-6">
      <header>
        <p className="text-xs font-semibold tracking-[0.15em] text-emerald-800 uppercase">
          Knowledge library
        </p>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight">
          Documents<span className="text-[#6ea386]">.</span>
        </h1>
        <p className="mt-2 text-sm text-stone-500">
          Upload hiring documents so the assistant can find relevant passages.
        </p>
      </header>
      <Can role="recruiter">
        <div
          onDragEnter={(event) => {
            event.preventDefault();
            setDragging(true);
          }}
          onDragOver={(event) => event.preventDefault()}
          onDragLeave={(event) => {
            if (!event.currentTarget.contains(event.relatedTarget))
              setDragging(false);
          }}
          onDrop={(event) => {
            event.preventDefault();
            setDragging(false);
            selectFile(event.dataTransfer.files?.[0]);
          }}
          className={`rounded-3xl border-2 border-dashed p-8 text-center transition ${dragging ? "border-emerald-600 bg-emerald-50" : "border-stone-300 bg-white"}`}
        >
          <span className="mx-auto grid size-12 place-items-center rounded-2xl bg-emerald-50 text-emerald-800">
            <UploadCloud size={23} />
          </span>
          <h2 className="mt-4 font-semibold">Drop a document to upload</h2>
          <p className="mt-1 text-sm text-stone-500">
            PDF or TXT - up to {Math.floor(MAX_FILE_SIZE / 1024 / 1024)} MB
          </p>
          <input
            ref={fileInput}
            type="file"
            accept=".pdf,.txt,application/pdf,text/plain"
            className="sr-only"
            onChange={(event) => {
              selectFile(event.target.files?.[0]);
              event.target.value = "";
            }}
          />
          <Button
            className="mt-4"
            disabled={upload.isPending}
            onClick={() => fileInput.current?.click()}
          >
            {upload.isPending ? (
              <>
                <LoaderCircle size={16} className="animate-spin" /> Uploading...
              </>
            ) : (
              "Choose file"
            )}
          </Button>
        </div>
      </Can>
      <section className="overflow-hidden rounded-3xl border border-stone-200 bg-white shadow-sm">
        <div className="border-b border-stone-100 px-5 py-4">
          <h2 className="font-semibold">Uploaded files</h2>
          <p className="mt-1 text-xs text-stone-500">
            Processing status updates automatically.
          </p>
        </div>
        {documents.isPending ? (
          <LoadingState label="Loading documents..." />
        ) : documents.isError ? (
          <div className="p-5">
            <ErrorState
              error={documents.error}
              onRetry={() => documents.refetch()}
            />
          </div>
        ) : documents.data.items.length === 0 ? (
          <div className="p-5">
            <EmptyState title="No documents yet">
              {"Recruiters can upload a PDF or text file for semantic search."}
            </EmptyState>
          </div>
        ) : (
          <div className="divide-y divide-stone-100">
            {pageItems.map((doc) => (
              <article
                key={doc.id}
                className="flex flex-wrap items-center justify-between gap-4 px-5 py-4"
              >
                <div className="flex min-w-0 items-center gap-3">
                  <span className="grid size-10 shrink-0 place-items-center rounded-xl bg-stone-100 text-stone-600">
                    <FileText size={18} />
                  </span>
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold">
                      {doc.filename}
                    </p>
                    <p className="mt-1 text-xs text-stone-500">
                      Uploaded by {doc.uploaded_by?.email ?? "Unknown"} -{" "}
                      {new Date(doc.created_at).toLocaleDateString()}
                      {doc.page_count ? ` - ${doc.page_count} pages` : ""}
                    </p>
                    {doc.error && (
                      <p role="alert" className="mt-1 text-xs text-rose-700">
                        {doc.error}
                      </p>
                    )}
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <Status status={doc.status} />
                  <Can role="recruiter">
                    <button
                      type="button"
                      aria-label={`Delete ${doc.filename}`}
                      disabled={remove.isPending}
                      onClick={() => confirmDelete(doc)}
                      className="rounded-lg p-2 text-rose-700 hover:bg-rose-50"
                    >
                      <Trash2 size={16} />
                    </button>
                  </Can>
                </div>
              </article>
            ))}
          </div>
        )}
        {documents.data?.total > PAGE_SIZE && (
          <div className="flex items-center justify-between border-t border-stone-100 px-5 py-4 text-xs text-stone-500">
            <span>
              Page {page} of {Math.ceil(documents.data.total / PAGE_SIZE)} -{" "}
              {documents.data.total} files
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
                disabled={page * PAGE_SIZE >= documents.data.total}
                onClick={() => setPage((value) => value + 1)}
              >
                Next <ChevronRight size={15} />
              </Button>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}

function Status({ status }) {
  const styles = {
    ready: "bg-emerald-100 text-emerald-800",
    failed: "bg-rose-100 text-rose-800",
    pending: "bg-amber-100 text-amber-800",
    processing: "bg-sky-100 text-sky-800",
  };
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-semibold ${styles[status] ?? "bg-stone-100 text-stone-700"}`}
    >
      {["pending", "processing"].includes(status) && (
        <LoaderCircle size={12} className="animate-spin" />
      )}
      {status}
    </span>
  );
}
