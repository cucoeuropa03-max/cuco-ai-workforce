"""Helpers for serializing ORM objects to JSON-safe dicts (for audit logs)."""
from datetime import datetime
from enum import Enum


def model_to_dict(obj) -> dict:
    """Return a JSON-safe dict of an ORM object's column values."""
    result: dict = {}
    for col in obj.__table__.columns:
        value = getattr(obj, col.name)
        if isinstance(value, Enum):
            value = value.value
        elif isinstance(value, datetime):
            value = value.isoformat()
        result[col.name] = value
    return result
