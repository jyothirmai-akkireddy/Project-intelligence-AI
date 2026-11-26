import json
import textwrap
from collections.abc import Callable
from datetime import datetime, timezone
from uuid import UUID

import fitz
from fastapi import APIRouter, Depends, HTTPException, Response

from app.api.dependencies import get_blocker_agent_service, get_risk_agent_service, get_scope_agent_service
from app.services.agent_run_repository import AgentRunNotFoundError
from app.services.blocker_agent import BlockerAgentService
from app.services.project_repository import ProjectNotFoundError
from app.services.risk_agent import RiskAgentService
from app.services.scope_agent import ScopeAgentService

router = APIRouter(prefix="/projects/{project_id}/analysis", tags=["Analysis exports"])


def _flatten(value, prefix="") -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    if isinstance(value, dict):
        for key, item in value.items():
            label = key.replace("_", " ").title()
            if key == "evidence" and isinstance(item, list):
                for citation in item:
                    rows.append(("Source", f"{citation.get('filename', 'Document')} · passage {int(citation.get('chunk_index', 0)) + 1}: “{citation.get('quote', '')}”"))
            elif isinstance(item, (dict, list)):
                rows.append(("heading", label))
                rows.extend(_flatten(item, label))
            elif item is not None:
                rows.append((label, str(item)))
    elif isinstance(value, list):
        for index, item in enumerate(value, 1):
            if isinstance(item, (dict, list)):
                rows.append(("item", f"{prefix} {index}"))
                rows.extend(_flatten(item, prefix))
            else:
                rows.append(("", f"• {item}"))
    return rows


def _render_pdf(title: str, run: dict) -> bytes:
    document = fitz.open()
    page = document.new_page(width=595, height=842)
    y = 58.0

    def new_page():
        nonlocal page, y
        page = document.new_page(width=595, height=842)
        y = 58.0

    def line(text: str, size=10.5, color=(0.18, 0.16, 0.25), bold=False, gap=5):
        nonlocal y
        font = "hebo" if bold else "helv"
        width = 78 if size >= 16 else 92
        wrapped = textwrap.wrap(str(text), width=width, replace_whitespace=False) or [""]
        height = len(wrapped) * (size + 4)
        if y + height > 790:
            new_page()
        page.insert_text((48, y), wrapped[0], fontsize=size, fontname=font, color=color)
        for value in wrapped[1:]:
            y += size + 4
            page.insert_text((48, y), value, fontsize=size, fontname=font, color=color)
        y += size + 4 + gap

    page.draw_rect(fitz.Rect(0, 0, 595, 150), color=None, fill=(0.10, 0.08, 0.16))
    page.insert_text((48, 52), "AI PROJECT INTELLIGENCE", fontsize=9, fontname="hebo", color=(0.73, 0.58, 0.96))
    page.insert_text((48, 84), title, fontsize=22, fontname="hebo", color=(1, 1, 1))
    page.insert_text((48, 112), f"Generated {datetime.now(timezone.utc).strftime('%d %b %Y, %H:%M UTC')} · Model {run.get('model', 'configured model')}", fontsize=9, color=(0.78, 0.76, 0.84))
    y = 178
    for label, value in _flatten(run.get("output") or {}):
        if label == "heading":
            line(value, size=15, color=(0.30, 0.20, 0.45), bold=True, gap=7)
        elif label == "item":
            line(value, size=11, color=(0.36, 0.25, 0.52), bold=True, gap=2)
        elif label == "Source":
            line(value, size=8.5, color=(0.38, 0.36, 0.44), gap=4)
        elif label:
            line(f"{label}: {value}", bold=label in {"Summary", "Title", "Name", "Action", "Decision"})
        else:
            line(value)
    data = document.tobytes(garbage=4, deflate=True)
    document.close()
    return data


def _export(project_id: UUID, title: str, latest: Callable[[UUID], dict], filename: str):
    try:
        content = _render_pdf(title, latest(project_id))
        return Response(content=content, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{filename}"'})
    except ProjectNotFoundError as exc:
        raise HTTPException(404, "Project not found") from exc
    except AgentRunNotFoundError as exc:
        raise HTTPException(404, "Run this agent before downloading its PDF") from exc


@router.get("/scope/pdf")
def scope_pdf(project_id: UUID, service: ScopeAgentService = Depends(get_scope_agent_service)):
    return _export(project_id, "Scope & Deliverable Analysis", service.latest, "scope-deliverable-analysis.pdf")


@router.get("/risks/pdf")
def risk_pdf(project_id: UUID, service: RiskAgentService = Depends(get_risk_agent_service)):
    return _export(project_id, "Risk & Delivery Forecast", service.latest, "risk-delivery-forecast.pdf")


@router.get("/blockers/pdf")
def blocker_pdf(project_id: UUID, service: BlockerAgentService = Depends(get_blocker_agent_service)):
    return _export(project_id, "Blockers & Action Items", service.latest, "blockers-action-items.pdf")
