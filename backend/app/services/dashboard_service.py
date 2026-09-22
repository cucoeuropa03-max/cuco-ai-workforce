"""Dashboard query services — every metric is computed from database records.

Each metric carries metric_code, display_name, value, unit, status, trend
(null when there is no history), as_of, data_source and is_demo. No random
numbers, no fabricated trends.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.integrations.cumora.factory import get_cumora_client
from app.integrations.weknora.factory import get_weknora_client
from app.models.approval import Approval
from app.models.case import Case
from app.models.case_room import CaseRoom
from app.models.employee import Employee
from app.models.enums import (
    ApprovalStatus, CaseStatus, CaseType, KnowledgeProposalStatus, LessonStatus,
    OutboxStatus, RiskLevel, SyncStatus, WorkflowState,
)
from app.models.integration_outbox_event import IntegrationOutboxEvent
from app.models.knowledge_change_proposal import KnowledgeChangeProposal
from app.models.lesson_candidate import LessonCandidate
from app.models.workflow import Workflow


def _count(db: Session, model, *conditions) -> int:
    return db.scalar(select(func.count()).select_from(model).where(*conditions)) or 0


def _metric(code, name, value, unit="count", status="ok", data_source="database", is_demo=False, drill_down_url=None) -> dict:
    return {
        "metric_code": code, "display_name": name, "value": value, "unit": unit,
        "status": status, "trend": None, "trend_period": None,
        "as_of": datetime.now(timezone.utc).isoformat(), "data_source": data_source,
        "is_demo": is_demo, "drill_down_url": drill_down_url,
    }


class DashboardQueryService:
    def executive(self, db: Session) -> dict:
        metrics = []
        metrics.append(_metric("open_cases", "Open Cases", _count(db, Case, Case.deleted_at.is_(None), Case.status != CaseStatus.CLOSED)))
        metrics.append(_metric("l4_l5_cases", "L4/L5 Cases", _count(db, Case, Case.deleted_at.is_(None), Case.risk_level.in_([RiskLevel.L4, RiskLevel.L5]))))
        metrics.append(_metric("unassigned_cases", "Unassigned Cases", _count(db, Case, Case.deleted_at.is_(None), Case.assigned_agent.is_(None))))
        metrics.append(_metric("pending_approvals", "Pending Approvals", _count(db, Approval, Approval.deleted_at.is_(None), Approval.status == ApprovalStatus.PENDING)))
        metrics.append(_metric("critical_approvals", "Critical Approvals", _count(db, Approval, Approval.deleted_at.is_(None), Approval.status == ApprovalStatus.PENDING, Approval.risk_level == RiskLevel.L5)))
        metrics.append(_metric("sla_breaches", "SLA Breaches", _count(db, Workflow, Workflow.deleted_at.is_(None), Workflow.sla_level == "CRITICAL", Workflow.current_state.notin_([WorkflowState.CLOSED, WorkflowState.REJECTED]))))
        metrics.append(_metric("blocked_workflows", "Blocked Workflows", _count(db, Workflow, Workflow.deleted_at.is_(None), Workflow.current_state == WorkflowState.APPROVAL_PENDING)))
        metrics.append(_metric("pending_lessons", "Pending Lesson Reviews", _count(db, LessonCandidate, LessonCandidate.deleted_at.is_(None), LessonCandidate.status.in_([LessonStatus.PROPOSED, LessonStatus.UNDER_REVIEW]))))
        metrics.append(_metric("recurring_errors", "Recurring Errors", _count(db, LessonCandidate, LessonCandidate.deleted_at.is_(None), LessonCandidate.occurrence_count > 1)))
        metrics.append(_metric("knowledge_gaps", "Knowledge Gaps", _count(db, LessonCandidate, LessonCandidate.deleted_at.is_(None), LessonCandidate.knowledge_gap_type.isnot(None), LessonCandidate.knowledge_gap_type != "NONE")))
        metrics.append(_metric("publication_failures", "Publication Failures", _count(db, KnowledgeChangeProposal, KnowledgeChangeProposal.deleted_at.is_(None), KnowledgeChangeProposal.status == KnowledgeProposalStatus.PUBLICATION_FAILED)))
        metrics.append(_metric("rooms_out_of_sync", "Rooms Out of Sync", _count(db, CaseRoom, CaseRoom.deleted_at.is_(None), CaseRoom.sync_status.in_([SyncStatus.FAILED, SyncStatus.OUT_OF_SYNC]))))
        metrics.append(_metric("failed_outbox", "Failed Outbox Events", _count(db, IntegrationOutboxEvent, IntegrationOutboxEvent.deleted_at.is_(None), IntegrationOutboxEvent.status == OutboxStatus.FAILED)))
        metrics.append(_metric("dead_letter", "Dead Letter Events", _count(db, IntegrationOutboxEvent, IntegrationOutboxEvent.deleted_at.is_(None), IntegrationOutboxEvent.status == OutboxStatus.DEAD_LETTER)))
        metrics.append(_metric("active_agents", "Active Agents", _count(db, Employee, Employee.deleted_at.is_(None), Employee.status == "ACTIVE"), data_source="agent_registry"))
        return {"metrics": metrics, "as_of": datetime.now(timezone.utc).isoformat(), "is_demo": False}

    def operations(self, db: Session, case_type: CaseType) -> dict:
        base = [Case.deleted_at.is_(None), Case.case_type == case_type]
        open_cases = _count(db, Case, *base, Case.status != CaseStatus.CLOSED)
        sla_warning = _count(db, Workflow, Workflow.deleted_at.is_(None), Workflow.sla_level.in_(["YELLOW", "RED"]), Workflow.current_state.notin_([WorkflowState.CLOSED, WorkflowState.REJECTED]))
        lessons = _count(db, LessonCandidate, LessonCandidate.deleted_at.is_(None), LessonCandidate.case_type == case_type)
        gaps = _count(db, LessonCandidate, LessonCandidate.deleted_at.is_(None), LessonCandidate.case_type == case_type, LessonCandidate.knowledge_gap_type.isnot(None), LessonCandidate.knowledge_gap_type != "NONE")
        rooms = _count(db, CaseRoom, CaseRoom.deleted_at.is_(None), CaseRoom.status == "ACTIVE")
        return {"metrics": [
            _metric("open_cases", "Open Cases", open_cases),
            _metric("sla_warning", "SLA Warning", sla_warning),
            _metric("lessons", "Lessons", lessons),
            _metric("knowledge_gaps", "Knowledge Gaps", gaps),
            _metric("active_rooms", "Active Rooms", rooms),
        ], "as_of": datetime.now(timezone.utc).isoformat(), "is_demo": False}

    def integration_health(self) -> dict:
        cumora = get_cumora_client().health_check().model_dump()
        weknora = get_weknora_client().health_check().model_dump()
        return {
            "business_system": {"status": "ok"},
            "knowledge": {"mode": weknora.get("mode"), "available": weknora.get("available")},
            "collaboration": {"mode": cumora.get("mode"), "available": cumora.get("available")},
            "as_of": datetime.now(timezone.utc).isoformat(),
        }
