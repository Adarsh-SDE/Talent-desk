# Frontend Completion Progress

Audit date: 2026-11-26. Status reflects the code at the start of the JavaScript conversion and feature-completion task.

Legend: **Done** = present and verified; **Todo** = not yet built; **Fix** = present but does not meet this request; **Unverified** = needs live evidence.

## Step 0 — Audit

- [x] Read the existing app, routes, API client, tests, config, Docker and README.
- [x] Baseline `npm run lint`, `npm test`, and `npm run build` pass (4 auth tests); build emits a 554 kB main-chunk advisory.
- [x] Live backend `/api/health` responds HTTP 200.
- [x] Vite app served HTTP 200; login through Vite proxy and authenticated `/me` returned recruiter profile.
- [x] Update this checklist after each phase.

## Phase 0 — TypeScript to JavaScript

- [x] Convert all `.ts` / `.tsx` source, config, tests and setup to `.js` / `.jsx`; removed `.d.ts` and TypeScript-only syntax.
- [x] Remove TypeScript, `@types/*`, `typescript-eslint`, `openapi-typescript`, generated schema and TS config files.
- [x] Use frozen JS constants for enums and define stages, status, roles, document states and stage colors once.
- [x] Replace OpenAPI client with single fetch client, JSON/form helpers, bearer injection, 401 cleanup/redirect and normalized `ApiError`.
- [x] Add endpoint functions with JSDoc, JSDoc typedefs, form Zod schemas, and critical response schemas.
- [x] Configure JS ESLint flat config, React hooks/refresh, Prettier, `jsconfig.json`, Vite alias, Docker build and scripts.
- [x] Baseline behavior preserved; lint, 4 tests, build and live login pass.
- [x] Clean Linux `npm ci` in Docker and Nginx `/healthz`, SPA route, login and `/me` verified.

## Contract integration

- [x] Lists use `{items,total,page,page_size}` with page size max 100 and retain prior page during fetch.
- [x] Central enums and API response types/schema agree with backend; capture differences in `docs/integration-notes.md`.
- [x] Normalize errors and prevent retries for 4xx.
- [x] Parse every chat SSE frame in `api/sse.js`, including split chunks, multiline data, comments and malformed JSON.

## Phase 2 — Jobs

- [x] Jobs summary card/table, stage counts, status filter, debounced title search and pagination.
- [x] Recruiter-only create/edit/delete dialogs with confirmation and validation.
- [x] Job detail route, loading/empty/error states and tests.

## Phase 3 — Job detail and candidates

- [x] Stage counts and candidate list/filter/debounced search/pagination.
- [x] Recruiter-only candidate create/edit/delete/move-stage controls and duplicate-email field errors.
- [x] History timeline drawer with loading/empty/error states.
- [x] Central query-key factory and mutation invalidation rules.
- [x] Tests cover move-stage and duplicate-email flows.

## Phase 4 — Documents

- [x] All-role document list and recruiter-only PDF/TXT drag-and-drop upload / delete.
- [x] Client-side size validation and status/error states.
- [x] Poll only while one or more documents are pending/processing; tests cover start/stop and role gating.

## Phase 5 — Chat

- [x] Responsive collapsible authenticated chat panel, composer, history, empty-state examples, stop/new chat/retry.
- [x] SSE reader and parser, streaming tokens, tool status chips, citations with expandable snippets.
- [x] Safe lightweight Markdown, cleanup on unmount, accessible live updates.
- [x] Parser and hook tests cover split/multiline/malformed events, tokens, chips, citations, abort and retry.

## Phase 6 — Quality, Docker and docs

- [x] Loading skeletons, empty calls to action, retryable errors, pending states, confirmations, keyboard/focus accessibility.
- [x] Viewer controls hidden; 403 surfaced to user; theme toggle honors system; responsive layout CSS, 404 and route error boundary.
- [x] Docker/Nginx proxy, streaming, gzip/cache/security headers, health endpoint and env config audited.
- [x] README covers setup, env, folder map, JS/JSDoc/Zod, token storage, cache strategy, SSE, and future work.
- [x] Docker/Nginx health, SPA fallback, proxy, headers and live backend integration verified; full interactive 360px recruiter/viewer browser walkthrough remains unverified.

## Definition of done

- [x] No `.ts` or `.tsx` files remain; lint, tests and build pass.
- [ ] Full interactive recruiter/viewer browser flow through every feature is unverified; feature tests and live Docker API/UI smoke checks pass.
- [x] Every checklist item above is complete or marked with an explicit unverified limitation.

## Phase history

- Phases 2–6: jobs, candidates, documents, chat, contract integration, accessibility and Nginx are complete; lint, format check, build and 16 component/API tests pass. Docker UI health, route fallback and backend proxy smoke pass. Full interactive browser walkthrough is unverified. Commit pending.
- Phase 0: no `.ts`/`.tsx` or direct TS tooling remains; clean Linux Docker install and live login passed in commit `a40c92a`.
