from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.agents.blocker import blocker_json_schema
from app.api.dependencies import get_blocker_agent_service
from app.main import app
from app.schemas.agent import AgentRunStatus, AgentType
from app.services.agent_run_repository import AgentRunNotFoundError
from app.services.blocker_agent import (
    BlockerAgentService,
    BlockerOutputValidationError,
    InsufficientBlockerEvidenceError,
    ScopeAnalysisRequiredError,
)
from app.services.project_repository import ProjectNotFoundError

PROJECT_ID, DOCUMENT_ID, CHUNK_ID, RUN_ID, SCOPE_RUN_ID = [uuid4() for _ in range(5)]
NOW = datetime.now(timezone.utc).isoformat()
CONTENT = "The API is incomplete and blocks dashboard integration. No integration owner is assigned. Priya must complete the API by Friday. Architecture approval remains pending."


def citation(quote="The API is incomplete and blocks dashboard integration."):
    return {
        "chunk_id": str(CHUNK_ID), "document_id": str(DOCUMENT_ID),
        "filename": "status.txt", "chunk_index": 0, "quote": quote,
        "similarity": None,
    }


def scope_output():
    return {
        "summary": "Deliver a dashboard.", "goals": [],
        "deliverables": [{
            "name": "Dashboard", "description": "Integrated dashboard", "owner": None,
            "due_date": None, "status": None, "dependencies": ["API"],
            "evidence": [citation()],
        }],
        "milestones": [], "responsibilities": [], "assumptions": [], "unknowns": [],
    }


def blocker_output():
    return {
        "summary": "API completion blocks integration.",
        "blockers": [{
            "title": "Incomplete API", "description": "Dashboard integration cannot proceed.",
            "status": "open", "owner": "Priya", "affected_items": ["Dashboard"],
            "resolution_needed": "Complete the API.", "evidence": [citation()],
        }],
        "pending_decisions": [{
            "decision": "Architecture approval", "owner": None, "due_date": None,
            "impact_if_delayed": "Integration remains blocked.",
            "evidence": [citation("Architecture approval remains pending.")],
        }],
        "action_items": [{
            "action": "Complete the API", "owner": "Priya", "due_date": "Friday",
            "priority": "high", "source": "explicit", "rationale": "Unblocks integration.",
            "evidence": [citation("Priya must complete the API by Friday.")],
        }],
        "unknowns": ["Integration owner is unknown."],
    }


def run_record(agent_type="blocker", output=None, **changes):
    item = {
        "id": str(RUN_ID if agent_type == "blocker" else SCOPE_RUN_ID),
        "project_id": str(PROJECT_ID), "agent_type": agent_type, "status": "completed",
        "model": "openai/gpt-oss-20b", "input_document_ids": [str(DOCUMENT_ID)],
        "output": output if output is not None else (blocker_output() if agent_type == "blocker" else scope_output()),
        "error_message": None, "started_at": NOW, "finished_at": NOW,
        "created_at": NOW, "updated_at": NOW,
    }
    item.update(changes)
    return item


class FakeProjects:
    def get(self, project_id):
        if project_id != PROJECT_ID:
            raise ProjectNotFoundError()
        return {"id": str(project_id)}


class FakeDocuments:
    def list(self, project_id):
        return [{"id": str(DOCUMENT_ID), "status": "indexed"}]


class FakeRetrieval:
    def search(self, project_id, query, top_k, min_similarity):
        return [{
            "chunk_id": str(CHUNK_ID), "document_id": str(DOCUMENT_ID),
            "project_id": str(PROJECT_ID), "filename": "status.txt", "chunk_index": 0,
            "content": CONTENT, "metadata": {}, "similarity": 0.89,
        }]


class FakeRuns:
    def __init__(self, has_scope=True):
        self.has_scope, self.statuses, self.list_call = has_scope, [], None

    def create(self, value):
        self.created = value
        return run_record(status="pending", output=None, finished_at=None)

    def update_status(self, project_id, run_id, status, output=None, error_message=None):
        self.statuses.append((status, output, error_message))
        return run_record(status=status.value, output=output, error_message=error_message)

    def list(self, project_id, agent_type=None, status=None):
        self.list_call = (project_id, agent_type, status)
        if agent_type == AgentType.SCOPE:
            return [run_record("scope")] if self.has_scope else []
        return [run_record("blocker")]


class FakeLLM:
    def __init__(self, output=None):
        self.output = output or blocker_output()

    def complete_json(self, system_prompt, user_prompt, schema_name, json_schema):
        self.call = (system_prompt, user_prompt, schema_name, json_schema)
        return self.output


def make_service(runs=None, llm=None):
    return BlockerAgentService(
        FakeProjects(), FakeDocuments(), FakeRetrieval(), runs or FakeRuns(),
        llm or FakeLLM(), "openai/gpt-oss-20b",
    )


def test_blocker_schema_is_strict_at_every_object():
    def walk(value):
        if isinstance(value, dict):
            if value.get("type") == "object":
                assert value.get("additionalProperties") is False
                assert set(value["required"]) == set(value["properties"])
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)
    walk(blocker_json_schema())


def test_blocker_agent_requires_completed_scope():
    with pytest.raises(ScopeAnalysisRequiredError):
        make_service(runs=FakeRuns(has_scope=False)).run(PROJECT_ID)


def test_blocker_agent_persists_grounded_output():
    runs, llm = FakeRuns(), FakeLLM()
    result = make_service(runs, llm).run(PROJECT_ID)
    assert result["output"]["blockers"][0]["evidence"][0]["similarity"] == 0.89
    assert result["output"]["action_items"][0]["source"] == "explicit"
    assert [entry[0] for entry in runs.statuses] == [AgentRunStatus.RUNNING, AgentRunStatus.COMPLETED]
    assert "<validated_scope>" in llm.call[1]


def test_blocker_agent_rejects_fabricated_quote_and_marks_failed():
    output = blocker_output()
    output["action_items"][0]["evidence"][0]["quote"] = "Invented assignment"
    runs = FakeRuns()
    with pytest.raises(BlockerOutputValidationError, match="not present"):
        make_service(runs, FakeLLM(output)).run(PROJECT_ID)
    assert runs.statuses[-1][0] == AgentRunStatus.FAILED


def test_latest_blocker_analysis_filters_completed_runs():
    runs = FakeRuns()
    assert make_service(runs).latest(PROJECT_ID)["agent_type"] == "blocker"
    assert runs.list_call == (PROJECT_ID, AgentType.BLOCKER, AgentRunStatus.COMPLETED)


class FakeApiService:
    error = None

    def run(self, project_id):
        if self.error:
            raise self.error
        return run_record()

    def latest(self, project_id):
        if self.error:
            raise self.error
        return run_record()


@pytest.fixture
def api_service():
    value = FakeApiService()
    app.dependency_overrides[get_blocker_agent_service] = lambda: value
    yield value
    app.dependency_overrides.clear()


@pytest.fixture
def client(api_service):
    return TestClient(app)


def test_blocker_api_runs_and_reads_latest(client):
    assert client.post(f"/api/v1/projects/{PROJECT_ID}/analysis/blockers").status_code == 200
    response = client.get(f"/api/v1/projects/{PROJECT_ID}/analysis/blockers")
    assert response.status_code == 200
    assert response.json()["data"]["output"]["blockers"][0]["title"] == "Incomplete API"


@pytest.mark.parametrize("error,status", [
    (ProjectNotFoundError(), 404), (AgentRunNotFoundError(), 404),
    (ScopeAnalysisRequiredError(), 409), (InsufficientBlockerEvidenceError(), 422),
    (BlockerOutputValidationError(), 502),
])
def test_blocker_api_maps_domain_errors(client, api_service, error, status):
    api_service.error = error
    assert client.post(f"/api/v1/projects/{PROJECT_ID}/analysis/blockers").status_code == status
