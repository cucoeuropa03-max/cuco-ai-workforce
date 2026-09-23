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

export type AgentStatus = "ACTIVE" | "PAUSED" | "TRAINING" | "DISABLED" | "ERROR";
export type AgentMode = "DRAFT_ONLY" | "REVIEW_ONLY" | "HUMAN_CONTROLLED";
export type AgentEventType = "STATUS_CHANGE" | "ASSIGNMENT" | "PERMISSION_CHANGE" | "CASE_ASSIGNMENT";

export interface Employee {
  id: number;
  employee_code: string;
  name: string;
  department: string;
  description: string | null;
  manager_id: number | null;
  manager_name: string | null;
  status: AgentStatus;
  mode: AgentMode;
  responsibilities: string[] | null;
  restrictions: string[] | null;
  created_at: string;
  updated_at: string;
  version: number;
}

export interface EmployeeListResponse {
  items: Employee[];
  total: number;
}

export interface Permission {
  permission_code: string;
  name: string;
  description: string | null;
}

export interface AgentCapabilities {
  responsibilities: string[];
  restrictions: string[];
}

export interface AgentTimeline {
  id: number;
  employee_id: number;
  event_type: AgentEventType;
  description: string | null;
  data: Record<string, unknown> | null;
  timestamp: string;
}

export interface KpiDefinition {
  id: number;
  employee_id: number;
  name: string;
  description: string | null;
}

export interface TaskCreateInput {
  case_id: number;
  title: string;
  description?: string | null;
  status?: TaskStatus;
  priority?: CasePriority;
  owner?: string | null;
  assigned_to?: string | null;
}

export type ApprovalType =
  | "RETURN_APPROVAL"
  | "REFUND_APPROVAL"
  | "DISPUTE_APPROVAL"
  | "KNOWLEDGE_APPROVAL";

export type ApprovalStatus =
  | "PENDING"
  | "UNDER_REVIEW"
  | "APPROVED"
  | "REJECTED"
  | "NEED_INFORMATION"
  | "EXPIRED"
  | "CANCELLED";

export interface Approval {
  id: number;
  approval_number: string;
  approval_type: ApprovalType;
  title: string;
  summary: string | null;
  description: string | null;
  case_id: number | null;
  created_by: string | null;
  created_by_agent: string | null;
  assigned_reviewer: string | null;
  status: ApprovalStatus;
  risk_level: RiskLevel;
  priority: CasePriority;
  amount: number | null;
  currency: string;
  decision: string | null;
  decision_comment: string | null;
  requested_at: string;
  approved_at: string | null;
  rejected_at: string | null;
  expires_at: string | null;
  payload: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
  version: number;
}

export interface ApprovalListResponse {
  items: Approval[];
  total: number;
}

export interface ApprovalCreateInput {
  approval_type: ApprovalType;
  title: string;
  summary?: string | null;
  description?: string | null;
  case_id?: number | null;
  created_by?: string | null;
  created_by_agent?: string | null;
  assigned_reviewer?: string | null;
  risk_level?: RiskLevel;
  priority?: CasePriority;
  amount?: number | null;
  currency?: string;
  expires_at?: string | null;
  payload?: Record<string, unknown>;
}

export interface ApprovalDecisionInput {
  actor_type?: string;
  comment?: string | null;
  reviewer?: string | null;
}

// ---- Phase 4: WeKnora Knowledge ----

export type KnowledgeStatus =
  | "DRAFT"
  | "UNDER_REVIEW"
  | "APPROVED"
  | "SUPERSEDED"
  | "ARCHIVED"
  | "UNKNOWN";

export type KnowledgeQueryStatus =
  | "SUCCESS"
  | "NO_RELIABLE_KNOWLEDGE"
  | "KNOWLEDGE_CONFLICT"
  | "KNOWLEDGE_SERVICE_UNAVAILABLE"
  | "ACCESS_DENIED"
  | "ERROR";

export type KnowledgePublicationStatus =
  | "PENDING"
  | "IN_PROGRESS"
  | "PUBLISHED"
  | "FAILED"
  | "CANCELLED";

export type KnowledgeOperationType = "CREATE_DRAFT" | "PUBLISH";

export interface WeKnoraHealth {
  mode: string;
  available: boolean;
  healthy: boolean;
  latency_ms: number | null;
  message: string | null;
  workspace_configured: boolean;
  write_enabled: boolean;
}

export interface WeKnoraKnowledgeBase {
  knowledge_base_id: string;
  workspace_id: string | null;
  name: string;
  description: string | null;
  document_count: number | null;
  scope_code: string | null;
}

export interface KnowledgeHit {
  external_knowledge_id: string;
  external_knowledge_base_id: string;
  title: string;
  scope_code: string | null;
  version: string | null;
  status: KnowledgeStatus;
  source_url: string | null;
  source_type: string | null;
  quoted_text: string;
  relevance_score: number;
  conflicting: boolean;
}

export interface KnowledgeReference {
  id: number;
  case_id: number | null;
  agent_id: number | null;
  query_id: number | null;
  external_knowledge_id: string;
  external_knowledge_base_id: string | null;
  title: string;
  scope_code: string | null;
  knowledge_version: string | null;
  knowledge_status: KnowledgeStatus;
  source_url: string | null;
  source_type: string | null;
  quoted_text: string | null;
  relevance_score: number;
  content_hash: string | null;
  retrieved_at: string;
  created_at: string;
  updated_at: string;
  version: number;
}

export interface KnowledgeQuery {
  id: number;
  query_number: string;
  case_id: number | null;
  agent_id: number | null;
  search_text: string;
  platform: string | null;
  case_type: CaseType | null;
  language: string | null;
  requested_scopes: string[] | null;
  applied_scopes: string[] | null;
  result_count: number;
  status: KnowledgeQueryStatus;
  latency_ms: number | null;
  error_code: string | null;
  created_at: string;
  updated_at: string;
  version: number;
}

export interface KnowledgeSearchResult {
  status: KnowledgeQueryStatus;
  message: string | null;
  query_id: number;
  query_number: string;
  applied_scopes: string[];
  hits: KnowledgeHit[];
  references: KnowledgeReference[];
  latency_ms: number | null;
}

export interface AgentKnowledgeScope {
  scope_code: string;
  display_name: string | null;
  can_search: boolean;
  can_view_source: boolean;
  can_propose_change: boolean;
  can_publish: boolean;
  source: string;
}

export interface KnowledgeCollection {
  local_scope_code: string;
  display_name: string | null;
  external_workspace_id: string | null;
  external_knowledge_base_id: string | null;
  allowed_agents: string[];
  allowed_case_types: string[];
  allowed_platforms: string[];
  allowed_languages: string[];
  minimum_status: string | null;
  searchable: boolean;
  writable: boolean;
  requires_approval: boolean;
  description: string | null;
  configured: boolean;
}

export interface KnowledgePublication {
  id: number;
  publication_number: string;
  approval_id: number | null;
  lesson_reference: string | null;
  target_scope_code: string;
  operation_type: KnowledgeOperationType;
  payload_hash: string | null;
  external_operation_id: string | null;
  status: KnowledgePublicationStatus;
  requested_by: string | null;
  published_by: string | null;
  requested_at: string;
  published_at: string | null;
  error_code: string | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
  version: number;
}

export interface CaseKnowledgeResponse {
  queries: KnowledgeQuery[];
  references: KnowledgeReference[];
  service_status: WeKnoraHealth;
}

export interface ChangeProposalResponse {
  approval: Approval;
  publication: KnowledgePublication;
}

// ---- Phase 5: AI Workflow Engine ----

export type WorkflowState =
  | "NEW"
  | "CLASSIFIED"
  | "ASSIGNED"
  | "COLLECTING_EVIDENCE"
  | "KNOWLEDGE_REVIEW"
  | "RECOMMENDATION_READY"
  | "APPROVAL_PENDING"
  | "APPROVED"
  | "REJECTED"
  | "EXECUTED"
  | "LESSON_PENDING"
  | "KNOWLEDGE_UPDATE_PENDING"
  | "CLOSED";

export type WorkflowEventType =
  | "STATE_CHANGE"
  | "ASSIGNMENT"
  | "KNOWLEDGE_SEARCH"
  | "EVIDENCE_ADDED"
  | "RECOMMENDATION_CREATED"
  | "APPROVAL_TRIGGERED"
  | "HUMAN_DECISION"
  | "LESSON_CANDIDATE"
  | "ESCALATION"
  | "SLA_ALERT";

export type SLALevel = "NONE" | "YELLOW" | "RED" | "CRITICAL";

export type RecommendationStatus = "PENDING" | "ACCEPTED" | "MODIFIED" | "REJECTED";

export type LessonCandidateStatus = "PENDING" | "ACCEPTED" | "REJECTED";

export type EvidenceStatus = "REQUIRED" | "PROVIDED";

export interface Workflow {
  id: number;
  case_id: number;
  current_state: WorkflowState;
  assigned_agent: string | null;
  escalation_level: number;
  escalation_reason: string | null;
  sla_due_at: string | null;
  sla_level: SLALevel;
  started_at: string;
  closed_at: string | null;
  created_at: string;
  updated_at: string;
  version: number;
}

export interface WorkflowEvent {
  id: number;
  workflow_id: number;
  case_id: number;
  event_type: WorkflowEventType;
  from_state: WorkflowState | null;
  to_state: WorkflowState | null;
  description: string | null;
  data: Record<string, unknown> | null;
  performed_by: string | null;
  timestamp: string;
}

export interface EvidenceItem {
  id: number;
  case_id: number;
  name: string;
  status: EvidenceStatus;
  note: string | null;
  provided_by: string | null;
  created_at: string;
  updated_at: string;
  version: number;
}

export interface Recommendation {
  id: number;
  case_id: number;
  agent_id: number | null;
  recommendation: string;
  confidence: number;
  risk_level: RiskLevel;
  knowledge_refs: unknown[] | null;
  status: RecommendationStatus;
  created_by: string | null;
  decided_by: string | null;
  decided_at: string | null;
  created_at: string;
  updated_at: string;
  version: number;
}

export interface LessonCandidate {
  id: number;
  case_id: number;
  recommendation_id: number | null;
  human_modification: string | null;
  proposed_change: string | null;
  target_scope_code: string | null;
  status: LessonCandidateStatus;
  created_by: string | null;
  created_at: string;
  updated_at: string;
  version: number;
}

export interface WorkflowDetail {
  workflow: Workflow;
  events: WorkflowEvent[];
  evidence: EvidenceItem[];
  recommendation: Recommendation | null;
  lesson_candidates: LessonCandidate[];
}

export interface WorkflowListResponse {
  items: Workflow[];
  total: number;
}

export interface LessonCandidateListResponse {
  items: LessonCandidate[];
  total: number;
}

// ---- Phase 6: Controlled Learning System ----

export type LessonStatus =
  | "PROPOSED"
  | "TRIAGED"
  | "DUPLICATE"
  | "UNDER_REVIEW"
  | "NEED_INFORMATION"
  | "APPROVED_FOR_KNOWLEDGE_PROPOSAL"
  | "REJECTED"
  | "MERGED"
  | "ARCHIVED";

export type HumanAction =
  | "APPROVED_UNCHANGED"
  | "APPROVED_WITH_EDIT"
  | "REJECTED"
  | "NEED_MORE_INFORMATION"
  | "ESCALATED"
  | "DEFERRED"
  | "CANCELLED"
  | "EXECUTED_DIFFERENT_ACTION";

export type KnowledgeProposalStatus =
  | "DRAFT"
  | "READY_FOR_REVIEW"
  | "APPROVAL_PENDING"
  | "APPROVED"
  | "REJECTED"
  | "PUBLICATION_PENDING"
  | "PUBLISHED"
  | "PUBLICATION_FAILED"
  | "CANCELLED";

export type EffectivenessStatus = "PENDING" | "IN_PROGRESS" | "COMPLETED" | "INSUFFICIENT_DATA";

export interface Lesson {
  id: number;
  lesson_number: string;
  source_case_id: number;
  source_workflow_id: number | null;
  source_recommendation_id: number | null;
  source_approval_id: number | null;
  agent_id: number | null;
  platform: string | null;
  case_type: CaseType | null;
  sop_code: string | null;
  title: string;
  summary: string | null;
  original_ai_output: string | null;
  human_final_output: string | null;
  human_action: HumanAction | null;
  human_feedback: string | null;
  correction_reason: string | null;
  difference_summary: string | null;
  detected_problem_type: string | null;
  root_cause_category: string | null;
  knowledge_gap_type: string | null;
  proposed_change_type: string | null;
  proposed_change_summary: string | null;
  proposed_content: string | null;
  target_knowledge_scope: string | null;
  target_knowledge_id: string | null;
  target_knowledge_version: string | null;
  knowledge_references: unknown[] | null;
  risk_level: RiskLevel;
  confidence: number;
  occurrence_count: number;
  duplicate_group_id: string | null;
  status: LessonStatus;
  review_owner: string | null;
  review_comment: string | null;
  created_at: string;
  updated_at: string;
}

export interface LessonListResponse {
  items: Lesson[];
  total: number;
}

export interface LessonGenerateResponse {
  kind: string;
  lesson: Lesson | null;
  difference_summary: string | null;
  problem_type: string | null;
}

export interface KnowledgeChangeProposal {
  id: number;
  proposal_number: string;
  source_lesson_id: number | null;
  source_case_id: number | null;
  proposed_by_agent_id: number | null;
  proposal_type: string;
  target_scope_code: string;
  target_external_knowledge_id: string | null;
  target_version: string | null;
  title: string;
  current_content_summary: string | null;
  proposed_content: string | null;
  change_summary: string | null;
  business_reason: string | null;
  risk_level: RiskLevel;
  status: KnowledgeProposalStatus;
  payload_hash: string | null;
  approval_id: number | null;
  publication_id: number | null;
  created_at: string;
  updated_at: string;
}

export interface KnowledgeChangeProposalListResponse {
  items: KnowledgeChangeProposal[];
  total: number;
}

export interface AgentLearningProfile {
  id: number;
  agent_id: number;
  total_reviewed_recommendations: number;
  approved_unchanged_count: number;
  approved_with_edit_count: number;
  rejected_count: number;
  need_information_count: number;
  escalated_count: number;
  lesson_candidate_count: number;
  approved_lesson_count: number;
  rejected_lesson_count: number;
  missed_escalation_count: number;
  unauthorized_action_attempt_count: number;
  knowledge_gap_count: number;
  classification_error_count: number;
  sop_selection_error_count: number;
  risk_assessment_error_count: number;
  last_learning_activity_at: string | null;
}

export interface LearningMetrics {
  recommendation_review_count: number;
  human_acceptance_rate: number;
  human_edit_rate: number;
  rejection_rate: number;
  lesson_candidate_rate: number;
  recurring_error_count: number;
  knowledge_gap_count: number;
  missed_escalation_count: number;
  unauthorized_action_attempt_count: number;
  lesson_approval_rate: number;
  knowledge_proposal_count: number;
  knowledge_publication_success_rate: number;
  demo: boolean;
}

export interface LearningSummary {
  pending_lessons: number;
  under_review: number;
  need_information: number;
  duplicate_lessons: number;
  approved_for_proposal: number;
  proposals_pending_approval: number;
  publication_failures: number;
  recurring_errors: number;
  knowledge_gaps: number;
  missed_escalations: number;
  unauthorized_action_attempts: number;
  demo: boolean;
}

export interface KnowledgeEffectiveness {
  id: number;
  publication_id: number | null;
  knowledge_scope: string | null;
  knowledge_version: string | null;
  problem_type: string | null;
  cases_before_count: number;
  errors_before_count: number;
  cases_after_count: number;
  errors_after_count: number;
  recurrence_delta: number;
  status: EffectivenessStatus;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

// ---- Phase 8: LLM Intelligence Layer ----
export interface LLMProvider {
  provider: string;
  mode: string;
  available: boolean;
  healthy: boolean;
  configured: boolean;
  enabled: boolean;
  circuit_state: string | null;
  base_url_configured: boolean;
  api_key_configured: boolean;
  priority: number;
  last_health_check_at: string | null;
  last_error_code: string | null;
  message: string | null;
}

export interface LLMModel {
  id: number;
  provider_code: string;
  model_id: string;
  display_name: string | null;
  enabled: boolean;
  quality_tier: string | null;
  cost_tier: string | null;
  latency_tier: string | null;
  max_input_tokens: number | null;
  max_output_tokens: number | null;
  supports_structured_output: boolean;
  supports_tools: boolean;
  supports_streaming: boolean;
  fallback_model_id: string | null;
  allowed_agents: string[] | null;
  allowed_task_types: string[] | null;
  priority: number;
}

export interface RoutingPolicy {
  id: number;
  version: number;
  agent_id: number | null;
  task_type: string;
  primary_provider: string | null;
  primary_model_id: string | null;
  fallback_provider: string | null;
  fallback_model_id: string | null;
  required_capabilities: string[];
  human_review_required: boolean;
  knowledge_required: boolean;
  structured_output_required: boolean;
  reasoning_mode: string;
  enabled: boolean;
}

export interface PromptTemplate {
  id: number;
  template_code: string;
  name: string;
  description: string | null;
  task_type: string;
  language: string;
  template_version: string;
  status: string;
  is_demo: boolean;
  approved_by: string | null;
  effective_at: string | null;
}

export interface LLMTrace {
  id: number;
  trace_id: string;
  request_id: string;
  case_id: number | null;
  agent_id: number | null;
  task_type: string | null;
  provider: string | null;
  model_id: string | null;
  schema_valid: boolean | null;
  governance_valid: boolean | null;
  citations_valid: boolean | null;
  status: string;
  error_code: string | null;
}

export interface LLMUsageRecord {
  id: number;
  provider: string;
  model_id: string;
  agent_id: number | null;
  case_id: number | null;
  task_type: string | null;
  input_tokens: number;
  output_tokens: number;
  cached_tokens: number;
  estimated_cost: number | null;
  currency: string;
  latency_ms: number;
  status: string;
  fallback_used: boolean;
}

export interface LLMUsageSummary {
  requests: number;
  input_tokens: number;
  output_tokens: number;
  estimated_cost: number | null;
}

export interface LLMSafetyEvent {
  id: number;
  trace_id: string | null;
  case_id: number | null;
  event_type: string;
  severity: string;
  description: string;
  created_at: string;
}

export interface LLMHealthSummary {
  providers: LLMProvider[];
  open_circuit_count: number;
  total_providers: number;
  healthy_providers: number;
}

// ---- Phase 9: Human Interaction Hub ----
export interface HumanChannel {
  channel: string;
  mode: string;
  available: boolean;
  healthy: boolean;
  configured: boolean;
  message: string | null;
}

export interface HumanUser {
  id: number;
  user_code: string;
  name: string;
  email: string | null;
  phone: string | null;
  role: string;
  status: string;
}

export interface HumanNotification {
  id: number;
  notification_code: string;
  human_user_id: number;
  category: string;
  priority: string;
  subject: string;
  body: string;
  entity_type: string | null;
  entity_id: number | null;
  approval_id: number | null;
  task_id: number | null;
  status: string;
  created_at: string;
}

export interface ChannelInboundEvent {
  id: number;
  event_id: string;
  channel_code: string;
  action: string;
  human_user_id: number | null;
  entity_type: string | null;
  entity_id: number | null;
  received_at: string;
  status: string;
}

// ---- Phase 10: Execution Governance Layer ----
export interface ExecutionRequest {
  id: number;
  execution_number: string;
  action_code: string;
  status: string;
  risk_level: string;
  decision_reason: string | null;
}

export interface ExecutionAction {
  id: number;
  action_code: string;
  display_name: string;
  domain: string;
  channel: string;
  operation_type: string;
  risk_level: string;
  approval_required: boolean;
  final_human_confirmation: boolean;
  enabled: boolean;
}

export interface ExecutionDashboard {
  requests_total: number;
  by_status: Record<string, number>;
}

export interface BrowserHealth {
  mode: string;
  available: boolean;
  healthy: boolean;
  installed: boolean;
  message: string | null;
}

export interface BrowserSession {
  id: number;
  session_code: string;
  status: string;
  agent_id: number | null;
  case_id: number | null;
}

// ---- Phase 11: Marketplace Interaction Layer ----
export interface MarketplaceProfile {
  platform: string;
  profile_code: string;
  status: string;
  allowed_actions: string[] | null;
  allowed_domains: string[] | null;
}

export interface MarketplaceSkill {
  skill_code: string;
  platform: string;
  domain: string;
  action_code: string;
  description: string | null;
  enabled: boolean;
}

export interface MarketplaceChange {
  id: number;
  platform: string;
  change_type: string;
  description: string;
  severity: string;
}

export interface MarketplaceDashboard {
  profiles: number;
  skills: number;
  change_alerts: number;
  platforms: string[];
  environment: string;
  twin_states: number;
  sync_lag_seconds: number;
}

export interface MarketplaceTwinState {
  id: number;
  platform: string;
  state_kind: string;
  reference: string;
  status: string | null;
  payload: Record<string, unknown> | null;
}

export interface MarketplaceEvent {
  id: number;
  event_type: string;
  platform: string;
  aggregate_id: string | null;
  processed: boolean;
}

export interface MarketplaceSelector {
  id: number;
  platform: string;
  page: string;
  selector_key: string;
  version: string;
  status: string;
}

export interface MarketplaceSession {
  id: number;
  session_code: string;
  platform: string | null;
  status: string;
  case_id: number | null;
}

// ---- Phase 12: Autonomous Operations Center ----
export interface OperationalGoal {
  id: number;
  goal_code: string;
  title: string;
  goal_owner: string | null;
  status: string;
  target_metrics: Record<string, unknown> | null;
}

export interface OperationalMemory {
  id: number;
  memory_kind: string;
  subject: string;
  detail: string | null;
}

export interface CollaborationRequest {
  id: number;
  request_code: string;
  request_type: string;
  target_agent_code: string;
  status: string;
  summary: string;
}

export interface OperationalPlan {
  id: number;
  plan_type: string;
  subject: string;
  status: string;
}

export interface CommandCenter {
  goals: { total: number; active: number; at_risk: number };
  queues: Record<string, number>;
  observation: Record<string, number>;
}
