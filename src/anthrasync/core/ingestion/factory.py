"""Select the email source based on ``APP_MODE``."""

from __future__ import annotations

from pathlib import Path

from anthrasync.config import settings
from anthrasync.core.ingestion.base import EmailSource


def get_email_source(offline_path: str | Path | None = None) -> EmailSource:
    """Return the live IMAP source, or an offline file source over ``offline_path``."""
    if settings.is_offline:
        from anthrasync.core.ingestion.file_source import FileSource

        return FileSource(offline_path or settings.samples_dir)

    from anthrasync.core.ingestion.imap_source import ImapSource

    return ImapSource()
