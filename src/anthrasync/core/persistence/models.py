"""Shared ORM models reused by all workflows."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from anthrasync.core.persistence.db import Base, PkMixin, TimestampMixin


class EmailMessage(Base, PkMixin, TimestampMixin):
    __tablename__ = "email_messages"

    message_id: Mapped[str] = mapped_column(String(512), unique=True, index=True)
    workflow: Mapped[str] = mapped_column(String(32), index=True)
    sender_email: Mapped[str] = mapped_column(String(320), default="")
    sender_name: Mapped[str] = mapped_column(String(320), default="")
    subject: Mapped[str] = mapped_column(Text, default="")
    body_text: Mapped[str] = mapped_column(Text, default="")
    received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="received")

    attachments: Mapped[list[Attachment]] = relationship(
        back_populates="email", cascade="all, delete-orphan"
    )


class Attachment(Base, PkMixin, TimestampMixin):
    __tablename__ = "attachments"

    email_id: Mapped[int] = mapped_column(ForeignKey("email_messages.id", ondelete="CASCADE"))
    filename: Mapped[str] = mapped_column(String(512))
    mime_type: Mapped[str] = mapped_column(String(128))
    byte_size: Mapped[int] = mapped_column(Integer, default=0)
    sha256: Mapped[str] = mapped_column(String(64), default="")
    storage_path: Mapped[str] = mapped_column(Text, default="")
    extracted_text: Mapped[str] = mapped_column(Text, default="")

    email: Mapped[EmailMessage] = relationship(back_populates="attachments")


class AuditLog(Base, PkMixin):
    __tablename__ = "audit_log"

    entity_type: Mapped[str] = mapped_column(String(64), index=True)
    entity_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True, index=True)
    workflow: Mapped[str] = mapped_column(String(32), default="")
    action: Mapped[str] = mapped_column(String(64))
    actor: Mapped[str] = mapped_column(String(320), default="system")
    from_status: Mapped[str | None] = mapped_column(String(48), nullable=True)
    to_status: Mapped[str | None] = mapped_column(String(48), nullable=True)
    changes: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    correlation_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class ProcessingError(Base, PkMixin, TimestampMixin):
    """Dead-letter table: one row per unrecoverable pipeline failure."""

    __tablename__ = "processing_errors"

    email_id: Mapped[int | None] = mapped_column(
        ForeignKey("email_messages.id", ondelete="SET NULL"), nullable=True
    )
    workflow: Mapped[str] = mapped_column(String(32), default="")
    stage: Mapped[str] = mapped_column(String(32), default="unknown")
    error_class: Mapped[str] = mapped_column(String(128), default="")
    error_detail: Mapped[str] = mapped_column(Text, default="")
    payload_snapshot: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(16), default="open")


Index("ix_audit_entity", AuditLog.entity_type, AuditLog.entity_id)
