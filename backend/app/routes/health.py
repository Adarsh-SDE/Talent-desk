from fastapi import APIRouter, Depends
from redis import Redis
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_db

router = APIRouter(tags=["Health"])


@router.get("/health", summary="Check service health")
def health(db: Session = Depends(get_db)) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    Redis.from_url(settings.redis_url).ping()
    return {"status": "ok", "database": "ok", "redis": "ok"}

