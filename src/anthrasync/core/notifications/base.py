"""Outbound-email value type and sender protocol."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable


@dataclass(slots=True)
class OutgoingAttachment:
    filename: str
    mime_type: str
    content: bytes


@dataclass(slots=True)
class OutgoingEmail:
    to: str
    subject: str
    html: str
    text: str
    attachments: list[OutgoingAttachment] = field(default_factory=list)
    cc: list[str] = field(default_factory=list)


@runtime_checkable
class EmailSender(Protocol):
    def send(self, email: OutgoingEmail) -> str:
        """Send/record the email; return a message reference."""
        ...
