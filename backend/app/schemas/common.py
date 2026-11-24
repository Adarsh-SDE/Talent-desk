from typing import Any

from pydantic import BaseModel, Field


class Paginated[ItemT](BaseModel):
    items: list[ItemT]
    total: int
    page: int
    page_size: int


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Any | None = None


class ErrorEnvelope(BaseModel):
    error: ErrorDetail


class HealthResponse(BaseModel):
    status: str = Field(examples=["ok"])
    database: str = Field(examples=["ok"])
    redis: str = Field(examples=["ok"])

    model_config = {
        "json_schema_extra": {
            "example": {"status": "ok", "database": "ok", "redis": "ok"}
        }
    }
