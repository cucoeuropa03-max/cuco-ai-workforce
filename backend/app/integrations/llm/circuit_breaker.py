"""Per-provider circuit breaker (CLOSED / OPEN / HALF_OPEN).

Thresholds come from configuration — never hardcoded. When a provider's failure
count reaches the threshold the circuit opens and new requests are refused
(callers use an allowed fallback). Recovery is gated by a controlled health
check through HALF_OPEN.
"""
from __future__ import annotations

import time

from app.models.enums import LLMCircuitState


class CircuitBreaker:
    def __init__(
        self,
        *,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        half_open_max_requests: int = 1,
    ) -> None:
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.half_open_max_requests = half_open_max_requests
        self._state = LLMCircuitState.CLOSED
        self._failure_count = 0
        self._opened_at: float | None = None
        self._half_open_count = 0

    @property
    def state(self) -> LLMCircuitState:
        return self._state

    @property
    def failure_count(self) -> int:
        return self._failure_count

    def allow_request(self) -> bool:
        if self._state == LLMCircuitState.CLOSED:
            return True
        if self._state == LLMCircuitState.OPEN:
            if self._opened_at is not None and \
                    time.monotonic() - self._opened_at >= self.recovery_timeout:
                self._state = LLMCircuitState.HALF_OPEN
                self._half_open_count = 0
            else:
                return False
        # HALF_OPEN: allow a limited number of trial requests.
        if self._half_open_count < self.half_open_max_requests:
            self._half_open_count += 1
            return True
        return False

    def record_success(self) -> None:
        self._failure_count = 0
        self._opened_at = None
        self._half_open_count = 0
        self._state = LLMCircuitState.CLOSED

    def record_failure(self) -> None:
        self._failure_count += 1
        if self._state == LLMCircuitState.HALF_OPEN:
            self._open()
        elif self._failure_count >= self.failure_threshold:
            self._open()

    def _open(self) -> None:
        self._state = LLMCircuitState.OPEN
        self._opened_at = time.monotonic()
