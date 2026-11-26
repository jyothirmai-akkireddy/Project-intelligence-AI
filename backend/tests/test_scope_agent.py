from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.agents.scope import scope_json_schema
from app.api.dependencies import get_scope_agent_service
from app.main import app
from app.schemas.agent import AgentRunStatus, AgentType
from app.services.agent_run_repository import AgentRunNotFoundError
from app.services.project_repository import ProjectNotFoundError
from app.services.scope_agent import (
    NoIndexedDocumentsError,
    ScopeAgentService,
    ScopeOutputValidationError,
)

PROJECT_ID = uuid4()
DOCUMENT_ID = uuid4()
CHUNK_ID = uuid4()
RUN_ID = uuid4()
NOW = datetime.now(timezone.utc).isoformat()


def retrieval_record(**changes):
    item = {
        "chunk_id": str(CHUNK_ID), "document_id": str(DOCUMENT_ID),
        "project_id": str(PROJECT_ID), "filename": "proposal.txt", "chunk_index": 0,
        "content": "The goal is to launch the portal. Priya owns the API deliverable due 2026-12-15.",
        "metadata": {}, "similarity": 0.86,
    }
    item.update(changes)
    return item


def scope_output(**changes):
    citation = {
        "chunk_id": str(CHUNK_ID), "document_id": str(DOCUMENT_ID),
        "filename": "proposal.txt", "chunk_index": 0,
        "quote": "The goal is to launch the portal.", "similarity": None,
    }
    output = {
        "summary": "Launch a portal with an API deliverable.",
        "goals": [{"title": "Launch portal", "description": "Launch the portal.", "evidence": [citation]}],
        "deliverables": [], "milestones": [], "responsibilities": [],
        "assumptions": [], "unknowns": ["Milestones are not specified."],
    }
    output.update(changes)
    return output


def run_record(**changes):
    item = {
        "id": str(RUN_ID), "project_id": str(PROJECT_ID), "agent_type": "scope",
        "status": "completed", "model": "openai/gpt-oss-20b",
        "input_document_ids": [str(DOCUMENT_ID)], "output": scope_output(),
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
    def __init__(self, indexed=True):
        self.indexed = indexed

    def list(self, project_id):
        return [{"id": str(DOCUMENT_ID), "status": "indexed" if self.indexed else "failed"}]


class FakeRetrieval:
    def __init__(self, records=None):
        self.records = records if records is not None else [retrieval_record()]
        self.calls = []

    def search(self, project_id, query, top_k, min_similarity):
        self.calls.append((project_id, query, top_k, min_similarity))
        return self.records


class FakeRuns:
    def __init__(self):
        self.statuses = []
        self.created = None
        self.list_result = [run_record()]
        self.list_call = None

    def create(self, value):
        self.created = value
        return run_record(status="pending", output=None, started_at=None, finished_at=None)

    def update_status(self, project_id, run_id, status, output=None, error_message=None):
        self.statuses.append((status, output, error_message))
        return run_record(status=status.value, output=output, error_message=error_message)

    def list(self, project_id, agent_type=None, status=None):
        self.list_call = (project_id, agent_type, status)
        return self.list_result


class FakeLLM:
    def __init__(self, output=None):
        self.output = output if output is not None else scope_output()
        self.call = None

    def complete_json(self, system_prompt, user_prompt, schema_name, json_schema):
        self.call = (system_prompt, user_prompt, schema_name, json_schema)
        return self.output


def make_service(documents=None, retrieval=None, runs=None, llm=None):
    return ScopeAgentService(
        FakeProjects(), documents or FakeDocuments(), retrieval or FakeRetrieval(),
        runs or FakeRuns(), llm or FakeLLM(), "openai/gpt-oss-20b",
    )


def test_scope_schema_is_strict_at_every_object():
    schema = scope_json_schema()

    def walk(value):
        if isinstance(value, dict):
            if value.get("type") == "object":
                assert value.get("additionalProperties") is False
                assert set(value.get("required", [])) == set(value.get("properties", {}))
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    walk(schema)


def test_scope_agent_runs_retrieval_validates_grounding_and_persists():
    runs, retrieval, llm = FakeRuns(), FakeRetrieval(), FakeLLM()
    result = make_service(retrieval=retrieval, runs=runs, llm=llm).run(PROJECT_ID)
    assert result["status"] == "completed"
    assert len(retrieval.calls) == 4
    assert runs.created.agent_type == AgentType.SCOPE
    assert [item[0] for item in runs.statuses] == [AgentRunStatus.RUNNING, AgentRunStatus.COMPLETED]
    assert runs.statuses[-1][1]["goals"][0]["evidence"][0]["similarity"] == 0.86
    assert llm.call[2] == "scope_analysis"
    assert str(CHUNK_ID) in llm.call[1]


def test_scope_agent_requires_indexed_document_before_creating_run():
    runs = FakeRuns()
    with pytest.raises(NoIndexedDocumentsError):
        make_service(documents=FakeDocuments(indexed=False), runs=runs).run(PROJECT_ID)
    assert runs.created is None


def test_scope_agent_rejects_hallucinated_citation_and_marks_failed():
    bad = scope_output()
    bad["goals"][0]["evidence"][0]["chunk_id"] = str(uuid4())
    runs = FakeRuns()
    with pytest.raises(ScopeOutputValidationError, match="outside retrieval"):
        make_service(runs=runs, llm=FakeLLM(bad)).run(PROJECT_ID)
    assert runs.statuses[-1][0] == AgentRunStatus.FAILED
    assert runs.statuses[-1][2] == "Scope analysis failed"


def test_scope_agent_rejects_quote_not_present_in_source():
    bad = scope_output()
    bad["goals"][0]["evidence"][0]["quote"] = "Invented project statement"
    with pytest.raises(ScopeOutputValidationError, match="not present"):
        make_service(llm=FakeLLM(bad)).run(PROJECT_ID)


def test_latest_scope_analysis_filters_completed_scope_runs():
    runs = FakeRuns()
    result = make_service(runs=runs).latest(PROJECT_ID)
    assert result["id"] == str(RUN_ID)
    assert runs.list_call == (PROJECT_ID, AgentType.SCOPE, AgentRunStatus.COMPLETED)


class FakeApiService:
    def __init__(self):
        self.error = None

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
    app.dependency_overrides[get_scope_agent_service] = lambda: value
    yield value
    app.dependency_overrides.clear()


@pytest.fixture
def client(api_service):
    return TestClient(app)


def test_scope_api_runs_and_reads_latest_analysis(client):
    created = client.post(f"/api/v1/projects/{PROJECT_ID}/analysis/scope")
    latest = client.get(f"/api/v1/projects/{PROJECT_ID}/analysis/scope")
    assert created.status_code == 200
    assert latest.status_code == 200
    assert created.json()["data"]["output"]["goals"][0]["title"] == "Launch portal"


@pytest.mark.parametrize("error,status", [
    (ProjectNotFoundError(), 404),
    (AgentRunNotFoundError(), 404),
    (NoIndexedDocumentsError(), 409),
    (ScopeOutputValidationError(), 502),
])
def test_scope_api_maps_domain_errors(client, api_service, error, status):
    api_service.error = error
    assert client.post(f"/api/v1/projects/{PROJECT_ID}/analysis/scope").status_code == status
