"""Dispatch extraction by MIME type."""

from __future__ import annotations

from dataclasses import dataclass

from anthrasync.core.errors import ExtractionError
from anthrasync.core.ingestion.base import DOCX_MIME, PDF_MIME, InboundAttachment
from anthrasync.core.logging import get_logger

log = get_logger(__name__)


@dataclass(slots=True)
class ExtractedText:
    text: str
    page_count: int = 0
    char_count: int = 0
    ocr_used: bool = False

    @property
    def is_empty(self) -> bool:
        return self.char_count < 20


def extract_text(attachment: InboundAttachment) -> ExtractedText:
    """Return plain text for a PDF or DOCX attachment."""
    if attachment.mime_type == PDF_MIME:
        from anthrasync.core.extraction.pdf import extract_pdf

        return extract_pdf(attachment.content)
    if attachment.mime_type == DOCX_MIME or attachment.filename.lower().endswith(".docx"):
        from anthrasync.core.extraction.docx import extract_docx

        return extract_docx(attachment.content)
    raise ExtractionError(f"Unsupported attachment type: {attachment.mime_type}")
