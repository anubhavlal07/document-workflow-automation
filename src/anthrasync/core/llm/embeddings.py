"""Deterministic local embedder for offline mode.

A hashing bag-of-words vectorizer (signed, L2-normalized). It is not semantically
deep, but it gives stable, non-trivial lexical similarity so RAG (Task 4) and
resume↔JD matching (Task 3) are demonstrable offline with no API key. Live mode
uses real Gemini embeddings instead.
"""

from __future__ import annotations

import hashlib
import math
import re

_TOKEN = re.compile(r"[a-z0-9]+")


def local_embed(text: str, dim: int) -> list[float]:
    vec = [0.0] * dim
    for tok in _TOKEN.findall(text.lower()):
        digest = hashlib.md5(tok.encode()).digest()
        idx = int.from_bytes(digest[:4], "big") % dim
        sign = 1.0 if digest[4] & 1 else -1.0
        vec[idx] += sign
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def normalize(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]
