from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_role
from app.db.models.enums import CandidateStage, UserRole
from app.db.models.user import User
from app.db.session import get_db
from app.schemas.candidate import (
    CandidateCreate,
    CandidateMoveRequest,
    CandidateResponse,
    CandidateUpdate,
    StageEventResponse,
    StageMoveResponse,
)
from app.schemas.common import ErrorEnvelope, Paginated
from app.services import candidate_service

router = APIRouter(prefix="/candidates", tags=["Candidates"])

RECRUITER = Depends(require_role(UserRole.RECRUITER))

ERRORS = {
    401: {"model": ErrorEnvelope, "description": "Missing or invalid token"},
    403: {"model": ErrorEnvelope, "description": "Viewer cannot write"},
    404: {"model": ErrorEnvelope, "description": "Candidate not found"},
    409: {"model": ErrorEnvelope, "description": "Duplicate email or unchanged stage"},
    422: {"model": ErrorEnvelope, "description": "Invalid request"},
}


@router.post(
    "",
    response_model=CandidateResponse,
    status_code=201,
    summary="Create a candidate",
    description="Duplicate email addresses return 409. The initial Applied event is appended.",
    responses=ERRORS,
)
def create_candidate(
    payload: CandidateCreate,
    db: Session = Depends(get_db),
    created_by: User = RECRUITER,
) -> CandidateResponse:
    return candidate_service.create_candidate(db, payload, created_by.id)


@router.get(
    "",
    response_model=Paginated[CandidateResponse],
    summary="List candidates",
    responses={401: ERRORS[401], 422: ERRORS[422]},
)
def list_candidates(
    job_id: int | None = Query(default=None),
    stage: CandidateStage | None = Query(default=None),
    search: str | None = Query(default=None, max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Paginated[CandidateResponse]:
    return candidate_service.list_candidates(db, job_id, stage, search, page, page_size)


@router.get(
    "/{candidate_id}",
    response_model=CandidateResponse,
    summary="Get one candidate",
    responses={401: ERRORS[401], 404: ERRORS[404], 422: ERRORS[422]},
)
def get_candidate(
    candidate_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> CandidateResponse:
    return candidate_service.get_candidate(db, candidate_id)


@router.get(
    "/{candidate_id}/history",
    response_model=list[StageEventResponse],
    summary="Get append-only stage history",
    responses={401: ERRORS[401], 404: ERRORS[404], 422: ERRORS[422]},
)
def get_history(
    candidate_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[StageEventResponse]:
    return candidate_service.list_history(db, candidate_id)


@router.post(
    "/{candidate_id}/move-stage",
    response_model=StageMoveResponse,
    summary="Move a candidate to another stage",
    description="Locks the row, appends one event, and updates the stage atomically.",
    responses=ERRORS,
)
def move_stage(
    candidate_id: int,
    payload: CandidateMoveRequest,
    db: Session = Depends(get_db),
    changed_by: User = RECRUITER,
) -> StageMoveResponse:
    return candidate_service.move_stage(db, candidate_id, payload, changed_by.id)


@router.patch(
    "/{candidate_id}",
    response_model=CandidateResponse,
    summary="Update candidate details",
    description="Stage changes must use /move-stage so every transition is recorded.",
    responses=ERRORS,
)
def update_candidate(
    candidate_id: int,
    payload: CandidateUpdate,
    db: Session = Depends(get_db),
    _: User = RECRUITER,
) -> CandidateResponse:
    return candidate_service.update_candidate(db, candidate_id, payload)


@router.delete(
    "/{candidate_id}",
    status_code=204,
    summary="Delete a candidate",
    responses=ERRORS,
)
def delete_candidate(
    candidate_id: int,
    db: Session = Depends(get_db),
    _: User = RECRUITER,
) -> None:
    candidate_service.delete_candidate(db, candidate_id)
