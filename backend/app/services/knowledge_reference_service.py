"""Knowledge reference — citation snapshots for case audit.

Stores only the minimum audit-safe snapshot (quoted fragment, external ids,
title, scope, version, source and content hash), never the full knowledge body.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.integrations.weknora.mapper import content_hash
from app.integrations.weknora.models import KnowledgeHit
from app.models.knowledge_reference import KnowledgeReference
from app.repositories.knowledge_reference import (
    KnowledgeReferenceRepository,
    SQLAlchemyKnowledgeReferenceRepository,
)
from app.services.errors import NotFoundError


class KnowledgeReferenceService:
    def __init__(self, repository: KnowledgeReferenceRepository | None = None) -> None:
        self._repo = repository or SQLAlchemyKnowledgeReferenceRepository()

    def snapshot(
        self,
        db: Session,
        *,
        case_id: int | None,
        agent_id: int | None,
        query_id: int,
        hit: KnowledgeHit,
    ) -> KnowledgeReference:
        """Persist one citation snapshot, de-duplicating identical references."""
        digest = hit.content_hash or content_hash(hit.quoted_text)
        existing = self._repo.find_duplicate(
            db,
            query_id=query_id,
            external_knowledge_id=hit.external_knowledge_id,
            knowledge_version=hit.version,
            content_hash=digest,
        )
        if existing is not None:
            return existing

        ref = KnowledgeReference(
            case_id=case_id,
            agent_id=agent_id,
            query_id=query_id,
            external_knowledge_id=hit.external_knowledge_id,
            external_knowledge_base_id=hit.external_knowledge_base_id,
            title=hit.title,
            scope_code=hit.scope_code,
            knowledge_version=hit.version,
            knowledge_status=hit.status,
            source_url=hit.source_url,
            source_type=hit.source_type,
            quoted_text=hit.quoted_text,
            relevance_score=hit.relevance_score,
            content_hash=digest,
            retrieved_at=datetime.now(timezone.utc),
        )
        return self._repo.create(db, ref)

    def get(self, db: Session, ref_id: int) -> KnowledgeReference:
        ref = self._repo.get(db, ref_id)
        if ref is None:
            raise NotFoundError("KnowledgeReference", ref_id)
        return ref

    def list_by_case(self, db: Session, case_id: int) -> list[KnowledgeReference]:
        return self._repo.list_by_case(db, case_id)
