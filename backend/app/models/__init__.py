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
    AgentActivityType,
    AgentEventType,
    AgentMode,
    AgentStatus,
    ApprovalEvent,
    ApprovalStatus,
    ApprovalType,
    AuthorType,
    CasePriority,
    CaseRoomStatus,
    CaseRoomType,
    CaseStatus,
    CaseType,
    CumoraMode,
    DetectedProblemType,
    DiscussionThreadType,
    EffectivenessStatus,
    EvidenceStatus,
    HumanAction,
    IntegrationType,
    KnowledgeGapType,
    KnowledgeOperationType,
    KnowledgeProposalStatus,
    KnowledgePublicationStatus,
    KnowledgeQueryStatus,
    KnowledgeStatus,
    LessonStatus,
    MessageType,
    NotificationSeverity,
    NotificationType,
    OutboxStatus,
    ProposedChangeType,
    RecommendationStatus,
    RiskLevel,
    RootCauseCategory,
    SLALevel,
    SyncStatus,
    TaskStatus,
    WeKnoraMode,
    WorkflowEventType,
    WorkflowState,
)
from app.models.agent_activity import AgentActivity
from app.models.agent_learning_profile import AgentLearningProfile
from app.models.case_discussion import CaseDiscussion, DiscussionMessage
from app.models.case_room import CaseRoom
from app.models.cumora_channel_mapping import CumoraChannelMapping
from app.models.cumora_webhook_event import CumoraWebhookEvent
from app.models.evidence import Evidence
from app.models.integration_outbox_event import IntegrationOutboxEvent
from app.models.knowledge_access_scope import KnowledgeAccessScope
from app.models.knowledge_change_proposal import KnowledgeChangeProposal
from app.models.knowledge_effectiveness import KnowledgeEffectiveness
from app.models.knowledge_publication import KnowledgePublication
from app.models.knowledge_query import KnowledgeQuery
from app.models.knowledge_reference import KnowledgeReference
from app.models.kpi_definition import KpiDefinition
from app.models.lesson_candidate import LessonCandidate
from app.models.office_notification import OfficeNotification
from app.models.permission import Permission
from app.models.positive_example import PositiveExample
from app.models.recommendation import Recommendation
from app.models.task import Task
from app.models.workflow import Workflow
from app.models.workflow_event import WorkflowEvent

__all__ = [
    "Case",
    "Task",
    "AuditLog",
    "Employee",
    "Permission",
    "KpiDefinition",
    "AgentTimeline",
    "Approval",
    "KnowledgeReference",
    "KnowledgeQuery",
    "KnowledgeAccessScope",
    "KnowledgePublication",
    "KnowledgeChangeProposal",
    "KnowledgeEffectiveness",
    "Workflow",
    "WorkflowEvent",
    "Recommendation",
    "LessonCandidate",
    "Evidence",
    "AgentLearningProfile",
    "PositiveExample",
    "CaseRoom",
    "CaseDiscussion",
    "DiscussionMessage",
    "AgentActivity",
    "OfficeNotification",
    "IntegrationOutboxEvent",
    "CumoraChannelMapping",
    "CumoraWebhookEvent",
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
    "WeKnoraMode",
    "KnowledgeStatus",
    "KnowledgeQueryStatus",
    "KnowledgeOperationType",
    "KnowledgePublicationStatus",
    "WorkflowState",
    "WorkflowEventType",
    "SLALevel",
    "RecommendationStatus",
    "EvidenceStatus",
    "LessonStatus",
    "HumanAction",
    "DetectedProblemType",
    "RootCauseCategory",
    "KnowledgeGapType",
    "ProposedChangeType",
    "KnowledgeProposalStatus",
    "EffectivenessStatus",
    "CumoraMode",
    "CaseRoomType",
    "CaseRoomStatus",
    "SyncStatus",
    "DiscussionThreadType",
    "AuthorType",
    "MessageType",
    "AgentActivityType",
    "NotificationType",
    "NotificationSeverity",
    "OutboxStatus",
    "IntegrationType",
]
