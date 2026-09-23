"""Retry policy — finite retries for transient errors ONLY.

Governance, schema, injection and PII failures are NEVER retried: retrying a
governance violation would be retrying a forbidden action.
"""
from __future__ import annotations

import time
from typing import Type

from app.integrations.llm.exceptions import (
    LLMTimeout,
    ProviderUnavailable,
    RateLimitExceeded,
)

# Only these transient errors are eligible for retry.
_RETRYABLE: tuple[Type[Exception], ...] = (
    ProviderUnavailable,
    RateLimitExceeded,
    LLMTimeout,
)


class RetryPolicy:
    def __init__(self, max_retries: int = 2, backoff_seconds: float = 0.5) -> None:
        self.max_retries = max_retries
        self.backoff_seconds = backoff_seconds

    def is_retryable(self, error: Exception) -> bool:
        return isinstance(error, _RETRYABLE)

    def should_retry(self, error: Exception, attempt: int) -> bool:
        return attempt < self.max_retries and self.is_retryable(error)

    def backoff(self, attempt: int) -> None:
        time.sleep(self.backoff_seconds * (attempt + 1))
