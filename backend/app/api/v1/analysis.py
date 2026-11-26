from collections.abc import Callable
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import ValidationError

from app.api.dependencies import get_analysis_orchestrator
from app.db.supabase import SupabaseRequestError
from app.api.analysis_errors import analysis_service_error
from app.llm.client import LLMRequestError
from app.rag.embeddings import EmbeddingError
from app.schemas.analysis import ProjectAnalysis, ProjectAnalysisEnvelope
from app.services.agent_run_repository import AgentRunNotFoundError
from app.services.analysis_orchestrator import ProjectAnalysisOrchestrator
from app.services.blocker_agent import BlockerOutputValidationError, InsufficientBlockerEvidenceError
from app.services.project_repository import ProjectNotFoundError
from app.services.risk_agent import InsufficientRiskEvidenceError, RiskOutputValidationError
from app.services.scope_agent import InsufficientScopeEvidenceError, NoIndexedDocumentsError, ScopeOutputValidationError

router = APIRouter(prefix="/projects/{project_id}/analysis", tags=["Project analysis"])


@router.post("", response_model=ProjectAnalysisEnvelope)
def run_project_analysis(
    project_id: UUID,
    service: ProjectAnalysisOrchestrator = Depends(get_analysis_orchestrator),
    scope_id: UUID | None = None,
    risk_id: UUID | None = None,
):
    try:
        return _execute(lambda: service.run(project_id, scope_id, risk_id) if scope_id else service.run(project_id))
    except HTTPException as exc:
        completed = getattr(exc.__cause__, "completed_runs", {})
        exc.headers = {**(exc.headers or {}), **{f"X-Completed-{name}": run_id for name, run_id in completed.items()}}
        raise


@router.get("", response_model=ProjectAnalysisEnvelope)
def get_latest_project_analysis(
    project_id: UUID,
    service: ProjectAnalysisOrchestrator = Depends(get_analysis_orchestrator),
):
    return _execute(lambda: service.latest(project_id))


def _execute(action: Callable[[], dict]):
    try:
        return {"data": ProjectAnalysis.model_validate(action())}
    except ProjectNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Project not found") from exc
    except AgentRunNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Complete project analysis not found") from exc
    except (NoIndexedDocumentsError, InsufficientScopeEvidenceError, InsufficientRiskEvidenceError, InsufficientBlockerEvidenceError) as exc:
        raise HTTPException(status_code=422, detail="Project does not contain sufficient indexed evidence") from exc
    except (ValidationError, ScopeOutputValidationError, RiskOutputValidationError, BlockerOutputValidationError) as exc:
        raise HTTPException(status_code=502, detail="Model returned an invalid project analysis") from exc
    except (LLMRequestError, EmbeddingError) as exc:
        raise analysis_service_error(exc) from exc
    except SupabaseRequestError as exc:
        raise HTTPException(status_code=503, detail="Database service is unavailable") from exc
