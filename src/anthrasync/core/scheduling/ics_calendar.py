"""Offline calendar: emit a valid .ics (METHOD:REQUEST) invite.

The .ics is written to the outbox and its bytes are returned so the interview
workflow can attach it to the invitation email — opening it in any client
creates a real calendar invite, so scheduling is demonstrable without OAuth.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from anthrasync.config import settings
from anthrasync.core.llm.cache import slugify
from anthrasync.core.logging import get_logger
from anthrasync.core.scheduling.base import CalendarEvent, EventResult

log = get_logger(__name__)


class IcsFileCalendar:
    def __init__(self, outbox_dir: str | None = None):
        self.dir = Path(outbox_dir or settings.outbox_dir)

    def create_event(self, event: CalendarEvent) -> EventResult:
        from ics import Attendee, Calendar, Event

        cal = Calendar()
        cal.method = "REQUEST"
        ev = Event()
        ev.name = event.summary
        ev.begin = event.start
        ev.end = event.end
        ev.description = event.description
        ev.location = event.location
        ev.organizer = event.organizer
        for a in event.attendees:
            try:
                ev.add_attendee(Attendee(a))
            except Exception:  # noqa: BLE001 - older ics API
                ev.attendees.add(a)
        cal.events.add(ev)

        ics_text = cal.serialize()
        ics_bytes = ics_text.encode("utf-8")
        event_id = hashlib.sha256(
            f"{event.summary}{event.start.isoformat()}".encode()
        ).hexdigest()[:16]

        self.dir.mkdir(parents=True, exist_ok=True)
        path = self.dir / f"invite-{slugify(event.summary)[:40]}-{event_id}.ics"
        path.write_bytes(ics_bytes)
        log.info("calendar.ics_written", path=str(path), summary=event.summary)
        return EventResult(event_id=event_id, provider="ics", ics_bytes=ics_bytes)
