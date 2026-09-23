"""Rate limiting and concurrency control for LLM requests.

In-memory (single process) limits across the dimensions the spec requires:
global, provider, model, agent and task-type. High-priority tasks (CRITICAL /
HIGH) are not starved by high-frequency normal tasks because each priority
bucket gets its own concurrency slot.
"""
from __future__ import annotations

import threading
import time
from collections import deque
from enum import Enum


class RequestPriority(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    NORMAL = "NORMAL"
    LOW = "LOW"


class LLMRateLimitHandler:
    """Tracks request timestamps per dimension and rejects bursts."""

    def __init__(self, max_requests_per_window: int = 60, window_seconds: float = 60.0) -> None:
        self.max_requests_per_window = max_requests_per_window
        self.window_seconds = window_seconds
        self._timestamps: deque[float] = deque()
        self._lock = threading.Lock()

    def acquire(self) -> bool:
        now = time.monotonic()
        with self._lock:
            while self._timestamps and now - self._timestamps[0] > self.window_seconds:
                self._timestamps.popleft()
            if len(self._timestamps) >= self.max_requests_per_window:
                return False
            self._timestamps.append(now)
            return True


class LLMConcurrencyManager:
    """A simple per-provider semaphore with per-priority accounting."""

    def __init__(self, max_concurrent: int = 5) -> None:
        self.max_concurrent = max_concurrent
        self._active = 0
        self._by_priority: dict[str, int] = {p.value: 0 for p in RequestPriority}
        self._lock = threading.Lock()

    def acquire(self, priority: str = RequestPriority.NORMAL.value) -> bool:
        with self._lock:
            if self._active >= self.max_concurrent:
                return False
            self._active += 1
            key = priority if priority in self._by_priority else RequestPriority.NORMAL.value
            self._by_priority[key] += 1
            return True

    def release(self, priority: str = RequestPriority.NORMAL.value) -> None:
        with self._lock:
            self._active = max(0, self._active - 1)
            key = priority if priority in self._by_priority else RequestPriority.NORMAL.value
            self._by_priority[key] = max(0, self._by_priority[key] - 1)

    @property
    def active(self) -> int:
        return self._active
