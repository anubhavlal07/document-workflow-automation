"""Generic per-workflow REST endpoints."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from anthrasync.api.serialization import load_detail, orm_to_dict
from anthrasync.config import settings
from anthrasync.core.errors import TransitionError
from anthrasync.core.ingestion.factory import get_email_source
from anthrasync.core.persistence.db import get_session
from anthrasync.core.persistence.models import AuditLog
from anthrasync.core.pipeline import process_email
from anthrasync.registry import get_registry, get_workflow
from anthrasync.workflows.base import Workflow

router = APIRouter(prefix="/tasks", tags=["workflows"])


class ReviewRequest(BaseModel):
    action: str = "save"
    edits: dict[str, Any] = {}
    actor: str = "reviewer"
    comment: str | None = None


def _resolve(key: str) -> Workflow:
    if key not in get_registry():
        raise HTTPException(404, f"Workflow '{key}' not found or not enabled")
    return get_workflow(key)


@router.get("")
async def list_workflows() -> dict:
    return {
        key: {"label": wf.label, "statuses": sorted(wf.status_machine.statuses)}
        for key, wf in get_registry().items()
    }


@router.get("/{key}")
async def list_records(
    key: str, limit: int = 100, session: AsyncSession = Depends(get_session)
) -> list[dict]:
    wf = _resolve(key)
    records = await wf.get_repository(session).list(limit=limit)
    return [orm_to_dict(r) for r in records]


@router.get("/{key}/{record_id}")
async def get_record(
    key: str, record_id: int, session: AsyncSession = Depends(get_session)
) -> dict:
    wf = _resolve(key)
    record = await load_detail(session, wf.repository_cls.model, record_id)
    if record is None:
        raise HTTPException(404, f"{wf.entity_type} {record_id} not found")
    audit = (
        await session.execute(
            select(AuditLog)
            .where(AuditLog.entity_type == wf.entity_type, AuditLog.entity_id == record_id)
            .order_by(AuditLog.id.asc())
        )
    ).scalars().all()
    return {
        "record": orm_to_dict(record, include_relationships=True),
        "audit": [orm_to_dict(a) for a in audit],
        "available_actions": wf.status_machine.actions_from(getattr(record, wf.status_attr)),
    }


@router.post("/{key}/{record_id}/review")
async def review_record(
    key: str, record_id: int, body: ReviewRequest,
    session: AsyncSession = Depends(get_session),
) -> dict:
    wf = _resolve(key)
    try:
        record = await wf.review(
            session, record_id=record_id, action=body.action,
            edits=body.edits, actor=body.actor, comment=body.comment,
        )
    except TransitionError as exc:
        raise HTTPException(409, str(exc)) from exc
    return orm_to_dict(record)


@router.get("/{key}/{record_id}/{action}", response_class=HTMLResponse)
async def action_link(
    key: str, record_id: int, action: str, session: AsyncSession = Depends(get_session)
) -> str:
    """Convenience GET links used by approval/action emails (Approve / Reject)."""
    wf = _resolve(key)
    try:
        record = await wf.review(session, record_id=record_id, action=action, actor="email-link")
    except TransitionError as exc:
        raise HTTPException(409, str(exc)) from exc
    status = getattr(record, wf.status_attr)
    return (
        f"<html><body style='font-family:sans-serif;padding:40px'>"
        f"<h2>Done</h2><p>{wf.label} #{record_id}: <b>{action}</b> &rarr; "
        f"status is now <b>{status}</b>.</p></body></html>"
    )


@router.post("/{key}/sweep")
async def run_sweep(key: str, session: AsyncSession = Depends(get_session)) -> dict:
    wf = _resolve(key)
    count = await wf.run_scheduled(session)
    return {"workflow": key, "acted_on": count}


@router.post("/{key}/ingest")
async def ingest(key: str) -> dict:
    """Poll the configured source and process new messages (offline: samples/<key>/emails)."""
    wf = _resolve(key)
    offline_path = Path(settings.samples_dir) / key / "emails"
    results = [
        {"status": r.status, "record_id": r.record_id, "message_id": r.message_id}
        for email in get_email_source(offline_path).fetch()
        for r in [await process_email(wf, email)]
    ]
    return {"workflow": key, "processed": len(results), "results": results}
