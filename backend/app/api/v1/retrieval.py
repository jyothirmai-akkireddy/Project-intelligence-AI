from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import get_semantic_retrieval_service
from app.db.supabase import SupabaseRequestError
from app.rag.embeddings import EmbeddingError
from app.schemas.retrieval import RetrievalEnvelope, RetrievalQuery, RetrievalResult
from app.services.project_repository import ProjectNotFoundError
from app.services.semantic_retrieval import SemanticRetrievalService

router = APIRouter(prefix="/projects/{project_id}/retrieval", tags=["Retrieval"])


@router.post("/search", response_model=RetrievalEnvelope)
def semantic_search(
    project_id: UUID, payload: RetrievalQuery,
    service: SemanticRetrievalService = Depends(get_semantic_retrieval_service),
):
    try:
        results = service.search(
            project_id, payload.query, payload.top_k, payload.min_similarity
        )
        return {"data": [RetrievalResult.model_validate(item) for item in results]}
    except ProjectNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Project not found") from exc
    except EmbeddingError as exc:
        raise HTTPException(status_code=503, detail="Embedding service is unavailable") from exc
    except SupabaseRequestError as exc:
        raise HTTPException(status_code=503, detail="Database service is unavailable") from exc
