from pathlib import Path

import pytest
from app.db.models import Chunk, Document
from app.repositories import document_repo
from app.seed import RECRUITER_EMAIL
from app.services import embedding_service, queue_service, text_service
from app.workers import document_worker
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session


def _fake_embed(texts: list[str]) -> list[list[float]]:
    return [[0.01] * 384 for _ in texts]


def _recruiter_id(db: Session) -> int:
    from app.db.models import User

    user = db.scalar(select(User).where(User.email == RECRUITER_EMAIL))
    assert user is not None
    return user.id


def test_upload_queues_ingest_and_enforces_role(
    db: Session,
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    recruiter_headers: dict[str, str],
    viewer_headers: dict[str, str],
) -> None:
    monkeypatch.setattr(queue_service, "enqueue_document_ingest", lambda doc_id: "rq-123")
    response = client.post(
        "/api/documents",
        files={"file": ("notes.txt", b"hello world", "text/plain")},
        headers=recruiter_headers,
    )
    assert response.status_code == 202
    body = response.json()
    assert body == {"id": body["id"], "status": "pending", "filename": "notes.txt"}
    stored = db.scalar(select(Document).where(Document.id == body["id"]))
    assert stored is not None
    assert Path(stored.stored_path).exists()

    denied = client.post(
        "/api/documents",
        files={"file": ("notes.txt", b"hello", "text/plain")},
        headers=viewer_headers,
    )
    assert denied.status_code == 403


def test_unsupported_file_type_rejected(
    client: TestClient, recruiter_headers: dict[str, str]
) -> None:
    response = client.post(
        "/api/documents",
        files={"file": ("payload.exe", b"binary", "application/octet-stream")},
        headers=recruiter_headers,
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "unsupported_file_type"


def test_txt_ingestion_stores_384_dimensional_chunks(
    db: Session,
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    recruiter_headers: dict[str, str],
) -> None:
    monkeypatch.setattr(queue_service, "enqueue_document_ingest", lambda doc_id: "rq-txt")
    monkeypatch.setattr(embedding_service, "embed", _fake_embed)
    upload = client.post(
        "/api/documents",
        files={"file": ("resume.txt", b"Talent desk recruitment pipeline " * 60, "text/plain")},
        headers=recruiter_headers,
    )
    document_id = upload.json()["id"]

    document_worker.ingest_document(document_id)

    db.expire_all()
    document = db.scalar(select(Document).where(Document.id == document_id))
    assert document is not None
    assert document.status.value == "ready"
    assert document.page_count == 1
    chunks = list(
        db.scalars(select(Chunk).where(Chunk.document_id == document_id).order_by(Chunk.id))
    )
    assert chunks
    assert all(len(chunk.embedding) == 384 for chunk in chunks)
    assert chunks[0].page == 1
    assert "Talent" in chunks[0].content


def test_pdf_ingestion_uses_extracted_pages(
    db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    class FakePage:
        def __init__(self, text: str) -> None:
            self.text = text

        def extract_text(self) -> str:
            return self.text

    class FakeReader:
        pages = [FakePage("page one text"), FakePage("page two text")]

    monkeypatch.setattr(text_service, "PdfReader", lambda _: FakeReader())
    monkeypatch.setattr(embedding_service, "embed", _fake_embed)
    document = document_repo.create(
        db, "cv.pdf", "/tmp/never-read.pdf", _recruiter_id(db)
    )
    db.commit()

    document_worker.ingest_document(document.id)

    db.expire_all()
    refreshed = db.scalar(select(Document).where(Document.id == document.id))
    assert refreshed is not None
    assert refreshed.status.value == "ready"
    assert refreshed.page_count == 2
    chunks = db.scalars(select(Chunk).where(Chunk.document_id == document.id))
    pages = {chunk.page for chunk in chunks}
    assert pages == {1, 2}


def test_ingestion_failure_marks_document_failed(
    db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(embedding_service, "embed", _fake_embed)
    document = document_repo.create(
        db, "missing.txt", "/tmp/definitely-missing-document.txt", _recruiter_id(db)
    )
    db.commit()

    document_worker.ingest_document(document.id)

    db.expire_all()
    refreshed = db.scalar(select(Document).where(Document.id == document.id))
    assert refreshed is not None
    assert refreshed.status.value == "failed"
    assert refreshed.error


def test_list_get_and_delete_document(
    db: Session,
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    recruiter_headers: dict[str, str],
    viewer_headers: dict[str, str],
) -> None:
    monkeypatch.setattr(queue_service, "enqueue_document_ingest", lambda doc_id: "rq-del")
    upload = client.post(
        "/api/documents",
        files={"file": ("delete-me.txt", b"content", "text/plain")},
        headers=recruiter_headers,
    )
    document_id = upload.json()["id"]
    document_row = db.scalar(select(Document).where(Document.id == document_id))
    assert document_row is not None
    stored_path = Path(document_row.stored_path)
    db.add(
        Chunk(
            document_id=document_id,
            page=1,
            chunk_index=0,
            content="An indexed passage.",
            embedding=_fake_embed(["passage"])[0],
        )
    )
    db.commit()

    assert client.get("/api/documents", headers=viewer_headers).json()["total"] == 1
    document = client.get(f"/api/documents/{document_id}", headers=viewer_headers)
    assert document.status_code == 200
    assert document.json()["uploaded_by"] == {
        "id": 1,
        "email": RECRUITER_EMAIL,
    }
    assert (
        client.delete(f"/api/documents/{document_id}", headers=viewer_headers).status_code == 403
    )
    deleted = client.delete(f"/api/documents/{document_id}", headers=recruiter_headers)
    assert deleted.status_code == 204
    db.expire_all()
    assert not stored_path.exists()
    assert db.scalar(select(Chunk.id).where(Chunk.document_id == document_id)) is None
    assert client.get(f"/api/documents/{document_id}", headers=recruiter_headers).status_code == 404


def test_chunker_keeps_pages_separate_and_uses_recursive_overlap() -> None:
    first_page = ("TalentDesk candidates need careful matching. " * 40).strip()
    second_page = ("Second page contains a different policy. " * 30).strip()
    chunks = text_service.chunk_pages([first_page, second_page])

    assert chunks
    assert {chunk.page for chunk in chunks} == {1, 2}
    assert all(len(chunk.content) <= text_service.CHUNK_SIZE for chunk in chunks)
    assert [chunk.chunk_index for chunk in chunks if chunk.page == 1] == list(
        range(sum(chunk.page == 1 for chunk in chunks))
    )
    page_one = [chunk.content for chunk in chunks if chunk.page == 1]
    if len(page_one) > 1:
        assert page_one[0][-30:] in page_one[1]
