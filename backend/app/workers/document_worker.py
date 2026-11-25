import logging
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.logging import log_context
from app.db.session import SessionLocal
from app.repositories import document_repo
from app.services import embedding_service, text_service

logger = logging.getLogger(__name__)


def _fail(db: Session, document_id: int, error: str) -> None:
    db.rollback()
    document = document_repo.get(db, document_id)
    if document is not None:
        document_repo.mark_failed(db, document, error)
        db.commit()


def ingest_document(document_id: int) -> None:
    """RQ job: extract, chunk, embed and store one uploaded document."""
    with SessionLocal() as db:
        document = document_repo.get(db, document_id)
        if document is None:
            log_context(logger, logging.WARNING, "document_missing", document_id=document_id)
            return
        stored_path = document.stored_path
        filename = document.filename
        document_repo.set_processing(db, document)
        db.commit()
        try:
            pages = text_service.extract_pages(stored_path, Path(filename).suffix.lower())
            chunks = text_service.chunk_pages(pages)
            if not chunks:
                raise ValueError("No extractable text found")
            vectors = embedding_service.embed([chunk.content for chunk in chunks])
            document_repo.replace_chunks(db, document_id, chunks, vectors)
            refreshed = document_repo.get(db, document_id)
            if refreshed is None:
                raise ValueError("Document disappeared during ingestion")
            document_repo.mark_ready(db, refreshed, len(pages))
            db.commit()
        except Exception as exc:
            _fail(db, document_id, str(exc))
            log_context(
                logger,
                logging.ERROR,
                "document_ingestion_failed",
                document_id=document_id,
                error=str(exc),
            )
