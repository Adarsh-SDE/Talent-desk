from app.db.models import Candidate, Job, StageEvent, User
from app.seed import main as seed
from sqlalchemy import select, text
from sqlalchemy.orm import Session


def test_seed_is_idempotent(db: Session) -> None:
    before = {
        "users": len(db.scalars(select(User)).all()),
        "jobs": len(db.scalars(select(Job)).all()),
        "candidates": len(db.scalars(select(Candidate)).all()),
        "events": len(db.scalars(select(StageEvent)).all()),
    }
    seed()
    after = {
        "users": len(db.scalars(select(User)).all()),
        "jobs": len(db.scalars(select(Job)).all()),
        "candidates": len(db.scalars(select(Candidate)).all()),
        "events": len(db.scalars(select(StageEvent)).all()),
    }
    assert before == after
    assert before["candidates"] == 15
    notice_days = set(db.scalars(select(Candidate.notice_days)).all())
    assert {0, 5, 15, 30, 90} <= notice_days


def test_required_indexes_exist(db: Session) -> None:
    names = set(db.scalars(text("SELECT indexname FROM pg_indexes WHERE schemaname = 'public'")))
    required = {
        "ix_candidates_job_id_stage",
        "ix_candidates_name_trgm",
        "ix_chunks_embedding_hnsw",
    }
    assert required <= names
