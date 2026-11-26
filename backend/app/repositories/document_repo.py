from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db.models import Chunk, Document
from app.db.models.enums import DocumentStatus
from app.schemas.document import ChunkData


def create(db: Session, filename: str, stored_path: str, uploaded_by: int) -> Document:
    document = Document(
        filename=filename,
        stored_path=stored_path,
        uploaded_by=uploaded_by,
        status=DocumentStatus.PENDING,
    )
    db.add(document)
    db.flush()
    return document


def get(db: Session, document_id: int) -> Document | None:
    return db.scalar(
        select(Document)
        .options(selectinload(Document.uploader))
        .where(Document.id == document_id)
    )


def list_documents(db: Session, page: int, page_size: int) -> tuple[list[Document], int]:
    total = int(db.scalar(select(func.count(Document.id))) or 0)
    rows: Sequence[Document] = db.scalars(
        select(Document)
        .options(selectinload(Document.uploader))
        .order_by(Document.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(rows), total


def set_processing(db: Session, document: Document) -> None:
    document.status = DocumentStatus.PROCESSING
    document.error = None
    db.flush()


def mark_ready(db: Session, document: Document, page_count: int) -> None:
    document.status = DocumentStatus.READY
    document.page_count = page_count
    document.error = None
    db.flush()


def mark_failed(db: Session, document: Document, error: str) -> None:
    document.status = DocumentStatus.FAILED
    document.error = error[:500]
    db.flush()


def replace_chunks(
    db: Session, document_id: int, chunks: list[ChunkData], vectors: list[list[float]]
) -> None:
    for existing in db.scalars(select(Chunk).where(Chunk.document_id == document_id)):
        db.delete(existing)
    db.flush()
    for chunk, vector in zip(chunks, vectors, strict=True):
        db.add(
            Chunk(
                document_id=document_id,
                page=chunk.page,
                chunk_index=chunk.chunk_index,
                content=chunk.content,
                embedding=vector,
            )
        )
    db.flush()


def delete(db: Session, document: Document) -> None:
    db.delete(document)
    db.flush()
