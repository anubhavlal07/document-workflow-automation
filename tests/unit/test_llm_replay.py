"""Unit tests for the Gemini replay client, cache, and local embedder."""

from __future__ import annotations

import math

import pytest
from pydantic import BaseModel

from anthrasync.core.errors import LlmError
from anthrasync.core.llm.cache import slugify
from anthrasync.core.llm.embeddings import local_embed, normalize
from anthrasync.core.llm.gemini_client import GeminiClient, _strip_fences


class _Schema(BaseModel):
    name: str
    score: int


def test_replay_returns_validated_object(tmp_path):
    (tmp_path / "demo_case.json").write_text('{"name": "Ada", "score": 42}')
    client = GeminiClient()
    client.cache.fixtures_dir = tmp_path
    out = client.generate_structured(
        prompt="ignored", schema=_Schema, model="m", cache_key="demo__case"
    )
    assert isinstance(out, _Schema)
    assert out.name == "Ada" and out.score == 42


def test_replay_missing_fixture_raises(tmp_path):
    client = GeminiClient()
    client.cache.fixtures_dir = tmp_path
    client.cache.cache_dir = tmp_path
    with pytest.raises(LlmError):
        client.generate_structured(prompt="x", schema=_Schema, model="m", cache_key="nope")


def test_replay_requires_cache_key():
    with pytest.raises(LlmError):
        GeminiClient().generate_structured(prompt="x", schema=_Schema, model="m")


def test_slugify_collapses_separators():
    assert slugify("invoice__acme_001") == "invoice_acme_001"
    assert slugify("PO Match #2") == "po_match_2"


def test_strip_fences():
    assert _strip_fences('```json\n{"a":1}\n```') == '{"a":1}'
    assert _strip_fences('{"a":1}') == '{"a":1}'


def test_local_embed_is_deterministic_and_normalized():
    a = local_embed("hello world", 128)
    b = local_embed("hello world", 128)
    assert a == b
    assert math.isclose(sum(x * x for x in a), 1.0, rel_tol=1e-6)


def test_local_embed_similarity_ranking():
    dim = 256
    q = local_embed("password reset locked out account", dim)
    related = local_embed("resetting your password and account access", dim)
    unrelated = local_embed("api rate limits and 429 errors", dim)

    def dot(x, y):
        return sum(i * j for i, j in zip(x, y, strict=True))

    assert dot(q, related) > dot(q, unrelated)


def test_normalize_unit_length():
    v = normalize([3.0, 4.0])
    assert math.isclose(math.sqrt(sum(x * x for x in v)), 1.0, rel_tol=1e-9)
