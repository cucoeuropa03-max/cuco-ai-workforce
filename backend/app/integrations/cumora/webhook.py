"""Cumora webhook signature verification (HMAC-SHA256) + replay guard."""
from __future__ import annotations

import hashlib
import hmac

from app.integrations.cumora.exceptions import WebhookSignatureError


def verify_signature(body: bytes, signature: str, secret: str) -> bool:
    if not secret or not signature:
        return False
    expected = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def verify_timestamp(timestamp: int, now: int, max_age_seconds: int = 300) -> bool:
    return abs(now - timestamp) <= max_age_seconds
