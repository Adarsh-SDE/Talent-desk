from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.errors import AppError, app_error_handler, http_error_handler, validation_error_handler
from app.core.logging import configure_logging
from app.routes import auth, health
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

DESCRIPTION = """Recruitment tracker API with candidate, job, document, and AI assistant workflows.

Demo credentials after seeding: recruiter@example.com / Recruiter123! and viewer@example.com / Viewer123!.
Authenticate with the OAuth2 password flow.
"""


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    yield


def create_app() -> FastAPI:
    application = FastAPI(title="TalentDesk API", description=DESCRIPTION, version="0.1.0", contact={"name": "TalentDesk API Support"}, docs_url="/api/docs", redoc_url="/api/redoc", openapi_url="/api/openapi.json", lifespan=lifespan, openapi_tags=[{"name": "Auth", "description": "Login and current user."}, {"name": "Jobs", "description": "Recruitment jobs."}, {"name": "Candidates", "description": "Candidate pipeline."}, {"name": "Documents", "description": "Uploaded recruiting documents."}, {"name": "Chat", "description": "AI assistant."}, {"name": "Health", "description": "Service health checks."}])
    application.add_exception_handler(AppError, app_error_handler)
    application.add_exception_handler(StarletteHTTPException, http_error_handler)
    application.add_exception_handler(RequestValidationError, validation_error_handler)
    application.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
    application.include_router(auth.router, prefix="/api")
    application.include_router(health.router, prefix="/api")
    return application


app = create_app()

