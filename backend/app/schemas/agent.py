from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AgentType(StrEnum):
    SCOPE = "scope"
    RISK = "risk"
    BLOCKER = "blocker"


class AgentRunStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class EvidenceCitation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chunk_id: UUID
    document_id: UUID
    filename: str = Field(min_length=1, max_length=255)
    chunk_index: int = Field(ge=0)
    quote: str = Field(min_length=1, max_length=2000)
    similarity: float | None = Field(ge=0, le=1)

    @field_validator("filename", "quote")
    @classmethod
    def text_must_contain_content(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("value must contain text")
        return normalized


class AgentRunCreate(BaseModel):
    project_id: UUID
    agent_type: AgentType
    model: str = Field(min_length=1, max_length=200)
    input_document_ids: list[UUID] = Field(default_factory=list, max_length=500)


class AgentRun(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: UUID
    project_id: UUID
    agent_type: AgentType
    status: AgentRunStatus
    model: str
    input_document_ids: list[UUID] = Field(default_factory=list)
    output: dict[str, Any] | None = None
    error_message: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
