"""Offline email sender: write a real .eml (and .html preview) to ``OUTBOX_DIR``.

The .eml is built with the same ``EmailMessage`` object the SMTP sender would
transmit, so offline output is byte-equivalent to what would be sent live.
"""

from __future__ import annotations

from datetime import UTC, datetime
from email.message import EmailMessage as PyEmailMessage
from pathlib import Path

from anthrasync.config import settings
from anthrasync.core.llm.cache import slugify
from anthrasync.core.logging import get_logger
from anthrasync.core.notifications.base import OutgoingEmail

log = get_logger(__name__)


class OutboxSender:
    def __init__(self, outbox_dir: str | None = None):
        self.dir = Path(outbox_dir or settings.outbox_dir)

    def send(self, email: OutgoingEmail) -> str:
        self.dir.mkdir(parents=True, exist_ok=True)
        msg = _build_message(email)
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%f")
        stem = f"{stamp}-{slugify(email.subject)[:48] or 'email'}"
        eml_path = self.dir / f"{stem}.eml"
        eml_path.write_bytes(msg.as_bytes())
        (self.dir / f"{stem}.html").write_text(email.html, encoding="utf-8")
        log.info("email.outbox_written", to=email.to, subject=email.subject, path=str(eml_path))
        return str(eml_path)


def _build_message(email: OutgoingEmail) -> PyEmailMessage:
    msg = PyEmailMessage()
    msg["From"] = settings.gmail_user or "no-reply@anthrasync.local"
    msg["To"] = email.to
    if email.cc:
        msg["Cc"] = ", ".join(email.cc)
    msg["Subject"] = email.subject
    msg.set_content(email.text)
    msg.add_alternative(email.html, subtype="html")
    for att in email.attachments:
        maintype, _, subtype = att.mime_type.partition("/")
        msg.add_attachment(
            att.content, maintype=maintype or "application", subtype=subtype or "octet-stream",
            filename=att.filename,
        )
    return msg
