"""Select the email sender based on ``APP_MODE``."""

from __future__ import annotations

from anthrasync.config import settings
from anthrasync.core.notifications.base import EmailSender


def get_email_sender() -> EmailSender:
    if settings.is_offline:
        from anthrasync.core.notifications.outbox import OutboxSender

        return OutboxSender()

    from anthrasync.core.notifications.smtp import SmtpSender

    return SmtpSender()
