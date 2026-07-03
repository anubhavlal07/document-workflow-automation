"""System endpoints: dead-letter inspection + retry."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from anthrasync.api.serialization import orm_to_dict
from anthrasync.core.persistence.db import get_session
from anthrasync.core.persistence.models import ProcessingError

router = APIRouter(tags=["system"])


@router.get("/errors")
async def list_errors(
    status: str = "open", session: AsyncSession = Depends(get_session)
) -> list[dict]:
    rows = (
        await session.execute(
            select(ProcessingError)
            .where(ProcessingError.status == status)
            .order_by(ProcessingError.id.desc())
        )
    ).scalars().all()
    return [orm_to_dict(r) for r in rows]


@router.post("/errors/{error_id}/resolve")
async def resolve_error(
    error_id: int, session: AsyncSession = Depends(get_session)
) -> dict:
    err = await session.get(ProcessingError, error_id)
    if err is None:
        raise HTTPException(404, "error not found")
    err.status = "resolved"
    await session.flush()
    return orm_to_dict(err)
