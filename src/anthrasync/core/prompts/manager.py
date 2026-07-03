"""Render Jinja2 prompt templates from files.

Shared instructions (return strict JSON, populate confidence + anomalies) are
injected as ``SHARED_RULES`` so all four workflow prompts stay consistent.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from jinja2 import Environment, StrictUndefined, select_autoescape

SHARED_RULES = """\
Rules:
- Output MUST be a single valid JSON object that conforms exactly to the schema.
- Do not invent values. If a field is genuinely absent, use null (or an empty list).
- Copy numbers and identifiers verbatim; never round or reformat money.
- Set "confidence" in [0,1] reflecting your certainty in the overall extraction.
- List anything ambiguous, inconsistent, or missing under the anomalies/warnings field.
"""


class PromptManager:
    def __init__(self) -> None:
        self._env = Environment(
            autoescape=select_autoescape(enabled_extensions=()),
            undefined=StrictUndefined,
            trim_blocks=True,
            lstrip_blocks=True,
        )
        self._env.globals["SHARED_RULES"] = SHARED_RULES

    def render(self, template_text: str, **ctx) -> str:
        return self._env.from_string(template_text).render(**ctx)

    def render_file(self, path: str | Path, **ctx) -> str:
        return self.render(_read(Path(path)), **ctx)


@lru_cache
def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


prompts = PromptManager()
