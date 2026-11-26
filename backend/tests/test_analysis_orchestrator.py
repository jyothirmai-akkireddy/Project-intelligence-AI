from uuid import uuid4

from app.schemas.analysis import ProjectAnalysis
from app.services.analysis_orchestrator import ProjectAnalysisOrchestrator


class FakeValidated:
    def __init__(self, value):
        self.value = value

    def model_dump(self, mode=None):
        return self.value


class FakeAgent:
    def __init__(self, name, calls):
        self.name = name
        self.calls = calls

    def run(self, project_id):
        self.calls.append(("run", self.name, project_id))
        return {"agent": self.name}

    def latest(self, project_id):
        self.calls.append(("latest", self.name, project_id))
        return {"agent": self.name}


def test_langgraph_runs_scope_then_risk_then_blocker(monkeypatch):
    calls, project_id = [], uuid4()
    monkeypatch.setattr(
        ProjectAnalysis, "model_validate",
        classmethod(lambda cls, value: FakeValidated(value)),
    )
    service = ProjectAnalysisOrchestrator(
        FakeAgent("scope", calls), FakeAgent("risk", calls), FakeAgent("blocker", calls),
    )
    result = service.run(project_id)
    assert [entry[1] for entry in calls] == ["scope", "risk", "blocker"]
    assert result == {
        "scope": {"agent": "scope"}, "risk": {"agent": "risk"},
        "blocker": {"agent": "blocker"},
    }


def test_latest_combines_three_completed_agent_results(monkeypatch):
    calls, project_id = [], uuid4()
    monkeypatch.setattr(
        ProjectAnalysis, "model_validate",
        classmethod(lambda cls, value: FakeValidated(value)),
    )
    service = ProjectAnalysisOrchestrator(
        FakeAgent("scope", calls), FakeAgent("risk", calls), FakeAgent("blocker", calls),
    )
    result = service.latest(project_id)
    assert [entry[0:2] for entry in calls] == [
        ("latest", "scope"), ("latest", "risk"), ("latest", "blocker"),
    ]
    assert set(result) == {"scope", "risk", "blocker"}


def test_retry_after_risk_limit_reuses_completed_scope(monkeypatch):
    import pytest
    from app.llm.client import ProviderRateLimit

    calls, project_id, scope_id = [], uuid4(), uuid4()
    class Scope(FakeAgent):
        def run(self, project_id):
            super().run(project_id)
            return {"id": str(scope_id)}

        def latest(self, project_id):
            return {"id": str(scope_id)}

    class LimitedRisk(FakeAgent):
        limited = True

        def run(self, project_id):
            if self.limited:
                self.limited = False
                raise ProviderRateLimit("12")
            return super().run(project_id)

    monkeypatch.setattr(ProjectAnalysis, "model_validate", classmethod(lambda cls, v: FakeValidated(v)))
    graph = ProjectAnalysisOrchestrator(Scope("scope", calls), LimitedRisk("risk", calls), FakeAgent("blocker", calls))
    with pytest.raises(ProviderRateLimit) as limited:
        graph.run(project_id)
    assert limited.value.completed_runs == {"scope": str(scope_id)}
    graph.run(project_id, scope_id=scope_id)
    assert [name for _, name, _ in calls] == ["scope", "risk", "blocker"]
