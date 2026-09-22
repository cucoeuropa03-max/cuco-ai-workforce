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
