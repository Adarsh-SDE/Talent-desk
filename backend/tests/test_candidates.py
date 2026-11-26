from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from app.core.errors import AppError
from app.db.models import Candidate, StageEvent, User
from app.db.session import SessionLocal
from app.repositories import candidate_repo
from app.schemas.candidate import CandidateMoveRequest
from app.seed import RECRUITER_EMAIL
from app.services import candidate_service
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select, update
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


def test_candidate_ctc_values_serialize_as_json_numbers(
    client: TestClient, recruiter_headers: dict[str, str]
) -> None:
    response = client.post(
        "/api/candidates",
        json={
            "name": "Numeric CTC",
            "email": "numeric.ctc@example.com",
            "job_id": 1,
            "current_ctc": 12.5,
            "expected_ctc": 18,
        },
        headers=recruiter_headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["current_ctc"] == 12.5 and isinstance(body["current_ctc"], float)
    assert body["expected_ctc"] == 18 and isinstance(body["expected_ctc"], (int, float))


def test_candidate_delete_preserves_append_only_history(
    db: Session, client: TestClient, recruiter_headers: dict[str, str]
) -> None:
    created = client.post(
        "/api/candidates",
        json={"name": "Delete Audit", "email": "delete.audit@example.com", "job_id": 1},
        headers=recruiter_headers,
    )
    assert created.status_code == 201
    candidate_id = created.json()["id"]
    event_id = db.scalar(select(StageEvent.id).where(StageEvent.candidate_id == candidate_id))
    assert event_id is not None

    deleted = client.delete(f"/api/candidates/{candidate_id}", headers=recruiter_headers)
    assert deleted.status_code == 204
    assert db.scalar(select(Candidate.id).where(Candidate.id == candidate_id)) is None
    assert db.scalar(select(StageEvent.id).where(StageEvent.id == event_id)) == event_id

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
    assert body["event"]["changed_by"] == {
        "id": _recruiter_id(db),
        "email": RECRUITER_EMAIL,
    }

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
    assert repeated.json()["error"]["code"] == "invalid_stage_transition"
    assert len(
        db.scalars(select(StageEvent).where(StageEvent.candidate_id == candidate.id)).all()
    ) == after


def test_move_stage_rolls_back_candidate_and_event_when_event_flush_fails(
    db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    candidate = db.scalar(select(Candidate).where(Candidate.name == "Alice Chen"))
    assert candidate is not None
    candidate_id = candidate.id
    before = db.scalar(
        select(func.count(StageEvent.id)).where(StageEvent.candidate_id == candidate_id)
    )
    append = candidate_repo.append_stage_event

    def append_then_fail(*args: object, **kwargs: object) -> StageEvent:
        append(*args, **kwargs)  # type: ignore[arg-type]
        raise RuntimeError("forced stage-event failure")

    monkeypatch.setattr(candidate_repo, "append_stage_event", append_then_fail)
    with pytest.raises(RuntimeError, match="forced stage-event failure"):
        candidate_service.move_stage(
            db, candidate_id, CandidateMoveRequest(to_stage="Screened"), _recruiter_id(db)
        )
    db.expire_all()
    assert db.scalar(select(Candidate.stage).where(Candidate.id == candidate_id)) == "Applied"
    assert db.scalar(
        select(func.count(StageEvent.id)).where(StageEvent.candidate_id == candidate_id)
    ) == before


def test_concurrent_moves_keep_stage_event_chain_consistent(db: Session) -> None:
    candidate = db.scalar(select(Candidate).where(Candidate.name == "Alice Chen"))
    assert candidate is not None
    candidate_id = candidate.id
    recruiter_id = _recruiter_id(db)
    start = Barrier(2)

    def move(to_stage: str) -> tuple[str | None, str]:
        with SessionLocal() as session:
            start.wait(timeout=5)
            result = candidate_service.move_stage(
                session,
                candidate_id,
                CandidateMoveRequest(to_stage=to_stage),
                recruiter_id,
            )
            return (
                result.event.from_stage.value if result.event.from_stage else None,
                result.event.to_stage.value,
            )

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(move, ("Screened", "Rejected")))

    db.expire_all()
    events = list(
        db.scalars(
            select(StageEvent)
            .where(StageEvent.candidate_id == candidate_id)
            .order_by(StageEvent.id)
        )
    )
    assert len(results) == 2
    assert len(events) == 3
    assert events[1].from_stage == events[0].to_stage
    assert events[2].from_stage == events[1].to_stage
    assert db.scalar(select(Candidate.stage).where(Candidate.id == candidate_id)) == events[
        2
    ].to_stage


def test_concurrent_same_stage_moves_return_one_clear_conflict(db: Session) -> None:
    candidate = db.scalar(select(Candidate).where(Candidate.name == "Alice Chen"))
    assert candidate is not None
    candidate_id = candidate.id
    recruiter_id = _recruiter_id(db)
    start = Barrier(2)

    def move() -> tuple[str, str | None]:
        with SessionLocal() as session:
            start.wait(timeout=5)
            try:
                candidate_service.move_stage(
                    session,
                    candidate_id,
                    CandidateMoveRequest(to_stage="Screened"),
                    recruiter_id,
                )
                return "moved", None
            except AppError as error:
                return "conflict", error.message

    with ThreadPoolExecutor(max_workers=2) as executor:
        outcomes = list(executor.map(lambda _: move(), range(2)))

    db.expire_all()
    assert sorted(status for status, _ in outcomes) == ["conflict", "moved"]
    assert next(message for status, message in outcomes if status == "conflict") == (
        "Candidate is already in that stage"
    )
    assert db.scalar(select(Candidate.stage).where(Candidate.id == candidate_id)) == "Screened"
    assert db.scalar(
        select(func.count(StageEvent.id)).where(StageEvent.candidate_id == candidate_id)
    ) == 2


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


def test_history_is_newest_first_with_changed_by_object(
    db: Session, client: TestClient, recruiter_headers: dict[str, str]
) -> None:
    candidate = db.scalar(select(Candidate).where(Candidate.name == "Alice Chen"))
    assert candidate is not None
    first = client.post(
        f"/api/candidates/{candidate.id}/move-stage",
        json={"to_stage": "Screened"},
        headers=recruiter_headers,
    )
    assert first.status_code == 200
    second = client.post(
        f"/api/candidates/{candidate.id}/move-stage",
        json={"to_stage": "Interviewed"},
        headers=recruiter_headers,
    )
    assert second.status_code == 200
    history = client.get(
        f"/api/candidates/{candidate.id}/history", headers=recruiter_headers
    ).json()["items"]
    assert history[0]["to_stage"] == "Interviewed"
    assert history[0]["changed_by"] == {
        "id": _recruiter_id(db),
        "email": RECRUITER_EMAIL,
    }


def test_candidate_update_rejects_duplicate_email_with_field_detail(
    client: TestClient, recruiter_headers: dict[str, str]
) -> None:
    response = client.patch(
        "/api/candidates/1",
        json={"email": "candidate02@talentdesk.dev"},
        headers=recruiter_headers,
    )
    assert response.status_code == 409
    assert response.json()["error"] == {
        "code": "duplicate_email",
        "message": "A candidate with that email already exists",
        "details": [
            {"field": "email", "message": "A candidate with that email already exists"}
        ],
    }
