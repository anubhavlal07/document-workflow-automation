"""Live email sender over SMTP (Gmail app-password)."""

from __future__ import annotations

import smtplib
from email.message import EmailMessage as PyEmailMessage

from anthrasync.config import settings
from anthrasync.core.logging import get_logger
from anthrasync.core.notifications.base import OutgoingEmail
from anthrasync.core.notifications.outbox import _build_message

log = get_logger(__name__)


class SmtpSender:
    def send(self, email: OutgoingEmail) -> str:
        msg: PyEmailMessage = _build_message(email)
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
            server.starttls()
            server.login(settings.gmail_user, settings.gmail_app_password)
            server.send_message(msg)
        log.info("email.smtp_sent", to=email.to, subject=email.subject)
        return f"smtp:{email.to}"
