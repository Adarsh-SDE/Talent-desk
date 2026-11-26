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

- [ ] Lists use `{items,total,page,page_size}` with page size max 100 and retain prior page during fetch.
- [ ] Central enums and API response types/schema agree with backend; capture differences in `docs/integration-notes.md`.
- [ ] Normalize errors and prevent retries for 4xx.
- [x] Parse every chat SSE frame in `api/sse.js`, including split chunks, multiline data, comments and malformed JSON.

## Phase 2 — Jobs

- [ ] Jobs summary card/table, stage counts, status filter, debounced title search and pagination.
- [ ] Recruiter-only create/edit/delete dialogs with confirmation and validation.
- [ ] Job detail route, loading/empty/error states and tests.

## Phase 3 — Job detail and candidates

- [ ] Stage counts and candidate list/filter/debounced search/pagination.
- [ ] Recruiter-only candidate create/edit/delete/move-stage controls and duplicate-email field errors.
- [ ] History timeline drawer with loading/empty/error states.
- [ ] Central query-key factory and mutation invalidation rules.
- [ ] Tests cover move-stage and duplicate-email flows.

## Phase 4 — Documents

- [ ] All-role document list and recruiter-only PDF/TXT drag-and-drop upload / delete.
- [ ] Client-side size validation and status/error states.
- [ ] Poll only while one or more documents are pending/processing; tests cover start/stop and role gating.

## Phase 5 — Chat

- [ ] Responsive collapsible authenticated chat panel, composer, history, empty-state examples, stop/new chat/retry.
- [ ] SSE reader and parser, streaming tokens, tool status chips, citations with expandable snippets.
- [ ] Safe lightweight Markdown, cleanup on unmount, accessible live updates.
- [ ] Parser and hook tests cover split/multiline/malformed events, tokens, chips, citations, abort and retry.

## Phase 6 — Quality, Docker and docs

- [ ] Loading skeletons, empty calls to action, retryable errors, pending states, confirmations, keyboard/focus accessibility.
- [ ] Viewer controls hidden; 403 surfaced to user; theme toggle honors system; responsive at 360 px; 404 and route error boundary.
- [ ] Docker/Nginx proxy, streaming, gzip/cache/security headers, health endpoint and env config audited.
- [ ] README covers setup, env, folder map, JS/JSDoc/Zod, token storage, cache strategy, SSE, and future work.
- [ ] Full recruiter and viewer flow verified against backend; no secrets committed.

## Definition of done

- [ ] No `.ts` or `.tsx` files remain; lint, tests and build pass.
- [ ] Full recruiter/viewer flow works through jobs, candidates, stage history, documents and streamed chat.
- [ ] Every checklist item above is complete or marked with an explicit unverified limitation.

## Phase history

- Phase 0: no `.ts`/`.tsx` or direct TS tooling remains; lint, 4 auth tests, build, clean Linux Docker install, live Vite-proxy login and Nginx login pass. Commit pending.
