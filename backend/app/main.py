from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import settings
from app.core.errors import (
    AppError,
    app_error_handler,
    http_error_handler,
    validation_error_handler,
)
from app.core.logging import configure_logging
from app.routes import auth, candidates, chat, documents, health, jobs

DESCRIPTION = """TalentDesk API for jobs, candidates, document RAG, and an AI assistant.

All endpoints are under `/api`. Authenticate with the **Authorize** button using the OAuth2
password flow (username = email).

Seeded demo accounts (development only):

- Recruiter: `recruiter@talentdesk.dev` / `Recruiter123!`
- Viewer: `viewer@talentdesk.dev` / `Viewer123!`

Recruiter credentials can create/update data; viewer credentials are read-only.
"""


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    yield


def create_app() -> FastAPI:
    application = FastAPI(
        title="TalentDesk API",
        description=DESCRIPTION,
        version="1.0.0",
        contact={"name": "TalentDesk Backend Team", "email": "support@talentdesk.dev"},
        openapi_url="/api/openapi.json",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        lifespan=lifespan,
        openapi_tags=[
            {"name": "Auth", "description": "Login and current user lookup."},
            {"name": "Jobs", "description": "Create, read, update and delete jobs."},
            {"name": "Candidates", "description": "Candidate pipeline and stage history."},
            {"name": "Documents", "description": "PDF/TXT uploads and ingestion status."},
            {"name": "Chat", "description": "AI assistant with database and document tools."},
            {"name": "Health", "description": "Dependency health check."},
        ],
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.include_router(auth.router, prefix="/api")
    application.include_router(jobs.router, prefix="/api")
    application.include_router(candidates.router, prefix="/api")
    application.include_router(documents.router, prefix="/api")
    application.include_router(chat.router, prefix="/api")
    application.include_router(health.router, prefix="/api")

    application.add_exception_handler(AppError, app_error_handler)
    application.add_exception_handler(StarletteHTTPException, http_error_handler)
    application.add_exception_handler(RequestValidationError, validation_error_handler)
    return application


app = create_app()
