from collections.abc import Callable
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import ValidationError

from app.api.dependencies import get_risk_agent_service
from app.db.supabase import SupabaseRequestError
from app.api.analysis_errors import analysis_service_error
from app.llm.client import LLMRequestError
from app.rag.embeddings import EmbeddingError
from app.schemas.risk import RiskAnalysisEnvelope, RiskAnalysisRun
from app.services.agent_run_repository import AgentRunNotFoundError
from app.services.project_repository import ProjectNotFoundError
from app.services.risk_agent import (
    InsufficientRiskEvidenceError,
    RiskAgentService,
    RiskOutputValidationError,
    ScopeAnalysisRequiredError,
)

router = APIRouter(prefix="/projects/{project_id}/analysis/risks", tags=["Risk analysis"])


@router.post("", response_model=RiskAnalysisEnvelope)
def run_risk_analysis(
    project_id: UUID,
    service: RiskAgentService = Depends(get_risk_agent_service),
):
    return _execute(lambda: service.run(project_id))


@router.get("", response_model=RiskAnalysisEnvelope)
def get_latest_risk_analysis(
    project_id: UUID,
    service: RiskAgentService = Depends(get_risk_agent_service),
):
    return _execute(lambda: service.latest(project_id))


def _execute(action: Callable[[], dict]):
    try:
        return {"data": RiskAnalysisRun.model_validate(action())}
    except ProjectNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Project not found") from exc
    except AgentRunNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Risk analysis not found") from exc
    except ScopeAnalysisRequiredError as exc:
        raise HTTPException(status_code=409, detail="Complete scope analysis before risk analysis") from exc
    except InsufficientRiskEvidenceError as exc:
        raise HTTPException(status_code=422, detail="No relevant risk evidence was found") from exc
    except (ValidationError, RiskOutputValidationError) as exc:
        raise HTTPException(status_code=502, detail="Model returned an invalid risk analysis") from exc
    except (LLMRequestError, EmbeddingError) as exc:
        raise analysis_service_error(exc) from exc
    except SupabaseRequestError as exc:
        raise HTTPException(status_code=503, detail="Database service is unavailable") from exc
