"""Select the calendar provider based on ``CALENDAR_MODE`` / ``APP_MODE``."""

from __future__ import annotations

from anthrasync.config import CalendarMode, settings
from anthrasync.core.scheduling.base import CalendarProvider


def get_calendar_provider() -> CalendarProvider:
    if settings.is_offline or settings.calendar_mode is CalendarMode.ICS:
        from anthrasync.core.scheduling.ics_calendar import IcsFileCalendar

        return IcsFileCalendar()

    from anthrasync.core.scheduling.google_calendar import GoogleCalendar

    return GoogleCalendar()
