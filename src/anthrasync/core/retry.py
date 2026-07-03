"""Retry policy for transient external failures (LLM / network / DB).

Only transient errors are retried; validation and 4xx-style errors propagate
immediately so they can be dead-lettered rather than retried in vain.
"""

from __future__ import annotations

from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential_jitter,
)

from anthrasync.core.logging import get_logger

log = get_logger(__name__)


class TransientError(Exception):
    """Wrap a retriable failure (429/5xx/timeout)."""


def transient_retry(max_attempts: int = 4):
    """Decorator: exponential backoff with jitter on :class:`TransientError`."""

    return retry(
        stop=stop_after_attempt(max_attempts),
        wait=wait_exponential_jitter(initial=1, max=30),
        retry=retry_if_exception_type((TransientError, TimeoutError, ConnectionError)),
        reraise=True,
    )
