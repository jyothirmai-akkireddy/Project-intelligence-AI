from collections.abc import Sequence
from uuid import UUID

from app.rag.embeddings import Embedder
from app.services.project_repository import ProjectRepository
from app.services.retrieval_repository import RetrievalRepository


class SemanticRetrievalService:
    def __init__(
        self, retrieval: RetrievalRepository, projects: ProjectRepository, embedder: Embedder,
    ):
        self.retrieval = retrieval
        self.projects = projects
        self.embedder = embedder

    def search(
        self, project_id: UUID, query: str, top_k: int = 5,
        min_similarity: float = 0.0,
    ) -> list[dict]:
        self.projects.get(project_id)
        normalized_query = query.strip()
        embedding = self.embedder.embed([normalized_query])[0]
        return self.retrieval.search(project_id, embedding, top_k, min_similarity)

    def search_many(
        self, project_id: UUID, queries: Sequence[str], top_k: int = 5,
        min_similarity: float = 0.0,
    ) -> list[dict]:
        """Embed multiple retrieval queries in one batch and merge unique chunks by best similarity."""
        self.projects.get(project_id)
        normalized = [query.strip() for query in queries if query.strip()]
        if not normalized:
            return []
        embeddings = self.embedder.embed(normalized)
        best_by_chunk: dict[str, dict] = {}
        for embedding in embeddings:
            for row in self.retrieval.search(project_id, embedding, top_k, min_similarity):
                key = str(row["chunk_id"])
                existing = best_by_chunk.get(key)
                if existing is None or (row.get("similarity") or 0.0) > (existing.get("similarity") or 0.0):
                    best_by_chunk[key] = row
        return sorted(best_by_chunk.values(), key=lambda row: row.get("similarity") or 0.0, reverse=True)
