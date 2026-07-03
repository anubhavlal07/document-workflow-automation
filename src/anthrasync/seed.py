"""Reference-data seeding.

Each workflow package may expose ``async def seed_data(session)``; this collects
and runs them. Purchase orders (Task 2), job description (Task 3), and the
knowledge base (Task 4) are loaded this way.
"""

from __future__ import annotations

import importlib

from anthrasync.core.logging import get_logger
from anthrasync.core.persistence.db import session_scope
from anthrasync.registry import _WORKFLOW_MODULES

log = get_logger(__name__)


def _collect_seeders():
    seeders = []
    for key, module_path in _WORKFLOW_MODULES.items():
        try:
            module = importlib.import_module(f"{module_path}.seed")
        except ImportError:
            continue
        fn = getattr(module, "seed_data", None)
        if fn is not None:
            seeders.append((key, fn))
    return seeders


async def run_seed() -> None:
    seeders = _collect_seeders()
    if not seeders:
        log.info("seed.nothing_to_do")
        return
    async with session_scope() as session:
        for key, fn in seeders:
            await fn(session)
            log.info("seed.done", workflow=key)
