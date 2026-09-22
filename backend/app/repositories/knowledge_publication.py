"""KnowledgePublication persistence — interface + SQLAlchemy implementation."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.enums import KnowledgePublicationStatus
from app.models.knowledge_publication import KnowledgePublication


class KnowledgePublicationRepository(ABC):
    @abstractmethod
    def create(self, db: Session, pub: KnowledgePublication) -> KnowledgePublication: ...

    @abstractmethod
    def get(self, db: Session, pub_id: int) -> KnowledgePublication | None: ...

    @abstractmethod
    def get_by_approval(self, db: Session, approval_id: int) -> KnowledgePublication | None: ...

    @abstractmethod
    def find_successful(
        self, db: Session, *, approval_id: int, payload_hash: str
    ) -> KnowledgePublication | None: ...

    @abstractmethod
    def update(self, db: Session, pub: KnowledgePublication) -> KnowledgePublication: ...

    @abstractmethod
    def list(
        self, db: Session, *, skip: int, limit: int
    ) -> tuple[list[KnowledgePublication], int]: ...


class SQLAlchemyKnowledgePublicationRepository(KnowledgePublicationRepository):
    def create(self, db: Session, pub: KnowledgePublication) -> KnowledgePublication:
        pub.publication_number = f"TMP-{uuid4().hex[:8]}"
        db.add(pub)
        db.flush()
        pub.publication_number = f"PUB-{datetime.now(timezone.utc).year}-{pub.id:04d}"
        return pub

    def get(self, db: Session, pub_id: int) -> KnowledgePublication | None:
        return db.scalar(
            select(KnowledgePublication).where(
                KnowledgePublication.id == pub_id,
                KnowledgePublication.deleted_at.is_(None),
            )
        )

    def get_by_approval(self, db: Session, approval_id: int) -> KnowledgePublication | None:
        return db.scalar(
            select(KnowledgePublication)
            .where(
                KnowledgePublication.approval_id == approval_id,
                KnowledgePublication.deleted_at.is_(None),
            )
            .order_by(KnowledgePublication.id.desc())
            .limit(1)
        )

    def find_successful(
        self, db: Session, *, approval_id: int, payload_hash: str
    ) -> KnowledgePublication | None:
        return db.scalar(
            select(KnowledgePublication)
            .where(
                KnowledgePublication.approval_id == approval_id,
                KnowledgePublication.payload_hash == payload_hash,
                KnowledgePublication.status == KnowledgePublicationStatus.PUBLISHED,
                KnowledgePublication.deleted_at.is_(None),
            )
            .limit(1)
        )

    def update(self, db: Session, pub: KnowledgePublication) -> KnowledgePublication:
        db.add(pub)
        db.flush()
        return pub

    def list(
        self, db: Session, *, skip: int = 0, limit: int = 50
    ) -> tuple[list[KnowledgePublication], int]:
        conditions = [KnowledgePublication.deleted_at.is_(None)]
        total = (
            db.scalar(
                select(func.count()).select_from(KnowledgePublication).where(*conditions)
            )
            or 0
        )
        stmt = (
            select(KnowledgePublication)
            .where(*conditions)
            .order_by(KnowledgePublication.id.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(db.scalars(stmt)), total
