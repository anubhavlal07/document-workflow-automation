"""Shared pytest fixtures."""

from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def _offline_env(monkeypatch):
    """Force offline/replay mode for tests regardless of the local .env."""
    monkeypatch.setenv("APP_MODE", "offline")
    monkeypatch.setenv("GEMINI_MODE", "replay")
    yield
