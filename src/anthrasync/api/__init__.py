"""Shared HTTP API used by every workflow (list / detail / review / sweep /
ingest / errors). Per-task routers stay thin because the record shape is generic."""

from fastapi import APIRouter

from anthrasync.api.system import router as system_router
from anthrasync.api.tasks import router as tasks_router

api_router = APIRouter()
api_router.include_router(tasks_router)
api_router.include_router(system_router)

__all__ = ["api_router"]
