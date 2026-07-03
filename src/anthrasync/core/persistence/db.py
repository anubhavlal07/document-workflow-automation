"""Async SQLAlchemy engine, session factory, and declarative base.

For the demo, ``init_models`` creates the schema directly (enables pgvector,
runs ``create_all``, installs the ``match_kb`` RPC). The canonical DDL is also
exported to ``db/schema.sql`` for the "database schema" deliverable.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, func, text
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from anthrasync.config import settings
from anthrasync.core.logging import get_logger

log = get_logger(__name__)


class Base(DeclarativeBase):
    pass


class PkMixin:
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


_engine = None
_sessionmaker: async_sessionmaker[AsyncSession] | None = None


def get_engine():
    global _engine
    if _engine is None:
        _engine = create_async_engine(settings.database_url, pool_pre_ping=True, future=True)
    return _engine


def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    global _sessionmaker
    if _sessionmaker is None:
        _sessionmaker = async_sessionmaker(get_engine(), expire_on_commit=False)
    return _sessionmaker


def reset_engine() -> None:
    """Drop the cached engine/sessionmaker so a fresh one is created in the current
    event loop. Used by tests that run in their own loop (asyncpg is loop-bound)."""
    global _engine, _sessionmaker
    _engine = None
    _sessionmaker = None


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency: yields a session, commits on success, rolls back on error."""
    async with session_scope() as session:
        yield session


@asynccontextmanager
async def session_scope() -> AsyncIterator[AsyncSession]:
    session = get_sessionmaker()()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()


async def init_models() -> None:
    """Create the pgvector extension, all tables, and the match_kb RPC."""
    # Import all model modules so they register on Base.metadata.
    import anthrasync.core.persistence.models  # noqa: F401
    from anthrasync.registry import import_all_workflow_models

    import_all_workflow_models()

    engine = get_engine()
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)
        # The RAG similarity RPC only makes sense once the ticket workflow's
        # knowledge_base table exists (added in its phase).
        if "knowledge_base" in Base.metadata.tables:
            await conn.execute(text(_MATCH_KB_SQL))
    log.info("db.init_models.done")


async def drop_models() -> None:
    """Drop all known tables (dev convenience)."""
    import anthrasync.core.persistence.models  # noqa: F401
    from anthrasync.registry import import_all_workflow_models

    import_all_workflow_models()
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    log.info("db.drop_models.done")


_MATCH_KB_SQL = """
CREATE OR REPLACE FUNCTION match_kb(query_embedding vector, match_count int DEFAULT 5)
RETURNS TABLE (id bigint, title text, content text, similarity float)
LANGUAGE sql STABLE AS $$
  SELECT id, title, content, 1 - (embedding <=> query_embedding) AS similarity
  FROM knowledge_base
  ORDER BY embedding <=> query_embedding
  LIMIT match_count;
$$;
"""
