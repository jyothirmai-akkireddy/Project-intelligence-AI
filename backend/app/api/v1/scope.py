from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import ValidationError

from app.api.dependencies import get_scope_agent_service
from app.db.supabase import SupabaseRequestError
from app.api.analysis_errors import analysis_service_error
from app.llm.client import LLMRequestError
from app.rag.embeddings import EmbeddingError
from app.schemas.scope import ScopeAnalysisEnvelope, ScopeAnalysisRun
from app.services.agent_run_repository import AgentRunNotFoundError
from app.services.project_repository import ProjectNotFoundError
from app.services.scope_agent import (
    InsufficientScopeEvidenceError,
    NoIndexedDocumentsError,
    ScopeAgentService,
    ScopeOutputValidationError,
)

router = APIRouter(prefix="/projects/{project_id}/analysis/scope", tags=["Scope analysis"])


@router.post("", response_model=ScopeAnalysisEnvelope)
def run_scope_analysis(
    project_id: UUID,
    service: ScopeAgentService = Depends(get_scope_agent_service),
):
    return _execute(lambda: service.run(project_id))


@router.get("", response_model=ScopeAnalysisEnvelope)
def get_latest_scope_analysis(
    project_id: UUID,
    service: ScopeAgentService = Depends(get_scope_agent_service),
):
    return _execute(lambda: service.latest(project_id))


def _execute(action):
    try:
        return {"data": ScopeAnalysisRun.model_validate(action())}
    except ProjectNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Project not found") from exc
    except AgentRunNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Scope analysis not found") from exc
    except NoIndexedDocumentsError as exc:
        raise HTTPException(status_code=409, detail="Index a project document before analysis") from exc
    except InsufficientScopeEvidenceError as exc:
        raise HTTPException(status_code=422, detail="No relevant scope evidence was found") from exc
    except (ValidationError, ScopeOutputValidationError) as exc:
        raise HTTPException(status_code=502, detail="Model returned an invalid scope analysis") from exc
    except (LLMRequestError, EmbeddingError) as exc:
        raise analysis_service_error(exc) from exc
    except SupabaseRequestError as exc:
        raise HTTPException(status_code=503, detail="Database service is unavailable") from exc
