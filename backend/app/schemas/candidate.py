from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_serializer

from app.db.models.enums import CandidateStage


class CandidateCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=200, examples=["Alice Chen"])
    email: EmailStr = Field(examples=["alice@example.com"])
    phone: str | None = Field(default=None, max_length=50)
    current_ctc: Decimal | None = Field(default=None, ge=0)
    expected_ctc: Decimal | None = Field(default=None, ge=0)
    notice_days: int = Field(default=0, ge=0, le=365)
    job_id: int = Field(gt=0)
    stage: CandidateStage = Field(default=CandidateStage.APPLIED)


class CandidateUpdate(BaseModel):
    """Stage is deliberately excluded: use /move-stage so history stays complete."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=200)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=50)
    current_ctc: Decimal | None = Field(default=None, ge=0)
    expected_ctc: Decimal | None = Field(default=None, ge=0)
    notice_days: int | None = Field(default=None, ge=0, le=365)
    job_id: int | None = Field(default=None, gt=0)


class CandidateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    phone: str | None
    current_ctc: Decimal | None
    expected_ctc: Decimal | None
    notice_days: int
    job_id: int
    stage: CandidateStage
    updated_at: datetime

    @field_serializer("current_ctc", "expected_ctc", when_used="json", return_type=float | None)
    def serialize_ctc(self, value: Decimal | None) -> float | None:
        return float(value) if value is not None else None


class CandidateMoveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    to_stage: CandidateStage = Field(examples=[CandidateStage.SCREENED.value])


class ChangedBy(BaseModel):
    id: int
    email: EmailStr


class StageEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_id: int
    from_stage: CandidateStage | None
    to_stage: CandidateStage
    changed_by: ChangedBy
    created_at: datetime


class StageEventList(BaseModel):
    items: list[StageEventResponse]


class StageMoveResponse(BaseModel):
    candidate: CandidateResponse
    event: StageEventResponse
