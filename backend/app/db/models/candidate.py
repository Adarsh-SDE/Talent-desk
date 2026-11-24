from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Index, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.models.enums import CandidateStage, candidate_stage_db


class Candidate(Base):
    __tablename__ = "candidates"
    __table_args__ = (Index("ix_candidates_job_id_stage", "job_id", "stage"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    phone: Mapped[str | None] = mapped_column(String(50))
    current_ctc: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    expected_ctc: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    notice_days: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False
    )
    stage: Mapped[CandidateStage] = mapped_column(
        candidate_stage_db, default=CandidateStage.APPLIED, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class StageEvent(Base):
    """Append-only transition log; a Postgres trigger rejects UPDATE and DELETE."""

    __tablename__ = "stage_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False, index=True
    )
    from_stage: Mapped[CandidateStage | None] = mapped_column(candidate_stage_db)
    to_stage: Mapped[CandidateStage] = mapped_column(candidate_stage_db, nullable=False)
    changed_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
