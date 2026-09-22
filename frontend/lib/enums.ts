import type { CaseStatus } from "@/types";

export const CASE_TYPES = [
  "RETURN",
  "REFUND",
  "DISPUTE",
  "KNOWLEDGE",
  "OTHER",
] as const;

export const CASE_STATUSES = [
  "NEW",
  "CLASSIFIED",
  "ASSIGNED",
  "COLLECTING_EVIDENCE",
  "REVIEW",
  "APPROVAL",
  "EXECUTION",
  "CLOSED",
  "REJECTED",
] as const;

export const CASE_PRIORITIES = [
  "LOW",
  "NORMAL",
  "HIGH",
  "URGENT",
  "CRITICAL",
] as const;

export const RISK_LEVELS = ["L1", "L2", "L3", "L4", "L5"] as const;

export const TASK_STATUSES = [
  "OPEN",
  "IN_PROGRESS",
  "WAITING",
  "BLOCKED",
  "DONE",
  "CANCELLED",
] as const;

export const KANBAN_COLUMNS = [
  "OPEN",
  "IN_PROGRESS",
  "WAITING",
  "BLOCKED",
  "DONE",
] as const;

export const PLATFORMS = ["Miravia", "AliExpress", "Odoo", "Manual"] as const;

export const AGENT_STATUSES = [
  "ACTIVE",
  "PAUSED",
  "TRAINING",
  "DISABLED",
  "ERROR",
] as const;

export const AGENT_MODES = [
  "DRAFT_ONLY",
  "REVIEW_ONLY",
  "HUMAN_CONTROLLED",
] as const;

export const APPROVAL_TYPES = [
  "RETURN_APPROVAL",
  "REFUND_APPROVAL",
  "DISPUTE_APPROVAL",
  "KNOWLEDGE_APPROVAL",
] as const;

export const APPROVAL_STATUSES = [
  "PENDING",
  "UNDER_REVIEW",
  "APPROVED",
  "REJECTED",
  "NEED_INFORMATION",
  "EXPIRED",
  "CANCELLED",
] as const;

export const KNOWLEDGE_STATUSES = [
  "DRAFT",
  "UNDER_REVIEW",
  "APPROVED",
  "SUPERSEDED",
  "ARCHIVED",
  "UNKNOWN",
] as const;

export const KNOWLEDGE_QUERY_STATUSES = [
  "SUCCESS",
  "NO_RELIABLE_KNOWLEDGE",
  "KNOWLEDGE_CONFLICT",
  "KNOWLEDGE_SERVICE_UNAVAILABLE",
  "ACCESS_DENIED",
  "ERROR",
] as const;

export const KNOWLEDGE_PUBLICATION_STATUSES = [
  "PENDING",
  "IN_PROGRESS",
  "PUBLISHED",
  "FAILED",
  "CANCELLED",
] as const;

export const KNOWLEDGE_OPERATION_TYPES = ["CREATE_DRAFT", "PUBLISH"] as const;

export const LANGUAGES = ["es", "en", "zh"] as const;

export const WORKFLOW_STATES = [
  "NEW",
  "CLASSIFIED",
  "ASSIGNED",
  "COLLECTING_EVIDENCE",
  "KNOWLEDGE_REVIEW",
  "RECOMMENDATION_READY",
  "APPROVAL_PENDING",
  "APPROVED",
  "REJECTED",
  "EXECUTED",
  "LESSON_PENDING",
  "KNOWLEDGE_UPDATE_PENDING",
  "CLOSED",
] as const;

export const SLA_LEVELS = ["NONE", "YELLOW", "RED", "CRITICAL"] as const;

export const RECOMMENDATION_STATUSES = ["PENDING", "ACCEPTED", "MODIFIED", "REJECTED"] as const;

export const LESSON_STATUSES = [
  "PROPOSED",
  "TRIAGED",
  "DUPLICATE",
  "UNDER_REVIEW",
  "NEED_INFORMATION",
  "APPROVED_FOR_KNOWLEDGE_PROPOSAL",
  "REJECTED",
  "MERGED",
  "ARCHIVED",
] as const;

export const HUMAN_ACTIONS = [
  "APPROVED_UNCHANGED",
  "APPROVED_WITH_EDIT",
  "REJECTED",
  "NEED_MORE_INFORMATION",
  "ESCALATED",
  "DEFERRED",
  "CANCELLED",
  "EXECUTED_DIFFERENT_ACTION",
] as const;

export const KNOWLEDGE_PROPOSAL_STATUSES = [
  "DRAFT",
  "READY_FOR_REVIEW",
  "APPROVAL_PENDING",
  "APPROVED",
  "REJECTED",
  "PUBLICATION_PENDING",
  "PUBLISHED",
  "PUBLICATION_FAILED",
  "CANCELLED",
] as const;

/** Allowed next statuses for a case (mirrors the backend state machine). */
export const CASE_TRANSITIONS: Record<CaseStatus, CaseStatus[]> = {
  NEW: ["CLASSIFIED", "ASSIGNED", "REJECTED"],
  CLASSIFIED: ["ASSIGNED", "REJECTED"],
  ASSIGNED: ["COLLECTING_EVIDENCE", "REJECTED"],
  COLLECTING_EVIDENCE: ["REVIEW", "REJECTED"],
  REVIEW: ["APPROVAL", "REJECTED"],
  APPROVAL: ["EXECUTION", "CLOSED", "REJECTED"],
  EXECUTION: ["CLOSED"],
  CLOSED: [],
  REJECTED: [],
};
