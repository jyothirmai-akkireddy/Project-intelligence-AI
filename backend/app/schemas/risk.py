from datetime import datetime
from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.agent import EvidenceCitation


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RiskCategory(StrEnum):
    SCHEDULE = "schedule"
    DEPENDENCY = "dependency"
    DELIVERY = "delivery"
    OWNERSHIP = "ownership"
    RESOURCE = "resource"
    REQUIREMENTS = "requirements"
    TECHNICAL = "technical"
    OTHER = "other"


class RiskLevel(StrEnum):
    UNKNOWN = "unknown"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ProbabilityImpact(StrEnum):
    UNKNOWN = "unknown"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ProjectRisk(StrictModel):
    title: str
    category: RiskCategory
    description: str
    probability: ProbabilityImpact
    impact: ProbabilityImpact
    severity: RiskLevel
    rationale: str
    mitigation: str
    affected_deliverables: list[str]
    evidence: list[EvidenceCitation]


class DependencyGap(StrictModel):
    description: str
    affected_items: list[str]
    recommendation: str
    evidence: list[EvidenceCitation]


class DeliveryForecast(StrictModel):
    status: Literal["on_track", "at_risk", "critical", "unknown"]
    forecast_date: str | None
    rationale: str
    evidence: list[EvidenceCitation]


class RiskAnalysis(StrictModel):
    summary: str
    overall_risk_level: RiskLevel
    delivery_forecast: DeliveryForecast
    risks: list[ProjectRisk]
    dependency_gaps: list[DependencyGap]
    unknowns: list[str]


class RiskAnalysisRun(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: UUID
    project_id: UUID
    agent_type: Literal["risk"]
    status: Literal["completed"]
    model: str
    input_document_ids: list[UUID] = Field(default_factory=list)
    output: RiskAnalysis
    error_message: None = None
    started_at: datetime | None = None
    finished_at: datetime
    created_at: datetime
    updated_at: datetime


class RiskAnalysisEnvelope(BaseModel):
    data: RiskAnalysisRun
