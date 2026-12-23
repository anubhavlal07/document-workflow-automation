"""Central application configuration.

One ``Settings`` object, populated from environment / ``.env``. No secrets in
code. Every external boundary (email, storage, calendar, LLM) is gated by a mode
flag so the whole system runs offline by default and switches to live providers
only when the relevant credentials are supplied.
"""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class AppMode(StrEnum):
    OFFLINE = "offline"
    LIVE = "live"


class GeminiMode(StrEnum):
    REPLAY = "replay"
    LIVE = "live"


class CalendarMode(StrEnum):
    ICS = "ics"
    GOOGLE = "google"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- Runtime ---------------------------------------------------------
    app_mode: AppMode = AppMode.OFFLINE
    enabled_workflows: str = "invoice,po_match,ticket,resume"

    # --- Database --------------------------------------------------------
    database_url: str = "postgresql+asyncpg://anthrasync:anthrasync@localhost:5432/anthrasync"
    database_url_sync: str = "postgresql+psycopg://anthrasync:anthrasync@localhost:5432/anthrasync"

    # --- Gemini ----------------------------------------------------------
    gemini_mode: GeminiMode = GeminiMode.REPLAY
    gemini_api_key: str = ""
    gemini_model_extract: str = "gemini-3.5-flash"
    gemini_model_classify: str = "gemini-3.5-flash-lite"
    gemini_model_reason: str = "gemini-3.5-flash"
    gemini_embed_model: str = "gemini-embedding-001"
    gemini_embed_dim: int = 768

    # --- Storage ---------------------------------------------------------
    storage_dir: str = "storage"
    supabase_url: str = ""
    supabase_service_key: str = ""
    supabase_storage_bucket: str = "attachments"

    # --- Email -----------------------------------------------------------
    imap_host: str = "imap.gmail.com"
    imap_port: int = 993
    gmail_user: str = ""
    gmail_app_password: str = ""
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    outbox_dir: str = "outbox"

    # --- Calendar --------------------------------------------------------
    calendar_mode: CalendarMode = CalendarMode.ICS
    google_calendar_id: str = "primary"
    google_service_account_json: str = ""

    # --- Business thresholds --------------------------------------------
    confidence_review_threshold: float = 0.75
    po_match_tolerance_pct: float = 2.0
    resume_shortlist_score: int = 80
    resume_review_score: int = 60

    # --- Logging ---------------------------------------------------------
    log_level: str = "INFO"
    log_json: bool = False

    # --- Cache paths (relative to CWD) ----------------------------------
    gemini_cache_dir: str = ".cache/gemini"
    fixtures_dir: str = "tests/fixtures/gemini"

    samples_dir: str = "samples"

    @property
    def enabled_workflow_keys(self) -> list[str]:
        return [k.strip() for k in self.enabled_workflows.split(",") if k.strip()]

    @property
    def is_offline(self) -> bool:
        return self.app_mode is AppMode.OFFLINE


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
