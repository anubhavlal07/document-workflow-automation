"""Serialize ORM records to plain JSON-safe dicts (columns + loaded relations)."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import inspect as sa_inspect
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload


def _jsonable(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return value


def orm_to_dict(record: Any, *, include_relationships: bool = False) -> dict:
    mapper = sa_inspect(record).mapper
    out: dict[str, Any] = {c.key: _jsonable(getattr(record, c.key)) for c in mapper.column_attrs}
    if include_relationships:
        loaded = sa_inspect(record).dict
        for rel in mapper.relationships:
            if rel.key not in loaded:
                continue
            value = getattr(record, rel.key)
            if isinstance(value, list):
                out[rel.key] = [orm_to_dict(v) for v in value]
            elif value is not None:
                out[rel.key] = orm_to_dict(value)
    return out


async def load_detail(session: AsyncSession, model: type, record_id: int) -> Any | None:
    """Fetch one record with all its relationships eagerly loaded."""
    stmt = select(model).where(model.id == record_id)
    for rel in sa_inspect(model).relationships:
        stmt = stmt.options(selectinload(getattr(model, rel.key)))
    return (await session.execute(stmt)).scalar_one_or_none()
