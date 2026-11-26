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
- [x] Document endpoints and shapes: upload 202 `{id,status,filename}`, `uploaded_by`, and CRUD contract.
- [x] Single `POST /chat`, `stream` flag, specified SSE names/payloads/headers and JSON response shape.
- [x] `backend/docs/api-contract.md` written; OpenAPI response tested and live SSE entry confirmed by smoke check.
- [x] Paginated job search is exposed on `GET /jobs` for the frontend list.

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
- [x] Delimited untrusted retrieved passages and prompt-injection safeguards.
- [x] RAG edge-case tests (page boundaries, threshold, failed ingestion).

## Workstream C — Agent and /chat

- [x] Exact four requested tools: `count_candidates`, `list_candidates`, `job_summary`, `search_documents`, fuzzy suggestions with exact selection required, and 25-row cap.
- [x] Pydantic argument validation, caller context and authorization in tool handlers, separate tools database URL.
- [x] Verify read-only database role has SELECT only, with no elevated role flags or memberships.
- [x] System prompt policy, untrusted history/doc delimiters, and tool-only TalentDesk fact constraints.
- [x] LLM client abstraction and direct Groq SDK function calling; env-configured provider/model/timeout.
- [x] Verify Groq default `llama-3.3-70b-versatile`; enforce provider timeouts and map rate limits/timeouts to 429/504.
- [x] Structured tool-call logs with args, duration, and status.
- [x] Exact streaming and non-streaming `/chat` contract, including ordered tool/token/source/done events.

## Workstream D — Swagger / OpenAPI

- [x] `/api/docs`, `/api/redoc`, `/api/openapi.json`, API title/description/version, demo credentials, OAuth2 password scheme, tags.
- [x] Route summaries/descriptions, response models, role/error statuses, request examples and shared error schemas are included.
- [x] Document SSE event names and shapes on `/chat`.

## Workstream E — Tests

- [x] Baseline and expanded tests use real Postgres + pgvector; LLM mocked.
- [x] Move-stage rollback/concurrency and append-only trigger.
- [x] Recruiter/viewer authorization is covered for write routes.
- [x] Search/filter/pagination/duplicate email/422 shape.
- [x] Tool authorization/validation/title suggestions/static read-only checks and database write-denial.
- [x] RAG chunking/retrieval, thresholds, status and cleanup tests.
- [x] Contract-accurate SSE ordering/payloads and non-stream response.

## Workstream F — Seed, ops and docs

- [x] Idempotent seed function, recruiter/viewer, 3 jobs, 15 candidates across stages and stage history.
- [x] Compose services and Makefile operations exist; API health checks DB and Redis; request IDs/JSON logging exist.
- [x] Verify seed is idempotent and notice-day data varies across the range.
- [x] Complete `.env.example` comments, README architecture/security tradeoffs/future-work sections.
- [x] Complete 10-question evaluation set and preserve blank `actual_answer` column.
- [x] Align API and worker upload paths with their shared writable volume after live upload exposed an `.env` override mismatch.

## Definition of done

- [x] Compose stack healthy; docs/login/list smoke passes; CRUD and move-stage covered in PostgreSQL tests; live upload reached ready and was deleted.
- [x] Ruff and the full PostgreSQL pytest suite pass.
- [x] API contract and SSE response match live OpenAPI.
- [ ] A live Groq/Gemini chat call is not verified because a real provider key is not part of the test setup; mocked JSON/SSE flow passes.

## Workstream history

- Workstream A: complete; Ruff clean and 34 PostgreSQL tests pass. Commit `16d9fed`.
- Workstream B: complete; Ruff clean and 36 PostgreSQL tests pass. Commit `76b9ee1`.
- Workstreams C–F: implementation and verification complete; 39 PostgreSQL tests pass, 10/10 deterministic evals pass, live Compose smoke and document ingestion pass. Commit pending.
