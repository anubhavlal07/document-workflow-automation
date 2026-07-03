"""Replay cache for LLM responses.

Keyed by an explicit, stable ``cache_key`` (e.g. ``invoice__acme_001``) so the
golden fixtures under ``tests/fixtures/gemini/`` are human-authorable and the
offline demo is byte-stable. Live calls are also *recorded* into ``.cache/`` so a
subsequent replay run reproduces them without a key.
"""

from __future__ import annotations

import re
from pathlib import Path

from anthrasync.config import settings
from anthrasync.core.logging import get_logger

log = get_logger(__name__)

_SLUG = re.compile(r"[^a-z0-9]+")


def slugify(value: str) -> str:
    return _SLUG.sub("_", value.lower()).strip("_")


class ReplayCache:
    def __init__(self, fixtures_dir: str | None = None, cache_dir: str | None = None):
        self.fixtures_dir = Path(fixtures_dir or settings.fixtures_dir)
        self.cache_dir = Path(cache_dir or settings.gemini_cache_dir)

    def _fixture_path(self, key: str) -> Path:
        return self.fixtures_dir / f"{key}.json"

    def _cache_path(self, key: str) -> Path:
        return self.cache_dir / f"{key}.json"

    def get(self, key: str) -> str | None:
        """Return the recorded raw JSON string for ``key`` (fixtures win)."""
        for path in (self._fixture_path(key), self._cache_path(key)):
            if path.exists():
                log.debug("llm.cache_hit", key=key, path=str(path))
                return path.read_text(encoding="utf-8")
        return None

    def put(self, key: str, raw_json: str) -> None:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._cache_path(key).write_text(raw_json, encoding="utf-8")
        log.debug("llm.cache_write", key=key)
