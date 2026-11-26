# Backend Completion Progress

Audit date: 2026-11-26. Status reflects the code and live Compose stack at the start of this completion run.

Legend: **Done** = verified in code or running stack; **Todo** = missing; **Fix** = present but does not meet this request's pinned contract; **Unverified** = needs execution evidence.

## Step 0 — Audit

- [x] Read existing backend routes, schemas, repositories, services, migrations, tests, and Compose setup.
- [x] `docker compose up --build -d` starts db, redis, migration, api, and worker.
- [x] Baseline tests passed: 29 tests; fixed dev image PATH so Ruff is executable.
- [x] Checklist is updated as workstreams are completed.

## Pinned API contract

- [x] `/api` prefix, ISO datetime serialization, JSON numeric CTC, exact enum values, generic pagination model.
- [x] List pagination defaults to 20 on jobs and candidates; max 100.
- [x] Normalize FastAPI validation details to `{field, message}`.
- [x] Duplicate-email 409 response includes contract code and field detail.
- [x] `GET /jobs/summary` contract with `items`, camel-case stage keys, `status` and `search` filters; grouped query includes all stages.
- [x] `GET /candidates/{id}/history` nested `changed_by`, wrapped `items`, newest-first order.
- [ ] Document endpoints and shapes: upload 202 `{id,status,filename}`, `uploaded_by`, and CRUD contract.
- [ ] Single `POST /chat`, `stream` flag, specified SSE names/payloads/headers and JSON response shape (current separate `/chat` + `/chat/stream`, differing event shapes).
- [ ] `backend/docs/api-contract.md` written and matched against live OpenAPI.

## Workstream A — Jobs and candidates

- [x] CRUD, filters, pagination, read auth and recruiter-only write auth exist.
- [x] Job search filter and exact jobs summary response.
- [x] Candidate search uses case-insensitive name/email matching; candidate email database uniqueness exists.
- [x] Candidate update duplicate email handling and standardized details.
- [x] Move-stage row lock, one event, transaction, same-stage rejection.
- [x] Append-only Postgres update/delete triggers exist in initial migration.
- [x] Move-stage rollback and concurrent move history coverage.
- [x] History output/order contract.

## Workstream B — Documents, worker and RAG

- [x] PDF/TXT extension and size validation, shared upload volume, pending row, RQ enqueue, worker service.
- [x] Idempotent ingestion, page-aware PDF/TXT parsing and chunking, fastembed model cache in Docker, cosine search with threshold.
- [x] RQ retry/backoff configuration; worker runs with scheduler and depends on healthy Redis/database migration.
- [x] Exact upload/document response contract and deletion/chunk cleanup evidence.
- [x] Structured citations and explicit no-relevant-passages behavior.
- [ ] Delimited untrusted retrieved passages and prompt-injection safeguards.
- [x] RAG edge-case tests (page boundaries, threshold, failed ingestion).

## Workstream C — Agent and /chat

- [ ] Exact four requested tools: `count_candidates`, `list_candidates`, `job_summary`, `search_documents`, job-title disambiguation, and 25-row cap (current tool names/arguments differ).
- [x] Pydantic argument validation, caller context and authorization in tool handlers, separate tools database URL.
- [ ] Verify read-only database role has SELECT only, including no inherited write privileges.
- [ ] System prompt policy and tool-only source constraints.
- [x] LLM client abstraction and direct Groq SDK function calling; env-configured provider/model/timeout.
- [ ] Confirm current Groq model default and enforce request timeout/rate-limit mapping.
- [ ] Structured tool-call logs with args and latency.
- [ ] Exact streaming and non-streaming `/chat` contract.

## Workstream D — Swagger / OpenAPI

- [x] `/api/docs`, `/api/redoc`, `/api/openapi.json`, API title/description/version, demo credentials, OAuth2 password scheme, tags.
- [ ] Consistent summaries, descriptions, response models, 401/403/404/409/422 docs and examples on every route.
- [ ] Document SSE event names and shapes on `/chat`.

## Workstream E — Tests

- [x] Baseline and expanded tests use real Postgres + pgvector; LLM mocked.
- [x] Move-stage rollback/concurrency and append-only trigger.
- [ ] All write-role routes parameterized (remaining Workstream E).
- [ ] Search/filter/pagination/duplicate email/422 shape.
- [ ] Tool authorization/validation/disambiguation/static read-only checks and DB write-denial.
- [ ] RAG ingestion/retriever tests.
- [ ] Contract-accurate SSE ordering/payloads and non-stream response.

## Workstream F — Seed, ops and docs

- [x] Idempotent seed function, recruiter/viewer, 3 jobs, 15 candidates across stages and stage history.
- [x] Compose services and Makefile operations exist; API health checks DB and Redis; request IDs/JSON logging exist.
- [ ] Verify seed is idempotent and correct varied notice-day coverage.
- [ ] Complete `.env.example` comments, README design/architecture/auth tradeoff/future-work sections.
- [ ] Complete 10-question evaluation set and preserve blank actual-answer column.

## Definition of done

- [ ] Full Compose stack healthy; Swagger flow, CRUD, move-stage, document-to-ready, and chat verified.
- [ ] `pytest` and `ruff check` pass.
- [ ] API contract document matches live OpenAPI.
- [ ] Every checklist item above is done or clearly marked with an unverified limitation.

## Workstream history

- Workstream A: complete; Ruff clean and 34 PostgreSQL tests pass. Commit `16d9fed`.
- Workstream B: complete; Ruff clean and 36 PostgreSQL tests pass. Commit pending.
