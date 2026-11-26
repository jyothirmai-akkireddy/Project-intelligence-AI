from typing import Any
from uuid import UUID

from app.db.supabase import SupabaseRestClient, SupabaseRequestError
from app.rag.chunking import TextChunk


class ChunkRepository:
    def __init__(self, client: SupabaseRestClient):
        self.client = client

    def create_many(
        self, document_id: UUID, project_id: UUID, chunks: list[TextChunk],
        embeddings: list[list[float]] | None = None,
    ) -> list[dict[str, Any]]:
        if embeddings is not None and len(embeddings) != len(chunks):
            raise ValueError("Embedding count must match chunk count")
        payload = [
            {
                "document_id": str(document_id),
                "project_id": str(project_id),
                "chunk_index": chunk.index,
                "content": chunk.content,
                "metadata": chunk.metadata,
                **({"embedding": embeddings[index]} if embeddings is not None else {}),
            }
            for index, chunk in enumerate(chunks)
        ]
        result = self.client.request(
            "POST", "/rest/v1/document_chunks", params={"select": "*"},
            headers={"Prefer": "return=representation"}, json=payload,
        )
        if not isinstance(result, list) or len(result) != len(payload):
            raise SupabaseRequestError("Supabase returned an unexpected chunk response")
        return result
