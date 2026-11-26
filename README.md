# TalentDesk

TalentDesk is a recruiting pipeline with a React web app, FastAPI API, PostgreSQL/pgvector storage, Redis-backed document ingestion, and an optional LLM assistant.

## Architecture

```mermaid
flowchart LR
  B[Browser] -->|same-origin /api| N[Nginx frontend]
  N -->|HTTP and SSE proxy| A[FastAPI API]
  A --> P[(PostgreSQL + pgvector)]
  A --> R[(Redis queue)]
  R --> W[Document worker]
  W --> P
  W --> U[(Shared uploads volume)]
  A --> U
  A -. optional chat provider .-> L[Groq or Gemini]
```

## Run everything with Docker Compose

Requirements: Docker Desktop or Docker Engine with Compose v2, Node.js 22 (for browser tests), and Python 3.12 (for host-side smoke tooling). From the repository root:

```bash
cp .env.example .env
docker compose up --build -d --wait
```

In PowerShell, use `Copy-Item .env.example .env` for the first command. The compose stack starts Postgres, Redis, runs Alembic migrations and demo seeding, then starts the API, document worker, and Nginx-served frontend.

- App: <http://localhost:8080>
- API docs: <http://localhost:8080/api/docs>
- ReDoc: <http://localhost:8080/api/redoc>
- OpenAPI: <http://localhost:8080/api/openapi.json>
- API direct (useful to diagnose proxy issues): <http://localhost:8000/api/health>

Development demo accounts (seeded on first startup):

| Role | Email | Password |
| --- | --- | --- |
| Recruiter | `recruiter@talentdesk.dev` | `Recruiter123!` |
| Viewer | `viewer@talentdesk.dev` | `Viewer123!` |

The API accepts a bearer JWT. The frontend calls relative `/api` URLs, and Nginx forwards both JSON and streaming requests to the API. No browser CORS configuration is needed for this deployment. Do not use the checked-in development secrets for a public deployment; replace the JWT secret, database passwords, and provider credentials.

## Run backend and frontend separately

Start the backend's own Compose stack from `backend/` (`docker compose up --build -d --wait`). Then from `frontend/`, install and run Vite:

```bash
npm ci
npm run dev -- --port 5173
```

Vite proxies `/api` to `http://localhost:8000` by default. Set `VITE_DEV_PROXY_TARGET` before starting Vite if the backend API is elsewhere. The integrated root Compose frontend uses Nginx and `API_UPSTREAM=http://api:8000` instead.

## Configuration

Copy `.env.example` to `.env` for the root stack. It lists database and Redis URLs, JWT lifetime/secret, LLM provider/model and optional API keys, embedding cache/model, upload limits, demo seeding, and the Vite dev proxy. The root Compose file overrides container-internal database, Redis, and upload paths to use service DNS and shared volumes. A blank `GROQ_API_KEY`/`GEMINI_API_KEY` is supported: app and document workflows run, while chat returns a provider-unavailable error. Add a valid provider key to enable live answers. Never commit `.env` or real credentials.

The backend has its own `backend/.env.example`; when running only the backend Compose stack, follow `backend/README.md`. On Linux, host-run Vite can use localhost; a containerized frontend reaching a host-run API may need `host.docker.internal` (or the host's gateway address).

## Checks

```bash
make test-backend
make test-frontend
make contract
make smoke
make test-e2e
```

The `test` Compose profile runs backend tests against a separate `talentdesk_test` database. Frontend tests run lint, Vitest, and production build. Playwright covers recruiter, viewer, upload, and chat-proxy journeys against a running stack. `scripts/check-contract.mjs` compares frontend API methods/enums to the live OpenAPI schema. The smoke script checks health, authentication/authorization, job/candidate stage history, TXT ingestion, and (when a provider key exists) tool and document chat.

On Windows without GNU Make or Bash, the equivalent root setup is:

```powershell
Copy-Item .env.example .env
docker compose up --build -d --wait
node scripts/check-contract.mjs http://localhost:8080/api/openapi.json
```

Run frontend checks with `cd frontend; npm ci; npm run lint; npm test; npm run build`. The smoke runner requires Bash plus Python 3; Git Bash or WSL works. For tests, see `backend/README.md` and `frontend/README.md` for component-specific details.

## Troubleshooting

- **Port in use:** change published ports in root `docker-compose.yml` and use the corresponding URL. The Vite dev server defaults to 5173.
- **Containers cannot resolve the provider or embeddings:** check host/container network access and provider credentials. Initial FastEmbed model download needs network access; subsequent runs use the configured cache.
- **Uploads remain pending:** check `docker compose logs worker`, Redis health, and that API and worker share `uploads_data`.
- **Chat stream appears delayed:** the Nginx location disables response buffering for SSE; inspect `docker compose logs api frontend` and verify the proxy configuration if changing it.
- **Migration/seed failure:** inspect `docker compose logs migrate`; `docker compose up --build` reruns failed dependencies. The seed is development-only and idempotent.
- **Reset all local data:** `make clean` (or `docker compose down -v --remove-orphans`) removes this root stack's database and uploads volumes. It is destructive.

## Integration decisions

See [integration notes](docs/integration-notes.md) for observed API response contracts, role behavior, error shapes, and the browser/backend wiring decisions.

The [assistant evaluation record](eval.md) contains the ten live API outcomes and the mock rubric result. The [four-minute demo script](docs/demo-script.md) provides a guided end-to-end walkthrough.

## License

TalentDesk is distributed under the [MIT License](LICENSE).
