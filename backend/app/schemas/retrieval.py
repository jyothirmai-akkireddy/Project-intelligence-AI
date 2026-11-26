from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class RetrievalQuery(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=20)
    min_similarity: float = Field(default=0.0, ge=0.0, le=1.0)

    @field_validator("query")
    @classmethod
    def query_must_contain_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("query must contain text")
        return normalized


class RetrievalResult(BaseModel):
    model_config = ConfigDict(extra="ignore")
    chunk_id: UUID
    document_id: UUID
    project_id: UUID
    filename: str
    chunk_index: int
    content: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    similarity: float


class RetrievalEnvelope(BaseModel):
    data: list[RetrievalResult]
