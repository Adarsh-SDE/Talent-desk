from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_current_user, require_role
from app.db.models.enums import UserRole
from app.db.models.user import User
from app.db.session import get_db
from app.schemas.common import ErrorEnvelope, Paginated
from app.schemas.document import DocumentResponse, DocumentUploadResponse
from app.services import document_service, storage_service

router = APIRouter(prefix="/documents", tags=["Documents"])

RECRUITER = Depends(require_role(UserRole.RECRUITER))

ERRORS = {
    401: {"model": ErrorEnvelope, "description": "Missing or invalid token"},
    403: {"model": ErrorEnvelope, "description": "Viewer cannot write"},
    404: {"model": ErrorEnvelope, "description": "Document not found"},
    413: {"model": ErrorEnvelope, "description": "File too large"},
    422: {"model": ErrorEnvelope, "description": "Invalid file or request"},
    503: {"model": ErrorEnvelope, "description": "Queue unavailable"},
}


@router.post(
    "",
    response_model=DocumentUploadResponse,
    status_code=202,
    summary="Upload a PDF or TXT document",
    description="Stores the file, creates a pending record, and queues background ingestion.",
    responses=ERRORS,
)
def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    uploader: User = RECRUITER,
) -> DocumentUploadResponse:
    content = file.file.read(settings.max_upload_bytes + 1)
    filename = file.filename or "upload"
    suffix = document_service.validate_upload(filename, len(content))
    stored_path = storage_service.save_upload(filename, content, suffix)
    return document_service.register_upload(db, filename, stored_path, uploader.id)


@router.get(
    "",
    response_model=Paginated[DocumentResponse],
    summary="List documents",
    responses={401: ERRORS[401], 422: ERRORS[422]},
)
def list_documents(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Paginated[DocumentResponse]:
    return document_service.list_documents(db, page, page_size)


@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
    summary="Get document ingestion status",
    responses={401: ERRORS[401], 404: ERRORS[404], 422: ERRORS[422]},
)
def get_document(
    document_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> DocumentResponse:
    return document_service.get_document(db, document_id)


@router.delete(
    "/{document_id}",
    status_code=204,
    summary="Delete a document",
    responses=ERRORS,
)
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    _: User = RECRUITER,
) -> None:
    document_service.delete_document(db, document_id)
