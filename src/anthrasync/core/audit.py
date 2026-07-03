"""Append-only audit trail. Every system step and human action records here."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from anthrasync.core.persistence.models import AuditLog


async def record_action(
    session: AsyncSession,
    *,
    entity_type: str,
    entity_id: int | None,
    action: str,
    workflow: str = "",
    actor: str = "system",
    from_status: str | None = None,
    to_status: str | None = None,
    changes: dict | None = None,
    comment: str | None = None,
    correlation_id: str | None = None,
) -> AuditLog:
    entry = AuditLog(
        entity_type=entity_type,
        entity_id=entity_id,
        workflow=workflow,
        action=action,
        actor=actor,
        from_status=from_status,
        to_status=to_status,
        changes=changes,
        comment=comment,
        correlation_id=correlation_id,
    )
    session.add(entry)
    await session.flush()
    return entry
