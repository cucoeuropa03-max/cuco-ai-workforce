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
