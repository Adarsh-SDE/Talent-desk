from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.db.models.enums import JobStatus


class JobBase(BaseModel):
    title: str = Field(min_length=1, max_length=200, examples=["Python Developer"])
    client_name: str = Field(min_length=1, max_length=200, examples=["Acme Corp"])
    location: str = Field(default="", max_length=200, examples=["Remote"])
    openings: int = Field(default=1, ge=1, le=1000, examples=[3])
    status: JobStatus = Field(default=JobStatus.OPEN, examples=[JobStatus.OPEN.value])


class JobCreate(JobBase):
    model_config = ConfigDict(extra="forbid")


class JobUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=200)
    client_name: str | None = Field(default=None, min_length=1, max_length=200)
    location: str | None = Field(default=None, max_length=200)
    openings: int | None = Field(default=None, ge=1, le=1000)
    status: JobStatus | None = None


class JobResponse(JobBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class JobSummary(JobResponse):
    applied: int = 0
    screened: int = 0
    interviewed: int = 0
    selected: int = 0
    joined: int = 0
    rejected: int = 0
    total_candidates: int = 0


class JobStageCounts(BaseModel):
    applied: int = Field(alias="Applied", default=0)
    screened: int = Field(alias="Screened", default=0)
    interviewed: int = Field(alias="Interviewed", default=0)
    selected: int = Field(alias="Selected", default=0)
    joined: int = Field(alias="Joined", default=0)
    rejected: int = Field(alias="Rejected", default=0)

    model_config = ConfigDict(populate_by_name=True)


class JobSummaryItem(JobResponse):
    stage_counts: JobStageCounts


class JobSummaryList(BaseModel):
    items: list[JobSummaryItem]
