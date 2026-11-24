from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class CandidateStage(StrEnum):
    APPLIED = "Applied"
    SCREENED = "Screened"
    INTERVIEWED = "Interviewed"
    SELECTED = "Selected"
    JOINED = "Joined"
    REJECTED = "Rejected"


class Candidate(Base):
    __tablename__ = "candidates"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    email: Mapped[str] = mapped_column(String(320), unique=True)
    phone: Mapped[str | None] = mapped_column(String(40))
    current_ctc: Mapped[float | None] = mapped_column(Numeric(12, 2))
    expected_ctc: Mapped[float | None] = mapped_column(Numeric(12, 2))
    notice_days: Mapped[int] = mapped_column(Integer)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"))
    stage: Mapped[CandidateStage] = mapped_column(
        Enum(CandidateStage, name="candidate_stage", values_callable=lambda enum: [item.value for item in enum]),
        default=CandidateStage.APPLIED,
    )
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    job: Mapped["Job"] = relationship(back_populates="candidates")
    stage_events: Mapped[list["StageEvent"]] = relationship(back_populates="candidate")

