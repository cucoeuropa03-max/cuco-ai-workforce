"""KnowledgeChangeProposal persistence — interface + SQLAlchemy implementation."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.enums import KnowledgeProposalStatus
from app.models.knowledge_change_proposal import KnowledgeChangeProposal


class KnowledgeChangeProposalRepository(ABC):
    @abstractmethod
    def create(self, db: Session, proposal: KnowledgeChangeProposal) -> KnowledgeChangeProposal: ...

    @abstractmethod
    def get(self, db: Session, proposal_id: int) -> KnowledgeChangeProposal | None: ...

    @abstractmethod
    def get_by_number(self, db: Session, number: str) -> KnowledgeChangeProposal | None: ...

    @abstractmethod
    def update(self, db: Session, proposal: KnowledgeChangeProposal) -> KnowledgeChangeProposal: ...

    @abstractmethod
    def list(
        self, db: Session, *, skip: int, limit: int, status: KnowledgeProposalStatus | None
    ) -> tuple[list[KnowledgeChangeProposal], int]: ...


class SQLAlchemyKnowledgeChangeProposalRepository(KnowledgeChangeProposalRepository):
    def create(self, db: Session, proposal: KnowledgeChangeProposal) -> KnowledgeChangeProposal:
        proposal.proposal_number = f"TMP-{uuid4().hex[:8]}"
        db.add(proposal)
        db.flush()
        proposal.proposal_number = f"KCP-{datetime.now(timezone.utc).year}-{proposal.id:04d}"
        return proposal

    def get(self, db: Session, proposal_id: int) -> KnowledgeChangeProposal | None:
        return db.scalar(
            select(KnowledgeChangeProposal).where(
                KnowledgeChangeProposal.id == proposal_id,
                KnowledgeChangeProposal.deleted_at.is_(None),
            )
        )

    def get_by_number(self, db: Session, number: str) -> KnowledgeChangeProposal | None:
        return db.scalar(
            select(KnowledgeChangeProposal).where(
                KnowledgeChangeProposal.proposal_number == number,
                KnowledgeChangeProposal.deleted_at.is_(None),
            )
        )

    def update(self, db: Session, proposal: KnowledgeChangeProposal) -> KnowledgeChangeProposal:
        db.add(proposal)
        db.flush()
        return proposal

    def list(
        self,
        db: Session,
        *,
        skip: int = 0,
        limit: int = 50,
        status: KnowledgeProposalStatus | None = None,
    ) -> tuple[list[KnowledgeChangeProposal], int]:
        conditions = [KnowledgeChangeProposal.deleted_at.is_(None)]
        if status is not None:
            conditions.append(KnowledgeChangeProposal.status == status)
        total = (
            db.scalar(select(func.count()).select_from(KnowledgeChangeProposal).where(*conditions))
            or 0
        )
        stmt = (
            select(KnowledgeChangeProposal)
            .where(*conditions)
            .order_by(KnowledgeChangeProposal.id.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(db.scalars(stmt)), total
