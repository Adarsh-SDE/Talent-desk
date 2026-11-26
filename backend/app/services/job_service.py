from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.models import Job
from app.db.models.enums import JobStatus
from app.repositories import job_repo
from app.repositories.job_repo import CountRow
from app.schemas.common import Paginated
from app.schemas.job import (
    JobCreate,
    JobResponse,
    JobStageCounts,
    JobSummary,
    JobSummaryItem,
    JobSummaryList,
    JobUpdate,
)


def _get_or_404(db: Session, job_id: int) -> Job:
    job = job_repo.get(db, job_id)
    if job is None:
        raise AppError(404, "not_found", f"Job {job_id} does not exist")
    return job


def create_job(db: Session, payload: JobCreate) -> JobResponse:
    try:
        job = job_repo.create(db, payload)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AppError(409, "job_conflict", "A job with that title already exists") from exc
    return JobResponse.model_validate(job)


def summary_from_row(row: CountRow) -> JobSummary:
    job, total, applied, screened, interviewed, selected_count, joined, rejected = row
    return JobSummary.model_validate(job).model_copy(
        update={
            "applied": applied,
            "screened": screened,
            "interviewed": interviewed,
            "selected": selected_count,
            "joined": joined,
            "rejected": rejected,
            "total_candidates": total,
        }
    )


def list_jobs(
    db: Session, status: JobStatus | None, search: str | None, page: int, page_size: int
) -> Paginated[JobSummary]:
    rows = job_repo.list_summaries(db, status, search)
    start = (page - 1) * page_size
    selected = rows[start : start + page_size]
    return Paginated(
        items=[summary_from_row(row) for row in selected],
        total=len(rows),
        page=page,
        page_size=page_size,
    )


def get_summary(
    db: Session, status: JobStatus | None, search: str | None
) -> JobSummaryList:
    items: list[JobSummaryItem] = []
    for row in job_repo.list_summaries(db, status, search):
        job, _total, applied, screened, interviewed, selected, joined, rejected = row
        items.append(
            JobSummaryItem(
                **JobResponse.model_validate(job).model_dump(),
                stage_counts=JobStageCounts(
                    Applied=applied,
                    Screened=screened,
                    Interviewed=interviewed,
                    Selected=selected,
                    Joined=joined,
                    Rejected=rejected,
                ),
            )
        )
    return JobSummaryList(items=items)


def get_job(db: Session, job_id: int) -> JobResponse:
    return JobResponse.model_validate(_get_or_404(db, job_id))


def update_job(db: Session, job_id: int, payload: JobUpdate) -> JobResponse:
    job = _get_or_404(db, job_id)
    updated = job_repo.update(db, job, payload)
    db.commit()
    return JobResponse.model_validate(updated)


def delete_job(db: Session, job_id: int) -> None:
    job = _get_or_404(db, job_id)
    job_repo.delete(db, job)
    db.commit()
