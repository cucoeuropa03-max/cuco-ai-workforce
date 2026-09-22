export type CaseStatus =
  | "NEW"
  | "CLASSIFIED"
  | "ASSIGNED"
  | "COLLECTING_EVIDENCE"
  | "REVIEW"
  | "APPROVAL"
  | "EXECUTION"
  | "CLOSED"
  | "REJECTED";

export type CasePriority = "LOW" | "NORMAL" | "HIGH" | "URGENT" | "CRITICAL";

export type RiskLevel = "L1" | "L2" | "L3" | "L4" | "L5";

export type CaseType = "RETURN" | "REFUND" | "DISPUTE" | "KNOWLEDGE" | "OTHER";

export type TaskStatus =
  | "OPEN"
  | "IN_PROGRESS"
  | "WAITING"
  | "BLOCKED"
  | "DONE"
  | "CANCELLED";

export interface Case {
  id: number;
  case_number: string;
  title: string;
  description: string | null;
  platform: string | null;
  case_type: CaseType;
  risk_level: RiskLevel;
  status: CaseStatus;
  priority: CasePriority;
  owner: string | null;
  assigned_agent: string | null;
  created_by: string | null;
  created_at: string;
  updated_at: string;
  closed_at: string | null;
  version: number;
}

export interface CaseCreateInput {
  title: string;
  description?: string | null;
  platform?: string | null;
  case_type?: CaseType;
  risk_level?: RiskLevel;
  priority?: CasePriority;
  owner?: string | null;
  assigned_agent?: string | null;
}

export interface Task {
  id: number;
  task_number: string;
  case_id: number;
  title: string;
  description: string | null;
  status: TaskStatus;
  priority: CasePriority;
  owner: string | null;
  assigned_to: string | null;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
  version: number;
}

export interface AuditLog {
  id: number;
  entity_type: string;
  entity_id: number;
  action: string;
  before_data: Record<string, unknown> | null;
  after_data: Record<string, unknown> | null;
  performed_by: string | null;
  timestamp: string;
  request_id: string | null;
}

export interface CaseListResponse {
  items: Case[];
  total: number;
}

export interface TaskListResponse {
  items: Task[];
  total: number;
}

export interface AuditListResponse {
  items: AuditLog[];
  total: number;
}

export interface HealthResponse {
  status: string;
  database: string;
}

export interface NavItem {
  href: string;
  label: string;
  icon: string;
}
