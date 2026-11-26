from typing import Any
from uuid import UUID

from app.db.supabase import SupabaseRestClient, SupabaseRequestError


class RetrievalRepository:
    def __init__(self, client: SupabaseRestClient):
        self.client = client

    def search(
        self, project_id: UUID, query_embedding: list[float],
        top_k: int, min_similarity: float,
    ) -> list[dict[str, Any]]:
        result = self.client.request(
            "POST", "/rest/v1/rpc/match_document_chunks",
            json={
                "query_embedding": query_embedding,
                "match_project_id": str(project_id),
                "match_count": top_k,
                "min_similarity": min_similarity,
            },
        )
        if not isinstance(result, list) or not all(isinstance(item, dict) for item in result):
            raise SupabaseRequestError("Supabase returned an unexpected retrieval response")
        return result
