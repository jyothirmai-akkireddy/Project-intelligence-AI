from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
from fastapi import HTTPException

from app.api.v1.report import generate_report
from app.core.config import LLMSettings
from app.llm.client import OpenAICompatibleLLM


def run_case(status, reply, include_evidence=True):
    project = uuid4()
    calls = []
    def provider(request):
        import json
        calls.append(json.loads(request.content))
        return httpx.Response(status, json=reply, headers={"Retry-After": "7"})
    client = OpenAICompatibleLLM(LLMSettings("https://example.test", "key", "model", 5, 5000), httpx.MockTransport(provider))
    rows = [dict(project_id=project, document_id=uuid4(), chunk_index=0, filename="notes.txt", content="The demo is Friday.")] if include_evidence else []
    retrieval = SimpleNamespace(search=lambda *args, **kwargs: rows)
    try:
        result = generate_report(project, retrieval, client)
    except HTTPException as exc:
        result = exc
    finally:
        client.close()
    return result, calls


@pytest.mark.parametrize("text", ["The demo is Friday.", "## Scope\n- Demo on Friday\n\n**Next steps**\n1. Confirm the venue."])
def test_normal_answers_need_one_chat_request(text):
    report, calls = run_case(200, {"choices":[{"message":{"content":text}}]})
    assert len(calls) == 1
    assert set(calls[0]) == {"model", "messages"}
    assert report.data.text == text
    assert report.data.sources[0].excerpt == "The demo is Friday."
    assert "The demo is Friday." in calls[0]["messages"][1]["content"]


def test_rate_limit_is_returned_without_retry():
    error, calls = run_case(429, {})
    assert len(calls) == 1 and error.status_code == 429
    assert error.headers["Retry-After"] == "7"


def test_no_evidence_makes_no_provider_call():
    error, calls = run_case(200, {}, False)
    assert not calls and error.status_code == 422

