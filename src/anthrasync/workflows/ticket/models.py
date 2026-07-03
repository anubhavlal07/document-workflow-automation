"""Support-ticket and knowledge-base ORM models (Task 4)."""

from __future__ import annotations

from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import Boolean, DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from anthrasync.config import settings
from anthrasync.core.persistence.db import Base, PkMixin, TimestampMixin
from anthrasync.core.persistence.repositories.base import Repository

_DIM = settings.gemini_embed_dim


class Ticket(Base, PkMixin, TimestampMixin):
    __tablename__ = "tickets"

    email_id: Mapped[int | None] = mapped_column(
        ForeignKey("email_messages.id", ondelete="SET NULL"), nullable=True
    )
    ticket_ref: Mapped[str | None] = mapped_column(String(24), unique=True, nullable=True)

    # customer / source
    customer_name: Mapped[str | None] = mapped_column(String(320), nullable=True)
    company: Mapped[str | None] = mapped_column(String(320), nullable=True)
    sender_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    email_subject: Mapped[str | None] = mapped_column(Text, nullable=True)
    email_body: Mapped[str | None] = mapped_column(Text, nullable=True)

    # AI triage
    issue_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    detailed_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str | None] = mapped_column(String(48), nullable=True, index=True)
    priority: Mapped[str] = mapped_column(String(16), default="Medium", index=True)
    priority_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    sentiment: Mapped[str | None] = mapped_column(String(16), nullable=True)
    product: Mapped[str | None] = mapped_column(String(128), nullable=True)
    suggested_department: Mapped[str | None] = mapped_column(String(64), nullable=True)
    tags: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    confidence: Mapped[float | None] = mapped_column(Numeric(4, 3), nullable=True)

    # routing / lifecycle
    assigned_team: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(24), default="Open", index=True)
    internal_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    needs_review: Mapped[bool] = mapped_column(Boolean, default=False)

    # RAG assistance
    suggested_reply: Mapped[str | None] = mapped_column(Text, nullable=True)
    kb_matches: Mapped[list | None] = mapped_column(JSONB, nullable=True)

    received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class KnowledgeBase(Base, PkMixin, TimestampMixin):
    __tablename__ = "knowledge_base"

    title: Mapped[str] = mapped_column(String(320))
    content: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float] | None] = mapped_column(Vector(_DIM), nullable=True)


class TicketRepo(Repository[Ticket]):
    model = Ticket


class KnowledgeBaseRepo(Repository[KnowledgeBase]):
    model = KnowledgeBase
