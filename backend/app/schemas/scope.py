from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.agent import EvidenceCitation


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ScopeGoal(StrictModel):
    title: str
    description: str
    evidence: list[EvidenceCitation]


class ScopeDeliverable(StrictModel):
    name: str
    description: str
    owner: str | None
    due_date: str | None
    status: str | None
    dependencies: list[str]
    evidence: list[EvidenceCitation]


class ScopeMilestone(StrictModel):
    name: str
    description: str
    target_date: str | None
    status: str | None
    dependencies: list[str]
    evidence: list[EvidenceCitation]


class ScopeResponsibility(StrictModel):
    owner: str
    responsibility: str
    due_date: str | None
    evidence: list[EvidenceCitation]


class ScopeAnalysis(StrictModel):
    summary: str
    goals: list[ScopeGoal]
    deliverables: list[ScopeDeliverable]
    milestones: list[ScopeMilestone]
    responsibilities: list[ScopeResponsibility]
    assumptions: list[str]
    unknowns: list[str]


class ScopeAnalysisRun(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: UUID
    project_id: UUID
    agent_type: Literal["scope"]
    status: Literal["completed"]
    model: str
    input_document_ids: list[UUID] = Field(default_factory=list)
    output: ScopeAnalysis
    error_message: None = None
    started_at: datetime | None = None
    finished_at: datetime
    created_at: datetime
    updated_at: datetime


class ScopeAnalysisEnvelope(BaseModel):
    data: ScopeAnalysisRun
