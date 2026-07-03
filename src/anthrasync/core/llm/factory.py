"""Provide the process-wide LLM client (override in tests via ``set_llm_client``)."""

from __future__ import annotations

from functools import lru_cache

from anthrasync.core.llm.base import LlmClient

_override: LlmClient | None = None


@lru_cache
def _default_client() -> LlmClient:
    from anthrasync.core.llm.gemini_client import GeminiClient

    return GeminiClient()


def get_llm_client() -> LlmClient:
    return _override or _default_client()


def set_llm_client(client: LlmClient | None) -> None:
    """Inject a fake client (tests) or reset to the default when ``None``."""
    global _override
    _override = client
