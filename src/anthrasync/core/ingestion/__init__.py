"""Email ingestion: a common source Protocol with offline + live adapters."""

from anthrasync.core.ingestion.base import (
    EmailSource,
    InboundAttachment,
    InboundEmail,
)
from anthrasync.core.ingestion.factory import get_email_source

__all__ = [
    "EmailSource",
    "InboundAttachment",
    "InboundEmail",
    "get_email_source",
]
