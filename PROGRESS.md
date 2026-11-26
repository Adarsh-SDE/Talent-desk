# TalentDesk Full Stack Integration Progress

Each phase is checked before moving on. Live UI/browser behavior is recorded as unverified when this environment cannot exercise it.

## Phase 1 — Contract audit
- [x] Capture recruiter and viewer API responses from the running backend, including auth, list, mutation, validation, permission, history and upload/ingestion outcomes.
- [x] Add `scripts/check-contract.mjs` and `make contract`; all 21 frontend endpoint operations and four enum sets match live OpenAPI.
- [x] Complete `docs/integration-notes.md` from observed responses and fix the two discovered backend defects: numeric CTC serialization and candidate delete conflicting with append-only history.
- [x] Ruff and 41 PostgreSQL tests pass; live API confirmed numeric CTC, delete 204 and preserved history. `node scripts/check-contract.mjs` passes; GNU Make is not installed here. Commit `0048533`.

## Phase 2 — REST integration
- [x] Resolve REST contract gaps, use realistic job list/summary payloads, normalize expiry handling, and cover filters, pagination, stage refresh, duplicate email and role gating.
- [x] Playwright passes recruiter create/edit/delete job and candidate, duplicate-email 409, move-stage/history, live upload/worker-ready, streamed chat (mocked), viewer read/chat/write-denial, logout/session restore and tampered-token 401 redirect.
- [x] Concurrent same-stage DB coverage verifies one success, one clear 409 and one history event; Ruff and 42 PostgreSQL tests pass. Frontend lint, 19 component/API tests, build, formatting and three Playwright tests pass. Commit `84e8646`.

## Phase 3 — Documents and worker
- [x] Browser uploads TXT and valid one-page PDF; API returns 202 `pending`; UI polling reaches `ready`; invalid type and oversized inputs show friendly errors; corrupt PDF reaches `failed` with its error shown.
- [x] Worker logs confirm successful RQ jobs and corrupt-PDF failure. The worker ingests API uploads through the shared volume. Full Playwright suite passes (3 tests). Commit `afc001b`.

## Phase 4 — Chat and SSE
- [x] Capture three raw SSE bodies from Nginx for tool, document and unknown-fact prompts; add fixture-based parsing and mid-event byte-split tests. These are real `llm_unavailable` frames because this environment has no provider key.
- [x] Live browser tests confirm SSE error/Retry behavior through Nginx and Vite. Nginx proxy buffering/cache are disabled and backend supplies `X-Accel-Buffering: no`; 22 frontend tests and all 4 Playwright tests pass.
- [ ] Successful live tokens/tool calls/citations and unknown-fact, deletion and prompt-injection refusals remain unverified until a real Groq/Gemini key is configured. Mocked stream displays tokens, tool chips, and citation snippets; viewer can chat and direct viewer document upload returns 403.
- [x] Commit `0f0db44`.

## Phase 5 — Root setup
- [x] Add root Compose, environment example, Makefile and setup documentation, including integrated API/docs URLs, separate-stack development, configuration, tests and troubleshooting.
- [x] Clean-state root Compose startup passed with a freshly copied `.env`; API and frontend became healthy. Swagger UI and OpenAPI returned 200 through `http://localhost:8080`; live contract check passed (21 operations, four enums).
- [x] Commit `00e1420`.

## Phase 6 — Automation
- [x] Add a host-run smoke script for health, auth/roles, job/candidate stage history, TXT ingestion, cleanup, and optional provider-backed chat assertions. Existing Playwright journeys cover recruiter, viewer, upload, tampered auth, and SSE proxy flows. Add path-filtered GitHub Actions jobs for backend PostgreSQL tests, frontend checks, and Compose smoke + browser integration.
- [x] Smoke passed (chat key absence reported as a skip); backend Compose tests: 42 passed; frontend: lint, 22 Vitest tests, build and formatting passed; fresh root stack Playwright: 4 passed. Root contract check passed. GNU Make is unavailable in this Windows environment; equivalent commands were run directly.
- [x] Commit `dad53e7`.

## Phase 7 — Evaluation and docs
- [x] Send all ten eval prompts to the live API and preserve each verbatim response plus a one-line diagnosis in `backend/evals/cases.json`; all returned HTTP 502 `llm_unavailable` because `GROQ_API_KEY` is empty. Successful provider answers, citations, and refusal behavior remain unverified until a real provider key is configured.
- [x] Mock assistant rubric passes 10/10 using isolated PostgreSQL. Complete root README, four-minute demo script, and human-readable `eval.md`.
- [x] Commit after relevant checks pass.
