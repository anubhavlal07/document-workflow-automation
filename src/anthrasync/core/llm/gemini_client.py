"""Gemini-backed LLM client with a replay cache and safe-parse/repair.

``generate_structured`` guarantees a validated Pydantic instance:
  * replay mode -> read the recorded JSON fixture for ``cache_key``
  * live mode   -> call Gemini with ``response_schema`` (native JSON mode),
                   record the response, and repair once if parsing fails.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from typing import TypeVar

from pydantic import BaseModel
from pydantic import ValidationError as PydanticValidationError

from anthrasync.config import GeminiMode, settings
from anthrasync.core.errors import LlmError
from anthrasync.core.llm.base import LlmFile
from anthrasync.core.llm.cache import ReplayCache, slugify
from anthrasync.core.llm.embeddings import local_embed, normalize
from anthrasync.core.logging import get_logger
from anthrasync.core.retry import TransientError, transient_retry

log = get_logger(__name__)

T = TypeVar("T", bound=BaseModel)


class GeminiClient:
    def __init__(self, mode: GeminiMode | None = None):
        self.mode = mode or settings.gemini_mode
        self.cache = ReplayCache()
        self._client = None  # lazily created; not needed in replay mode

    # -- structured generation -------------------------------------------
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
        key = slugify(cache_key) if cache_key else None

        if self.mode is GeminiMode.REPLAY:
            if not key:
                raise LlmError("Replay mode requires a cache_key")
            raw = self.cache.get(key)
            if raw is None:
                raise LlmError(
                    f"No LLM fixture for '{key}'. Record it in live mode or add "
                    f"{settings.fixtures_dir}/{key}.json"
                )
            return self._validate(raw, schema, key)

        raw = self._call_live(prompt=prompt, schema=schema, model=model, files=files,
                              temperature=temperature)
        if key:
            self.cache.put(key, raw)
        return self._validate(raw, schema, key or model, allow_repair=True, model=model)

    @transient_retry()
    def _call_live(self, *, prompt, schema, model, files, temperature) -> str:
        from google.genai import types

        parts: list = [prompt]
        for f in files or []:
            parts.append(types.Part.from_bytes(data=f.content, mime_type=f.mime_type))
        try:
            resp = self._genai().models.generate_content(
                model=model,
                contents=parts,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=schema,
                    temperature=temperature,
                ),
            )
        except Exception as exc:  # noqa: BLE001
            if _is_transient(exc):
                raise TransientError(str(exc)) from exc
            raise LlmError(f"Gemini call failed: {exc}") from exc
        return resp.text or ""

    def _validate(
        self, raw: str, schema: type[T], key: str, *, allow_repair: bool = False, model: str = ""
    ) -> T:
        cleaned = _strip_fences(raw)
        try:
            return schema.model_validate_json(cleaned)
        except (PydanticValidationError, json.JSONDecodeError) as exc:
            if not allow_repair:
                raise LlmError(f"Invalid JSON for '{key}': {exc}") from exc
            log.warning("llm.repair_attempt", key=key, error=str(exc))
            return self._repair(cleaned, schema, model)

    def _repair(self, bad: str, schema: type[T], model: str) -> T:
        from google.genai import types

        resp = self._genai().models.generate_content(
            model=settings.gemini_model_classify,
            contents=[f"Return ONLY valid JSON matching the schema. Fix this:\n{bad}"],
            config=types.GenerateContentConfig(
                response_mime_type="application/json", response_schema=schema
            ),
        )
        try:
            return schema.model_validate_json(_strip_fences(resp.text or ""))
        except (PydanticValidationError, json.JSONDecodeError) as exc:
            raise LlmError(f"Unrepairable JSON: {exc}") from exc

    # -- embeddings ------------------------------------------------------
    def embed(
        self,
        texts: Sequence[str],
        *,
        task_type: str = "RETRIEVAL_DOCUMENT",
        model: str | None = None,
        dim: int | None = None,
    ) -> list[list[float]]:
        d = dim or settings.gemini_embed_dim
        if self.mode is GeminiMode.REPLAY:
            return [local_embed(t, d) for t in texts]

        from google.genai import types

        out: list[list[float]] = []
        for t in texts:
            r = self._genai().models.embed_content(
                model=model or settings.gemini_embed_model,
                contents=[t],
                config=types.EmbedContentConfig(task_type=task_type, output_dimensionality=d),
            )
            out.append(normalize(list(r.embeddings[0].values)))
        return out

    # -- helpers ---------------------------------------------------------
    def _genai(self):
        if self._client is None:
            if not settings.gemini_api_key:
                raise LlmError("GEMINI_API_KEY is required for live Gemini calls")
            from google import genai

            self._client = genai.Client(api_key=settings.gemini_api_key)
        return self._client


def _strip_fences(raw: str) -> str:
    s = raw.strip()
    if s.startswith("```"):
        s = s.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    return s


def _is_transient(exc: Exception) -> bool:
    text = str(exc).lower()
    return any(tok in text for tok in ("429", "500", "503", "timeout", "unavailable", "deadline"))
