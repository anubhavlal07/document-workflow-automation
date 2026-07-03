"""Exception hierarchy for the pipeline.

Each stage raises a specific error so the orchestrator can record *where* a run
failed (the ``stage`` attribute maps directly onto the ``processing_errors``
dead-letter table).
"""

from __future__ import annotations


class AnthrasyncError(Exception):
    """Base class for all application errors."""

    stage: str = "unknown"


class IngestionError(AnthrasyncError):
    stage = "ingest"


class ExtractionError(AnthrasyncError):
    stage = "extract"


class LlmError(AnthrasyncError):
    stage = "analyze"


class ValidationError(AnthrasyncError):
    stage = "validate"


class DomainError(AnthrasyncError):
    stage = "domain"


class PersistenceError(AnthrasyncError):
    stage = "persist"


class NotificationError(AnthrasyncError):
    stage = "post_persist"


class TransitionError(AnthrasyncError):
    """Raised when an illegal status transition is attempted."""

    stage = "review"
