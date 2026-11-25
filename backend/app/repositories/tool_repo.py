from collections.abc import Sequence
from typing import Any

from sqlalchemy import literal, select
from sqlalchemy.orm import Session

from app.db.models import Candidate, Chunk, Document, StageEvent
from app.db.models.enums import CandidateStage, JobStatus
from app.repositories.candidate_repo import list_candidates as list_candidate_rows
from app.repositories.candidate_repo import list_events
from app.repositories.job_repo import CountRow
from app.repositories.job_repo import list_summaries as list_job_rows

SearchRow = tuple[Chunk, str, float]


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
