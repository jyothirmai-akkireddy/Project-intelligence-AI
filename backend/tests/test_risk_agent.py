from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.agents.risk import calculate_severity, risk_json_schema
from app.api.dependencies import get_risk_agent_service
from app.main import app
from app.schemas.agent import AgentRunStatus, AgentType
from app.schemas.risk import ProbabilityImpact, RiskLevel
from app.services.agent_run_repository import AgentRunNotFoundError
from app.services.project_repository import ProjectNotFoundError
from app.services.risk_agent import (
    InsufficientRiskEvidenceError,
    RiskAgentService,
    RiskOutputValidationError,
    ScopeAnalysisRequiredError,
)

PROJECT_ID = uuid4()
DOCUMENT_ID = uuid4()
CHUNK_ID = uuid4()
RUN_ID = uuid4()
SCOPE_RUN_ID = uuid4()
NOW = datetime.now(timezone.utc).isoformat()


def citation():
    return {
        "chunk_id": str(CHUNK_ID), "document_id": str(DOCUMENT_ID),
        "filename": "plan.txt", "chunk_index": 0,
        "quote": "The API deadline is tomorrow and no integration owner is assigned.",
        "similarity": None,
    }


def scope_output():
    return {
        "summary": "Deliver an API and dashboard.",
        "goals": [],
        "deliverables": [{
            "name": "API", "description": "Project API", "owner": None,
            "due_date": "tomorrow", "status": None, "dependencies": ["integration"],
            "evidence": [citation()],
        }],
        "milestones": [], "responsibilities": [], "assumptions": [],
        "unknowns": ["Integration owner is unknown."],
    }


def risk_output(**changes):
    output = {
        "summary": "The API delivery is at risk.",
        "overall_risk_level": "low",
        "delivery_forecast": {
            "status": "at_risk", "forecast_date": None,
            "rationale": "Deadline is immediate and ownership is missing.",
            "evidence": [citation()],
        },
        "risks": [{
            "title": "API schedule risk", "category": "schedule",
            "description": "The deadline is immediate.", "probability": "high",
            "impact": "high", "severity": "low", "rationale": "No time remains.",
            "mitigation": "Assign an owner and replan integration.",
            "affected_deliverables": ["API"], "evidence": [citation()],
        }],
        "dependency_gaps": [{
            "description": "Integration has no owner.", "affected_items": ["API"],
            "recommendation": "Assign an integration owner.", "evidence": [citation()],
        }],
        "unknowns": [],
    }
    output.update(changes)
    return output


def run_record(agent_type="risk", output=None, **changes):
    item = {
        "id": str(RUN_ID if agent_type == "risk" else SCOPE_RUN_ID),
        "project_id": str(PROJECT_ID), "agent_type": agent_type,
        "status": "completed", "model": "openai/gpt-oss-20b",
        "input_document_ids": [str(DOCUMENT_ID)],
        "output": output if output is not None else (risk_output() if agent_type == "risk" else scope_output()),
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
            "project_id": str(PROJECT_ID), "filename": "plan.txt", "chunk_index": 0,
            "content": "The API deadline is tomorrow and no integration owner is assigned.",
            "metadata": {}, "similarity": 0.91,
        }]


class FakeRuns:
    def __init__(self, has_scope=True):
        self.has_scope = has_scope
        self.statuses = []
        self.list_call = None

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
        return [run_record("risk")]


class FakeLLM:
    def __init__(self, output=None):
        self.output = output if output is not None else risk_output()
        self.call = None

    def complete_json(self, system_prompt, user_prompt, schema_name, json_schema):
        self.call = (system_prompt, user_prompt, schema_name, json_schema)
        return self.output


def make_service(runs=None, llm=None):
    return RiskAgentService(
        FakeProjects(), FakeDocuments(), FakeRetrieval(), runs or FakeRuns(),
        llm or FakeLLM(), "openai/gpt-oss-20b",
    )


def test_risk_schema_is_strict_at_every_object():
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
    walk(risk_json_schema())


@pytest.mark.parametrize("probability,impact,expected", [
    (ProbabilityImpact.HIGH, ProbabilityImpact.HIGH, RiskLevel.CRITICAL),
    (ProbabilityImpact.HIGH, ProbabilityImpact.MEDIUM, RiskLevel.HIGH),
    (ProbabilityImpact.MEDIUM, ProbabilityImpact.MEDIUM, RiskLevel.MEDIUM),
    (ProbabilityImpact.LOW, ProbabilityImpact.LOW, RiskLevel.LOW),
    (ProbabilityImpact.UNKNOWN, ProbabilityImpact.HIGH, RiskLevel.UNKNOWN),
])
def test_severity_is_deterministic(probability, impact, expected):
    assert calculate_severity(probability, impact) == expected


def test_risk_agent_requires_completed_scope_analysis():
    with pytest.raises(ScopeAnalysisRequiredError):
        make_service(runs=FakeRuns(has_scope=False)).run(PROJECT_ID)


def test_risk_agent_overrides_model_severity_and_persists_grounded_output():
    runs, llm = FakeRuns(), FakeLLM()
    result = make_service(runs=runs, llm=llm).run(PROJECT_ID)
    assert result["output"]["risks"][0]["severity"] == "critical"
    assert result["output"]["overall_risk_level"] == "critical"
    assert result["output"]["risks"][0]["evidence"][0]["similarity"] == 0.91
    assert [item[0] for item in runs.statuses] == [AgentRunStatus.RUNNING, AgentRunStatus.COMPLETED]
    assert "<validated_scope>" in llm.call[1]


def test_risk_agent_rejects_ungrounded_quote_and_marks_failed():
    bad = risk_output()
    bad["risks"][0]["evidence"][0]["quote"] = "Invented delay statement"
    runs = FakeRuns()
    with pytest.raises(RiskOutputValidationError, match="not present"):
        make_service(runs=runs, llm=FakeLLM(bad)).run(PROJECT_ID)
    assert runs.statuses[-1][0] == AgentRunStatus.FAILED


def test_latest_risk_analysis_filters_completed_risk_runs():
    runs = FakeRuns()
    assert make_service(runs=runs).latest(PROJECT_ID)["agent_type"] == "risk"
    assert runs.list_call == (PROJECT_ID, AgentType.RISK, AgentRunStatus.COMPLETED)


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
    app.dependency_overrides[get_risk_agent_service] = lambda: value
    yield value
    app.dependency_overrides.clear()


@pytest.fixture
def client(api_service):
    return TestClient(app)


def test_risk_api_runs_and_reads_latest(client):
    assert client.post(f"/api/v1/projects/{PROJECT_ID}/analysis/risks").status_code == 200
    response = client.get(f"/api/v1/projects/{PROJECT_ID}/analysis/risks")
    assert response.status_code == 200
    assert response.json()["data"]["output"]["risks"][0]["title"] == "API schedule risk"


@pytest.mark.parametrize("error,status", [
    (ProjectNotFoundError(), 404),
    (AgentRunNotFoundError(), 404),
    (ScopeAnalysisRequiredError(), 409),
    (InsufficientRiskEvidenceError(), 422),
    (RiskOutputValidationError(), 502),
])
def test_risk_api_maps_domain_errors(client, api_service, error, status):
    api_service.error = error
    assert client.post(f"/api/v1/projects/{PROJECT_ID}/analysis/risks").status_code == status
