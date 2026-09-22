"""Workflow Engine — rule-based orchestration of Case, Knowledge, Approval, Agent.

This phase is NOT AI reasoning. It defines how the four AI employees cooperate
through a deterministic state machine. Every transition is validated against
``workflow_states.yaml`` and recorded on the workflow timeline + audit log.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.approval import Approval
from app.models.case import Case
from app.models.enums import (
    ApprovalStatus,
    ApprovalType,
    CaseType,
    HumanAction,
    KnowledgeQueryStatus,
    RecommendationStatus,
    RiskLevel,
    WorkflowEventType,
    WorkflowState,
)
from app.models.workflow import Workflow
from app.models.workflow_event import WorkflowEvent
from app.repositories.agent import AgentRepository, SQLAlchemyAgentRepository
from app.repositories.workflow import WorkflowRepository, SQLAlchemyWorkflowRepository
from app.repositories.workflow_event import (
    WorkflowEventRepository,
    SQLAlchemyWorkflowEventRepository,
)
from app.schemas.approval import ApprovalCreate
from app.schemas.evidence import EvidenceRead
from app.schemas.knowledge_search import KnowledgeSearchRequest
from app.schemas.lesson_candidate import LessonRead
from app.schemas.recommendation import RecommendationRead
from app.schemas.workflow import (
    WorkflowDetailResponse,
    WorkflowEventRead,
    WorkflowRead,
)
from app.services.agent import AgentService
from app.services.approval import ApprovalService
from app.services.audit import AuditService
from app.services.case import CaseService
from app.services.errors import (
    GovernanceViolationException,
    InvalidTransitionError,
    NotFoundError,
)
from app.services.evidence import EvidenceService
from app.services.knowledge_service import KnowledgeService
from app.services.lesson_candidate import LessonCandidateService
from app.services.recommendation import RecommendationService
from app.services.sla import SLAService
from app.services.workflow_config import WorkflowConfigService


class WorkflowEngine:
    def __init__(
        self,
        config: WorkflowConfigService | None = None,
        workflow_repo: WorkflowRepository | None = None,
        event_repo: WorkflowEventRepository | None = None,
        agent_repo: AgentRepository | None = None,
        agent_service: AgentService | None = None,
        case_service: CaseService | None = None,
        audit_service: AuditService | None = None,
        approval_service: ApprovalService | None = None,
        knowledge_service: KnowledgeService | None = None,
        recommendation_service: RecommendationService | None = None,
        lesson_service: LessonCandidateService | None = None,
        evidence_service: EvidenceService | None = None,
        sla_service: SLAService | None = None,
    ) -> None:
        self._config = config or WorkflowConfigService()
        self._wf_repo = workflow_repo or SQLAlchemyWorkflowRepository()
        self._event_repo = event_repo or SQLAlchemyWorkflowEventRepository()
        self._agent_repo = agent_repo or SQLAlchemyAgentRepository()
        self._agents = agent_service or AgentService()
        self._cases = case_service or CaseService()
        self._audit = audit_service or AuditService()
        self._approvals = approval_service or ApprovalService()
        self._knowledge = knowledge_service or KnowledgeService()
        self._recommendations = recommendation_service or RecommendationService()
        self._lessons = lesson_service or LessonCandidateService()
        self._evidence = evidence_service or EvidenceService()
        self._sla = sla_service or SLAService()

    # ---- lifecycle -------------------------------------------------------

    def start(self, db: Session, case_id: int) -> Workflow:
        case = self._cases.get(db, case_id)
        if self._wf_repo.get_by_case(db, case_id) is not None:
            raise InvalidTransitionError("workflow", "already-started")

        agent_code = self._config.route(case.case_type.value)
        now = datetime.now(timezone.utc)
        workflow = Workflow(
            case_id=case.id,
            current_state=WorkflowState.NEW,
            assigned_agent=agent_code,
            escalation_level=0,
            sla_due_at=self._sla.due_at(now, case.case_type.value),
            sla_level=self._sla.level(now, case.case_type.value),
            started_at=now,
        )
        workflow = self._wf_repo.create(db, workflow)
        self._record_event(
            db, workflow, WorkflowEventType.ASSIGNMENT,
            WorkflowState.NEW, WorkflowState.NEW,
            f"Routed {case.case_type.value} to {agent_code}",
            {"agent_code": agent_code}, "system",
        )
        self._evidence.initialize(db, case.id, case.case_type.value)
        workflow = self._transition(db, workflow, WorkflowState.CLASSIFIED,
                                    actor="system", description="Case classified")
        workflow = self._transition(db, workflow, WorkflowState.ASSIGNED,
                                    actor="system", description=f"Assigned to {agent_code}")
        db.commit()
        db.refresh(workflow)
        return workflow

    def get(self, db: Session, workflow_id: int) -> Workflow:
        workflow = self._wf_repo.get(db, workflow_id)
        if workflow is None:
            raise NotFoundError("Workflow", workflow_id)
        return workflow

    def get_for_case(self, db: Session, case_id: int) -> Workflow:
        workflow = self._wf_repo.get_by_case(db, case_id)
        if workflow is None:
            raise NotFoundError("Workflow", case_id)
        return workflow

    def timeline(self, db: Session, workflow_id: int) -> list[WorkflowEvent]:
        self.get(db, workflow_id)
        return self._event_repo.list_by_workflow(db, workflow_id)

    def detail(self, db: Session, workflow_id: int) -> WorkflowDetailResponse:
        workflow = self.get(db, workflow_id)
        events = self._event_repo.list_by_workflow(db, workflow_id)
        evidence = self._evidence.list_for_case(db, workflow.case_id)
        recommendation = self._recommendations.latest_for_case(db, workflow.case_id)
        lessons = self._lessons.list_for_case(db, workflow.case_id)
        return WorkflowDetailResponse(
            workflow=WorkflowRead.model_validate(workflow),
            events=[WorkflowEventRead.model_validate(e) for e in events],
            evidence=[EvidenceRead.model_validate(x) for x in evidence],
            recommendation=RecommendationRead.model_validate(recommendation) if recommendation else None,
            lesson_candidates=[LessonRead.model_validate(c) for c in lessons],
        )

    def detail_for_case(self, db: Session, case_id: int) -> WorkflowDetailResponse:
        workflow = self.get_for_case(db, case_id)
        return self.detail(db, workflow.id)

    def list(
        self,
        db: Session,
        *,
        skip: int = 0,
        limit: int = 50,
        state: WorkflowState | None = None,
        assigned_agent: str | None = None,
        sla_level=None,
    ) -> tuple[list[Workflow], int]:
        return self._wf_repo.list(
            db, skip=skip, limit=limit, state=state,
            assigned_agent=assigned_agent, sla_level=sla_level,
        )

    # ---- transitions -----------------------------------------------------

    def transition(
        self,
        db: Session,
        workflow_id: int,
        to_state: WorkflowState,
        *,
        actor: str | None = None,
        description: str | None = None,
    ) -> Workflow:
        workflow = self.get(db, workflow_id)
        workflow = self._transition(db, workflow, to_state, actor=actor, description=description)
        db.commit()
        db.refresh(workflow)
        return workflow

    def escalate(self, db: Session, workflow_id: int, reason: str, actor: str | None = None) -> Workflow:
        workflow = self.get(db, workflow_id)
        workflow.escalation_level += 1
        workflow.escalation_reason = reason
        workflow.assigned_agent = "AGT-COO"
        self._wf_repo.update(db, workflow)
        self._record_event(
            db, workflow, WorkflowEventType.ESCALATION,
            workflow.current_state, workflow.current_state,
            f"Escalated to AI COO: {reason}",
            {"reason": reason, "level": workflow.escalation_level}, actor,
        )
        self._audit.record(
            db, entity_type="workflow", entity_id=workflow.id,
            action="WORKFLOW_ESCALATION",
            after={"reason": reason, "level": workflow.escalation_level},
            performed_by=actor,
        )
        db.commit()
        db.refresh(workflow)
        return workflow

    # ---- evidence --------------------------------------------------------

    def collect_evidence(self, db: Session, workflow_id: int, actor: str | None = None) -> Workflow:
        workflow = self.get(db, workflow_id)
        workflow = self._transition(db, workflow, WorkflowState.COLLECTING_EVIDENCE,
                                    actor=actor, description="Evidence collection started")
        db.commit()
        db.refresh(workflow)
        return workflow

    def provide_evidence(
        self, db: Session, workflow_id: int, name: str, *, provided_by: str | None = None, note: str | None = None
    ):
        workflow = self.get(db, workflow_id)
        evidence = self._evidence.provide(
            db, case_id=workflow.case_id, name=name, provided_by=provided_by, note=note
        )
        self._record_event(
            db, workflow, WorkflowEventType.EVIDENCE_ADDED,
            workflow.current_state, workflow.current_state,
            f"Evidence provided: {name}",
            {"name": name, "provided_by": provided_by}, provided_by,
        )
        db.commit()
        return evidence

    def complete_evidence(self, db: Session, workflow_id: int, actor: str | None = None) -> Workflow:
        workflow = self.get(db, workflow_id)
        if not self._evidence.is_complete(db, workflow.case_id):
            raise InvalidTransitionError(workflow.current_state.value, "complete-evidence")
        workflow = self._transition(db, workflow, WorkflowState.KNOWLEDGE_REVIEW, actor=actor,
                                    description="Evidence collection complete")
        db.commit()
        db.refresh(workflow)
        return workflow

    # ---- knowledge review ------------------------------------------------

    def review_knowledge(self, db: Session, workflow_id: int, query: str, actor: str | None = None) -> Workflow:
        workflow = self.get(db, workflow_id)
        agent = self._agent_repo.get_by_code(db, workflow.assigned_agent or "")
        status = KnowledgeQueryStatus.NO_RELIABLE_KNOWLEDGE
        query_id: int | None = None
        if agent is not None:
            try:
                result = self._knowledge.search(
                    db,
                    KnowledgeSearchRequest(
                        case_id=workflow.case_id,
                        agent_id=agent.id,
                        original_question=query,
                    ),
                )
                status = result.status
                query_id = result.query_id
            except Exception:  # noqa: BLE001 — degrade, do not fail the workflow
                status = KnowledgeQueryStatus.KNOWLEDGE_SERVICE_UNAVAILABLE

        self._record_event(
            db, workflow, WorkflowEventType.KNOWLEDGE_SEARCH,
            workflow.current_state, workflow.current_state,
            f"Knowledge search completed ({status.value})",
            {"status": status.value, "query_id": query_id, "query": query}, actor,
        )

        if status == KnowledgeQueryStatus.KNOWLEDGE_CONFLICT and self._config.escalation_on_conflict():
            workflow.escalation_level += 1
            workflow.escalation_reason = "knowledge conflict"
            workflow.assigned_agent = "AGT-COO"
            self._wf_repo.update(db, workflow)
            self._record_event(
                db, workflow, WorkflowEventType.ESCALATION,
                workflow.current_state, workflow.current_state,
                "Knowledge conflict escalated to AI COO",
                {"status": status.value}, actor,
            )

        workflow = self._transition(db, workflow, WorkflowState.RECOMMENDATION_READY,
                                    actor=actor, description=f"Knowledge review ({status.value})")
        db.commit()
        db.refresh(workflow)
        return workflow

    # ---- recommendation + approval ---------------------------------------

    def submit_recommendation(
        self,
        db: Session,
        workflow_id: int,
        *,
        recommendation: str,
        confidence: float,
        risk_level: RiskLevel,
        knowledge_refs: list | None = None,
        actor: str | None = None,
    ) -> Workflow:
        workflow = self.get(db, workflow_id)
        agent = self._agent_repo.get_by_code(db, workflow.assigned_agent or "")

        rec = self._recommendations.create(
            db,
            case_id=workflow.case_id,
            agent_id=agent.id if agent else None,
            recommendation=recommendation,
            confidence=confidence,
            risk_level=risk_level,
            knowledge_refs=knowledge_refs,
            created_by=workflow.assigned_agent,
        )
        self._record_event(
            db, workflow, WorkflowEventType.RECOMMENDATION_CREATED,
            workflow.current_state, workflow.current_state,
            f"Recommendation created by {workflow.assigned_agent}",
            {"recommendation_id": rec.id, "confidence": confidence}, actor,
        )

        case = self._cases.get(db, workflow.case_id)
        approval = self._approvals.create(
            db,
            ApprovalCreate(
                approval_type=self._approval_type_for(case.case_type),
                title=f"Workflow approval for {case.case_number}",
                summary=recommendation,
                case_id=case.id,
                created_by=actor,
                created_by_agent=workflow.assigned_agent,
                risk_level=risk_level,
                payload=self._build_approval_payload(case, recommendation, risk_level),
            ),
        )
        self._record_event(
            db, workflow, WorkflowEventType.APPROVAL_TRIGGERED,
            workflow.current_state, workflow.current_state,
            f"Approval {approval.approval_number} triggered",
            {"approval_id": approval.id}, actor,
        )

        workflow = self._transition(db, workflow, WorkflowState.APPROVAL_PENDING,
                                    actor=actor, description="Recommendation submitted for approval")
        db.commit()
        db.refresh(workflow)
        return workflow

    def decide(
        self,
        db: Session,
        workflow_id: int,
        *,
        decision: str,
        actor_type: str,
        comment: str | None = None,
    ) -> Workflow:
        if actor_type != "human":
            raise GovernanceViolationException("workflow_decision")
        workflow = self.get(db, workflow_id)
        target = WorkflowState.APPROVED if decision == "approve" else WorkflowState.REJECTED
        # Keep the Phase 3 approval record in sync with the human decision.
        self._sync_approval_decision(db, workflow, decision, comment)
        workflow = self._transition(
            db, workflow, target, actor="human-reviewer",
            description=f"Human {decision}",
            event_type=WorkflowEventType.HUMAN_DECISION,
            data={"decision": decision, "comment": comment},
        )
        db.commit()
        db.refresh(workflow)
        return workflow

    def decide_recommendation(
        self,
        db: Session,
        workflow_id: int,
        *,
        status: RecommendationStatus,
        decided_by: str | None,
        human_modification: str | None = None,
        target_scope_code: str | None = None,
        actor_type: str = "human",
    ):
        if actor_type != "human":
            raise GovernanceViolationException("recommendation_decision")
        workflow = self.get(db, workflow_id)
        rec = self._recommendations.latest_for_case(db, workflow.case_id)
        if rec is None:
            raise NotFoundError("Recommendation", workflow.case_id)
        self._recommendations.decide(
            db, rec.id, status=status, decided_by=decided_by,
            human_modification=human_modification,
        )
        lesson_id = None
        if status == RecommendationStatus.MODIFIED:
            candidate = self._lessons.create(
                db,
                source_case_id=workflow.case_id,
                source_workflow_id=workflow.id,
                source_recommendation_id=rec.id,
                agent_id=rec.agent_id,
                title=f"Lesson for case {workflow.case_id}",
                original_ai_output=rec.recommendation,
                human_final_output=human_modification,
                human_action=HumanAction.APPROVED_WITH_EDIT,
                human_feedback=human_modification,
                proposed_change_summary=human_modification,
                target_knowledge_scope=target_scope_code,
                review_owner=decided_by,
            )
            lesson_id = candidate.id
            self._record_event(
                db, workflow, WorkflowEventType.LESSON_CANDIDATE,
                workflow.current_state, workflow.current_state,
                "Lesson candidate created from human modification",
                {"lesson_candidate_id": lesson_id}, decided_by,
            )
        self._record_event(
            db, workflow, WorkflowEventType.HUMAN_DECISION,
            workflow.current_state, workflow.current_state,
            f"Recommendation {status.value}",
            {"recommendation_id": rec.id, "status": status.value, "lesson_candidate_id": lesson_id},
            decided_by,
        )
        db.commit()
        return rec

    # ---- execution / close ----------------------------------------------

    def execute(self, db: Session, workflow_id: int, actor: str | None = None) -> Workflow:
        workflow = self.get(db, workflow_id)
        workflow = self._transition(db, workflow, WorkflowState.EXECUTED,
                                    actor=actor, description="Rule-based execution (no side effects)")
        db.commit()
        db.refresh(workflow)
        return workflow

    def resolve_lesson(self, db: Session, workflow_id: int, actor: str | None = None) -> Workflow:
        workflow = self.get(db, workflow_id)
        workflow = self._transition(db, workflow, WorkflowState.KNOWLEDGE_UPDATE_PENDING,
                                    actor=actor, description="Lesson review complete; knowledge update pending")
        db.commit()
        db.refresh(workflow)
        return workflow

    def close(self, db: Session, workflow_id: int, actor: str | None = None) -> Workflow:
        workflow = self.get(db, workflow_id)
        if workflow.current_state == WorkflowState.EXECUTED:
            pending = self._lessons.list_for_case(db, workflow.case_id)
            if pending:
                workflow = self._transition(db, workflow, WorkflowState.LESSON_PENDING,
                                            actor=actor, description="Lesson candidate pending review")
            else:
                workflow = self._transition(db, workflow, WorkflowState.CLOSED, actor=actor)
        else:
            workflow = self._transition(db, workflow, WorkflowState.CLOSED, actor=actor)
        db.commit()
        db.refresh(workflow)
        return workflow

    # ---- SLA -------------------------------------------------------------

    def refresh_sla(self, db: Session, workflow_id: int) -> Workflow:
        workflow = self.get(db, workflow_id)
        case = self._cases.get(db, workflow.case_id)
        level = self._sla.level(workflow.started_at, case.case_type.value)
        if level != workflow.sla_level:
            workflow.sla_level = level
            self._wf_repo.update(db, workflow)
            if level.value != "NONE":
                self._record_event(
                    db, workflow, WorkflowEventType.SLA_ALERT,
                    workflow.current_state, workflow.current_state,
                    f"SLA level raised to {level.value}",
                    {"sla_level": level.value}, "system",
                )
            db.commit()
            db.refresh(workflow)
        return workflow

    def overdue(self, db: Session) -> list[Workflow]:
        now = datetime.now(timezone.utc)
        overdue = self._wf_repo.find_overdue(db, now)
        for workflow in overdue:
            workflow.sla_level = self._sla.level(workflow.started_at, self._case_type(db, workflow.case_id))
            self._wf_repo.update(db, workflow)
            self._record_event(
                db, workflow, WorkflowEventType.SLA_ALERT,
                workflow.current_state, workflow.current_state,
                "SLA overdue",
                {"sla_level": workflow.sla_level.value}, "system",
            )
        if overdue:
            db.commit()
        return overdue

    # ---- internals -------------------------------------------------------

    def _transition(
        self,
        db: Session,
        workflow: Workflow,
        to_state: WorkflowState,
        *,
        actor: str | None = None,
        description: str | None = None,
        event_type: WorkflowEventType = WorkflowEventType.STATE_CHANGE,
        data: dict | None = None,
    ) -> Workflow:
        allowed = self._config.allowed_transitions(workflow.current_state.value)
        if to_state.value not in allowed:
            raise InvalidTransitionError(workflow.current_state.value, to_state.value)
        from_state = workflow.current_state
        workflow.current_state = to_state
        if to_state in (WorkflowState.CLOSED, WorkflowState.REJECTED):
            workflow.closed_at = datetime.now(timezone.utc)
        self._wf_repo.update(db, workflow)
        self._record_event(db, workflow, event_type, from_state, to_state, description, data, actor)
        self._audit.record(
            db, entity_type="workflow", entity_id=workflow.id,
            action=f"WORKFLOW_{event_type.value}",
            before={"state": from_state.value},
            after={"state": to_state.value},
            performed_by=actor,
        )
        return workflow

    def _record_event(
        self,
        db: Session,
        workflow: Workflow,
        event_type: WorkflowEventType,
        from_state: WorkflowState | None,
        to_state: WorkflowState | None,
        description: str | None,
        data: dict | None,
        performed_by: str | None,
    ) -> WorkflowEvent:
        event = WorkflowEvent(
            workflow_id=workflow.id,
            case_id=workflow.case_id,
            event_type=event_type,
            from_state=from_state,
            to_state=to_state,
            description=description,
            data=data,
            performed_by=performed_by,
        )
        return self._event_repo.create(db, event)

    def _sync_approval_decision(self, db: Session, workflow: Workflow, decision: str, comment: str | None) -> None:
        items, _ = self._approvals.list(
            db, case_id=workflow.case_id, status=ApprovalStatus.PENDING, skip=0, limit=1
        )
        for approval in items:
            from app.schemas.approval import ApprovalDecision

            if decision == "approve":
                self._approvals.approve(db, approval.id, ApprovalDecision(actor_type="human", comment=comment))
            else:
                self._approvals.reject(db, approval.id, ApprovalDecision(actor_type="human", comment=comment))

    def _approval_type_for(self, case_type: CaseType) -> ApprovalType:
        return {
            CaseType.RETURN: ApprovalType.RETURN_APPROVAL,
            CaseType.REFUND: ApprovalType.REFUND_APPROVAL,
            CaseType.DISPUTE: ApprovalType.DISPUTE_APPROVAL,
        }.get(case_type, ApprovalType.KNOWLEDGE_APPROVAL)

    def _build_approval_payload(self, case: Case, recommendation: str, risk_level: RiskLevel) -> dict:
        base: dict = {
            "platform": case.platform or "Miravia",
            "ai_recommendation": recommendation,
            "risk_level": risk_level.value,
        }
        if case.case_type == CaseType.RETURN:
            base.update({"order_reference": case.title, "sku": "N/A", "reason": recommendation, "evidence": ["collected-evidence"]})
        elif case.case_type == CaseType.REFUND:
            base.update({"order_reference": case.title, "refund_type": "partial", "refund_amount": 0, "currency": "EUR"})
        elif case.case_type == CaseType.DISPUTE:
            base.update({"case_reference": case.title, "deadline": "TBD", "evidence_package": ["collected-evidence"]})
        else:
            base.update({"lesson_reference": "WORKFLOW", "affected_knowledge": case.title, "change_summary": recommendation})
        return base

    def _case_type(self, db: Session, case_id: int) -> str:
        return self._cases.get(db, case_id).case_type.value
