"""LLM access: a provider-agnostic client Protocol with a Gemini implementation,
a replay cache for deterministic offline runs, and a local embedder fallback."""

from anthrasync.core.llm.base import LlmClient
from anthrasync.core.llm.factory import get_llm_client

__all__ = ["LlmClient", "get_llm_client"]
