from typing import TypedDict
from uuid import UUID

from langgraph.graph import END, START, StateGraph

from app.schemas.analysis import ProjectAnalysis
from app.services.blocker_agent import BlockerAgentService
from app.services.risk_agent import RiskAgentService
from app.services.scope_agent import ScopeAgentService


class AnalysisState(TypedDict, total=False):
    project_id: UUID
    scope: dict
    risk: dict
    blocker: dict


class ProjectAnalysisOrchestrator:
    def __init__(
        self, scope: ScopeAgentService, risk: RiskAgentService,
        blocker: BlockerAgentService,
    ):
        self.scope = scope
        self.risk = risk
        self.blocker = blocker
        graph = StateGraph(AnalysisState)
        graph.add_node("scope", self._run_scope)
        graph.add_node("risk", self._run_risk)
        graph.add_node("blocker", self._run_blocker)
        graph.add_edge(START, "scope")
        graph.add_edge("scope", "risk")
        graph.add_edge("risk", "blocker")
        graph.add_edge("blocker", END)
        self.graph = graph.compile()

    def run(self, project_id: UUID, scope_id: UUID | None = None, risk_id: UUID | None = None) -> dict:
        state: AnalysisState = {"project_id": project_id}
        if scope_id:
            scope = self.scope.latest(project_id)
            if str(scope["id"]) == str(scope_id):
                state["scope"] = scope
                if risk_id:
                    risk = self.risk.latest(project_id)
                    if str(risk["id"]) == str(risk_id):
                        state["risk"] = risk
        try:
            for update in self.graph.stream(state, stream_mode="updates"):
                for values in update.values():
                    state.update(values)
        except Exception as exc:
            exc.completed_runs = {
                name: str(state[name]["id"]) for name in ("scope", "risk") if name in state
            }
            raise
        return ProjectAnalysis.model_validate({
            "scope": state["scope"], "risk": state["risk"],
            "blocker": state["blocker"],
        }).model_dump(mode="json")

    def latest(self, project_id: UUID) -> dict:
        return ProjectAnalysis.model_validate({
            "scope": self.scope.latest(project_id),
            "risk": self.risk.latest(project_id),
            "blocker": self.blocker.latest(project_id),
        }).model_dump(mode="json")

    def _run_scope(self, state: AnalysisState) -> dict:
        return {"scope": state.get("scope") or self.scope.run(state["project_id"])}

    def _run_risk(self, state: AnalysisState) -> dict:
        return {"risk": state.get("risk") or self.risk.run(state["project_id"])}

    def _run_blocker(self, state: AnalysisState) -> dict:
        return {"blocker": self.blocker.run(state["project_id"])}
