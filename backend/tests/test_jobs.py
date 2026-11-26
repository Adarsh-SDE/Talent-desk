from app.db.models import Candidate, Job
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session


def test_create_job_and_enforce_recruiter_role(
    client: TestClient,
    recruiter_headers: dict[str, str],
    viewer_headers: dict[str, str],
) -> None:
    payload = {
        "title": "Platform Engineer",
        "client_name": "Initech",
        "location": "Remote",
        "openings": 2,
    }
    created = client.post("/api/jobs", json=payload, headers=recruiter_headers)
    assert created.status_code == 201
    body = created.json()
    assert body["title"] == "Platform Engineer"
    assert body["status"] == "Open"
    assert body["id"] > 0

    denied = client.post("/api/jobs", json=payload, headers=viewer_headers)
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "forbidden"
    job_id = body["id"]
    assert client.patch(
        f"/api/jobs/{job_id}", json={"status": "Closed"}, headers=viewer_headers
    ).status_code == 403
    assert client.delete(f"/api/jobs/{job_id}", headers=viewer_headers).status_code == 403


def test_list_jobs_uses_one_grouped_summary(
    db: Session, client: TestClient, recruiter_headers: dict[str, str]
) -> None:
    jobs = db.scalars(select(Job).where(Job.title == "Python Developer")).all()
    assert len(jobs) == 1
    expected_total = len(
        db.scalars(select(Candidate).where(Candidate.job_id == jobs[0].id)).all()
    )

    response = client.get("/api/jobs", headers=recruiter_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    summary = next(item for item in body["items"] if item["title"] == "Python Developer")
    assert summary["total_candidates"] == expected_total
    assert sum(summary[stage] for stage in (
        "applied", "screened", "interviewed", "selected", "joined", "rejected"
    )) == summary["total_candidates"]


def test_update_and_delete_job(client: TestClient, recruiter_headers: dict[str, str]) -> None:
    created = client.post(
        "/api/jobs",
        json={"title": "QA Engineer", "client_name": "Umbrella"},
        headers=recruiter_headers,
    )
    job_id = created.json()["id"]

    updated = client.patch(
        f"/api/jobs/{job_id}",
        json={"status": "On hold", "openings": 4},
        headers=recruiter_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "On hold"
    assert updated.json()["openings"] == 4

    deleted = client.delete(f"/api/jobs/{job_id}", headers=recruiter_headers)
    assert deleted.status_code == 204
    assert client.get(f"/api/jobs/{job_id}", headers=recruiter_headers).status_code == 404


def test_job_validation_and_not_found(
    client: TestClient, recruiter_headers: dict[str, str]
) -> None:
    invalid = client.post("/api/jobs", json={"title": ""}, headers=recruiter_headers)
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "validation_error"
    assert client.get("/api/jobs/9999", headers=recruiter_headers).status_code == 404


def test_pinned_job_summary_contract(
    client: TestClient, recruiter_headers: dict[str, str]
) -> None:
    response = client.get("/api/jobs/summary?search=python", headers=recruiter_headers)
    assert response.status_code == 200
    body = response.json()
    assert list(body) == ["items"]
    assert len(body["items"]) == 1
    item = body["items"][0]
    assert item["title"] == "Python Developer"
    assert item["stage_counts"].keys() == {
        "Applied",
        "Screened",
        "Interviewed",
        "Selected",
        "Joined",
        "Rejected",
    }


def test_paginated_jobs_support_case_insensitive_search(
    client: TestClient, recruiter_headers: dict[str, str]
) -> None:
    response = client.get(
        "/api/jobs?search=python&page=1&page_size=1", headers=recruiter_headers
    )
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["page"] == 1
    assert body["page_size"] == 1
    assert body["items"][0]["title"] == "Python Developer"
