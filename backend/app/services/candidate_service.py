from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.models import Candidate
from app.db.models.enums import CandidateStage
from app.repositories import candidate_repo
from app.schemas.candidate import (
    CandidateCreate,
    CandidateMoveRequest,
    CandidateResponse,
    CandidateUpdate,
    StageEventResponse,
    StageMoveResponse,
)
from app.schemas.common import Paginated


def _get_or_404(db: Session, candidate_id: int) -> Candidate:
    candidate = candidate_repo.get(db, candidate_id)
    if candidate is None:
        raise AppError(404, "candidate_not_found", f"Candidate {candidate_id} does not exist")
    return candidate


def create_candidate(
    db: Session, payload: CandidateCreate, created_by: int
) -> CandidateResponse:
    email = payload.email.strip().lower()
    if candidate_repo.get_by_email(db, email) is not None:
        raise AppError(409, "duplicate_email", "A candidate with that email already exists")
    try:
        candidate = candidate_repo.create(db, payload.model_copy(update={"email": email}))
        candidate_repo.append_stage_event(db, candidate, None, candidate.stage, created_by)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AppError(
            409, "duplicate_email", "A candidate with that email already exists"
        ) from exc
    return CandidateResponse.model_validate(candidate)


def list_candidates(
    db: Session,
    job_id: int | None,
    stage: CandidateStage | None,
    search: str | None,
    page: int,
    page_size: int,
) -> Paginated[CandidateResponse]:
    candidates, total = candidate_repo.list_candidates(db, job_id, stage, search)
    start = (page - 1) * page_size
    return Paginated(
        items=[CandidateResponse.model_validate(c) for c in candidates[start : start + page_size]],
        total=total,
        page=page,
        page_size=page_size,
    )


def get_candidate(db: Session, candidate_id: int) -> CandidateResponse:
    return CandidateResponse.model_validate(_get_or_404(db, candidate_id))


def update_candidate(
    db: Session, candidate_id: int, payload: CandidateUpdate
) -> CandidateResponse:
    candidate = _get_or_404(db, candidate_id)
    updated = candidate_repo.update(db, candidate, payload)
    db.commit()
    return CandidateResponse.model_validate(updated)


def delete_candidate(db: Session, candidate_id: int) -> None:
    candidate = _get_or_404(db, candidate_id)
    candidate_repo.delete(db, candidate)
    db.commit()


def move_stage(
    db: Session, candidate_id: int, payload: CandidateMoveRequest, changed_by: int
) -> StageMoveResponse:
    """Lock, transition, and append one event inside a single transaction."""
    candidate = candidate_repo.lock_by_id(db, candidate_id)
    if candidate is None:
        raise AppError(404, "candidate_not_found", f"Candidate {candidate_id} does not exist")
    from_stage = candidate.stage
    if from_stage == payload.to_stage:
        raise AppError(409, "stage_unchanged", "Candidate is already in that stage")
    event = candidate_repo.append_stage_event(
        db, candidate, from_stage, payload.to_stage, changed_by
    )
    candidate.stage = payload.to_stage
    db.commit()
    return StageMoveResponse(
        candidate=CandidateResponse.model_validate(candidate),
        event=StageEventResponse.model_validate(event),
    )


def list_history(db: Session, candidate_id: int) -> list[StageEventResponse]:
    _get_or_404(db, candidate_id)
    return [
        StageEventResponse.model_validate(event)
        for event in candidate_repo.list_events(db, candidate_id)
    ]
