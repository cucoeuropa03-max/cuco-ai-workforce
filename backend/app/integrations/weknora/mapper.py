"""Mapping rules between raw WeKnora payloads and normalized models.

This is the single place where the "missing field → null/UNKNOWN" rule lives.
If a field is absent from the WeKnora response it is mapped to ``None`` or
``UNKNOWN`` — never invented. The status string is validated against the
``KnowledgeStatus`` enum and falls back to ``UNKNOWN`` on any mismatch.
"""
import hashlib
from typing import Any

from app.integrations.weknora.models import KnowledgeHit, KnowledgeStatus


def map_status(raw: Any) -> KnowledgeStatus:
    """Map an arbitrary WeKnora status token to a ``KnowledgeStatus``."""
    if raw is None:
        return KnowledgeStatus.UNKNOWN
    if isinstance(raw, KnowledgeStatus):
        return raw
    try:
        return KnowledgeStatus(str(raw).strip().upper())
    except ValueError:
        return KnowledgeStatus.UNKNOWN


def content_hash(text: str) -> str:
    """Stable SHA-256 hex digest of a knowledge fragment (used for snapshots
    and for approval payload integrity checks)."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def map_raw_hit(raw: dict[str, Any]) -> KnowledgeHit:
    """Normalize one raw WeKnora search result into a ``KnowledgeHit``."""
    tags = raw.get("tags") or []
    if isinstance(tags, str):
        tags = [tags]
    score = raw.get("relevance_score", raw.get("score", 0.0))
    try:
        score = float(score)
    except (TypeError, ValueError):
        score = 0.0

    return KnowledgeHit(
        external_knowledge_id=str(raw.get("knowledge_id") or raw.get("id") or ""),
        external_knowledge_base_id=str(
            raw.get("knowledge_base_id") or raw.get("kb_id") or ""
        ),
        external_workspace_id=raw.get("workspace_id"),
        title=str(raw.get("title") or raw.get("name") or ""),
        category=raw.get("category"),
        scope_code=raw.get("scope_code"),
        platform=raw.get("platform"),
        case_type=raw.get("case_type"),
        language=raw.get("language"),
        version=raw.get("version"),
        status=map_status(raw.get("status", raw.get("knowledge_status"))),
        effective_date=raw.get("effective_date"),
        expiry_date=raw.get("expiry_date"),
        owner=raw.get("owner"),
        approved_by=raw.get("approved_by"),
        source_url=raw.get("source_url"),
        source_type=raw.get("source_type"),
        tags=[str(t) for t in tags],
        content_hash=raw.get("content_hash"),
        last_synced_at=raw.get("last_synced_at"),
        quoted_text=str(
            raw.get("quoted_text") or raw.get("content") or raw.get("snippet") or ""
        ),
        relevance_score=score,
        conflicting=bool(raw.get("conflicting", False)),
    )
