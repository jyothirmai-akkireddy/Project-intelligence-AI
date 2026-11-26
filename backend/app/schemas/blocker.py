from datetime import datetime
from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.agent import EvidenceCitation


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class BlockerStatus(StrEnum):
    OPEN = "open"
    RESOLVED = "resolved"
    UNKNOWN = "unknown"


class ActionPriority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"
    UNKNOWN = "unknown"


class ProjectBlocker(StrictModel):
    title: str
    description: str
    status: BlockerStatus
    owner: str | None
    affected_items: list[str]
    resolution_needed: str
    evidence: list[EvidenceCitation]


class PendingDecision(StrictModel):
    decision: str
    owner: str | None
    due_date: str | None
    impact_if_delayed: str
    evidence: list[EvidenceCitation]


class ActionItem(StrictModel):
    action: str
    owner: str | None
    due_date: str | None
    priority: ActionPriority
    source: Literal["explicit", "recommended"]
    rationale: str
    evidence: list[EvidenceCitation]


class BlockerAnalysis(StrictModel):
    summary: str
    blockers: list[ProjectBlocker]
    pending_decisions: list[PendingDecision]
    action_items: list[ActionItem]
    unknowns: list[str]


class BlockerAnalysisRun(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: UUID
    project_id: UUID
    agent_type: Literal["blocker"]
    status: Literal["completed"]
    model: str
    input_document_ids: list[UUID] = Field(default_factory=list)
    output: BlockerAnalysis
    error_message: None = None
    started_at: datetime | None = None
    finished_at: datetime
    created_at: datetime
    updated_at: datetime


class BlockerAnalysisEnvelope(BaseModel):
    data: BlockerAnalysisRun
