"""Generic async repository providing typed CRUD over a single model."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Generic, TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from anthrasync.core.persistence.db import Base

M = TypeVar("M", bound=Base)


class Repository(Generic[M]):
    model: type[M]

    def __init__(self, session: AsyncSession):
        self.session = session

    async def add(self, obj: M) -> M:
        self.session.add(obj)
        await self.session.flush()
        return obj

    async def get(self, obj_id: int) -> M | None:
        return await self.session.get(self.model, obj_id)

    async def get_by(self, **filters: Any) -> M | None:
        stmt = select(self.model).filter_by(**filters).limit(1)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def list(
        self, *, order_desc: bool = True, limit: int = 200, **filters: Any
    ) -> Sequence[M]:
        stmt = select(self.model).filter_by(**filters)
        if hasattr(self.model, "id"):
            stmt = stmt.order_by(self.model.id.desc() if order_desc else self.model.id.asc())
        stmt = stmt.limit(limit)
        return (await self.session.execute(stmt)).scalars().all()

    async def update(self, obj: M, changes: dict[str, Any]) -> M:
        for key, value in changes.items():
            if hasattr(obj, key):
                setattr(obj, key, value)
        await self.session.flush()
        return obj
