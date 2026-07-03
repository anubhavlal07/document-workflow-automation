"""Render email templates (HTML + plain-text) from ``templates/``.

Each template is ``<name>.html.jinja`` with a sibling ``<name>.txt.jinja``. If
the text version is missing, a naive HTML-to-text fallback is used.
"""

from __future__ import annotations

import re
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

_TEMPLATE_DIR = Path(__file__).parent / "templates"

_env = Environment(
    loader=FileSystemLoader(str(_TEMPLATE_DIR)),
    autoescape=select_autoescape(["html", "jinja"]),
    trim_blocks=True,
    lstrip_blocks=True,
)


def render_email(name: str, **ctx) -> tuple[str, str]:
    """Return ``(html, text)`` for template ``name``."""
    html = _env.get_template(f"{name}.html.jinja").render(**ctx)
    try:
        text = _env.get_template(f"{name}.txt.jinja").render(**ctx)
    except Exception:  # noqa: BLE001 - fall back to stripped HTML
        text = _html_to_text(html)
    return html, text


def _html_to_text(html: str) -> str:
    text = re.sub(r"<br\s*/?>", "\n", html)
    text = re.sub(r"</p>", "\n\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()
