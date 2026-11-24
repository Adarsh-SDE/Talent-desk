import redis
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.schemas.common import HealthResponse


def check_health(db: Session) -> HealthResponse:
    try:
        db.execute(text("SELECT 1"))
        database = "ok"
    except SQLAlchemyError:
        database = "unavailable"

    try:
        client = redis.from_url(settings.redis_url, socket_connect_timeout=2)
        try:
            client.ping()
        finally:
            client.close()
        cache = "ok"
    except RedisError:
        cache = "unavailable"

    status = "ok" if database == cache == "ok" else "degraded"
    if status != "ok":
        raise AppError(503, "service_unavailable", "A dependency is unavailable")
    return HealthResponse(status=status, database=database, redis=cache)
