from collections.abc import Callable
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import ValidationError

from app.api.dependencies import get_blocker_agent_service
from app.db.supabase import SupabaseRequestError
from app.api.analysis_errors import analysis_service_error
from app.llm.client import LLMRequestError
from app.rag.embeddings import EmbeddingError
from app.schemas.blocker import BlockerAnalysisEnvelope, BlockerAnalysisRun
from app.services.agent_run_repository import AgentRunNotFoundError
from app.services.blocker_agent import (
    BlockerAgentService,
    BlockerOutputValidationError,
    InsufficientBlockerEvidenceError,
    ScopeAnalysisRequiredError,
)
from app.services.project_repository import ProjectNotFoundError

router = APIRouter(prefix="/projects/{project_id}/analysis/blockers", tags=["Blocker analysis"])


@router.post("", response_model=BlockerAnalysisEnvelope)
def run_blocker_analysis(
    project_id: UUID,
    service: BlockerAgentService = Depends(get_blocker_agent_service),
):
    return _execute(lambda: service.run(project_id))


@router.get("", response_model=BlockerAnalysisEnvelope)
def get_latest_blocker_analysis(
    project_id: UUID,
    service: BlockerAgentService = Depends(get_blocker_agent_service),
):
    return _execute(lambda: service.latest(project_id))


def _execute(action: Callable[[], dict]):
    try:
        return {"data": BlockerAnalysisRun.model_validate(action())}
    except ProjectNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Project not found") from exc
    except AgentRunNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Blocker analysis not found") from exc
    except ScopeAnalysisRequiredError as exc:
        raise HTTPException(status_code=409, detail="Complete scope analysis before blocker analysis") from exc
    except InsufficientBlockerEvidenceError as exc:
        raise HTTPException(status_code=422, detail="No relevant blocker evidence was found") from exc
    except (ValidationError, BlockerOutputValidationError) as exc:
        raise HTTPException(status_code=502, detail="Model returned an invalid blocker analysis") from exc
    except (LLMRequestError, EmbeddingError) as exc:
        raise analysis_service_error(exc) from exc
    except SupabaseRequestError as exc:
        raise HTTPException(status_code=503, detail="Database service is unavailable") from exc
