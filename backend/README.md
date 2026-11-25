# TalentDesk Backend

FastAPI backend for a recruitment tracker with job/candidate management, PDF/TXT document ingestion, local pgvector search, and a tool-calling AI assistant.

## What was built

- JWT authentication with `recruiter` and `viewer` roles; passwords hashed with Argon2.
- Jobs CRUD with a single grouped query for candidate stage counts.
- Candidates CRUD, search/filtering, and atomic `move-stage` using `SELECT ... FOR UPDATE` plus append-only history events.
- Document upload, RQ background ingestion, deterministic chunking, local `fastembed` embeddings (384 dimensions), and pgvector similarity search.
- Chat assistant with both JSON and SSE endpoints, direct Groq/Gemini function calling, typed read-only tools, and cited document passages.
- Alembic migrations, PostgreSQL 16 + pgvector, Redis, RQ worker, health checks, structured error envelopes, and OpenAPI docs.
- Deterministic eval harness, HTTP smoke check, Makefile, and Docker Compose stack.

## Quick start

Prerequisites: Docker Desktop with Compose v2.

```bash
cd backend
cp .env.example .env
docker compose up --build
```

Only the API port is published:

- API/Swagger UI: <http://localhost:8000/api/docs>
- ReDoc: <http://localhost:8000/api/redoc>
- OpenAPI JSON: <http://localhost:8000/api/openapi.json>
- Health: <http://localhost:8000/api/health>

Compose starts `db`, `redis`, `migrate`, `api`, and `worker`. The `migrate` service applies Alembic migrations, refreshes SELECT grants for `talentdesk_ro`, and seeds demo data when `SEED_ON_START=true`.

### Demo accounts

These credentials are for local development only and are also documented in the OpenAPI description:

| Role | Email | Password |
| --- | --- | --- |
| Recruiter | `recruiter@talentdesk.dev` | `Recruiter123!` |
| Viewer | `viewer@talentdesk.dev` | `Viewer123!` |

Recruiters can write; viewers are read-only. Log in through Swagger's **Authorize** button using the OAuth2 password flow (username = email), or POST a form body to `/api/auth/login`.

The chat endpoint returns `502 llm_unavailable` with the placeholder API key in `.env.example`. Set a real `GROQ_API_KEY` (or `GEMINI_API_KEY` with `LLM_PROVIDER=gemini`) to use live chat.

## API overview

All routes are under `/api`.

| Method | Path | Access | Purpose |
| --- | --- | --- | --- |
| POST | `/auth/login` | public | OAuth2 form login; returns a bearer token |
| GET | `/auth/me` | authenticated | Current user |
| GET | `/health` | authenticated | PostgreSQL and Redis connectivity |
| GET, POST | `/jobs` | read / recruiter | Job list with counts / create job |
| GET, PATCH, DELETE | `/jobs/{id}` | read / recruiter | Job detail, update, delete |
| GET, POST | `/candidates` | read / recruiter | Candidate list / create |
| GET, PATCH, DELETE | `/candidates/{id}` | read / recruiter | Candidate detail, update, delete |
| GET | `/candidates/{id}/history` | authenticated | Append-only stage events |
| POST | `/candidates/{id}/move-stage` | recruiter | Atomic stage transition + one history event |
| POST, GET | `/documents` | upload: recruiter | Upload PDF/TXT / list documents |
| GET, DELETE | `/documents/{id}` | read / recruiter | Ingestion status / delete |
| POST | `/chat` | authenticated | JSON answer with `tool_calls` and `sources` |
| POST | `/chat/stream` | authenticated | SSE stream |

Stage changes are intentionally rejected on `PATCH /candidates/{id}`; use `move-stage` so every transition is recorded.

### SSE frame format

`/api/chat/stream` emits `text/event-stream` frames:

```text
event: tool
data: {"name":"get_job_summary","arguments":{},"result":{"count":3}}

event: token
data: {"delta":"There are "}

event: done
data: {"answer":"...","tool_calls":[],"sources":[]}
```

`error` frames carry `{"code":"...","message":"..."}`. Tool frames are emitted before tokens because tool resolution completes before the final answer is streamed.

## Architecture

Layering is strictly `routes -> services -> repositories`:

- `app/routes/`: HTTP, auth dependencies, and response models only.
- `app/services/`: business rules, LLM adapters, tool registry, embedding calls, and queueing.
- `app/repositories/`: SQLAlchemy queries.
- `app/db/`: engines, models, grants, and Alembic.
- `app/workers/`: RQ ingestion worker.

Key design choices:

- SQLAlchemy 2.0 typed synchronous sessions with psycopg3.
- Shared native enum instances to avoid duplicate PostgreSQL enum types.
- One grouped jobs summary query instead of N+1 candidate lookups.
- HNSW vector index plus `pg_trgm` indexes for names/emails.
- A database trigger prevents updates/deletes on `stage_events`.
- Embeddings are generated locally; no external embedding API is used.
- LLM function calling uses the Groq or Gemini SDK directly; no LangChain.

### Assistant tools

Available tools: `get_job_summary`, `list_candidates`, `get_candidate_history`, and `search_documents`.

Safety properties:

- Arguments are Pydantic models with `extra="forbid"`; SQL, free-form filters, and unknown fields are rejected.
- Unknown tool names, invalid arguments, and authorization failures return structured tool errors.
- Every tool re-checks the authenticated user context internally.
- All tool queries use `TOOLS_DATABASE_URL` with the `talentdesk_ro` role and `SET TRANSACTION READ ONLY`.
- Documents above `SIMILARITY_THRESHOLD` are returned as citations with filename, page, similarity, and excerpt.

## Configuration

Copy `.env.example` to `.env`. Values in the example are development-only.

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | Read/write PostgreSQL connection |
| `TOOLS_DATABASE_URL` | SELECT-only `talentdesk_ro` connection used by assistant tools |
| `REDIS_URL` | Redis connection for RQ |
| `JWT_SECRET` | Token signing key; use a random 32+ character value in production |
| `JWT_EXPIRE_MINUTES` | Access-token lifetime |
| `LLM_PROVIDER` | `groq` (default) or `gemini` |
| `GROQ_API_KEY` | Groq API key |
| `GEMINI_API_KEY` | Gemini API key |
| `LLM_MODEL` | Provider model id; default `llama-3.3-70b-versatile` |
| `EMBED_MODEL` | Local fastembed model; default `BAAI/bge-small-en-v1.5` |
| `SIMILARITY_THRESHOLD` | Minimum cosine similarity for accepted passages |
| `UPLOAD_DIR` | Shared directory for uploaded files |
| `MAX_UPLOAD_MB` | Upload size limit |
| `SEED_ON_START` | Whether `migrate` inserts idempotent demo data |
| `CORS_ORIGINS` | Comma-separated frontend origins |
| `LLM_TIMEOUT_SECONDS` | Optional Groq request timeout |
| `EMBED_CACHE_DIR` | Optional local model cache path |

No `.env` or secret values are committed. The embedding model is pre-downloaded during the Docker build.

## Checks

```bash
make test        # Ruff + pytest on real PostgreSQL + pgvector; LLM calls mocked
make eval-mock   # Recreate the test DB and run 4 deterministic assistant cases
make eval-live   # Same cases through the configured live LLM provider
make smoke       # Docs, OpenAPI, auth, health, and read endpoints on localhost:8000
make reset       # Destructive: stop containers and delete database volumes
```

See `eval.md` for metrics, case definitions, and safety checks. Tests recreate a separate `talentdesk_test` database; they never use SQLite.

Latest local verification: Ruff passed, `29 passed` pytest, `4/4` mocked evals, and all smoke checks passed.

## Assumptions

- The frontend is hosted separately; the default CORS origin is `http://localhost:5173`.
- Demo seed data is for local/development use; production deployments should set `SEED_ON_START=false` and rotate credentials.
- A single RQ worker and a shared upload volume are sufficient for this local stack.
- The default LLM model is a Groq tool-calling model; both provider adapters use direct SDKs.
- Docker Compose with the pinned pgvector image is the supported runtime.

## Unverified

- Live Groq/Gemini requests were not executed because no real API key/network path was available; provider adapters are import-checked and exercised only with mocked LLM responses.
- Live SSE token streaming was verified with a fake client; real provider chunking was not observed end to end.
- Frontend integration was outside this backend scope and was not tested.
- Production concerns such as TLS termination, secret management, rate limiting, external object storage, and horizontal worker scaling are not implemented.
