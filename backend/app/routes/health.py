from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.common import ErrorEnvelope, HealthResponse
from app.services.health_service import check_health

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Check database and Redis connectivity",
    description="Returns 200 when both PostgreSQL and Redis answer, otherwise 503.",
    responses={503: {"model": ErrorEnvelope, "description": "A dependency is unavailable"}},
)
def health(db: Session = Depends(get_db)) -> HealthResponse:
    return check_health(db)
