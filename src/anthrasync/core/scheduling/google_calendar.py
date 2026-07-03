"""Live calendar: create events via the Google Calendar API (service account)."""

from __future__ import annotations

import json

from anthrasync.config import settings
from anthrasync.core.errors import NotificationError
from anthrasync.core.logging import get_logger
from anthrasync.core.scheduling.base import CalendarEvent, EventResult

log = get_logger(__name__)

_SCOPES = ["https://www.googleapis.com/auth/calendar.events"]


class GoogleCalendar:
    def create_event(self, event: CalendarEvent) -> EventResult:
        try:
            from google.oauth2 import service_account
            from googleapiclient.discovery import build
        except ImportError as exc:  # pragma: no cover
            raise NotificationError(
                "google-api-python-client / google-auth not installed for live calendar"
            ) from exc

        info = json.loads(settings.google_service_account_json)
        creds = service_account.Credentials.from_service_account_info(info, scopes=_SCOPES)
        service = build("calendar", "v3", credentials=creds, cache_discovery=False)
        body = {
            "summary": event.summary,
            "description": event.description,
            "location": event.location,
            "start": {"dateTime": event.start.isoformat()},
            "end": {"dateTime": event.end.isoformat()},
            "attendees": [{"email": a} for a in event.attendees],
        }
        created = (
            service.events()
            .insert(calendarId=settings.google_calendar_id, body=body, sendUpdates="all")
            .execute()
        )
        log.info("calendar.google_created", event_id=created.get("id"))
        return EventResult(
            event_id=created["id"], provider="google", html_link=created.get("htmlLink")
        )
