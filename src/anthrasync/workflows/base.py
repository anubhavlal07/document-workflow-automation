"""The ``Workflow`` contract — the small per-task surface the shared orchestrator
and the generic review layer call into. Everything else (ingest, extract, analyze,
validate, persist scaffolding, review, audit, lifecycle) is provided by the core.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel

from anthrasync.config import settings
from anthrasync.core.audit import record_action
from anthrasync.core.errors import PersistenceError
from anthrasync.core.ingestion.base import PDF_MIME
from anthrasync.core.llm.base import LlmFile
from anthrasync.core.llm.cache import slugify
from anthrasync.core.statemachine import StatusMachine

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from anthrasync.core.persistence.repositories.base import Repository
    from anthrasync.core.pipeline import PipelineContext


class Workflow(ABC):
    #: unique key: invoice | po_match | resume | ticket
    key: str
    #: human label for the review UI
    label: str
    #: audit entity_type for this workflow's records
    entity_type: str
    #: attachment MIME types this workflow consumes (empty => body-as-content)
    accepted_mimes: set[str] = {PDF_MIME}
    #: True for ticket: use the email body, no attachment required
    uses_body_as_content: bool = False
    #: Pydantic model the LLM must return (the extraction contract)
    extraction_schema: type[BaseModel]
    #: status lifecycle
    status_machine: StatusMachine
    #: repository class for this workflow's primary record
    repository_cls: type[Repository]
    #: attribute holding the record's lifecycle status
    status_attr: str = "status"
    #: fields a reviewer may edit via the generic review endpoint
    editable_fields: Sequence[str] = ()
    #: columns to show in the dashboard list view (empty => all columns)
    list_columns: Sequence[str] = ()

    # -- LLM configuration ----------------------------------------------
    def llm_model(self) -> str:
        return settings.gemini_model_extract

    def llm_files(self, ctx: PipelineContext) -> list[LlmFile]:
        """PDFs are sent to Gemini vision by default; override as needed."""
        return [
            LlmFile(content=a.content, mime_type=a.mime_type)
            for a in ctx.inbound.attachments
            if a.mime_type == PDF_MIME
        ]

    def cache_key(self, ctx: PipelineContext) -> str:
        ref = ctx.inbound.ref or slugify(ctx.inbound.message_id)
        return f"{self.key}__{ref}"

    def get_repository(self, session: AsyncSession) -> Repository:
        return self.repository_cls(session)

    # -- required per-task steps ----------------------------------------
    @abstractmethod
    def build_prompt(self, ctx: PipelineContext) -> str: ...

    @abstractmethod
    def clean(self, ctx: PipelineContext) -> dict:
        """Turn ``ctx.llm_output`` into a validated dict ready to persist."""

    @abstractmethod
    async def persist(self, ctx: PipelineContext, session: AsyncSession) -> int:
        """Insert the domain record (with initial status) and return its id."""

    # -- optional per-task steps ----------------------------------------
    async def domain_step(self, ctx: PipelineContext, session: AsyncSession) -> None:
        """PO match / JD score / classify+route. Default: no-op."""

    async def post_persist(self, ctx: PipelineContext, session: AsyncSession) -> None:
        """Side effects after persistence (ack email, scheduling). Default: no-op."""

    def initial_status(self, ctx: PipelineContext) -> str:
        return self.status_machine.initial

    def confidence(self, ctx: PipelineContext) -> float:
        value = (ctx.clean or {}).get("confidence")
        try:
            return float(value)  # type: ignore[arg-type]
        except (TypeError, ValueError):
            return 1.0

    def needs_review(self, ctx: PipelineContext) -> bool:
        """Route low-confidence extractions to a human by default."""
        return self.confidence(ctx) < settings.confidence_review_threshold

    # -- generic review / lifecycle -------------------------------------
    async def review(
        self,
        session: AsyncSession,
        *,
        record_id: int,
        action: str = "save",
        edits: dict[str, Any] | None = None,
        actor: str = "reviewer",
        comment: str | None = None,
    ):
        """Apply reviewer edits and (optionally) a lifecycle transition, atomically
        writing the audit trail. ``action='save'`` edits without changing status."""
        repo = self.get_repository(session)
        record = await repo.get(record_id)
        if record is None:
            raise PersistenceError(f"{self.entity_type} {record_id} not found")

        applied = {}
        for field, value in (edits or {}).items():
            if field in self.editable_fields and getattr(record, field, None) != value:
                setattr(record, field, value)
                applied[field] = value

        from_status = getattr(record, self.status_attr)
        to_status = from_status
        if action != "save":
            to_status = self.status_machine.apply(from_status, action)
            setattr(record, self.status_attr, to_status)

        await session.flush()
        await self.on_transition(session, record, action, from_status, to_status)
        await record_action(
            session,
            entity_type=self.entity_type,
            entity_id=record_id,
            workflow=self.key,
            action=action,
            actor=actor,
            from_status=from_status if action != "save" else None,
            to_status=to_status if action != "save" else None,
            changes=applied or None,
            comment=comment,
        )
        return record

    async def on_transition(
        self, session: AsyncSession, record, action: str, from_status: str, to_status: str
    ) -> None:
        """Hook for side effects on a lifecycle change (e.g. notify). Default: no-op."""

    # -- optional scheduled work (e.g. approval sweep) ------------------
    async def run_scheduled(self, session: AsyncSession) -> int:
        """Periodic job for this workflow. Returns count of items acted on."""
        return 0
