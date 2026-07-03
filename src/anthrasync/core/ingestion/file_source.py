"""Offline email source: load emails from ``.json`` descriptors or ``.eml`` files.

This is the canonical demo/test path — it lets the whole pipeline run with no
mailbox and no credentials. JSON descriptor shape::

    {
      "message_id": "<optional; synthesized if absent>",
      "sender_email": "billing@acme.com",
      "sender_name": "Acme Billing",
      "subject": "Invoice INV-2024-001",
      "body_text": "Please find the invoice attached.",
      "received_at": "2024-06-01T10:00:00Z",
      "attachments": ["../pdfs/acme-inv-001.pdf"]   // paths relative to the JSON file
    }
"""

from __future__ import annotations

import json
import mimetypes
from collections.abc import Iterable
from datetime import datetime
from email import policy
from email.parser import BytesParser
from email.utils import parsedate_to_datetime
from pathlib import Path

from anthrasync.core.ingestion.base import InboundAttachment, InboundEmail
from anthrasync.core.logging import get_logger

log = get_logger(__name__)

mimetypes.add_type(
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document", ".docx"
)


class FileSource:
    """Reads emails from a file or directory of ``.json`` / ``.eml`` files."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def fetch(self) -> Iterable[InboundEmail]:
        if not self.path.exists():
            log.warning("file_source.missing_path", path=str(self.path))
            return
        files = [self.path] if self.path.is_file() else sorted(self._iter_dir())
        for f in files:
            try:
                if f.suffix.lower() == ".json":
                    yield self._load_json(f)
                elif f.suffix.lower() == ".eml":
                    yield self._load_eml(f)
            except Exception as exc:  # noqa: BLE001 - surface bad sample files, keep going
                log.error("file_source.load_failed", file=str(f), error=str(exc))

    def _iter_dir(self):
        yield from self.path.glob("*.json")
        yield from self.path.glob("*.eml")

    # -- JSON descriptor -------------------------------------------------
    def _load_json(self, f: Path) -> InboundEmail:
        data = json.loads(f.read_text(encoding="utf-8"))
        attachments: list[InboundAttachment] = []
        for rel in data.get("attachments", []):
            apath = (f.parent / rel).resolve()
            if not apath.exists():
                log.warning("file_source.attachment_missing", file=str(f), attachment=rel)
                continue
            mime = mimetypes.guess_type(apath.name)[0] or "application/octet-stream"
            attachments.append(
                InboundAttachment(filename=apath.name, mime_type=mime, content=apath.read_bytes())
            )
        received = data.get("received_at")
        received_at = (
            datetime.fromisoformat(received.replace("Z", "+00:00"))
            if received
            else InboundEmail.now()
        )
        message_id = data.get("message_id") or InboundEmail.synthesize_message_id(
            f.name, data.get("subject", ""), data.get("sender_email", "")
        )
        return InboundEmail(
            message_id=message_id,
            sender_email=data.get("sender_email", ""),
            sender_name=data.get("sender_name", ""),
            subject=data.get("subject", ""),
            body_text=data.get("body_text", ""),
            received_at=received_at,
            attachments=attachments,
            ref=f.stem,
        )

    # -- .eml file -------------------------------------------------------
    def _load_eml(self, f: Path) -> InboundEmail:
        msg = BytesParser(policy=policy.default).parse(f.open("rb"))
        body_part = msg.get_body(preferencelist=("plain", "html"))
        body_text = body_part.get_content() if body_part else ""
        attachments: list[InboundAttachment] = []
        for part in msg.iter_attachments():
            payload = part.get_payload(decode=True)
            if payload is None:
                continue
            attachments.append(
                InboundAttachment(
                    filename=part.get_filename() or "attachment",
                    mime_type=part.get_content_type(),
                    content=payload,
                )
            )
        try:
            received_at = parsedate_to_datetime(msg["Date"]) if msg["Date"] else InboundEmail.now()
        except (TypeError, ValueError):
            received_at = InboundEmail.now()
        from_addr = msg["From"] or ""
        name, _, email_part = from_addr.partition("<")
        sender_email = email_part.rstrip(">").strip() or from_addr.strip()
        return InboundEmail(
            message_id=msg["Message-ID"]
            or InboundEmail.synthesize_message_id(f.name, msg["Subject"] or ""),
            sender_email=sender_email,
            sender_name=name.strip().strip('"') or sender_email,
            subject=msg["Subject"] or "",
            body_text=body_text,
            received_at=received_at,
            attachments=attachments,
            ref=f.stem,
        )
