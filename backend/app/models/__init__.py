"""ORM models for the AI Workforce.

Importing this package registers every model on ``Base.metadata`` so that
Alembic autogenerate and ``Base.metadata.create_all`` see the full schema.
"""
from app.models.agent_timeline import AgentTimeline
from app.models.approval import Approval
from app.models.audit_log import AuditLog
from app.models.case import Case
from app.models.employee import Employee
from app.models.enums import (
    AgentEventType,
    AgentMode,
    AgentStatus,
    ApprovalEvent,
    ApprovalStatus,
    ApprovalType,
    CasePriority,
    CaseStatus,
    CaseType,
    RiskLevel,
    TaskStatus,
)
from app.models.kpi_definition import KpiDefinition
from app.models.permission import Permission
from app.models.task import Task

__all__ = [
    "Case",
    "Task",
    "AuditLog",
    "Employee",
    "Permission",
    "KpiDefinition",
    "AgentTimeline",
    "Approval",
    "CaseStatus",
    "CasePriority",
    "RiskLevel",
    "CaseType",
    "TaskStatus",
    "AgentStatus",
    "AgentMode",
    "AgentEventType",
    "ApprovalType",
    "ApprovalStatus",
    "ApprovalEvent",
]
