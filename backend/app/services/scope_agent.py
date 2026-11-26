from uuid import UUID

from pydantic import ValidationError

from app.agents.safety import (
    build_evidence_prompt,
    retrieve_agent_evidence,
    validate_evidence_citations,
)
from app.agents.scope import SCOPE_RETRIEVAL_QUERIES, SCOPE_SYSTEM_PROMPT, scope_json_schema
from app.llm.client import StructuredLLM
from app.schemas.agent import AgentRunCreate, AgentRunStatus, AgentType
from app.schemas.retrieval import RetrievalResult
from app.schemas.scope import ScopeAnalysis
from app.services.agent_run_repository import AgentRunNotFoundError, AgentRunRepository
from app.services.document_repository import DocumentRepository
from app.services.project_repository import ProjectRepository
from app.services.semantic_retrieval import SemanticRetrievalService


class NoIndexedDocumentsError(ValueError):
    pass


class InsufficientScopeEvidenceError(ValueError):
    pass


class ScopeOutputValidationError(ValueError):
    pass


class ScopeAgentService:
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
        indexed = [item for item in self.documents.list(project_id) if item.get("status") == "indexed"]
        if not indexed:
            raise NoIndexedDocumentsError("Project has no indexed documents")
        created = self.runs.create(AgentRunCreate(
            project_id=project_id, agent_type=AgentType.SCOPE, model=self.model,
            input_document_ids=[item["id"] for item in indexed],
        ))
        run_id = UUID(str(created["id"]))
        self.runs.update_status(project_id, run_id, AgentRunStatus.RUNNING)
        try:
            evidence = self._retrieve_evidence(project_id)
            evidence_prompt = build_evidence_prompt(evidence)
            schema = scope_json_schema()
            raw = self.llm.complete_json(
                SCOPE_SYSTEM_PROMPT, evidence_prompt, "scope_analysis", schema,
            )
            try:
                output = ScopeAnalysis.model_validate(raw)
                self._validate_grounding(output, evidence)
            except (ValidationError, ScopeOutputValidationError) as exc:
                repair_prompt = (
                    SCOPE_SYSTEM_PROMPT
                    + "\nYour previous answer failed application validation: "
                    + str(exc)[:300]
                    + "\nCorrect it once. Keep only findings supported by the supplied evidence. "
                    "For every finding, copy all citation identifiers exactly and use a short "
                    "contiguous quote copied verbatim from its cited evidence block."
                )
                repaired = self.llm.complete_json(
                    repair_prompt, evidence_prompt, "scope_analysis_repair", schema,
                )
                output = ScopeAnalysis.model_validate(repaired)
                self._validate_grounding(output, evidence)
            return self.runs.update_status(
                project_id, run_id, AgentRunStatus.COMPLETED,
                output=output.model_dump(mode="json"),
            )
        except Exception:
            self._mark_failed(project_id, run_id)
            raise

    def latest(self, project_id: UUID) -> dict:
        self.projects.get(project_id)
        runs = self.runs.list(project_id, AgentType.SCOPE, AgentRunStatus.COMPLETED)
        if not runs:
            raise AgentRunNotFoundError("No completed scope analysis exists")
        return runs[0]

    def _retrieve_evidence(self, project_id: UUID) -> list[RetrievalResult]:
        return retrieve_agent_evidence(
            self.retrieval, project_id, SCOPE_RETRIEVAL_QUERIES,
            InsufficientScopeEvidenceError, "No relevant scope evidence was found",
        )

    @staticmethod
    def _validate_grounding(output: ScopeAnalysis, evidence: list[RetrievalResult]) -> None:
        findings = [*output.goals, *output.deliverables, *output.milestones, *output.responsibilities]
        validate_evidence_citations(
            (finding.evidence for finding in findings), evidence, ScopeOutputValidationError,
        )

    def _mark_failed(self, project_id: UUID, run_id: UUID) -> None:
        try:
            self.runs.update_status(
                project_id, run_id, AgentRunStatus.FAILED,
                error_message="Scope analysis failed",
            )
        except Exception:
            pass
