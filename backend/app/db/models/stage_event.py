from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.models.candidate import CandidateStage


class StageEvent(Base):
    __tablename__ = "stage_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("candidates.id", ondelete="CASCADE"))
    from_stage: Mapped[CandidateStage] = mapped_column(
        Enum(CandidateStage, name="candidate_stage", values_callable=lambda enum: [item.value for item in enum])
    )
    to_stage: Mapped[CandidateStage] = mapped_column(
        Enum(CandidateStage, name="candidate_stage", values_callable=lambda enum: [item.value for item in enum])
    )
    changed_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    candidate: Mapped["Candidate"] = relationship(back_populates="stage_events")

