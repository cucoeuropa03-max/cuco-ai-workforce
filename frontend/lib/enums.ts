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
