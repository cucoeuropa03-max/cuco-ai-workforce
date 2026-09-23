"""Autonomous Operations Center services (Phase 12).

Observation → Analysis → Plan → Execute → Verify → Learn → Improve. Everything
here is a recommendation or a read-only aggregation; NO component bypasses
Approval, Execution Governance, Knowledge Governance, or the audit layer.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.agent_contract import AgentContract
from app.models.approval import Approval
from app.models.case import Case
from app.models.collaboration_request import CollaborationRequest
from app.models.enums import (
    ApprovalStatus,
    CaseType,
    CollaborationRequestStatus,
    CollaborationRequestType,
    OperationalGoalStatus,
    OperationalMemoryKind,
    OperationalPlanType,
    ReviewPeriod,
)
from app.models.execution_request import ExecutionRequest
from app.models.knowledge_change_proposal import KnowledgeChangeProposal
from app.models.lesson_candidate import LessonCandidate
from app.models.marketplace_change_event import MarketplaceChangeEvent
from app.models.marketplace_event import MarketplaceEvent
from app.models.operational_goal import OperationalGoal
from app.models.operational_memory import OperationalMemory
from app.models.operational_plan import OperationalPlan
from app.models.operational_review import OperationalReview
from app.repositories.autonomous_ops import (
    AgentContractRepository,
    CollaborationRequestRepository,
    OperationalGoalRepository,
    OperationalMemoryRepository,
    OperationalPlanRepository,
    OperationalReviewRepository,
)
from app.services.audit import AuditService
from app.services.errors import NotFoundError


def _count(db: Session, model, *conditions) -> int:
    return db.scalar(select(func.count()).select_from(model).where(*conditions)) or 0


class GoalService:
    def __init__(self, repo: OperationalGoalRepository | None = None,
                 audit_service: AuditService | None = None) -> None:
        self._repo = repo or OperationalGoalRepository()
        self._audit = audit_service or AuditService()

    def create(self, db: Session, *, title: str, goal_owner: str,
               supporting_agents: list | None = None, target_metrics: dict | None = None,
               description: str | None = None) -> OperationalGoal:
        goal = self._repo.create(db, OperationalGoal(
            goal_code=f"GOAL-{uuid.uuid4().hex[:8]}", title=title, description=description,
            goal_owner=goal_owner, supporting_agents=supporting_agents,
            target_metrics=target_metrics, current_metrics={},
            status=OperationalGoalStatus.NEW, created_by_agent=goal_owner,
        ))
        self._audit.record(db, entity_type="operational_goal", entity_id=goal.id,
                           action="GOAL_CREATED", after={"title": title, "owner": goal_owner})
        db.commit()
        db.refresh(goal)
        return goal

    def list(self, db: Session) -> list[OperationalGoal]:
        return self._repo.list(db)

    def set_status(self, db: Session, goal_id: int, status: OperationalGoalStatus) -> OperationalGoal:
        goal = self._repo.get(db, goal_id)
        if goal is None:
            raise NotFoundError("OperationalGoal", goal_id)
        goal.status = status
        self._repo.update(db, goal)
        self._audit.record(db, entity_type="operational_goal", entity_id=goal.id,
                           action="GOAL_STATUS_CHANGED", after={"status": status.value})
        db.commit()
        db.refresh(goal)
        return goal


class OperationalMemoryService:
    def __init__(self, repo: OperationalMemoryRepository | None = None) -> None:
        self._repo = repo or OperationalMemoryRepository()

    def record(self, db: Session, *, memory_kind: OperationalMemoryKind, subject: str,
               detail: str | None = None, related_case_id: int | None = None) -> OperationalMemory:
        memory = self._repo.create(db, OperationalMemory(
            memory_kind=memory_kind, subject=subject, detail=detail,
            related_case_id=related_case_id,
        ))
        db.commit()
        return memory

    def list(self, db: Session) -> list[OperationalMemory]:
        return self._repo.list(db)


class ContractService:
    def __init__(self, repo: AgentContractRepository | None = None) -> None:
        self._repo = repo or AgentContractRepository()

    def list(self, db: Session) -> list[AgentContract]:
        return self._repo.list(db)

    def is_allowed(self, db: Session, agent_code: str, target_agent_code: str,
                   interaction: str) -> bool:
        contract = self._repo.find(db, agent_code, target_agent_code)
        if contract is None or not contract.enabled:
            return False
        if contract.allowed_interactions:
            return interaction in contract.allowed_interactions
        return True


class CollaborationService:
    def __init__(self, repo: CollaborationRequestRepository | None = None,
                 contracts: ContractService | None = None,
                 audit_service: AuditService | None = None) -> None:
        self._repo = repo or CollaborationRequestRepository()
        self._contracts = contracts or ContractService()
        self._audit = audit_service or AuditService()

    def request(self, db: Session, *, requester_agent_code: str, requester_agent_id: int | None,
                target_agent_code: str, request_type: CollaborationRequestType,
                case_id: int | None, summary: str, payload: dict | None = None) -> CollaborationRequest:
        if not self._contracts.is_allowed(db, requester_agent_code, target_agent_code,
                                          request_type.value):
            raise PermissionError(
                f"{requester_agent_code} may not request {request_type.value} from {target_agent_code}")
        request = self._repo.create(db, CollaborationRequest(
            request_code=f"COLLAB-{uuid.uuid4().hex[:8]}",
            requester_agent_id=requester_agent_id, target_agent_code=target_agent_code,
            request_type=request_type, case_id=case_id, summary=summary, payload=payload,
            status=CollaborationRequestStatus.OPEN,
        ))
        self._audit.record(db, entity_type="collaboration_request", entity_id=request.id,
                           action="COLLABORATION_REQUEST_CREATED",
                           after={"type": request_type.value, "target": target_agent_code})
        db.commit()
        return request

    def list(self, db: Session) -> list[CollaborationRequest]:
        return self._repo.list(db)

    def resolve(self, db: Session, request_id: int, status: CollaborationRequestStatus) -> CollaborationRequest:
        request = self._repo.get(db, request_id)
        if request is None:
            raise NotFoundError("CollaborationRequest", request_id)
        request.status = status
        if status == CollaborationRequestStatus.RESOLVED:
            request.resolved_at = datetime.now(timezone.utc)
        db.flush()
        db.commit()
        return request


class PlanningService:
    def __init__(self, repo: OperationalPlanRepository | None = None) -> None:
        self._repo = repo or OperationalPlanRepository()

    def create(self, db: Session, *, plan_type: OperationalPlanType, subject: str,
               content: dict | None = None, related_case_id: int | None = None,
               created_by_agent: str | None = None) -> OperationalPlan:
        plan = self._repo.create(db, OperationalPlan(
            plan_type=plan_type, subject=subject, content=content,
            related_case_id=related_case_id, created_by_agent=created_by_agent,
            status="DRAFT",
        ))
        db.commit()
        return plan

    def list(self, db: Session) -> list[OperationalPlan]:
        return self._repo.list(db)


class QueueService:
    """Computed queues over existing tables (read-only)."""

    def snapshot(self, db: Session) -> dict:
        return {
            "return_queue": _count(db, Case, Case.case_type == CaseType.RETURN, Case.status != "CLOSED", Case.deleted_at.is_(None)),
            "refund_queue": _count(db, Case, Case.case_type == CaseType.REFUND, Case.status != "CLOSED", Case.deleted_at.is_(None)),
            "dispute_queue": _count(db, Case, Case.case_type == CaseType.DISPUTE, Case.status != "CLOSED", Case.deleted_at.is_(None)),
            "approval_queue": _count(db, Approval, Approval.status.in_([ApprovalStatus.PENDING, ApprovalStatus.UNDER_REVIEW]), Approval.deleted_at.is_(None)),
            "execution_queue": _count(db, ExecutionRequest, ExecutionRequest.status.in_(["APPROVAL_PENDING", "AUTHORIZED", "EXECUTION_PENDING"]), ExecutionRequest.deleted_at.is_(None)),
            "learning_queue": _count(db, LessonCandidate, LessonCandidate.status.in_(["PROPOSED", "TRIAGED", "UNDER_REVIEW"]), LessonCandidate.deleted_at.is_(None)),
            "knowledge_queue": _count(db, KnowledgeChangeProposal, KnowledgeChangeProposal.status == "APPROVAL_PENDING", KnowledgeChangeProposal.deleted_at.is_(None)),
            "marketplace_queue": _count(db, MarketplaceEvent, MarketplaceEvent.processed == False, MarketplaceEvent.deleted_at.is_(None)),
        }


class ObservationService:
    """Aggregate operational health (read-only)."""

    def snapshot(self, db: Session) -> dict:
        return {
            "sla_at_risk": _count(db, Case, Case.status == "REVIEW", Case.deleted_at.is_(None)),
            "l4_l5_cases": _count(db, Case, Case.risk_level.in_(["L4", "L5"]), Case.deleted_at.is_(None)),
            "approval_bottleneck": _count(db, Approval, Approval.status == ApprovalStatus.PENDING, Approval.deleted_at.is_(None)),
            "execution_failures": _count(db, ExecutionRequest, ExecutionRequest.status.in_(["FAILED", "BLOCKED"]), ExecutionRequest.deleted_at.is_(None)),
            "marketplace_changes": _count(db, MarketplaceChangeEvent, MarketplaceChangeEvent.deleted_at.is_(None)),
            "unprocessed_events": _count(db, MarketplaceEvent, MarketplaceEvent.processed == False, MarketplaceEvent.deleted_at.is_(None)),
        }


class StrategyService:
    """Marketplace strategy recommendations (recommendations only)."""

    def recommendations(self, db: Session) -> list[dict]:
        recs: list[dict] = []
        penalties = _count(db, MarketplaceEvent, MarketplaceEvent.event_type == "PENALTY_ISSUED")
        disputes = _count(db, MarketplaceEvent, MarketplaceEvent.event_type.in_(["DISPUTE_OPENED", "DISPUTE_UPDATED"]))
        if penalties > 0:
            recs.append({"area": "penalties", "recommendation": "review penalty drivers", "signal": penalties})
        if disputes > 0:
            recs.append({"area": "disputes", "recommendation": "strengthen evidence collection", "signal": disputes})
        return recs


class ReviewService:
    def __init__(self, repo: OperationalReviewRepository | None = None,
                 observation: ObservationService | None = None,
                 queues: QueueService | None = None) -> None:
        self._repo = repo or OperationalReviewRepository()
        self._observation = observation or ObservationService()
        self._queues = queues or QueueService()

    def generate(self, db: Session, period: ReviewPeriod) -> OperationalReview:
        findings = {
            "observation": self._observation.snapshot(db),
            "queues": self._queues.snapshot(db),
        }
        review = self._repo.create(db, OperationalReview(
            review_period=period,
            period_start=datetime.now(timezone.utc),
            summary=f"Autonomous {period.value.lower()} operations review",
            findings=findings,
        ))
        db.commit()
        return review

    def list(self, db: Session) -> list[OperationalReview]:
        return self._repo.list(db)


class CommandCenterService:
    """Aggregates the AI COO operations command center."""

    def __init__(self, goals: GoalService | None = None,
                 queues: QueueService | None = None,
                 observation: ObservationService | None = None) -> None:
        self._goals = goals or GoalService()
        self._queues = queues or QueueService()
        self._observation = observation or ObservationService()

    def snapshot(self, db: Session) -> dict:
        goals = self._goals.list(db)
        return {
            "goals": {"total": len(goals),
                      "active": sum(1 for g in goals if g.status == OperationalGoalStatus.ACTIVE),
                      "at_risk": sum(1 for g in goals if g.status == OperationalGoalStatus.AT_RISK)},
            "queues": self._queues.snapshot(db),
            "observation": self._observation.snapshot(db),
        }
