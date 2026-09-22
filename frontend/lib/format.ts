import type {
  AgentStatus,
  ApprovalStatus,
  CasePriority,
  CaseStatus,
  KnowledgePublicationStatus,
  KnowledgeStatus,
  LessonStatus,
  RiskLevel,
  SLALevel,
  TaskStatus,
  WorkflowState,
} from "@/types";

export type BadgeTone =
  | "green"
  | "red"
  | "amber"
  | "orange"
  | "blue"
  | "teal"
  | "purple"
  | "gray";

export function caseStatusTone(status: CaseStatus): BadgeTone {
  switch (status) {
    case "CLOSED":
      return "green";
    case "REJECTED":
      return "red";
    case "NEW":
      return "blue";
    case "CLASSIFIED":
      return "purple";
    case "ASSIGNED":
      return "teal";
    case "COLLECTING_EVIDENCE":
      return "orange";
    case "REVIEW":
      return "amber";
    case "APPROVAL":
      return "blue";
    case "EXECUTION":
      return "purple";
    default:
      return "gray";
  }
}

export function taskStatusTone(status: TaskStatus): BadgeTone {
  switch (status) {
    case "DONE":
      return "green";
    case "BLOCKED":
      return "red";
    case "IN_PROGRESS":
      return "teal";
    case "OPEN":
      return "blue";
    case "WAITING":
      return "amber";
    case "CANCELLED":
      return "gray";
    default:
      return "gray";
  }
}

export function priorityTone(priority: CasePriority): BadgeTone {
  switch (priority) {
    case "CRITICAL":
      return "red";
    case "URGENT":
      return "orange";
    case "HIGH":
      return "amber";
    case "NORMAL":
      return "blue";
    case "LOW":
      return "gray";
    default:
      return "gray";
  }
}

export function riskTone(risk: RiskLevel): BadgeTone {
  switch (risk) {
    case "L5":
      return "red";
    case "L4":
      return "orange";
    case "L3":
      return "amber";
    case "L2":
      return "teal";
    case "L1":
      return "green";
    default:
      return "gray";
  }
}

export function agentStatusTone(status: AgentStatus): BadgeTone {
  switch (status) {
    case "ACTIVE":
      return "green";
    case "PAUSED":
      return "amber";
    case "TRAINING":
      return "blue";
    case "DISABLED":
      return "gray";
    case "ERROR":
      return "red";
    default:
      return "gray";
  }
}

export function approvalStatusTone(status: ApprovalStatus): BadgeTone {
  switch (status) {
    case "APPROVED":
      return "green";
    case "REJECTED":
      return "red";
    case "NEED_INFORMATION":
      return "orange";
    case "UNDER_REVIEW":
      return "blue";
    case "PENDING":
      return "amber";
    case "EXPIRED":
      return "gray";
    case "CANCELLED":
      return "gray";
    default:
      return "gray";
  }
}

export function knowledgeStatusTone(status: KnowledgeStatus): BadgeTone {
  switch (status) {
    case "APPROVED":
      return "green";
    case "UNDER_REVIEW":
      return "blue";
    case "DRAFT":
      return "amber";
    case "SUPERSEDED":
      return "purple";
    case "ARCHIVED":
      return "gray";
    case "UNKNOWN":
      return "gray";
    default:
      return "gray";
  }
}

export function publicationStatusTone(status: KnowledgePublicationStatus): BadgeTone {
  switch (status) {
    case "PUBLISHED":
      return "green";
    case "FAILED":
      return "red";
    case "IN_PROGRESS":
      return "blue";
    case "PENDING":
      return "amber";
    case "CANCELLED":
      return "gray";
    default:
      return "gray";
  }
}

export function workflowStateTone(state: WorkflowState): BadgeTone {
  switch (state) {
    case "CLOSED":
    case "APPROVED":
    case "EXECUTED":
      return "green";
    case "REJECTED":
      return "red";
    case "APPROVAL_PENDING":
    case "LESSON_PENDING":
    case "KNOWLEDGE_UPDATE_PENDING":
      return "amber";
    case "COLLECTING_EVIDENCE":
    case "KNOWLEDGE_REVIEW":
      return "orange";
    case "RECOMMENDATION_READY":
      return "blue";
    case "ASSIGNED":
      return "teal";
    case "CLASSIFIED":
      return "purple";
    case "NEW":
      return "blue";
    default:
      return "gray";
  }
}

export function slaLevelTone(level: SLALevel): BadgeTone {
  switch (level) {
    case "CRITICAL":
      return "red";
    case "RED":
      return "orange";
    case "YELLOW":
      return "amber";
    case "NONE":
      return "gray";
    default:
      return "gray";
  }
}

export function lessonStatusTone(status: LessonStatus): BadgeTone {
  switch (status) {
    case "APPROVED_FOR_KNOWLEDGE_PROPOSAL":
    case "MERGED":
      return "green";
    case "REJECTED":
      return "red";
    case "UNDER_REVIEW":
      return "blue";
    case "TRIAGED":
      return "purple";
    case "NEED_INFORMATION":
    case "PROPOSED":
      return "amber";
    case "DUPLICATE":
      return "orange";
    case "ARCHIVED":
      return "gray";
    default:
      return "gray";
  }
}

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "—";
  return d.toLocaleString(undefined, {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatDateShort(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "—";
  return d.toLocaleDateString(undefined, {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  });
}
