from typing import Any
from uuid import UUID

from app.db.supabase import SupabaseRestClient, SupabaseRequestError


class DocumentNotFoundError(LookupError):
    pass


class DuplicateDocumentError(ValueError):
    pass


class DocumentRepository:
    def __init__(self, client: SupabaseRestClient):
        self.client = client

    @staticmethod
    def _one(payload: Any) -> dict[str, Any]:
        if not isinstance(payload, list) or not payload or not isinstance(payload[0], dict):
            raise SupabaseRequestError("Supabase returned an unexpected document response")
        return DocumentRepository._with_length(payload[0])

    @staticmethod
    def _with_length(item: dict[str, Any]) -> dict[str, Any]:
        value = dict(item)
        value["extracted_text_length"] = len(value.get("extracted_text") or "")
        return value

    def find_duplicate(self, project_id: UUID, content_hash: str) -> dict[str, Any] | None:
        result = self.client.request(
            "GET", "/rest/v1/documents",
            params={"select": "*", "project_id": f"eq.{project_id}", "content_hash": f"eq.{content_hash}", "limit": "1"},
        )
        if not isinstance(result, list):
            raise SupabaseRequestError("Supabase returned an unexpected duplicate response")
        return self._with_length(result[0]) if result else None

    def create(self, payload: dict[str, Any]) -> dict[str, Any]:
        result = self.client.request(
            "POST", "/rest/v1/documents", params={"select": "*"},
            headers={"Prefer": "return=representation"}, json=payload,
        )
        return self._one(result)

    def update(self, document_id: UUID, payload: dict[str, Any]) -> dict[str, Any]:
        result = self.client.request(
            "PATCH", "/rest/v1/documents",
            params={"select": "*", "id": f"eq.{document_id}"},
            headers={"Prefer": "return=representation"}, json=payload,
        )
        if not isinstance(result, list) or not result:
            raise DocumentNotFoundError(str(document_id))
        return self._one(result)

    def list(self, project_id: UUID) -> list[dict[str, Any]]:
        result = self.client.request(
            "GET", "/rest/v1/documents",
            params={"select": "*", "project_id": f"eq.{project_id}", "order": "created_at.desc"},
        )
        if not isinstance(result, list):
            raise SupabaseRequestError("Supabase returned an unexpected document list")
        return [self._with_length(item) for item in result]

    def get(self, project_id: UUID, document_id: UUID) -> dict[str, Any]:
        result = self.client.request(
            "GET", "/rest/v1/documents",
            params={"select": "*", "project_id": f"eq.{project_id}", "id": f"eq.{document_id}", "limit": "1"},
        )
        if not isinstance(result, list) or not result:
            raise DocumentNotFoundError(str(document_id))
        return self._one(result)

    def upload(self, storage_path: str, content: bytes, content_type: str) -> None:
        self.client.upload_object(storage_path, content, content_type)
