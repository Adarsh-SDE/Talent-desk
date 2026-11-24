from sqlalchemy import select

from app.core.security import hash_password
from app.db.models import Candidate, CandidateStage, Job, JobStatus, StageEvent, User, UserRole
from app.db.session import SessionLocal

DEMO_USERS = [("recruiter@example.com", "Recruiter123!", UserRole.RECRUITER), ("viewer@example.com", "Viewer123!", UserRole.VIEWER)]


def seed() -> None:
    with SessionLocal.begin() as db:
        users: dict[str, User] = {}
        for email, password, role in DEMO_USERS:
            user = db.scalar(select(User).where(User.email == email))
            if user is None:
                user = User(email=email, password_hash=hash_password(password), role=role)
                db.add(user)
            users[email] = user
        db.flush()
        job_specs = [("Python Developer", "Acme", "Remote", 2, JobStatus.OPEN), ("Product Designer", "Northstar", "Bengaluru", 1, JobStatus.OPEN), ("Data Analyst", "Contoso", "Hyderabad", 2, JobStatus.ON_HOLD)]
        jobs: list[Job] = []
        for title, client, location, openings, job_status in job_specs:
            job = db.scalar(select(Job).where(Job.title == title, Job.client_name == client))
            if job is None:
                job = Job(title=title, client_name=client, location=location, openings=openings, status=job_status)
                db.add(job)
            jobs.append(job)
        db.flush()
        stages = list(CandidateStage)
        recruiter = users["recruiter@example.com"]
        for index in range(15):
            email = f"candidate{index + 1}@example.com"
            if db.scalar(select(Candidate.id).where(Candidate.email == email)) is not None:
                continue
            stage = stages[index % len(stages)]
            candidate = Candidate(name=f"Candidate {index + 1}", email=email, phone=f"+91-900000{index + 1:04d}", current_ctc=600000 + index * 50000, expected_ctc=750000 + index * 50000, notice_days=(index * 7) % 91, job_id=jobs[index % len(jobs)].id, stage=stage)
            db.add(candidate)
            db.flush()
            if stage != CandidateStage.APPLIED:
                db.add(StageEvent(candidate_id=candidate.id, from_stage=CandidateStage.APPLIED, to_stage=stage, changed_by=recruiter.id))


if __name__ == "__main__":
    seed()

