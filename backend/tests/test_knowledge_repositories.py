"""Repository tests for the Phase 4 knowledge persistence layer."""
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.enums import (
    KnowledgeOperationType,
    KnowledgePublicationStatus,
    KnowledgeQueryStatus,
    KnowledgeStatus,
)
from app.models.knowledge_access_scope import KnowledgeAccessScope
from app.models.knowledge_publication import KnowledgePublication
from app.models.knowledge_query import KnowledgeQuery
from app.models.knowledge_reference import KnowledgeReference
from app.repositories.knowledge_publication import SQLAlchemyKnowledgePublicationRepository
from app.repositories.knowledge_query import SQLAlchemyKnowledgeQueryRepository
from app.repositories.knowledge_reference import SQLAlchemyKnowledgeReferenceRepository
from app.repositories.knowledge_scope import SQLAlchemyKnowledgeScopeRepository


def test_reference_create_get_and_dedup(db_engine):
    repo = SQLAlchemyKnowledgeReferenceRepository()
    with Session(db_engine) as db:
        ref = repo.create(
            db,
            KnowledgeReference(
                case_id=None, agent_id=None, query_id=None,
                external_knowledge_id="KN-1", title="T", scope_code="CUCO-SOP",
                knowledge_version="v1", knowledge_status=KnowledgeStatus.APPROVED,
                quoted_text="body", relevance_score=0.9, content_hash="abc123",
                retrieved_at=datetime.now(timezone.utc),
            ),
        )
        db.commit()
        assert repo.get(db, ref.id) is not None
        dup = repo.find_duplicate(
            db, query_id=None, external_knowledge_id="KN-1",
            knowledge_version="v1", content_hash="abc123",
        )
        assert dup is not None


def test_query_repo_assigns_number(db_engine):
    repo = SQLAlchemyKnowledgeQueryRepository()
    with Session(db_engine) as db:
        q = repo.create(
            db,
            KnowledgeQuery(
                search_text="return policy", status=KnowledgeQueryStatus.SUCCESS,
                result_count=0,
            ),
        )
        db.commit()
        assert q.query_number.startswith("KQ-")
        items, total = repo.list(db, skip=0, limit=50, case_id=None, agent_id=None, status=None)
        assert total == 1


def test_scope_repo_upsert(db_engine):
    repo = SQLAlchemyKnowledgeScopeRepository()
    with Session(db_engine) as db:
        repo.upsert(
            db,
            KnowledgeAccessScope(
                agent_id=1, scope_code="CUCO-RETURNS",
                can_search=True, can_view_source=True,
                can_propose_change=False, can_publish=False,
            ),
        )
        db.commit()
        scopes = repo.list_by_agent(db, 1)
        assert len(scopes) == 1
        assert scopes[0].can_search is True
        # upsert again updates in place rather than duplicating
        repo.upsert(
            db,
            KnowledgeAccessScope(
                agent_id=1, scope_code="CUCO-RETURNS",
                can_search=False, can_view_source=False,
                can_propose_change=False, can_publish=False,
            ),
        )
        db.commit()
        scopes = repo.list_by_agent(db, 1)
        assert len(scopes) == 1
        assert scopes[0].can_search is False


def test_publication_repo_number_and_successful(db_engine):
    repo = SQLAlchemyKnowledgePublicationRepository()
    with Session(db_engine) as db:
        pub = repo.create(
            db,
            KnowledgePublication(
                target_scope_code="CUCO-LESSONS",
                operation_type=KnowledgeOperationType.PUBLISH,
                payload_hash="hash-1",
                status=KnowledgePublicationStatus.PUBLISHED,
                requested_at=datetime.now(timezone.utc),
            ),
        )
        db.commit()
        assert pub.publication_number.startswith("PUB-")
        found = repo.find_successful(db, approval_id=None, payload_hash="hash-1")
        assert found is not None
