from pydantic import BaseModel, ConfigDict

from app.schemas.blocker import BlockerAnalysisRun
from app.schemas.risk import RiskAnalysisRun
from app.schemas.scope import ScopeAnalysisRun


class ProjectAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scope: ScopeAnalysisRun
    risk: RiskAnalysisRun
    blocker: BlockerAnalysisRun


class ProjectAnalysisEnvelope(BaseModel):
    data: ProjectAnalysis
