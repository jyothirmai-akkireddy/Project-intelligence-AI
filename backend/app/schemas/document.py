from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DocumentResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: UUID
    project_id: UUID
    filename: str
    file_type: Literal["pdf", "docx", "csv", "txt"]
    file_size: int
    storage_path: str
    content_hash: str
    status: Literal["pending", "processing", "indexed", "failed"]
    error_message: str | None = None
    extraction_metadata: dict[str, Any] = Field(default_factory=dict)
    extracted_text_length: int = 0
    created_at: datetime
    updated_at: datetime


class DocumentEnvelope(BaseModel):
    data: DocumentResponse


class DocumentListEnvelope(BaseModel):
    data: list[DocumentResponse]
