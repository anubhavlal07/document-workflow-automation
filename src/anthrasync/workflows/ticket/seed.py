"""Seed the knowledge base from ``samples/ticket/kb/*.md`` (idempotent).

Each markdown file's first ``# heading`` is the title; the rest is the content.
Content is embedded (local embedder offline, Gemini live) for pgvector search.
"""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import select

from anthrasync.config import settings
from anthrasync.core.llm.factory import get_llm_client
from anthrasync.core.logging import get_logger
from anthrasync.workflows.ticket.models import KnowledgeBase

log = get_logger(__name__)


def _parse(md: str) -> tuple[str, str]:
    lines = md.strip().splitlines()
    title = lines[0].lstrip("# ").strip() if lines and lines[0].startswith("#") else "Untitled"
    body = "\n".join(lines[1:]).strip() if len(lines) > 1 else md.strip()
    return title, body


async def seed_data(session) -> None:
    kb_dir = Path(settings.samples_dir) / "ticket" / "kb"
    if not kb_dir.exists():
        log.warning("seed.kb_dir_missing", path=str(kb_dir))
        return
    files = sorted(kb_dir.glob("*.md"))
    llm = get_llm_client()
    for f in files:
        title, content = _parse(f.read_text(encoding="utf-8"))
        exists = await session.scalar(select(KnowledgeBase.id).where(KnowledgeBase.title == title))
        if exists:
            continue
        embedding = llm.embed([f"{title}\n{content}"], task_type="RETRIEVAL_DOCUMENT")[0]
        session.add(KnowledgeBase(title=title, content=content, embedding=embedding))
        log.info("seed.kb", title=title)
