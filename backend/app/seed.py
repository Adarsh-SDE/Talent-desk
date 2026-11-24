"""Idempotent demo data: `python -m app.seed`."""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.models import Candidate, CandidateStage, Job, JobStatus, StageEvent, User, UserRole
from app.db.session import SessionLocal

RECRUITER_EMAIL = "recruiter@talentdesk.dev"
VIEWER_EMAIL = "viewer@talentdesk.dev"
RECRUITER_PASSWORD = "Recruiter123!"
VIEWER_PASSWORD = "Viewer123!"

JOBS = (
    ("Python Developer", "Acme Corp", "Remote", 3, JobStatus.OPEN),
    ("Data Analyst", "Northwind", "New York", 2, JobStatus.OPEN),
    ("Frontend Engineer", "Globex", "London", 1, JobStatus.ON_HOLD),
)

CANDIDATES = (
    ("Alice Chen", CandidateStage.APPLIED, 0),
    ("Ben Carter", CandidateStage.APPLIED, 15),
    ("Chloe Diaz", CandidateStage.SCREENED, 30),
    ("Daniel Evans", CandidateStage.SCREENED, 7),
    ("Elena Fischer", CandidateStage.INTERVIEWED, 45),
    ("Farid Hassan", CandidateStage.INTERVIEWED, 10),
    ("Grace Ito", CandidateStage.INTERVIEWED, 60),
    ("Hannah Jones", CandidateStage.SELECTED, 20),
    ("Ibrahim Khan", CandidateStage.SELECTED, 5),
    ("Julia Lopez", CandidateStage.JOINED, 0),
    ("Kevin Moore", CandidateStage.JOINED, 0),
    ("Lina Novak", CandidateStage.REJECTED, 0),
    ("Mateo Ortiz", CandidateStage.REJECTED, 3),
    ("Nina Patel", CandidateStage.APPLIED, 90),
    ("Omar Rahman", CandidateStage.SCREENED, 14),
)


def _seed_users(db: Session) -> dict[str, User]:
    for email, password, role in (
        (RECRUITER_EMAIL, RECRUITER_PASSWORD, UserRole.RECRUITER),
        (VIEWER_EMAIL, VIEWER_PASSWORD, UserRole.VIEWER),
    ):
        if db.scalar(select(User).where(User.email == email)) is None:
            db.add(
                User(
                    email=email,
                    password_hash=hash_password(password),
                    role=role,
                )
            )
    db.flush()
    return {
        user.email: user
        for user in db.scalars(select(User).where(User.email.in_([RECRUITER_EMAIL, VIEWER_EMAIL])))
    }


def _seed_jobs(db: Session) -> dict[str, Job]:
    for title, client, location, openings, status in JOBS:
        if db.scalar(select(Job).where(Job.title == title)) is None:
            db.add(
                Job(
                    title=title,
                    client_name=client,
                    location=location,
                    openings=openings,
                    status=status,
                )
            )
    db.flush()
    return {job.title: job for job in db.scalars(select(Job))}


def _seed_candidates(db: Session, jobs: dict[str, Job], changed_by: int) -> None:
    titles = tuple(jobs)
    for index, (name, stage, notice_days) in enumerate(CANDIDATES):
        email = f"candidate{index + 1:02d}@talentdesk.dev"
        candidate = db.scalar(select(Candidate).where(Candidate.email == email))
        if candidate is None:
            candidate = Candidate(
                name=name,
                email=email,
                phone=f"+1-555-{1000 + index:04d}",
                current_ctc=Decimal("60000") + index * 1000,
                expected_ctc=Decimal("80000") + index * 1500,
                notice_days=notice_days,
                job_id=jobs[titles[index % len(titles)]].id,
                stage=stage,
            )
            db.add(candidate)
            db.flush()
        has_events = db.scalar(
            select(StageEvent.id).where(StageEvent.candidate_id == candidate.id).limit(1)
        )
        if has_events is not None:
            continue
        db.add(
            StageEvent(
                candidate_id=candidate.id,
                from_stage=None,
                to_stage=CandidateStage.APPLIED,
                changed_by=changed_by,
            )
        )
        if stage != CandidateStage.APPLIED:
            db.add(
                StageEvent(
                    candidate_id=candidate.id,
                    from_stage=CandidateStage.APPLIED,
                    to_stage=stage,
                    changed_by=changed_by,
                )
            )


def main() -> None:
    with SessionLocal() as db:
        users = _seed_users(db)
        jobs = _seed_jobs(db)
        _seed_candidates(db, jobs, users[RECRUITER_EMAIL].id)
        db.commit()


if __name__ == "__main__":
    main()
