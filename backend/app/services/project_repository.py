from typing import Any
from uuid import UUID

from app.db.supabase import SupabaseRestClient, SupabaseRequestError
from app.schemas.project import ProjectCreate, ProjectUpdate


class ProjectNotFoundError(LookupError):
    pass


class ProjectRepository:
    def __init__(self, client: SupabaseRestClient):
        self.client = client

    @staticmethod
    def _one(payload: Any) -> dict[str, Any]:
        if not isinstance(payload, list) or not payload or not isinstance(payload[0], dict):
            raise SupabaseRequestError("Supabase returned an unexpected project response")
        return payload[0]

    def create(self, project: ProjectCreate) -> dict[str, Any]:
        result = self.client.request(
            "POST", "/rest/v1/projects", params={"select": "*"},
            headers={"Prefer": "return=representation"}, json=project.model_dump(),
        )
        return self._one(result)

    def list(self) -> list[dict[str, Any]]:
        result = self.client.request(
            "GET", "/rest/v1/projects",
            params={"select": "*", "order": "created_at.desc"},
        )
        if not isinstance(result, list):
            raise SupabaseRequestError("Supabase returned an unexpected project list")
        return result

    def get(self, project_id: UUID) -> dict[str, Any]:
        result = self.client.request(
            "GET", "/rest/v1/projects",
            params={"select": "*", "id": f"eq.{project_id}", "limit": "1"},
        )
        if not isinstance(result, list) or not result:
            raise ProjectNotFoundError(str(project_id))
        return self._one(result)

    def update(self, project_id: UUID, project: ProjectUpdate) -> dict[str, Any]:
        changes = project.model_dump(exclude_none=True)
        if not changes:
            return self.get(project_id)
        result = self.client.request(
            "PATCH", "/rest/v1/projects",
            params={"select": "*", "id": f"eq.{project_id}"},
            headers={"Prefer": "return=representation"}, json=changes,
        )
        if not isinstance(result, list) or not result:
            raise ProjectNotFoundError(str(project_id))
        return self._one(result)

    def health(self) -> None:
        result = self.client.request(
            "GET", "/rest/v1/projects", params={"select": "id", "limit": "1"}
        )
        if not isinstance(result, list):
            raise SupabaseRequestError("Database health response was invalid")

    def storage_bucket(self) -> dict[str, Any]:
        result = self.client.request(
            "GET", f"/storage/v1/bucket/{self.client.settings.storage_bucket}"
        )
        if not isinstance(result, dict):
            raise SupabaseRequestError("Storage health response was invalid")
        return result
