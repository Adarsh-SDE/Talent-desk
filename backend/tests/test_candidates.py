import pytest
from app.db.models import Candidate, StageEvent, User
from app.seed import RECRUITER_EMAIL
from fastapi.testclient import TestClient
from sqlalchemy import delete, select, update
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session


def _recruiter_id(db: Session) -> int:
    user = db.scalar(select(User).where(User.email == RECRUITER_EMAIL))
    assert user is not None
    return user.id


def test_create_candidate_appends_initial_event_and_rejects_duplicate_email(
    db: Session, client: TestClient, recruiter_headers: dict[str, str]
) -> None:
    payload = {
        "name": "Zoe Test",
        "email": "ZOE.Test@Example.com",
        "job_id": 1,
        "notice_days": 5,
    }
    created = client.post("/api/candidates", json=payload, headers=recruiter_headers)
    assert created.status_code == 201
    candidate = created.json()
    assert candidate["email"] == "zoe.test@example.com"

    events = list(
        db.scalars(select(StageEvent).where(StageEvent.candidate_id == candidate["id"]))
    )
    assert [(e.from_stage, e.to_stage, e.changed_by) for e in events] == [
        (None, "Applied", _recruiter_id(db))
    ]

    duplicate = client.post("/api/candidates", json=payload, headers=recruiter_headers)
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "duplicate_email"


def test_move_stage_appends_exactly_one_event(
    db: Session, client: TestClient, recruiter_headers: dict[str, str]
) -> None:
    candidate = db.scalar(select(Candidate).where(Candidate.name == "Alice Chen"))
    assert candidate is not None
    before = len(
        db.scalars(select(StageEvent).where(StageEvent.candidate_id == candidate.id)).all()
    )

    moved = client.post(
        f"/api/candidates/{candidate.id}/move-stage",
        json={"to_stage": "Screened"},
        headers=recruiter_headers,
    )
    assert moved.status_code == 200
    body = moved.json()
    assert body["candidate"]["stage"] == "Screened"
    assert body["event"]["from_stage"] == "Applied"
    assert body["event"]["to_stage"] == "Screened"
    assert body["event"]["changed_by"] == _recruiter_id(db)

    after = len(
        db.scalars(select(StageEvent).where(StageEvent.candidate_id == candidate.id)).all()
    )
    assert after == before + 1

    repeated = client.post(
        f"/api/candidates/{candidate.id}/move-stage",
        json={"to_stage": "Screened"},
        headers=recruiter_headers,
    )
    assert repeated.status_code == 409
    assert repeated.json()["error"]["code"] == "stage_unchanged"
    assert len(
        db.scalars(select(StageEvent).where(StageEvent.candidate_id == candidate.id)).all()
    ) == after


def test_stage_events_are_append_only(db: Session) -> None:
    event_id = db.scalar(select(StageEvent.id).limit(1))
    assert event_id is not None

    with pytest.raises(DBAPIError):
        db.execute(
            update(StageEvent).where(StageEvent.id == event_id).values(to_stage="Joined")
        )
    db.rollback()

    with pytest.raises(DBAPIError):
        db.execute(delete(StageEvent).where(StageEvent.id == event_id))
    db.rollback()


def test_viewer_can_read_but_cannot_write(
    db: Session, client: TestClient, viewer_headers: dict[str, str]
) -> None:
    candidate = db.scalar(select(Candidate).where(Candidate.name == "Alice Chen"))
    assert candidate is not None
    assert client.get("/api/candidates", headers=viewer_headers).status_code == 200
    assert client.get(f"/api/candidates/{candidate.id}", headers=viewer_headers).status_code == 200

    payload = {"name": "No Access", "email": "no.access@example.com", "job_id": 1}
    assert client.post("/api/candidates", json=payload, headers=viewer_headers).status_code == 403
    assert (
        client.patch(
            f"/api/candidates/{candidate.id}", json={"name": "Nope"}, headers=viewer_headers
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/candidates/{candidate.id}/move-stage",
            json={"to_stage": "Screened"},
            headers=viewer_headers,
        ).status_code
        == 403
    )
    denied = client.delete(f"/api/candidates/{candidate.id}", headers=viewer_headers)
    assert denied.status_code == 403


def test_candidate_filters_pagination_and_stage_field_protection(
    client: TestClient, recruiter_headers: dict[str, str]
) -> None:
    applied = client.get(
        "/api/candidates?stage=Applied&page=1&page_size=2", headers=recruiter_headers
    )
    assert applied.status_code == 200
    body = applied.json()
    assert body["total"] == 3
    assert len(body["items"]) == 2
    assert all(item["stage"] == "Applied" for item in body["items"])

    searched = client.get("/api/candidates?search=Alice", headers=recruiter_headers)
    assert searched.json()["total"] == 1

    rejected = client.patch(
        "/api/candidates/1", json={"stage": "Rejected"}, headers=recruiter_headers
    )
    assert rejected.status_code == 422
