import httpx
import pytest

from app.core.config import SupabaseSettings
from app.db.supabase import SupabaseRequestError, SupabaseRestClient


def settings():
    return SupabaseSettings("https://example.supabase.co", "secret", "project-documents", 1)


def test_supabase_response_validation():
    transport = httpx.MockTransport(lambda request: httpx.Response(200, text="not-json"))
    client = SupabaseRestClient(settings(), transport=transport)
    with pytest.raises(SupabaseRequestError, match="invalid response"):
        client.request("GET", "/rest/v1/projects")


def test_supabase_http_error_is_sanitized():
    transport = httpx.MockTransport(lambda request: httpx.Response(500, json={"secret": "details"}))
    client = SupabaseRestClient(settings(), transport=transport)
    with pytest.raises(SupabaseRequestError, match="rejected"):
        client.request("GET", "/rest/v1/projects")


def test_modern_secret_key_is_not_sent_as_bearer_token():
    seen = {}
    def handler(request):
        seen.update(request.headers)
        return httpx.Response(200, json=[])
    modern = SupabaseSettings("https://example.supabase.co", "sb_secret_test", "project-documents", 1)
    client = SupabaseRestClient(modern, transport=httpx.MockTransport(handler))
    client.request("GET", "/rest/v1/projects")
    assert seen["apikey"] == "sb_secret_test"
    assert "authorization" not in seen
