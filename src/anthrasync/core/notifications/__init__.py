"""Outbound email: offline outbox (writes .eml/.html) or live SMTP."""

from anthrasync.core.notifications.base import EmailSender, OutgoingEmail
from anthrasync.core.notifications.factory import get_email_sender
from anthrasync.core.notifications.templating import render_email

__all__ = ["EmailSender", "OutgoingEmail", "get_email_sender", "render_email"]
