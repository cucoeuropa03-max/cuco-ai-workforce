"""Recommendation persistence — interface + SQLAlchemy implementation."""
from __future__ import annotations

from abc import ABC, abstractmethod

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.recommendation import Recommendation


class RecommendationRepository(ABC):
    @abstractmethod
    def create(self, db: Session, rec: Recommendation) -> Recommendation: ...

    @abstractmethod
    def get(self, db: Session, rec_id: int) -> Recommendation | None: ...

    @abstractmethod
    def list_by_case(self, db: Session, case_id: int) -> list[Recommendation]: ...

    @abstractmethod
    def get_latest_by_case(self, db: Session, case_id: int) -> Recommendation | None: ...

    @abstractmethod
    def update(self, db: Session, rec: Recommendation) -> Recommendation: ...


class SQLAlchemyRecommendationRepository(RecommendationRepository):
    def create(self, db: Session, rec: Recommendation) -> Recommendation:
        db.add(rec)
        db.flush()
        return rec

    def get(self, db: Session, rec_id: int) -> Recommendation | None:
        return db.scalar(
            select(Recommendation).where(
                Recommendation.id == rec_id, Recommendation.deleted_at.is_(None)
            )
        )

    def list_by_case(self, db: Session, case_id: int) -> list[Recommendation]:
        stmt = (
            select(Recommendation)
            .where(
                Recommendation.case_id == case_id,
                Recommendation.deleted_at.is_(None),
            )
            .order_by(Recommendation.id.desc())
        )
        return list(db.scalars(stmt))

    def get_latest_by_case(self, db: Session, case_id: int) -> Recommendation | None:
        stmt = (
            select(Recommendation)
            .where(
                Recommendation.case_id == case_id,
                Recommendation.deleted_at.is_(None),
            )
            .order_by(Recommendation.id.desc())
            .limit(1)
        )
        return db.scalar(stmt)

    def update(self, db: Session, rec: Recommendation) -> Recommendation:
        db.add(rec)
        db.flush()
        return rec
