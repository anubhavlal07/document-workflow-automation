"""Retrieval-augmented reply suggestions using pgvector over the knowledge base.

Retrieval is always vector-based (works offline via the local embedder). Reply
drafting is extractive/templated offline and can be polished by Gemini when live.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from anthrasync.config import GeminiMode, settings
from anthrasync.core.llm.factory import get_llm_client
from anthrasync.core.logging import get_logger
from anthrasync.workflows.ticket.models import KnowledgeBase

log = get_logger(__name__)


async def retrieve(session: AsyncSession, query_text: str, k: int = 3) -> list[dict]:
    """Top-k knowledge-base articles by cosine similarity to the query."""
    qvec = get_llm_client().embed([query_text], task_type="RETRIEVAL_QUERY")[0]
    dist = KnowledgeBase.embedding.cosine_distance(qvec).label("distance")
    rows = (
        await session.execute(
            select(KnowledgeBase, dist).order_by(dist).limit(k)
        )
    ).all()
    return [
        {"id": kb.id, "title": kb.title, "content": kb.content,
         "similarity": round(1 - float(d), 4)}
        for kb, d in rows
    ]


def suggest_reply(customer_name: str | None, summary: str, matches: list[dict]) -> str:
    """Compose a suggested agent reply grounded in the retrieved KB articles."""
    name = customer_name or "there"
    if not matches:
        return (
            f"Hi {name},\n\nThanks for contacting support regarding \"{summary}\". "
            "A support agent will review your request and follow up shortly.\n\n"
            "Best regards,\nSupport Team"
        )
    top = matches[0]
    draft = (
        f"Hi {name},\n\nThanks for reaching out about \"{summary}\". "
        f"This looks related to our guidance on \"{top['title']}\":\n\n"
        f"{top['content']}\n\n"
        "If this doesn't resolve your issue, reply to this ticket and an agent "
        "will assist further.\n\n"
        "Best regards,\nSupport Team"
    )
    if settings.gemini_mode is GeminiMode.LIVE:
        draft = _polish_with_gemini(name, summary, matches, draft)
    return draft


def _polish_with_gemini(name, summary, matches, draft) -> str:
    context = "\n\n".join(f"[{m['title']}]\n{m['content']}" for m in matches[:2])
    prompt = (
        "You are a support agent. Write a concise, friendly reply to the customer using ONLY the "
        f"knowledge-base context. Address them as {name}. Issue: {summary}.\n\nContext:\n{context}"
    )
    try:
        from google.genai import types

        client = get_llm_client()
        resp = client._genai().models.generate_content(  # type: ignore[attr-defined]
            model=settings.gemini_model_reason,
            contents=[prompt],
            config=types.GenerateContentConfig(temperature=0.3),
        )
        return resp.text or draft
    except Exception as exc:  # noqa: BLE001 - fall back to the extractive draft
        log.warning("rag.polish_failed", error=str(exc))
        return draft
