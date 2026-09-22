"""KnowledgeReference persistence — interface + SQLAlchemy implementation."""
from __future__ import annotations

from abc import ABC, abstractmethod

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.knowledge_reference import KnowledgeReference


class KnowledgeReferenceRepository(ABC):
    @abstractmethod
    def create(self, db: Session, ref: KnowledgeReference) -> KnowledgeReference: ...

    @abstractmethod
    def get(self, db: Session, ref_id: int) -> KnowledgeReference | None: ...

    @abstractmethod
    def list_by_case(self, db: Session, case_id: int) -> list[KnowledgeReference]: ...

    @abstractmethod
    def list_by_query(self, db: Session, query_id: int) -> list[KnowledgeReference]: ...

    @abstractmethod
    def find_duplicate(
        self,
        db: Session,
        *,
        query_id: int,
        external_knowledge_id: str,
        knowledge_version: str | None,
        content_hash: str | None,
    ) -> KnowledgeReference | None: ...


class SQLAlchemyKnowledgeReferenceRepository(KnowledgeReferenceRepository):
    def create(self, db: Session, ref: KnowledgeReference) -> KnowledgeReference:
        db.add(ref)
        db.flush()
        return ref

    def get(self, db: Session, ref_id: int) -> KnowledgeReference | None:
        return db.scalar(
            select(KnowledgeReference).where(
                KnowledgeReference.id == ref_id,
                KnowledgeReference.deleted_at.is_(None),
            )
        )

    def list_by_case(self, db: Session, case_id: int) -> list[KnowledgeReference]:
        stmt = (
            select(KnowledgeReference)
            .where(
                KnowledgeReference.case_id == case_id,
                KnowledgeReference.deleted_at.is_(None),
            )
            .order_by(KnowledgeReference.retrieved_at.desc())
        )
        return list(db.scalars(stmt))

    def list_by_query(self, db: Session, query_id: int) -> list[KnowledgeReference]:
        stmt = select(KnowledgeReference).where(
            KnowledgeReference.query_id == query_id,
            KnowledgeReference.deleted_at.is_(None),
        )
        return list(db.scalars(stmt))

    def find_duplicate(
        self,
        db: Session,
        *,
        query_id: int,
        external_knowledge_id: str,
        knowledge_version: str | None,
        content_hash: str | None,
    ) -> KnowledgeReference | None:
        stmt = select(KnowledgeReference).where(
            KnowledgeReference.query_id == query_id,
            KnowledgeReference.external_knowledge_id == external_knowledge_id,
            KnowledgeReference.knowledge_version == knowledge_version,
            KnowledgeReference.content_hash == content_hash,
            KnowledgeReference.deleted_at.is_(None),
        )
        return db.scalar(stmt)
