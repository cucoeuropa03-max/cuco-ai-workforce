"""Structured JSON logging.

Every log line is a single JSON object with the fields required by the spec:
timestamp, request_id, user, action, entity, entity_id, status, message.
"""
import json
import logging
import sys
from contextvars import ContextVar
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from typing import Any

from app.core.config import LOGS_DIR, settings

# Context variables so each request can tag its logs with a request id / user.
request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)
user_var: ContextVar[str | None] = ContextVar("user", default=None)


class JsonFormatter(logging.Formatter):
    """Emit a single JSON object per log record."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "request_id": getattr(record, "request_id", None) or request_id_var.get(),
            "user": getattr(record, "user", None) or user_var.get(),
            "action": getattr(record, "action", None),
            "entity": getattr(record, "entity", None),
            "entity_id": getattr(record, "entity_id", None),
            "status": getattr(record, "status", None),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, default=str)


def setup_logging() -> None:
    """Configure the root logger once with JSON console + rotating file handlers."""
    root = logging.getLogger()
    if getattr(root, "_cuco_logging_configured", False):
        return

    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    root.setLevel(getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO))
    root.handlers.clear()

    formatter = JsonFormatter()

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)
    root.addHandler(console)

    file_handler = RotatingFileHandler(
        LOGS_DIR / "backend.jsonl",
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    root.addHandler(file_handler)

    root._cuco_logging_configured = True
