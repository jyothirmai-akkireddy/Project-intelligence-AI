import logging
from typing import Any
from urllib.parse import quote

import httpx

from app.core.config import SupabaseSettings

logger = logging.getLogger(__name__)


class SupabaseConfigurationError(RuntimeError):
    pass


class SupabaseRequestError(RuntimeError):
    pass


class SupabaseRestClient:
    """Backend-only client for the Supabase PostgREST and Storage APIs."""

    def __init__(self, settings: SupabaseSettings, transport: httpx.BaseTransport | None = None):
        if not settings.configured:
            raise SupabaseConfigurationError("Supabase server configuration is incomplete")
        self.settings = settings
        headers = {
            "apikey": settings.service_role_key,
            "Content-Type": "application/json",
        }
        # Current sb_secret_* keys are opaque API keys, not JWT bearer tokens.
        # Legacy service-role JWTs still require the Authorization header.
        if not settings.service_role_key.startswith("sb_secret_"):
            headers["Authorization"] = f"Bearer {settings.service_role_key}"
        self._client = httpx.Client(
            base_url=settings.url,
            timeout=settings.timeout_seconds,
            transport=transport,
            headers=headers,
        )

    def request(self, method: str, path: str, **kwargs: Any) -> Any:
        try:
            response = self._client.request(method, path, **kwargs)
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            logger.warning("Supabase returned status %s for %s", exc.response.status_code, path)
            raise SupabaseRequestError("Supabase rejected the request") from exc
        except httpx.HTTPError as exc:
            logger.warning("Supabase request failed for %s: %s", path, type(exc).__name__)
            raise SupabaseRequestError("Supabase is unavailable") from exc
        if response.status_code == 204 or not response.content:
            return None
        try:
            return response.json()
        except ValueError as exc:
            raise SupabaseRequestError("Supabase returned an invalid response") from exc

    def close(self) -> None:
        self._client.close()

    def upload_object(self, path: str, content: bytes, content_type: str) -> None:
        bucket = quote(self.settings.storage_bucket, safe="")
        object_path = quote(path, safe="/")
        self.request(
            "POST", f"/storage/v1/object/{bucket}/{object_path}",
            headers={"Content-Type": content_type, "x-upsert": "false"}, content=content,
        )
