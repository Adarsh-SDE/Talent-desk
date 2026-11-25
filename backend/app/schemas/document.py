from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.db.models.enums import DocumentStatus


class ChunkData(BaseModel):
    page: int = Field(ge=1)
    chunk_index: int = Field(ge=0)
    content: str = Field(min_length=1)


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    status: DocumentStatus
    error: str | None
    page_count: int | None
    created_at: datetime


class DocumentUploadResponse(BaseModel):
    document: DocumentResponse
    job_id: str
    message: str = "Document queued for processing"
