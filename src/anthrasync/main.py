"""FastAPI application factory.

Mounts the shared API (health, ingest, review) plus each enabled workflow's
router and the review dashboard.
"""

from __future__ import annotations

from fastapi import FastAPI

from anthrasync import __version__
from anthrasync.config import settings
from anthrasync.core.logging import configure_logging, get_logger
from anthrasync.registry import get_registry

log = get_logger(__name__)


def create_app() -> FastAPI:
    configure_logging()
    app = FastAPI(
        title="Anthrasync AI Automation Platform",
        version=__version__,
        description="Invoice, PO-matching, resume-screening, and support-ticket workflows.",
    )

    @app.get("/health", tags=["system"])
    async def health() -> dict:
        return {
            "status": "ok",
            "version": __version__,
            "mode": settings.app_mode,
            "workflows": list(get_registry().keys()),
        }

    # Shared API routers (ingest, review, errors).
    try:
        from anthrasync.api import api_router

        app.include_router(api_router)
    except ImportError as exc:  # pragma: no cover
        log.debug("main.api_router_unavailable", error=str(exc))

    # Per-workflow routers.
    import importlib

    from anthrasync.registry import _WORKFLOW_MODULES

    for key in get_registry():
        try:
            module = importlib.import_module(f"{_WORKFLOW_MODULES[key]}.router")
        except ImportError:
            continue
        router = getattr(module, "router", None)
        if router is not None:
            app.include_router(router)
            log.info("main.mounted_workflow_router", workflow=key)

    # Review dashboard (HTMX).
    try:
        from anthrasync.web.dashboard import dashboard_router

        app.include_router(dashboard_router)
    except ImportError as exc:  # pragma: no cover
        log.debug("main.dashboard_unavailable", error=str(exc))

    return app


app = create_app()
