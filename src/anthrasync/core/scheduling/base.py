"""Calendar value types and provider protocol."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol, runtime_checkable


@dataclass(slots=True)
class EventResult:
    event_id: str
    provider: str
    ics_bytes: bytes | None = None
    html_link: str | None = None


@dataclass(slots=True)
class CalendarEvent:
    summary: str
    start: datetime
    end: datetime
    attendees: list[str] = field(default_factory=list)
    description: str = ""
    location: str = ""
    organizer: str = "recruiting@anthrasync.local"


@runtime_checkable
class CalendarProvider(Protocol):
    def create_event(self, event: CalendarEvent) -> EventResult: ...
