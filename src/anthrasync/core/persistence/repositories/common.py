"""Repositories for the shared tables."""

from __future__ import annotations

from anthrasync.core.persistence.models import (
    Attachment,
    AuditLog,
    EmailMessage,
    ProcessingError,
)
from anthrasync.core.persistence.repositories.base import Repository


class EmailRepo(Repository[EmailMessage]):
    model = EmailMessage


class AttachmentRepo(Repository[Attachment]):
    model = Attachment


class AuditRepo(Repository[AuditLog]):
    model = AuditLog


class ProcessingErrorRepo(Repository[ProcessingError]):
    model = ProcessingError
