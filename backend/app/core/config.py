import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

APP_NAME = os.getenv("APP_NAME", "AI Project Intelligence & Risk Advisor")
VERSION = os.getenv("APP_VERSION", "1.0.0")
ENV = os.getenv("APP_ENV", "development")
API_PREFIX = os.getenv("API_PREFIX", "/api/v1")
ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")


@dataclass(frozen=True)
class SupabaseSettings:
    url: str
    service_role_key: str
    storage_bucket: str
    timeout_seconds: float

    @property
    def configured(self) -> bool:
        return bool(self.url and self.service_role_key and self.storage_bucket)


def get_supabase_settings() -> SupabaseSettings:
    """Read settings at call time so tests and local configuration remain predictable."""
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_SECRET_KEY", "")
    return SupabaseSettings(
        url=os.getenv("SUPABASE_URL", "").rstrip("/"),
        service_role_key=key,
        storage_bucket=os.getenv("SUPABASE_STORAGE_BUCKET", "project-documents"),
        timeout_seconds=float(os.getenv("SUPABASE_TIMEOUT_SECONDS", "10")),
    )


@dataclass(frozen=True)
class LLMSettings:
    base_url: str
    api_key: str
    model: str
    timeout_seconds: float
    max_input_characters: int

    @property
    def configured(self) -> bool:
        return bool(self.base_url and self.model)


def get_llm_settings() -> LLMSettings:
    """Read backend-only model settings without selecting a vendor in application code."""
    return LLMSettings(
        base_url=os.getenv("LLM_BASE_URL", "").rstrip("/"),
        api_key=os.getenv("LLM_API_KEY", ""),
        model=os.getenv("LLM_MODEL", ""),
        timeout_seconds=float(os.getenv("LLM_TIMEOUT_SECONDS", "60")),
        max_input_characters=int(os.getenv("LLM_MAX_INPUT_CHARACTERS", "60000")),
    )
