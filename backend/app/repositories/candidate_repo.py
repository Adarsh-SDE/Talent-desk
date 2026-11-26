from collections.abc import Sequence

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.db.models import Candidate, StageEvent, User
from app.db.models.enums import CandidateStage
from app.schemas.candidate import CandidateCreate, CandidateUpdate


def get(db: Session, candidate_id: int) -> Candidate | None:
    return db.scalar(select(Candidate).where(Candidate.id == candidate_id))


def get_by_email(db: Session, email: str) -> Candidate | None:
    return db.scalar(select(Candidate).where(Candidate.email == email))


def lock_by_id(db: Session, candidate_id: int) -> Candidate | None:
    """Lock the candidate row for the duration of the move-stage transaction."""
    return db.scalar(
        select(Candidate)
        .where(Candidate.id == candidate_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )


def list_candidates(
    db: Session,
    job_id: int | None,
    stage: CandidateStage | None,
    search: str | None,
) -> tuple[list[Candidate], int]:
    query = select(Candidate)
    count_query = select(func.count(Candidate.id))
    if job_id is not None:
        query = query.where(Candidate.job_id == job_id)
        count_query = count_query.where(Candidate.job_id == job_id)
    if stage is not None:
        query = query.where(Candidate.stage == stage)
        count_query = count_query.where(Candidate.stage == stage)
    if search:
        pattern = f"%{search}%"
        condition = or_(Candidate.name.ilike(pattern), Candidate.email.ilike(pattern))
        query = query.where(condition)
        count_query = count_query.where(condition)
    total = int(db.scalar(count_query) or 0)
    rows: Sequence[Candidate] = db.scalars(query.order_by(Candidate.id)).all()
    return list(rows), total


def create(db: Session, payload: CandidateCreate) -> Candidate:
    candidate = Candidate(**payload.model_dump())
    db.add(candidate)
    db.flush()
    return candidate


def update(db: Session, candidate: Candidate, payload: CandidateUpdate) -> Candidate:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(candidate, field, value)
    db.flush()
    return candidate


def delete(db: Session, candidate: Candidate) -> None:
    db.delete(candidate)
    db.flush()


def append_stage_event(
    db: Session,
    candidate: Candidate,
    from_stage: CandidateStage | None,
    to_stage: CandidateStage,
    changed_by: int,
) -> StageEvent:
    event = StageEvent(
        candidate_id=candidate.id,
        from_stage=from_stage,
        to_stage=to_stage,
        changed_by=changed_by,
    )
    db.add(event)
    db.flush()
    return event


def list_events(db: Session, candidate_id: int) -> list[tuple[StageEvent, User]]:
    return list(
        db.execute(
            select(StageEvent, User)
            .join(User, User.id == StageEvent.changed_by)
            .where(StageEvent.candidate_id == candidate_id)
            .order_by(StageEvent.created_at.desc(), StageEvent.id.desc())
        ).tuples()
    )
