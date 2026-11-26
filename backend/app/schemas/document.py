from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.db.models.enums import DocumentStatus


class ChunkData(BaseModel):
    page: int = Field(ge=1)
    chunk_index: int = Field(ge=0)
    content: str = Field(min_length=1)


class DocumentUploader(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    status: DocumentStatus
    error: str | None
    page_count: int | None
    created_at: datetime
    uploaded_by: DocumentUploader = Field(validation_alias="uploader")


class DocumentUploadResponse(BaseModel):
    id: int
    status: DocumentStatus
    filename: str
