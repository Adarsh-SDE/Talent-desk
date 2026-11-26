from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.db.models import Document
from app.repositories import document_repo
from app.schemas.common import Paginated
from app.schemas.document import DocumentResponse, DocumentUploadResponse
from app.services import queue_service, storage_service

ALLOWED_SUFFIXES = {".pdf", ".txt"}


def validate_upload(filename: str, size: int) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise AppError(422, "unsupported_file_type", "Only PDF and TXT files are supported")
    if size == 0:
        raise AppError(422, "empty_file", "The uploaded file is empty")
    if size > settings.max_upload_bytes:
        raise AppError(
            413,
            "file_too_large",
            f"File exceeds the {settings.max_upload_mb} MB upload limit",
        )
    return suffix


def register_upload(
    db: Session, filename: str, stored_path: str, uploaded_by: int
) -> DocumentUploadResponse:
    document = document_repo.create(db, filename, stored_path, uploaded_by)
    db.commit()
    try:
        queue_service.enqueue_document_ingest(document.id)
    except Exception as exc:
        document_repo.mark_failed(db, document, "Could not queue ingestion")
        db.commit()
        raise AppError(503, "queue_unavailable", "Document could not be queued") from exc
    return DocumentUploadResponse(
        id=document.id,
        status=document.status,
        filename=document.filename,
    )


def list_documents(db: Session, page: int, page_size: int) -> Paginated[DocumentResponse]:
    documents, total = document_repo.list_documents(db, page, page_size)
    return Paginated(
        items=[DocumentResponse.model_validate(item) for item in documents],
        total=total,
        page=page,
        page_size=page_size,
    )


def _get_or_404(db: Session, document_id: int) -> Document:
    document = document_repo.get(db, document_id)
    if document is None:
        raise AppError(404, "document_not_found", f"Document {document_id} does not exist")
    return document


def get_document(db: Session, document_id: int) -> DocumentResponse:
    return DocumentResponse.model_validate(_get_or_404(db, document_id))


def delete_document(db: Session, document_id: int) -> None:
    document = _get_or_404(db, document_id)
    stored_path = document.stored_path
    document_repo.delete(db, document)
    db.commit()
    storage_service.remove_file(stored_path)
