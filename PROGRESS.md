# TalentDesk Full Stack Integration Progress

Each phase is checked before moving on. Live UI/browser behavior is recorded as unverified when this environment cannot exercise it.

## Phase 1 — Contract audit
- [x] Capture recruiter and viewer API responses from the running backend, including auth, list, mutation, validation, permission, history and upload/ingestion outcomes.
- [x] Add `scripts/check-contract.mjs` and `make contract`; all 21 frontend endpoint operations and four enum sets match live OpenAPI.
- [x] Complete `docs/integration-notes.md` from observed responses and fix the two discovered backend defects: numeric CTC serialization and candidate delete conflicting with append-only history.
- [x] Ruff and 41 PostgreSQL tests pass; live API confirmed numeric CTC, delete 204 and preserved history. `node scripts/check-contract.mjs` passes; the `make contract` wrapper could not be invoked because GNU Make is not installed in this Windows environment.

## Phase 2 — REST integration
- [ ] Resolve all REST contract gaps and update realistic MSW/tests.
- [ ] Verify recruiter and viewer flows; record browser-only gaps honestly.
- [ ] Commit after relevant checks pass.

## Phase 3 — Documents and worker
- [ ] Verify upload, ingestion polling, failure cases and shared volume behavior.
- [ ] Commit after relevant checks pass.

## Phase 4 — Chat and SSE
- [ ] Capture real SSE samples, add parser fixtures/tests, and verify Vite and Nginx paths.
- [ ] Verify refusals and viewer permissions; record unavailable provider checks.
- [ ] Commit after relevant checks pass.

## Phase 5 — Root setup
- [ ] Add root Compose, environment example, Makefile and setup documentation.
- [ ] Verify clean-state root startup and Swagger through the frontend origin.
- [ ] Commit after relevant checks pass.

## Phase 6 — Automation
- [ ] Add smoke script, Playwright flows and path-filtered CI.
- [ ] Run available checks; record external-service limitations.
- [ ] Commit after relevant checks pass.

## Phase 7 — Evaluation and docs
- [ ] Run the ten eval questions against the live configured provider and preserve verbatim outcomes.
- [ ] Complete root README and four-minute demo script.
- [ ] Commit after relevant checks pass.
