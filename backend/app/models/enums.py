"""Enumerations shared by the Case Management Engine models."""
from enum import Enum


class CaseStatus(str, Enum):
    NEW = "NEW"
    CLASSIFIED = "CLASSIFIED"
    ASSIGNED = "ASSIGNED"
    COLLECTING_EVIDENCE = "COLLECTING_EVIDENCE"
    REVIEW = "REVIEW"
    APPROVAL = "APPROVAL"
    EXECUTION = "EXECUTION"
    CLOSED = "CLOSED"
    REJECTED = "REJECTED"


class CasePriority(str, Enum):
    LOW = "LOW"
    NORMAL = "NORMAL"
    HIGH = "HIGH"
    URGENT = "URGENT"
    CRITICAL = "CRITICAL"


class RiskLevel(str, Enum):
    L1 = "L1"
    L2 = "L2"
    L3 = "L3"
    L4 = "L4"
    L5 = "L5"


class CaseType(str, Enum):
    RETURN = "RETURN"
    REFUND = "REFUND"
    DISPUTE = "DISPUTE"
    KNOWLEDGE = "KNOWLEDGE"
    OTHER = "OTHER"


class TaskStatus(str, Enum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    WAITING = "WAITING"
    BLOCKED = "BLOCKED"
    DONE = "DONE"
    CANCELLED = "CANCELLED"


class AgentStatus(str, Enum):
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    TRAINING = "TRAINING"
    DISABLED = "DISABLED"
    ERROR = "ERROR"


class AgentMode(str, Enum):
    DRAFT_ONLY = "DRAFT_ONLY"
    REVIEW_ONLY = "REVIEW_ONLY"
    HUMAN_CONTROLLED = "HUMAN_CONTROLLED"


class AgentEventType(str, Enum):
    STATUS_CHANGE = "STATUS_CHANGE"
    ASSIGNMENT = "ASSIGNMENT"
    PERMISSION_CHANGE = "PERMISSION_CHANGE"
    CASE_ASSIGNMENT = "CASE_ASSIGNMENT"


class ApprovalType(str, Enum):
    RETURN_APPROVAL = "RETURN_APPROVAL"
    REFUND_APPROVAL = "REFUND_APPROVAL"
    DISPUTE_APPROVAL = "DISPUTE_APPROVAL"
    KNOWLEDGE_APPROVAL = "KNOWLEDGE_APPROVAL"


class ApprovalStatus(str, Enum):
    PENDING = "PENDING"
    UNDER_REVIEW = "UNDER_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    NEED_INFORMATION = "NEED_INFORMATION"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"


class ApprovalEvent(str, Enum):
    APPROVAL_CREATED = "APPROVAL_CREATED"
    APPROVAL_ASSIGNED = "APPROVAL_ASSIGNED"
    APPROVAL_APPROVED = "APPROVAL_APPROVED"
    APPROVAL_REJECTED = "APPROVAL_REJECTED"
    APPROVAL_EXPIRED = "APPROVAL_EXPIRED"
    APPROVAL_MORE_INFO = "APPROVAL_MORE_INFO"
    GOVERNANCE_VIOLATION = "GOVERNANCE_VIOLATION"


class WeKnoraMode(str, Enum):
    """How the CUCO workbench talks to WeKnora."""
    MOCK = "MOCK"
    LOCAL = "LOCAL"
    REMOTE = "REMOTE"
    DISABLED = "DISABLED"


class KnowledgeStatus(str, Enum):
    """Unified knowledge lifecycle status mapped from WeKnora metadata."""
    DRAFT = "DRAFT"
    UNDER_REVIEW = "UNDER_REVIEW"
    APPROVED = "APPROVED"
    SUPERSEDED = "SUPERSEDED"
    ARCHIVED = "ARCHIVED"
    UNKNOWN = "UNKNOWN"


class KnowledgeQueryStatus(str, Enum):
    """Outcome of a knowledge search (mirrors the spec's safe-degradation states)."""
    SUCCESS = "SUCCESS"
    NO_RELIABLE_KNOWLEDGE = "NO_RELIABLE_KNOWLEDGE"
    KNOWLEDGE_CONFLICT = "KNOWLEDGE_CONFLICT"
    KNOWLEDGE_SERVICE_UNAVAILABLE = "KNOWLEDGE_SERVICE_UNAVAILABLE"
    ACCESS_DENIED = "ACCESS_DENIED"
    ERROR = "ERROR"


class KnowledgeOperationType(str, Enum):
    """The controlled write operation a publication performs in WeKnora."""
    CREATE_DRAFT = "CREATE_DRAFT"
    PUBLISH = "PUBLISH"


class KnowledgePublicationStatus(str, Enum):
    """Publication lifecycle — kept separate from Approval status by design."""
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    PUBLISHED = "PUBLISHED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"

