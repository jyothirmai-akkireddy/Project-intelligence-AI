import json
import logging
from typing import Any, Protocol

import httpx

from app.core.config import LLMSettings

logger = logging.getLogger(__name__)


class LLMConfigurationError(RuntimeError):
    pass


class LLMRequestError(RuntimeError):
    pass


class ModelOutputError(LLMRequestError):
    """The provider could not produce the requested JSON report."""


class ProviderAccessError(LLMRequestError):
    """The provider rejected the backend credentials or model access."""


class ProviderInputError(LLMRequestError):
    """The request exceeded a configured or provider input limit."""


class ProviderTimeout(LLMRequestError):
    pass


class ProviderRateLimit(LLMRequestError):
    def __init__(self, retry_after: str | None):
        from email.utils import parsedate_to_datetime
        from datetime import datetime, timezone
        from math import ceil
        self.seconds = None
        if retry_after:
            try:
                delay = float(retry_after)
            except ValueError:
                try:
                    delay = (parsedate_to_datetime(retry_after) - datetime.now(timezone.utc)).total_seconds()
                except (ValueError, TypeError, OverflowError):
                    delay = None
            if delay is not None and 0 <= delay <= 2147483647:
                self.seconds = ceil(delay)
        super().__init__("The AI provider reached its rate limit.")


class StructuredLLM(Protocol):
    def complete_json(
        self, system_prompt: str, user_prompt: str,
        schema_name: str, json_schema: dict[str, Any],
    ) -> dict[str, Any]: ...


class OpenAICompatibleLLM:
    """Minimal backend-only client for OpenAI-compatible structured chat APIs."""

    def __init__(self, settings: LLMSettings, transport: httpx.BaseTransport | None = None):
        if not settings.configured:
            raise LLMConfigurationError("Language model configuration is incomplete")
        if settings.timeout_seconds <= 0 or settings.max_input_characters <= 0:
            raise LLMConfigurationError("Language model limits must be positive")
        self.settings = settings
        headers = {"Content-Type": "application/json"}
        if settings.api_key:
            headers["Authorization"] = f"Bearer {settings.api_key}"
        self._client = httpx.Client(
            base_url=settings.base_url,
            timeout=settings.timeout_seconds,
            transport=transport,
            headers=headers,
        )

    def complete_text(self, system_prompt: str, evidence: str) -> str:
        """One ordinary chat completion. Formatting belongs to the application."""
        if len(system_prompt) + len(evidence) > self.settings.max_input_characters:
            raise ProviderInputError("Provider input limit exceeded")
        try:
            response = self._client.post("chat/completions", json={
                "model": self.settings.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": evidence},
                ],
            })
            if response.status_code == 429:
                raise ProviderRateLimit(response.headers.get("retry-after"))
            if response.status_code in (401, 403):
                raise ProviderAccessError("Provider access rejected")
            if response.status_code == 413:
                raise ProviderInputError("Provider input limit exceeded")
            response.raise_for_status()
            text = response.json()["choices"][0]["message"]["content"]
        except httpx.TimeoutException as exc:
            raise ProviderTimeout("Provider request timed out") from exc
        except httpx.HTTPError as exc:
            raise LLMRequestError("Provider request failed") from exc
        except (ValueError, KeyError, TypeError, IndexError) as exc:
            raise LLMRequestError("Missing provider reply") from exc
        if not isinstance(text, str) or not text.strip():
            raise LLMRequestError("Empty provider reply")
        return text.strip()

    def complete_json(
        self, system_prompt: str, user_prompt: str,
        schema_name: str, json_schema: dict[str, Any],
    ) -> dict[str, Any]:
        if len(system_prompt) + len(user_prompt) > self.settings.max_input_characters:
            raise ProviderInputError("Language model input exceeds the configured limit")
        payload: dict[str, Any] = {
            "model": self.settings.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0,
            "max_completion_tokens": 2048,
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": schema_name, "strict": True, "schema": json_schema},
            },
        }
        if "gpt-oss" in self.settings.model.lower():
            payload["reasoning_effort"] = "low"
        try:
            response = self._client.post("chat/completions", json=payload)
            if response.status_code == 400 and self._provider_error_code(response) == "json_validate_failed":
                logger.warning("%s: provider rejected generated JSON; retrying with explicit schema", schema_name)
                schema_text = json.dumps(json_schema, separators=(",", ":"))
                error_detail = self._provider_schema_hint(response)
                retry_prompt = (
                    system_prompt + "\nThe previous response failed validation. Return a single JSON "
                    "object with all required keys, the specified types, and no extra keys. "
                    "Every array item whose schema type is object must be an object, never a string. "
                    "Use empty arrays for unsupported findings. Keep evidence quotes short and exact. "
                    + (f"Fix this validation issue: {error_detail}\n" if error_detail else "")
                    + "Follow this JSON schema:\n" + schema_text
                )
                if len(retry_prompt) + len(user_prompt) > self.settings.max_input_characters:
                    raise ModelOutputError("Insufficient input budget for schema repair")
                repair = dict(payload, messages=[
                    {"role": "system", "content": retry_prompt},
                    {"role": "user", "content": user_prompt},
                ])
                response = self._client.post("chat/completions", json=repair)
            if response.is_error:
                logger.warning("%s: model endpoint returned HTTP %s", schema_name, response.status_code)
            if response.status_code == 400 and self._provider_error_code(response) == "json_validate_failed":
                raise ModelOutputError("Generated JSON did not satisfy the report schema")
            if response.status_code in (401, 403):
                raise ProviderAccessError("Provider access rejected")
            if response.status_code == 413:
                raise ProviderInputError("Provider input limit exceeded")
            if response.status_code == 429:
                raise ProviderRateLimit(response.headers.get("retry-after"))
            response.raise_for_status()
            body = response.json()
            content = body["choices"][0]["message"]["content"]
            result = json.loads(content) if isinstance(content, str) else content
        except httpx.TimeoutException as exc:
            raise ProviderTimeout("Provider request timed out") from exc
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise ModelOutputError("Provider returned an incomplete JSON response") from exc
        except httpx.HTTPError as exc:
            logger.warning("Language model request failed: %s", type(exc).__name__)
            raise LLMRequestError("Language model request failed") from exc
        if not isinstance(result, dict):
            raise ModelOutputError("Language model returned an invalid structured response")
        return result

    @staticmethod
    def _provider_error_code(response: httpx.Response) -> str:
        try:
            body = response.json()
            return body.get("error", {}).get("code", "unknown") if isinstance(body, dict) else "unknown"
        except (ValueError, AttributeError):
            return "unknown"

    @staticmethod
    def _provider_schema_hint(response: httpx.Response) -> str:
        try:
            message = response.json().get("error", {}).get("message", "")
        except (ValueError, AttributeError):
            return ""
        if not isinstance(message, str):
            return ""
        marker = "Error: jsonschema:"
        index = message.find(marker)
        return message[index:index + 240].strip() if index >= 0 else ""

    def close(self) -> None:
        self._client.close()
