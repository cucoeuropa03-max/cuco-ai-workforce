"""Evidence persistence — interface + SQLAlchemy implementation."""
from __future__ import annotations

from abc import ABC, abstractmethod

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.evidence import Evidence


class EvidenceRepository(ABC):
    @abstractmethod
    def create(self, db: Session, evidence: Evidence) -> Evidence: ...

    @abstractmethod
    def get(self, db: Session, evidence_id: int) -> Evidence | None: ...

    @abstractmethod
    def list_by_case(self, db: Session, case_id: int) -> list[Evidence]: ...

    @abstractmethod
    def get_by_name(self, db: Session, case_id: int, name: str) -> Evidence | None: ...

    @abstractmethod
    def update(self, db: Session, evidence: Evidence) -> Evidence: ...


class SQLAlchemyEvidenceRepository(EvidenceRepository):
    def create(self, db: Session, evidence: Evidence) -> Evidence:
        db.add(evidence)
        db.flush()
        return evidence

    def get(self, db: Session, evidence_id: int) -> Evidence | None:
        return db.scalar(
            select(Evidence).where(
                Evidence.id == evidence_id, Evidence.deleted_at.is_(None)
            )
        )

    def list_by_case(self, db: Session, case_id: int) -> list[Evidence]:
        stmt = (
            select(Evidence)
            .where(Evidence.case_id == case_id, Evidence.deleted_at.is_(None))
            .order_by(Evidence.id)
        )
        return list(db.scalars(stmt))

    def get_by_name(self, db: Session, case_id: int, name: str) -> Evidence | None:
        return db.scalar(
            select(Evidence).where(
                Evidence.case_id == case_id,
                Evidence.name == name,
                Evidence.deleted_at.is_(None),
            )
        )

    def update(self, db: Session, evidence: Evidence) -> Evidence:
        db.add(evidence)
        db.flush()
        return evidence
