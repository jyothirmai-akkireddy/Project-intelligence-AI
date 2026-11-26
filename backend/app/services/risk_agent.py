from uuid import UUID

from app.agents.risk import (
    RISK_RETRIEVAL_QUERIES,
    RISK_SYSTEM_PROMPT,
    calculate_severity,
    overall_risk_level,
    risk_json_schema,
)
from app.agents.safety import (
    build_evidence_prompt,
    compact_scope_context,
    retrieve_agent_evidence,
    validate_evidence_citations,
)
from app.llm.client import StructuredLLM
from app.schemas.agent import AgentRunCreate, AgentRunStatus, AgentType
from app.schemas.retrieval import RetrievalResult
from app.schemas.risk import RiskAnalysis
from app.schemas.scope import ScopeAnalysis
from app.services.agent_run_repository import AgentRunNotFoundError, AgentRunRepository
from app.services.document_repository import DocumentRepository
from app.services.project_repository import ProjectRepository
from app.services.semantic_retrieval import SemanticRetrievalService


class ScopeAnalysisRequiredError(ValueError):
    pass


class InsufficientRiskEvidenceError(ValueError):
    pass


class RiskOutputValidationError(ValueError):
    pass


class RiskAgentService:
    def __init__(
        self, projects: ProjectRepository, documents: DocumentRepository,
        retrieval: SemanticRetrievalService, runs: AgentRunRepository,
        llm: StructuredLLM, model: str,
    ):
        self.projects = projects
        self.documents = documents
        self.retrieval = retrieval
        self.runs = runs
        self.llm = llm
        self.model = model

    def run(self, project_id: UUID) -> dict:
        self.projects.get(project_id)
        scope = self._latest_scope(project_id)
        indexed = [item for item in self.documents.list(project_id) if item.get("status") == "indexed"]
        if not indexed:
            raise InsufficientRiskEvidenceError("Project has no indexed documents")
        created = self.runs.create(AgentRunCreate(
            project_id=project_id, agent_type=AgentType.RISK, model=self.model,
            input_document_ids=[item["id"] for item in indexed],
        ))
        run_id = UUID(str(created["id"]))
        self.runs.update_status(project_id, run_id, AgentRunStatus.RUNNING)
        try:
            evidence = self._retrieve_evidence(project_id)
            prompt = (
                "<validated_scope>\n"
                + compact_scope_context(scope)
                + "\n</validated_scope>\n\n"
                + build_evidence_prompt(evidence)
            )
            raw = self.llm.complete_json(
                RISK_SYSTEM_PROMPT, prompt, "risk_analysis", risk_json_schema(),
            )
            output = RiskAnalysis.model_validate(raw)
            self._validate_grounding(output, evidence)
            for risk in output.risks:
                risk.severity = calculate_severity(risk.probability, risk.impact)
            output.overall_risk_level = overall_risk_level([risk.severity for risk in output.risks])
            return self.runs.update_status(
                project_id, run_id, AgentRunStatus.COMPLETED,
                output=output.model_dump(mode="json"),
            )
        except Exception:
            self._mark_failed(project_id, run_id)
            raise

    def latest(self, project_id: UUID) -> dict:
        self.projects.get(project_id)
        runs = self.runs.list(project_id, AgentType.RISK, AgentRunStatus.COMPLETED)
        if not runs:
            raise AgentRunNotFoundError("No completed risk analysis exists")
        return runs[0]

    def _latest_scope(self, project_id: UUID) -> ScopeAnalysis:
        runs = self.runs.list(project_id, AgentType.SCOPE, AgentRunStatus.COMPLETED)
        if not runs:
            raise ScopeAnalysisRequiredError("Run scope analysis before risk analysis")
        try:
            return ScopeAnalysis.model_validate(runs[0].get("output"))
        except Exception as exc:
            raise ScopeAnalysisRequiredError("Latest scope analysis is invalid") from exc

    def _retrieve_evidence(self, project_id: UUID) -> list[RetrievalResult]:
        return retrieve_agent_evidence(
            self.retrieval, project_id, RISK_RETRIEVAL_QUERIES,
            InsufficientRiskEvidenceError, "No relevant risk evidence was found",
        )

    @staticmethod
    def _validate_grounding(output: RiskAnalysis, evidence: list[RetrievalResult]) -> None:
        cited_groups = [item.evidence for item in output.risks]
        cited_groups.extend(item.evidence for item in output.dependency_gaps)
        if output.delivery_forecast.status != "unknown":
            cited_groups.append(output.delivery_forecast.evidence)
        validate_evidence_citations(cited_groups, evidence, RiskOutputValidationError)

    def _mark_failed(self, project_id: UUID, run_id: UUID) -> None:
        try:
            self.runs.update_status(
                project_id, run_id, AgentRunStatus.FAILED,
                error_message="Risk analysis failed",
            )
        except Exception:
            pass
