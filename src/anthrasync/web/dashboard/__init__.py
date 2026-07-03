"""HTMX/Jinja review dashboard shared by all workflows."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import Boolean, func, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncSession

from anthrasync.api.serialization import load_detail, orm_to_dict
from anthrasync.config import settings
from anthrasync.core.errors import TransitionError
from anthrasync.core.persistence.db import get_session
from anthrasync.core.persistence.models import AuditLog
from anthrasync.registry import get_registry, get_workflow

dashboard_router = APIRouter(prefix="/dashboard", tags=["dashboard"])

_templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))


def _badge(status) -> str:
    s = str(status or "").lower()
    table = {
        "fully approved": "b-approved", "ready for payment": "b-ready",
        "rejected": "b-rejected", "draft": "b-draft", "open": "b-open",
        "new": "b-new", "resolved": "b-resolved", "closed": "b-closed",
        "shortlisted": "b-shortlisted", "interview scheduled": "b-approved",
        "in progress": "b-progress", "procurement review": "b-review",
        "manual review": "b-review", "waiting for customer": "b-progress",
    }
    return table.get(s, "b-draft")


_templates.env.globals["badge"] = _badge


def _resolve(key: str):
    if key not in get_registry():
        raise HTTPException(404, f"Workflow '{key}' not found")
    return get_workflow(key)


@dashboard_router.get("", response_class=HTMLResponse)
async def index(request: Request, session: AsyncSession = Depends(get_session)):
    registry = get_registry()
    counts = {}
    for key, wf in registry.items():
        counts[key] = await session.scalar(
            select(func.count()).select_from(wf.repository_cls.model)
        )
    return _templates.TemplateResponse(
        request, "index.html", {"workflows": registry, "counts": counts, "mode": settings.app_mode}
    )


@dashboard_router.get("/{key}", response_class=HTMLResponse)
async def list_view(key: str, request: Request, session: AsyncSession = Depends(get_session)):
    wf = _resolve(key)
    records = await wf.get_repository(session).list(limit=200)
    rows = [orm_to_dict(r) for r in records]
    columns = list(wf.list_columns) or (list(rows[0].keys()) if rows else ["id"])
    return _templates.TemplateResponse(
        request, "list.html",
        {"wf": wf, "key": key, "rows": rows, "columns": columns,
         "status_attr": wf.status_attr, "mode": settings.app_mode},
    )


@dashboard_router.get("/{key}/{record_id}", response_class=HTMLResponse)
async def detail_view(
    key: str, record_id: int, request: Request, session: AsyncSession = Depends(get_session)
):
    wf = _resolve(key)
    record = await load_detail(session, wf.repository_cls.model, record_id)
    if record is None:
        raise HTTPException(404, "record not found")
    audit = (
        await session.execute(
            select(AuditLog)
            .where(AuditLog.entity_type == wf.entity_type, AuditLog.entity_id == record_id)
            .order_by(AuditLog.id.asc())
        )
    ).scalars().all()
    return _templates.TemplateResponse(
        request, "detail.html",
        {
            "wf": wf, "key": key,
            "record": orm_to_dict(record, include_relationships=True),
            "audit": [orm_to_dict(a) for a in audit],
            "available_actions": wf.status_machine.actions_from(getattr(record, wf.status_attr)),
            "status_attr": wf.status_attr, "mode": settings.app_mode,
        },
    )


@dashboard_router.post("/{key}/{record_id}/review")
async def review_submit(
    key: str, record_id: int, request: Request,
    action: str = Form("save"), actor: str = Form("dashboard-user"),
    comment: str = Form(""), session: AsyncSession = Depends(get_session),
):
    wf = _resolve(key)
    model = wf.repository_cls.model
    form = await request.form()
    edits = {}
    for field in wf.editable_fields:
        raw = form.get(f"edit__{field}")
        if raw is None:
            continue
        edits[field] = _coerce(model, field, raw)
    try:
        await wf.review(
            session, record_id=record_id, action=action,
            edits=edits, actor=actor, comment=comment or None,
        )
    except TransitionError as exc:
        raise HTTPException(409, str(exc)) from exc
    return RedirectResponse(f"/dashboard/{key}/{record_id}", status_code=303)


def _coerce(model, field: str, raw: str):
    col = model.__table__.columns.get(field)
    if col is not None and isinstance(col.type, Boolean):
        return raw.strip().lower() in ("true", "1", "yes", "on")
    if col is not None and isinstance(col.type, JSONB):
        return [x.strip() for x in raw.split(",") if x.strip()]
    return raw.strip() or None
