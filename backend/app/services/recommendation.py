"""Recommendation — agent advice (never a decision or an execution)."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.enums import RecommendationStatus, RiskLevel
from app.models.recommendation import Recommendation
from app.repositories.recommendation import (
    RecommendationRepository,
    SQLAlchemyRecommendationRepository,
)
from app.services.errors import NotFoundError


class RecommendationService:
    def __init__(self, repository: RecommendationRepository | None = None) -> None:
        self._repo = repository or SQLAlchemyRecommendationRepository()

    def create(
        self,
        db: Session,
        *,
        case_id: int,
        agent_id: int | None,
        recommendation: str,
        confidence: float,
        risk_level: RiskLevel,
        knowledge_refs: list | None,
        created_by: str | None,
    ) -> Recommendation:
        rec = Recommendation(
            case_id=case_id,
            agent_id=agent_id,
            recommendation=recommendation,
            confidence=confidence,
            risk_level=risk_level,
            knowledge_refs=knowledge_refs,
            status=RecommendationStatus.PENDING,
            created_by=created_by,
        )
        return self._repo.create(db, rec)

    def get(self, db: Session, rec_id: int) -> Recommendation:
        rec = self._repo.get(db, rec_id)
        if rec is None:
            raise NotFoundError("Recommendation", rec_id)
        return rec

    def latest_for_case(self, db: Session, case_id: int) -> Recommendation | None:
        return self._repo.get_latest_by_case(db, case_id)

    def list_for_case(self, db: Session, case_id: int) -> list[Recommendation]:
        return self._repo.list_by_case(db, case_id)

    def decide(
        self,
        db: Session,
        rec_id: int,
        *,
        status: RecommendationStatus,
        decided_by: str | None,
        human_modification: str | None = None,
    ) -> Recommendation:
        rec = self.get(db, rec_id)
        rec.status = status
        rec.decided_by = decided_by
        rec.decided_at = datetime.now(timezone.utc)
        if human_modification:
            rec.recommendation = human_modification
        return self._repo.update(db, rec)
