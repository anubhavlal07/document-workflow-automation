"""LLM client protocol and shared value types."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol, TypeVar, runtime_checkable

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


@dataclass(slots=True)
class LlmFile:
    """A binary document (e.g. a PDF) passed inline to a multimodal model."""

    content: bytes
    mime_type: str


@runtime_checkable
class LlmClient(Protocol):
    def generate_structured(
        self,
        *,
        prompt: str,
        schema: type[T],
        model: str,
        files: Sequence[LlmFile] | None = None,
        temperature: float = 0.0,
        cache_key: str | None = None,
    ) -> T:
        """Return a validated instance of ``schema`` (guaranteed-valid JSON)."""
        ...

    def embed(
        self,
        texts: Sequence[str],
        *,
        task_type: str = "RETRIEVAL_DOCUMENT",
        model: str | None = None,
        dim: int | None = None,
    ) -> list[list[float]]:
        """Return one L2-normalized embedding vector per input text."""
        ...
