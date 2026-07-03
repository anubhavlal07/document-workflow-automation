"""The generic pipeline orchestrator — identical for all four workflows.

    ingest -> extract -> analyze -> validate -> [domain] -> persist -> [post]

Only the bracketed steps and the extraction schema/prompt vary per workflow.
Failures are dead-lettered into ``processing_errors`` and never crash a batch.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from sqlalchemy.ext.asyncio import AsyncSession

from anthrasync.core.audit import record_action
from anthrasync.core.errors import AnthrasyncError
from anthrasync.core.extraction import extract_text
from anthrasync.core.ingestion.base import InboundEmail
from anthrasync.core.llm.factory import get_llm_client
from anthrasync.core.logging import bind_run, clear_run, get_logger
from anthrasync.core.persistence.db import session_scope
from anthrasync.core.persistence.models import Attachment, EmailMessage
from anthrasync.core.persistence.repositories.common import (
    EmailRepo,
    ProcessingErrorRepo,
)
from anthrasync.core.persistence.storage import get_object_store

if TYPE_CHECKING:
    from anthrasync.workflows.base import Workflow

log = get_logger(__name__)


@dataclass
class PipelineContext:
    run_id: str
    workflow: Workflow
    inbound: InboundEmail
    text: str | None = None
    llm_output: Any = None
    clean: dict | None = None
    domain: dict = field(default_factory=dict)
    email_row: EmailMessage | None = None
    attachments: list[Attachment] = field(default_factory=list)
    record_id: int | None = None
    needs_review: bool = False


@dataclass
class RunResult:
    status: str  # processed | skipped_duplicate | ignored_no_attachment | failed
    workflow: str
    message_id: str
    record_id: int | None = None
    needs_review: bool = False
    error: str | None = None


async def process_email(workflow: Workflow, inbound: InboundEmail) -> RunResult:
    run_id = uuid.uuid4().hex[:12]
    bind_run(run_id, workflow=workflow.key, message_id=inbound.message_id)
    ctx = PipelineContext(run_id=run_id, workflow=workflow, inbound=inbound)
    log.info("pipeline.start", subject=inbound.subject, sender=inbound.sender_email)
    try:
        async with session_scope() as session:
            emails = EmailRepo(session)
            if await emails.get_by(message_id=inbound.message_id):
                log.info("pipeline.skip_duplicate")
                return RunResult("skipped_duplicate", workflow.key, inbound.message_id)

            result = await _run_stages(ctx, session)
        return result
    except Exception as exc:  # noqa: BLE001 - dead-letter, never crash the batch
        await _dead_letter(workflow, inbound, exc)
        log.error("pipeline.failed", error=str(exc), stage=getattr(exc, "stage", "unknown"))
        return RunResult("failed", workflow.key, inbound.message_id, error=str(exc))
    finally:
        clear_run()


async def _run_stages(ctx: PipelineContext, session: AsyncSession) -> RunResult:
    workflow = ctx.workflow

    # 1. INGEST -------------------------------------------------------
    email_row = EmailMessage(
        message_id=ctx.inbound.message_id,
        workflow=workflow.key,
        sender_email=ctx.inbound.sender_email,
        sender_name=ctx.inbound.sender_name,
        subject=ctx.inbound.subject,
        body_text=ctx.inbound.body_text,
        received_at=ctx.inbound.received_at,
        status="processing",
    )
    session.add(email_row)
    await session.flush()
    ctx.email_row = email_row

    relevant = (
        [] if workflow.uses_body_as_content
        else ctx.inbound.attachments_for(workflow.accepted_mimes)
    )
    if not workflow.uses_body_as_content and not relevant:
        email_row.status = "ignored"
        log.info("pipeline.ignored_no_attachment")
        return RunResult("ignored_no_attachment", workflow.key, ctx.inbound.message_id)

    store = get_object_store()
    text_parts: list[str] = []
    for att in relevant:
        storage_path = store.put(
            f"{workflow.key}/{email_row.id}/{att.filename}", att.content, att.mime_type
        )
        extracted = ""
        try:
            extracted = extract_text(att).text
        except AnthrasyncError as exc:
            log.warning("pipeline.extract_failed", file=att.filename, error=str(exc))
        row = Attachment(
            email_id=email_row.id,
            filename=att.filename,
            mime_type=att.mime_type,
            byte_size=att.size,
            sha256=att.sha256,
            storage_path=storage_path,
            extracted_text=extracted,
        )
        session.add(row)
        ctx.attachments.append(row)
        if extracted:
            text_parts.append(extracted)
    await session.flush()

    ctx.text = ctx.inbound.body_text if workflow.uses_body_as_content else "\n\n".join(text_parts)

    # 2-3. ANALYZE (LLM structured extraction) ------------------------
    llm = get_llm_client()
    ctx.llm_output = llm.generate_structured(
        prompt=workflow.build_prompt(ctx),
        schema=workflow.extraction_schema,
        model=workflow.llm_model(),
        files=workflow.llm_files(ctx),
        cache_key=workflow.cache_key(ctx),
    )
    log.info("pipeline.analyzed")

    # 4. VALIDATE / CLEAN --------------------------------------------
    ctx.clean = workflow.clean(ctx)

    # 5. DOMAIN STEP (per task) --------------------------------------
    await workflow.domain_step(ctx, session)

    # needs_review is computed after the domain step so it can depend on it
    # (e.g. PO-match outcome), not just the raw extraction confidence.
    ctx.needs_review = workflow.needs_review(ctx)

    # 6. PERSIST ------------------------------------------------------
    ctx.record_id = await workflow.persist(ctx, session)
    email_row.status = "processed"
    await record_action(
        session,
        entity_type=workflow.entity_type,
        entity_id=ctx.record_id,
        workflow=workflow.key,
        action="created",
        to_status=workflow.initial_status(ctx),
        correlation_id=ctx.run_id,
        changes={"needs_review": ctx.needs_review},
    )

    # 7. POST-PERSIST (per task side effects) -------------------------
    await workflow.post_persist(ctx, session)

    log.info("pipeline.done", record_id=ctx.record_id, needs_review=ctx.needs_review)
    return RunResult(
        "processed", workflow.key, ctx.inbound.message_id,
        record_id=ctx.record_id, needs_review=ctx.needs_review,
    )


async def _dead_letter(workflow: Workflow, inbound: InboundEmail, exc: Exception) -> None:
    """Record an unrecoverable failure in its own transaction."""
    try:
        async with session_scope() as session:
            await ProcessingErrorRepo(session).add(
                ProcessingErrorRepo.model(
                    workflow=workflow.key,
                    stage=getattr(exc, "stage", "unknown"),
                    error_class=type(exc).__name__,
                    error_detail=str(exc),
                    payload_snapshot={
                        "message_id": inbound.message_id,
                        "subject": inbound.subject,
                        "sender_email": inbound.sender_email,
                    },
                    status="open",
                )
            )
    except Exception as inner:  # noqa: BLE001
        log.error("pipeline.dead_letter_failed", error=str(inner))
