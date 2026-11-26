from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Candidate, Job
from app.db.models.enums import CandidateStage, JobStatus
from app.schemas.job import JobCreate, JobUpdate

CountRow = tuple[Job, int, int, int, int, int, int, int]


def get(db: Session, job_id: int) -> Job | None:
    return db.scalar(select(Job).where(Job.id == job_id))


def get_by_title(db: Session, title: str) -> Job | None:
    return db.scalar(select(Job).where(Job.title == title))


def list_summaries(
    db: Session, status: JobStatus | None, search: str | None = None
) -> list[CountRow]:
    """Return jobs and all stage counts in one grouped query, avoiding N+1 lookups."""
    query = (
        select(
            Job,
            func.count(Candidate.id).label("total"),
            func.count(Candidate.id)
            .filter(Candidate.stage == CandidateStage.APPLIED)
            .label("applied"),
            func.count(Candidate.id)
            .filter(Candidate.stage == CandidateStage.SCREENED)
            .label("screened"),
            func.count(Candidate.id)
            .filter(Candidate.stage == CandidateStage.INTERVIEWED)
            .label("interviewed"),
            func.count(Candidate.id)
            .filter(Candidate.stage == CandidateStage.SELECTED)
            .label("selected"),
            func.count(Candidate.id)
            .filter(Candidate.stage == CandidateStage.JOINED)
            .label("joined"),
            func.count(Candidate.id)
            .filter(Candidate.stage == CandidateStage.REJECTED)
            .label("rejected"),
        )
        .outerjoin(Candidate, Candidate.job_id == Job.id)
        .group_by(Job.id)
        .order_by(Job.id)
    )
    if status is not None:
        query = query.where(Job.status == status)
    if search:
        pattern = f"%{search}%"
        query = query.where(
            Job.title.ilike(pattern)
            | Job.client_name.ilike(pattern)
            | Job.location.ilike(pattern)
        )
    rows: Sequence[CountRow] = [
        (
            row[0],
            int(row[1]),
            int(row[2]),
            int(row[3]),
            int(row[4]),
            int(row[5]),
            int(row[6]),
            int(row[7]),
        )
        for row in db.execute(query).all()
    ]
    return list(rows)


def create(db: Session, payload: JobCreate) -> Job:
    job = Job(**payload.model_dump())
    db.add(job)
    db.flush()
    return job


def update(db: Session, job: Job, payload: JobUpdate) -> Job:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(job, field, value)
    db.flush()
    return job


def delete(db: Session, job: Job) -> None:
    db.delete(job)
    db.flush()
