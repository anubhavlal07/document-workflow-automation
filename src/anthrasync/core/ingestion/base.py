"""Normalized inbound-email types and the ``EmailSource`` protocol."""

from __future__ import annotations

import hashlib
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Protocol, runtime_checkable

PDF_MIME = "application/pdf"
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


@dataclass(slots=True)
class InboundAttachment:
    filename: str
    mime_type: str
    content: bytes

    @property
    def size(self) -> int:
        return len(self.content)

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.content).hexdigest()


@dataclass(slots=True)
class InboundEmail:
    """A source-agnostic email ready for the pipeline."""

    message_id: str
    sender_email: str
    sender_name: str
    subject: str
    body_text: str
    received_at: datetime
    attachments: list[InboundAttachment] = field(default_factory=list)
    # Stable, human-readable source reference (e.g. sample file stem). Used to
    # name LLM replay fixtures so they are deterministic and hand-authorable.
    ref: str = ""

    def attachments_for(self, mimes: set[str]) -> list[InboundAttachment]:
        if not mimes:
            return []
        return [a for a in self.attachments if a.mime_type in mimes]

    @staticmethod
    def synthesize_message_id(*parts: str | int | bytes) -> str:
        """Deterministic Message-ID for sources that lack one (e.g. file drop)."""
        h = hashlib.sha256()
        for p in parts:
            h.update(p if isinstance(p, bytes) else str(p).encode())
        return f"<{h.hexdigest()[:32]}@anthrasync.local>"

    @staticmethod
    def now() -> datetime:
        return datetime.now(UTC)


@runtime_checkable
class EmailSource(Protocol):
    """Yields new emails to process. Implementations must be idempotent-friendly
    (the pipeline dedupes on ``message_id``)."""

    def fetch(self) -> Iterable[InboundEmail]: ...
