from collections.abc import Sequence
from typing import Any

from sqlalchemy import func, literal, select
from sqlalchemy.orm import Session

from app.db.models import Candidate, Chunk, Document, Job, StageEvent
from app.db.models.enums import CandidateStage, JobStatus
from app.repositories.candidate_repo import list_candidates as list_candidate_rows
from app.repositories.candidate_repo import list_events
from app.repositories.job_repo import CountRow
from app.repositories.job_repo import list_summaries as list_job_rows

SearchRow = tuple[Chunk, str, float]


def jobs_by_title(db: Session, title: str) -> list[Job]:
    query = select(Job).where(func.lower(Job.title) == title.casefold()).order_by(Job.id)
    return list(db.scalars(query))


def suggest_jobs_by_title(db: Session, title: str) -> list[Job]:
    score = func.similarity(Job.title, title)
    query = (
        select(Job)
        .where(score >= 0.2)
        .order_by(score.desc(), Job.title)
        .limit(5)
    )
    return list(db.scalars(query))


def count_candidates(db: Session, job_id: int, stage: CandidateStage | None) -> int:
    query = select(func.count(Candidate.id)).where(Candidate.job_id == job_id)
    if stage is not None:
        query = query.where(Candidate.stage == stage)
    return int(db.scalar(query) or 0)


def candidates_by_job_title(
    db: Session, job_id: int, stage: CandidateStage | None, max_notice_days: int | None
) -> list[Candidate]:
    query = select(Candidate).where(Candidate.job_id == job_id)
    if stage is not None:
        query = query.where(Candidate.stage == stage)
    if max_notice_days is not None:
        query = query.where(Candidate.notice_days <= max_notice_days)
    return list(db.scalars(query.order_by(Candidate.id).limit(25)))


def job_summaries(db: Session, status: JobStatus | None) -> list[CountRow]:
    """Reuse the single grouped jobs query also used by the jobs API."""
    return list_job_rows(db, status)


def candidates(
    db: Session, job_id: int | None, stage: CandidateStage | None, limit: int
) -> tuple[list[Candidate], int]:
    rows, total = list_candidate_rows(db, job_id, stage, None)
    return rows[:limit], total


def candidate_events(db: Session, candidate_id: int) -> list[StageEvent]:
    return list_events(db, candidate_id)


def search_chunks(
    db: Session, vector: list[float], top_k: int, threshold: float
) -> list[SearchRow]:
    """Return the closest passages above the configured cosine similarity threshold."""
    distance = Chunk.embedding.cosine_distance(vector)
    query = (
        select(Chunk, Document.filename, (literal(1.0) - distance).label("similarity"))
        .join(Document, Document.id == Chunk.document_id)
        .where(distance <= 1.0 - threshold)
        .order_by(distance)
        .limit(top_k)
    )
    rows: Sequence[Any] = db.execute(query).all()
    return [(row[0], row[1], float(row[2])) for row in rows]
