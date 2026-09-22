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

