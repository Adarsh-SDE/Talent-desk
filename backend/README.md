# TalentDesk Backend

Phase 1 foundation for the TalentDesk recruitment tracker: FastAPI application factory, PostgreSQL models and migration, OAuth2 password login, role-aware dependencies, Redis/database health check, idempotent demo seed, and standalone Docker Compose services.

## Run

```powershell
Copy-Item .env.example .env
docker compose up --build
```

Then open [http://localhost:8000/api/docs](http://localhost:8000/api/docs). The app publishes only port 8000; PostgreSQL and Redis are internal. `docker compose down -v` removes the local database volume.

Demo accounts, created when `SEED_ON_START=true`:

| Role | Email | Password |
| --- | --- | --- |
| Recruiter | recruiter@example.com | Recruiter123! |
| Viewer | viewer@example.com | Viewer123! |

Login uses the OAuth2 password form, with the email in its `username` field. Get a token at `/api/auth/login`, then authorize Swagger with it.

## Architecture

```mermaid
flowchart LR
    Client --> API[FastAPI routes]
    API --> Services[Services]
    Services --> Repositories[Repositories]
    Repositories --> DB[(PostgreSQL + pgvector)]
    API --> Redis[(Redis)]
    Worker[RQ worker, Phase 3] --> DB
```

The current foundation creates the ORM and migration layer. Feature services, repositories, and remaining routes are added in later phases. Schema changes go through Alembic; the application never calls `create_all`.

## Assumptions and decisions

- The workspace was empty and did not contain Git metadata, so this implementation initializes Git at the workspace root to follow the requested phase commit workflow.
- Seed credentials are development-only and should be changed before deployment.
- The requested Groq Llama 3.3 70B model was shut down for developer-tier access on August 16, 2026, so the default is its currently recommended replacement, `openai/gpt-oss-120b`. Set `LLM_MODEL` to override it.
- The read-only DB role is initialized for the local Compose database. Change its example password for shared environments.
- Upload and embedding settings are present now for subsequent phases; ingestion and worker services are not part of Phase 1.

## Commands

```sh
alembic upgrade head
python -m app.seed
ruff check app alembic
pytest
```

