"""Persistence for the Phase 12 Autonomous Operations Center."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.agent_contract import AgentContract
from app.models.collaboration_request import CollaborationRequest
from app.models.operational_goal import OperationalGoal
from app.models.operational_memory import OperationalMemory
from app.models.operational_plan import OperationalPlan
from app.models.operational_review import OperationalReview


class OperationalGoalRepository:
    def create(self, db: Session, goal: OperationalGoal) -> OperationalGoal:
        db.add(goal)
        db.flush()
        return goal

    def get(self, db: Session, goal_id: int) -> OperationalGoal | None:
        return db.scalar(select(OperationalGoal).where(
            OperationalGoal.id == goal_id, OperationalGoal.deleted_at.is_(None)))

    def get_by_code(self, db: Session, code: str) -> OperationalGoal | None:
        return db.scalar(select(OperationalGoal).where(
            OperationalGoal.goal_code == code, OperationalGoal.deleted_at.is_(None)))

    def list(self, db: Session) -> list[OperationalGoal]:
        return list(db.scalars(select(OperationalGoal).where(
            OperationalGoal.deleted_at.is_(None)).order_by(OperationalGoal.id)))

    def update(self, db: Session, goal: OperationalGoal) -> OperationalGoal:
        db.flush()
        return goal


class OperationalMemoryRepository:
    def create(self, db: Session, memory: OperationalMemory) -> OperationalMemory:
        db.add(memory)
        db.flush()
        return memory

    def list(self, db: Session, *, skip: int = 0, limit: int = 50) -> list[OperationalMemory]:
        return list(db.scalars(select(OperationalMemory).where(
            OperationalMemory.deleted_at.is_(None)).order_by(OperationalMemory.id.desc()).offset(skip).limit(limit)))


class AgentContractRepository:
    def list(self, db: Session) -> list[AgentContract]:
        return list(db.scalars(select(AgentContract).where(
            AgentContract.deleted_at.is_(None)).order_by(AgentContract.id)))

    def find(self, db: Session, agent_code: str, target_agent_code: str) -> AgentContract | None:
        return db.scalar(select(AgentContract).where(
            AgentContract.agent_code == agent_code,
            AgentContract.target_agent_code == target_agent_code,
            AgentContract.deleted_at.is_(None)))


class CollaborationRequestRepository:
    def create(self, db: Session, request: CollaborationRequest) -> CollaborationRequest:
        db.add(request)
        db.flush()
        return request

    def get(self, db: Session, request_id: int) -> CollaborationRequest | None:
        return db.scalar(select(CollaborationRequest).where(
            CollaborationRequest.id == request_id, CollaborationRequest.deleted_at.is_(None)))

    def list(self, db: Session, *, skip: int = 0, limit: int = 50) -> list[CollaborationRequest]:
        return list(db.scalars(select(CollaborationRequest).where(
            CollaborationRequest.deleted_at.is_(None)).order_by(CollaborationRequest.id.desc()).offset(skip).limit(limit)))


class OperationalPlanRepository:
    def create(self, db: Session, plan: OperationalPlan) -> OperationalPlan:
        db.add(plan)
        db.flush()
        return plan

    def list(self, db: Session) -> list[OperationalPlan]:
        return list(db.scalars(select(OperationalPlan).where(
            OperationalPlan.deleted_at.is_(None)).order_by(OperationalPlan.id.desc())))


class OperationalReviewRepository:
    def create(self, db: Session, review: OperationalReview) -> OperationalReview:
        db.add(review)
        db.flush()
        return review

    def list(self, db: Session) -> list[OperationalReview]:
        return list(db.scalars(select(OperationalReview).where(
            OperationalReview.deleted_at.is_(None)).order_by(OperationalReview.id.desc())))
