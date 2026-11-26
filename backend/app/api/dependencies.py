from functools import lru_cache

from fastapi import HTTPException, status

from app.core.config import get_llm_settings, get_supabase_settings
from app.db.supabase import SupabaseConfigurationError, SupabaseRestClient
from app.services.project_repository import ProjectRepository
from app.services.document_ingestion import DocumentIngestionService
from app.services.document_repository import DocumentRepository
from app.services.chunk_repository import ChunkRepository
from app.rag.embeddings import SentenceTransformerEmbedder
from app.services.retrieval_repository import RetrievalRepository
from app.services.semantic_retrieval import SemanticRetrievalService
from app.llm.client import LLMConfigurationError, OpenAICompatibleLLM
from app.services.agent_run_repository import AgentRunRepository
from app.services.scope_agent import ScopeAgentService
from app.services.risk_agent import RiskAgentService
from app.services.blocker_agent import BlockerAgentService
from app.services.analysis_orchestrator import ProjectAnalysisOrchestrator


@lru_cache(maxsize=1)
def get_embedder() -> SentenceTransformerEmbedder:
    """Keep the embedding model loaded once per process instead of reloading per request."""
    return SentenceTransformerEmbedder()


def get_project_repository() -> ProjectRepository:
    try:
        return ProjectRepository(SupabaseRestClient(get_supabase_settings()))
    except SupabaseConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is not configured",
        ) from exc


def get_document_ingestion_service() -> DocumentIngestionService:
    try:
        client = SupabaseRestClient(get_supabase_settings())
        return DocumentIngestionService(
            DocumentRepository(client), ProjectRepository(client), ChunkRepository(client),
            embedder=get_embedder(),
        )
    except SupabaseConfigurationError as exc:
        raise HTTPException(status_code=503, detail="Database is not configured") from exc


def get_semantic_retrieval_service() -> SemanticRetrievalService:
    try:
        client = SupabaseRestClient(get_supabase_settings())
        return SemanticRetrievalService(
            RetrievalRepository(client), ProjectRepository(client),
            get_embedder(),
        )
    except SupabaseConfigurationError as exc:
        raise HTTPException(status_code=503, detail="Database is not configured") from exc


def _build_agent_services() -> tuple[ScopeAgentService, RiskAgentService, BlockerAgentService]:
    try:
        client = SupabaseRestClient(get_supabase_settings())
        llm_settings = get_llm_settings()
        projects = ProjectRepository(client)
        documents = DocumentRepository(client)
        retrieval = SemanticRetrievalService(
            RetrievalRepository(client), projects, get_embedder(),
        )
        runs = AgentRunRepository(client)
        llm = OpenAICompatibleLLM(llm_settings)
        return (
            ScopeAgentService(projects, documents, retrieval, runs, llm, llm_settings.model),
            RiskAgentService(projects, documents, retrieval, runs, llm, llm_settings.model),
            BlockerAgentService(projects, documents, retrieval, runs, llm, llm_settings.model),
        )
    except SupabaseConfigurationError as exc:
        raise HTTPException(status_code=503, detail="Database is not configured") from exc
    except LLMConfigurationError as exc:
        raise HTTPException(status_code=503, detail="AI analysis is not configured") from exc


def get_scope_agent_service() -> ScopeAgentService:
    return _build_agent_services()[0]


def get_risk_agent_service() -> RiskAgentService:
    return _build_agent_services()[1]


def get_blocker_agent_service() -> BlockerAgentService:
    return _build_agent_services()[2]


def get_analysis_orchestrator() -> ProjectAnalysisOrchestrator:
    scope, risk, blocker = _build_agent_services()
    return ProjectAnalysisOrchestrator(scope, risk, blocker)


def get_report_writer():
    try:
        writer = OpenAICompatibleLLM(get_llm_settings())
    except LLMConfigurationError as exc:
        raise HTTPException(503, "AI analysis is not configured") from exc
    try:
        yield writer
    finally:
        writer.close()
