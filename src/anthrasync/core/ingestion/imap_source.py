"""Live email source: poll an IMAP mailbox (Gmail app-password).

Only imported/instantiated when ``APP_MODE=live``. After a message is handed to
the pipeline it is flagged Seen so subsequent polls skip it; the pipeline also
dedupes on Message-ID as a second line of defence.
"""

from __future__ import annotations

from collections.abc import Iterable

from anthrasync.config import settings
from anthrasync.core.ingestion.base import InboundAttachment, InboundEmail
from anthrasync.core.logging import get_logger

log = get_logger(__name__)


class ImapSource:
    def __init__(self, folder: str = "INBOX", mark_seen: bool = True):
        self.folder = folder
        self.mark_seen = mark_seen

    def fetch(self) -> Iterable[InboundEmail]:
        from imap_tools import AND, MailBox  # imported lazily to keep offline path light

        with MailBox(settings.imap_host, port=settings.imap_port).login(
            settings.gmail_user, settings.gmail_app_password, initial_folder=self.folder
        ) as mailbox:
            for msg in mailbox.fetch(AND(seen=False), mark_seen=self.mark_seen):
                attachments = [
                    InboundAttachment(
                        filename=att.filename or "attachment",
                        mime_type=att.content_type,
                        content=att.payload,
                    )
                    for att in msg.attachments
                ]
                yield InboundEmail(
                    message_id=msg.headers.get("message-id", (msg.uid,))[0] or msg.uid,
                    sender_email=msg.from_,
                    sender_name=msg.from_values.name if msg.from_values else msg.from_,
                    subject=msg.subject,
                    body_text=msg.text or msg.html or "",
                    received_at=msg.date,
                    attachments=attachments,
                )
