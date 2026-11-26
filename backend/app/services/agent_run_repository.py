from typing import Any
from uuid import UUID
from datetime import UTC, datetime

from app.db.supabase import SupabaseRestClient, SupabaseRequestError
from app.schemas.agent import AgentRunCreate, AgentRunStatus, AgentType


class AgentRunNotFoundError(LookupError):
    pass


class AgentRunRepository:
    def __init__(self, client: SupabaseRestClient):
        self.client = client

    @staticmethod
    def _one(payload: Any) -> dict[str, Any]:
        if not isinstance(payload, list) or not payload or not isinstance(payload[0], dict):
            raise SupabaseRequestError("Supabase returned an unexpected agent run response")
        return payload[0]

    def create(self, run: AgentRunCreate) -> dict[str, Any]:
        payload = run.model_dump(mode="json")
        result = self.client.request(
            "POST", "/rest/v1/agent_runs", params={"select": "*"},
            headers={"Prefer": "return=representation"}, json=payload,
        )
        return self._one(result)

    def get(self, project_id: UUID, run_id: UUID) -> dict[str, Any]:
        result = self.client.request(
            "GET", "/rest/v1/agent_runs",
            params={
                "select": "*", "id": f"eq.{run_id}",
                "project_id": f"eq.{project_id}", "limit": "1",
            },
        )
        if not isinstance(result, list) or not result:
            raise AgentRunNotFoundError(str(run_id))
        return self._one(result)

    def list(
        self, project_id: UUID, agent_type: AgentType | None = None,
        status: AgentRunStatus | None = None,
    ) -> list[dict[str, Any]]:
        params = {
            "select": "*", "project_id": f"eq.{project_id}",
            "order": "created_at.desc",
        }
        if agent_type is not None:
            params["agent_type"] = f"eq.{agent_type.value}"
        if status is not None:
            params["status"] = f"eq.{status.value}"
        result = self.client.request(
            "GET", "/rest/v1/agent_runs",
            params=params,
        )
        if not isinstance(result, list):
            raise SupabaseRequestError("Supabase returned an unexpected agent run list")
        return result

    def update_status(
        self, project_id: UUID, run_id: UUID, status: AgentRunStatus,
        output: dict[str, Any] | None = None, error_message: str | None = None,
    ) -> dict[str, Any]:
        changes: dict[str, Any] = {"status": status.value}
        now = datetime.now(UTC).isoformat()
        if status == AgentRunStatus.RUNNING:
            changes["started_at"] = now
        if status in (AgentRunStatus.COMPLETED, AgentRunStatus.FAILED):
            changes["finished_at"] = now
        if output is not None:
            changes["output"] = output
        if error_message is not None:
            changes["error_message"] = error_message[:1000]
        result = self.client.request(
            "PATCH", "/rest/v1/agent_runs",
            params={"select": "*", "id": f"eq.{run_id}", "project_id": f"eq.{project_id}"},
            headers={"Prefer": "return=representation"}, json=changes,
        )
        if not isinstance(result, list) or not result:
            raise AgentRunNotFoundError(str(run_id))
        return self._one(result)
