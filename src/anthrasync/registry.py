"""Workflow registry.

Discovers the four workflow plugins, exposes the enabled subset, and imports
their ORM models so ``Base.metadata`` is complete for schema creation. Missing
plugins (e.g. during incremental development) are skipped, not fatal.
"""

from __future__ import annotations

import importlib

from anthrasync.config import settings
from anthrasync.core.logging import get_logger
from anthrasync.workflows.base import Workflow

log = get_logger(__name__)

# All known workflows, in canonical order.
_WORKFLOW_MODULES: dict[str, str] = {
    "invoice": "anthrasync.workflows.invoice",
    "po_match": "anthrasync.workflows.po_match",
    "ticket": "anthrasync.workflows.ticket",
    "resume": "anthrasync.workflows.resume",
}


def _load(key: str) -> Workflow | None:
    module_path = _WORKFLOW_MODULES.get(key)
    if not module_path:
        return None
    try:
        module = importlib.import_module(module_path)
    except ImportError as exc:
        log.debug("registry.workflow_unavailable", key=key, error=str(exc))
        return None
    wf = getattr(module, "WORKFLOW", None)
    if wf is None:
        log.warning("registry.no_workflow_instance", key=key)
    return wf


def get_registry() -> dict[str, Workflow]:
    """Return ``{key: Workflow}`` for the enabled, importable workflows."""
    registry: dict[str, Workflow] = {}
    for key in settings.enabled_workflow_keys:
        wf = _load(key)
        if wf is not None:
            registry[key] = wf
    return registry


def get_workflow(key: str) -> Workflow:
    wf = _load(key)
    if wf is None:
        raise KeyError(f"Unknown or unavailable workflow: {key!r}")
    return wf


def import_all_workflow_models() -> None:
    """Import every workflow package so its models register on ``Base.metadata``."""
    for key, module_path in _WORKFLOW_MODULES.items():
        try:
            importlib.import_module(f"{module_path}.models")
        except ImportError as exc:
            log.debug("registry.models_unavailable", key=key, error=str(exc))
