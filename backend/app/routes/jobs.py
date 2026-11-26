from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_role
from app.db.models.enums import JobStatus, UserRole
from app.db.models.user import User
from app.db.session import get_db
from app.schemas.common import ErrorEnvelope, Paginated
from app.schemas.job import (
    JobCreate,
    JobResponse,
    JobSummary,
    JobSummaryList,
    JobUpdate,
)
from app.services import job_service

router = APIRouter(prefix="/jobs", tags=["Jobs"])

RECRUITER = Depends(require_role(UserRole.RECRUITER))

ERRORS = {
    401: {"model": ErrorEnvelope, "description": "Missing or invalid token"},
    403: {"model": ErrorEnvelope, "description": "Viewer cannot write"},
    404: {"model": ErrorEnvelope, "description": "Job not found"},
    409: {"model": ErrorEnvelope, "description": "Job conflict"},
    422: {"model": ErrorEnvelope, "description": "Invalid request"},
}


@router.post(
    "",
    response_model=JobResponse,
    status_code=201,
    summary="Create a job",
    responses=ERRORS,
)
def create_job(
    payload: JobCreate,
    db: Session = Depends(get_db),
    _: User = RECRUITER,
) -> JobResponse:
    return job_service.create_job(db, payload)


@router.get(
    "",
    response_model=Paginated[JobSummary],
    summary="List jobs with candidate stage counts",
    description="All stage counts come from one grouped query; viewers may read.",
    responses={401: ERRORS[401], 422: ERRORS[422]},
)
def list_jobs(
    status: JobStatus | None = Query(default=None),
    search: str | None = Query(default=None, max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Paginated[JobSummary]:
    return job_service.list_jobs(db, status, search, page, page_size)


@router.get(
    "/summary",
    response_model=JobSummaryList,
    summary="Summarize jobs and candidate pipeline stages",
    description="Returns one grouped query with all six stage counts for every matching job.",
    responses={401: ERRORS[401], 422: ERRORS[422]},
)
def get_job_summary(
    status: JobStatus | None = Query(default=None),
    search: str | None = Query(default=None, max_length=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> JobSummaryList:
    return job_service.get_summary(db, status, search)


@router.get(
    "/{job_id}",
    response_model=JobResponse,
    summary="Get one job",
    responses={401: ERRORS[401], 404: ERRORS[404], 422: ERRORS[422]},
)
def get_job(
    job_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> JobResponse:
    return job_service.get_job(db, job_id)


@router.patch(
    "/{job_id}",
    response_model=JobResponse,
    summary="Update a job",
    responses=ERRORS,
)
def update_job(
    job_id: int,
    payload: JobUpdate,
    db: Session = Depends(get_db),
    _: User = RECRUITER,
) -> JobResponse:
    return job_service.update_job(db, job_id, payload)


@router.delete(
    "/{job_id}",
    status_code=204,
    summary="Delete a job",
    responses=ERRORS,
)
def delete_job(
    job_id: int,
    db: Session = Depends(get_db),
    _: User = RECRUITER,
) -> None:
    job_service.delete_job(db, job_id)
