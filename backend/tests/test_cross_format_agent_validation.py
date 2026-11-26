from io import BytesIO
from uuid import uuid4

import fitz
import pytest
from docx import Document

from app.parsers.factory import parser_for
from app.schemas.blocker import BlockerAnalysis
from app.schemas.retrieval import RetrievalResult
from app.schemas.risk import RiskAnalysis
from app.schemas.scope import ScopeAnalysis
from app.services.blocker_agent import BlockerAgentService
from app.services.risk_agent import RiskAgentService
from app.services.scope_agent import ScopeAgentService


FACTS = (
    "Project Atlas goal is to deliver the dashboard by 20 December 2026. "
    "The dashboard depends on the API. The API is incomplete and blocks integration. "
    "Priya must complete the API by Friday. Architecture approval remains pending."
)


def sample_bytes(file_type: str) -> bytes:
    if file_type == "txt":
        return FACTS.encode()
    if file_type == "csv":
        return ("type,detail\nstatus,\"" + FACTS + "\"\n").encode()
    if file_type == "docx":
        document, stream = Document(), BytesIO()
        document.add_paragraph(FACTS)
        document.save(stream)
        return stream.getvalue()
    document = fitz.open()
    page = document.new_page()
    page.insert_textbox(fitz.Rect(50, 50, 550, 780), FACTS)
    value = document.tobytes()
    document.close()
    return value


def citation(chunk_id, document_id, filename, quote):
    return {
        "chunk_id": str(chunk_id), "document_id": str(document_id),
        "filename": filename, "chunk_index": 0, "quote": quote,
        "similarity": None,
    }


@pytest.mark.parametrize("file_type", ["pdf", "docx", "csv", "txt"])
def test_all_agent_outputs_are_grounded_across_supported_formats(file_type):
    extracted = parser_for(file_type).extract(sample_bytes(file_type)).text
    assert "API is incomplete" in extracted
    project_id, document_id, chunk_id = uuid4(), uuid4(), uuid4()
    filename = f"validation.{file_type}"
    evidence = [RetrievalResult(
        chunk_id=chunk_id, document_id=document_id, project_id=project_id,
        filename=filename, chunk_index=0, content=extracted, metadata={}, similarity=0.92,
    )]

    scope = ScopeAnalysis.model_validate({
        "summary": "Deliver Project Atlas dashboard.", "goals": [],
        "deliverables": [{
            "name": "Dashboard", "description": "Project dashboard", "owner": None,
            "due_date": "20 December 2026", "status": None, "dependencies": ["API"],
            "evidence": [citation(chunk_id, document_id, filename, "The dashboard depends on the API.")],
        }],
        "milestones": [], "responsibilities": [], "assumptions": [], "unknowns": [],
    })
    ScopeAgentService._validate_grounding(scope, evidence)

    risk = RiskAnalysis.model_validate({
        "summary": "Dashboard delivery is at risk.", "overall_risk_level": "high",
        "delivery_forecast": {
            "status": "at_risk", "forecast_date": None,
            "rationale": "The API blocks integration.",
            "evidence": [citation(chunk_id, document_id, filename, "The API is incomplete and blocks integration.")],
        },
        "risks": [{
            "title": "API delivery risk", "category": "schedule",
            "description": "The incomplete API blocks dashboard work.",
            "probability": "high", "impact": "high", "severity": "critical",
            "rationale": "Integration is blocked.", "mitigation": "Complete the API.",
            "affected_deliverables": ["Dashboard"],
            "evidence": [citation(chunk_id, document_id, filename, "The API is incomplete and blocks integration.")],
        }],
        "dependency_gaps": [], "unknowns": [],
    })
    RiskAgentService._validate_grounding(risk, evidence)

    blocker = BlockerAnalysis.model_validate({
        "summary": "API completion blocks integration.",
        "blockers": [{
            "title": "Incomplete API", "description": "Integration cannot proceed.",
            "status": "open", "owner": "Priya", "affected_items": ["Dashboard"],
            "resolution_needed": "Complete the API.",
            "evidence": [citation(chunk_id, document_id, filename, "The API is incomplete and blocks integration.")],
        }],
        "pending_decisions": [{
            "decision": "Architecture approval", "owner": None, "due_date": None,
            "impact_if_delayed": "Integration remains blocked.",
            "evidence": [citation(chunk_id, document_id, filename, "Architecture approval remains pending.")],
        }],
        "action_items": [{
            "action": "Complete the API", "owner": "Priya", "due_date": "Friday",
            "priority": "high", "source": "explicit", "rationale": "Unblocks integration.",
            "evidence": [citation(chunk_id, document_id, filename, "Priya must complete the API by Friday.")],
        }],
        "unknowns": [],
    })
    BlockerAgentService._validate_grounding(blocker, evidence)

    citations = [
        scope.deliverables[0].evidence[0], risk.risks[0].evidence[0],
        blocker.blockers[0].evidence[0], blocker.pending_decisions[0].evidence[0],
        blocker.action_items[0].evidence[0],
    ]
    assert all(item.similarity == 0.92 for item in citations)
