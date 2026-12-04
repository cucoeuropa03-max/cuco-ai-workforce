import type {
  CsConversation,
  CsMetrics,
  CsStatusResponse,
} from "@/types/cs";
import type {
  AgentCapabilities,
  AgentKnowledgeScope,
  AgentTimeline,
  Approval,
  ApprovalCreateInput,
  ApprovalDecisionInput,
  ApprovalListResponse,
  AuditListResponse,
  AuditLog,
  Case,
  CaseCreateInput,
  CaseKnowledgeResponse,
  CaseListResponse,
  ChangeProposalResponse,
  Employee,
  EmployeeListResponse,
  KnowledgeCollection,
  KnowledgeEffectiveness,
  KnowledgePublication,
  KnowledgeQuery,
  KnowledgeReference,
  KnowledgeSearchResult,
  KpiDefinition,
  LearningMetrics,
  LearningSummary,
  Lesson,
  LessonGenerateResponse,
  LessonListResponse,
  KnowledgeChangeProposal,
  KnowledgeChangeProposalListResponse,
  AgentLearningProfile,
  Permission,
  Task,
  TaskCreateInput,
  TaskListResponse,
  WeKnoraHealth,
  WeKnoraKnowledgeBase,
  Workflow,
  WorkflowDetail,
  WorkflowListResponse,
  LLMProvider,
  LLMModel,
  RoutingPolicy,
  PromptTemplate,
  LLMTrace,
  LLMUsageRecord,
  LLMUsageSummary,
  LLMSafetyEvent,
  LLMHealthSummary,
  HumanChannel,
  HumanUser,
  HumanNotification,
  ChannelInboundEvent,
  ExecutionRequest,
  ExecutionAction,
  ExecutionDashboard,
  BrowserHealth,
  BrowserSession,
  MarketplaceProfile,
  MarketplaceSkill,
  MarketplaceChange,
  MarketplaceDashboard,
  MarketplaceTwinState,
  MarketplaceEvent,
  MarketplaceSelector,
  MarketplaceSession,
  OperationalGoal,
  OperationalMemory,
  CollaborationRequest,
  OperationalPlan,
  CommandCenter,
} from "@/types";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

type QueryValue = string | number | undefined | null;

function buildQuery(params?: Record<string, QueryValue>): string {
  if (!params) return "";
  const parts = Object.entries(params)
    .filter(([, v]) => v !== undefined && v !== null && v !== "")
    .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(String(v))}`);
  return parts.length ? `?${parts.join("&")}` : "";
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, init);
  if (!res.ok) {
    let detail = `API ${path} failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) {
        detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
      }
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
  return (await res.json()) as T;
}

function jsonInit(method: string, body?: unknown): RequestInit {
  return {
    method,
    headers: { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  };
}

export const api = {
  get<T>(path: string): Promise<T> {
    return request<T>(path);
  },
  post<T>(path: string, body?: unknown): Promise<T> {
    return request<T>(path, jsonInit("POST", body));
  },
  put<T>(path: string, body?: unknown): Promise<T> {
    return request<T>(path, jsonInit("PUT", body));
  },
  patch<T>(path: string, body?: unknown): Promise<T> {
    return request<T>(path, jsonInit("PATCH", body));
  },
};

// ---- Cases ----
export function listCases(params?: Record<string, QueryValue>) {
  return api.get<CaseListResponse>(`/api/v1/cases${buildQuery(params)}`);
}
export function getCase(id: number) {
  return api.get<Case>(`/api/v1/cases/${id}`);
}
export function getCaseAudit(id: number) {
  return api.get<AuditLog[]>(`/api/v1/cases/${id}/audit`);
}
export function createCase(body: CaseCreateInput) {
  return api.post<Case>("/api/v1/cases", body);
}
export function updateCase(id: number, body: Record<string, unknown>) {
  return api.put<Case>(`/api/v1/cases/${id}`, body);
}
export function assignCase(
  id: number,
  body: { assigned_agent?: string | null; owner?: string | null },
) {
  return api.post<Case>(`/api/v1/cases/${id}/assign`, body);
}
export function closeCase(id: number) {
  return api.post<Case>(`/api/v1/cases/${id}/close`);
}

// ---- Tasks ----
export function listTasks(params?: Record<string, QueryValue>) {
  return api.get<TaskListResponse>(`/api/v1/tasks${buildQuery(params)}`);
}
export function getTask(id: number) {
  return api.get<Task>(`/api/v1/tasks/${id}`);
}
export function createTask(body: TaskCreateInput) {
  return api.post<Task>("/api/v1/tasks", body);
}
export function updateTask(id: number, body: Record<string, unknown>) {
  return api.put<Task>(`/api/v1/tasks/${id}`, body);
}
export function completeTask(id: number) {
  return api.post<Task>(`/api/v1/tasks/${id}/complete`);
}

// ---- Audit ----
export function listAudit(params?: Record<string, QueryValue>) {
  return api.get<AuditListResponse>(`/api/v1/audit${buildQuery(params)}`);
}

// ---- Agents ----
export function listAgents(params?: Record<string, QueryValue>) {
  return api.get<EmployeeListResponse>(`/api/v1/agents${buildQuery(params)}`);
}
export function getAgent(id: number) {
  return api.get<Employee>(`/api/v1/agents/${id}`);
}
export function getAgentPermissions(id: number) {
  return api.get<Permission[]>(`/api/v1/agents/${id}/permissions`);
}
export function getAgentCapabilities(id: number) {
  return api.get<AgentCapabilities>(`/api/v1/agents/${id}/capabilities`);
}
export function updateAgentStatus(id: number, status: string) {
  return api.put<Employee>(`/api/v1/agents/${id}/status`, { status });
}
export function getAgentTimeline(id: number) {
  return api.get<AgentTimeline[]>(`/api/v1/agents/${id}/timeline`);
}
export function getAgentKpis(id: number) {
  return api.get<KpiDefinition[]>(`/api/v1/agents/${id}/kpis`);
}

// ---- Approvals ----
export function listApprovals(params?: Record<string, QueryValue>) {
  return api.get<ApprovalListResponse>(`/api/v1/approvals${buildQuery(params)}`);
}
export function getApproval(id: number) {
  return api.get<Approval>(`/api/v1/approvals/${id}`);
}
export function createApproval(body: ApprovalCreateInput) {
  return api.post<Approval>("/api/v1/approvals", body);
}
export function approveApproval(id: number, body: ApprovalDecisionInput) {
  return api.post<Approval>(`/api/v1/approvals/${id}/approve`, body);
}
export function rejectApproval(id: number, body: ApprovalDecisionInput) {
  return api.post<Approval>(`/api/v1/approvals/${id}/reject`, body);
}
export function needInfoApproval(id: number, body: ApprovalDecisionInput) {
  return api.post<Approval>(`/api/v1/approvals/${id}/need-info`, body);
}
export function getApprovalHistory(id: number) {
  return api.get<AuditLog[]>(`/api/v1/approvals/${id}/history`);
}

// ---- Phase 4: WeKnora Knowledge ----
export function getWeKnoraHealth() {
  return api.get<WeKnoraHealth>("/api/v1/integrations/weknora/health");
}
export function getWeKnoraKnowledgeBases() {
  return api.get<WeKnoraKnowledgeBase[]>("/api/v1/integrations/weknora/knowledge-bases");
}
export function listKnowledgeScopes() {
  return api.get<KnowledgeCollection[]>("/api/v1/knowledge/scopes");
}
export function getKnowledgeMappingStatus() {
  return api.get<{ mode: string; total_collections: number; configured_collections: number; pending_configuration: number }>(
    "/api/v1/knowledge/mapping-status",
  );
}
export function searchKnowledge(body: {
  case_id?: number | null;
  agent_id?: number | null;
  original_question: string;
  platform?: string | null;
  case_type?: string | null;
  language?: string | null;
  allowed_scopes?: string[];
  max_results?: number;
  include_sources?: boolean;
}) {
  return api.post<KnowledgeSearchResult>("/api/v1/knowledge/search", body);
}
export function listKnowledgeQueries(params?: Record<string, QueryValue>) {
  return api.get<{ items: KnowledgeQuery[]; total: number }>(
    `/api/v1/knowledge/queries${buildQuery(params)}`,
  );
}
export function getKnowledgeQuery(id: number) {
  return api.get<KnowledgeQuery>(`/api/v1/knowledge/queries/${id}`);
}
export function getKnowledgeReference(id: number) {
  return api.get<KnowledgeReference>(`/api/v1/knowledge/references/${id}`);
}
export function getCaseKnowledge(id: number) {
  return api.get<CaseKnowledgeResponse>(`/api/v1/cases/${id}/knowledge`);
}
export function getAgentKnowledgeScopes(id: number) {
  return api.get<AgentKnowledgeScope[]>(`/api/v1/agents/${id}/knowledge-scopes`);
}
export function createChangeProposal(body: Record<string, unknown>) {
  return api.post<ChangeProposalResponse>("/api/v1/knowledge/change-proposals", body);
}
export function createKnowledgePublication(body: {
  approval_id: number;
  actor_type?: string;
  published_by?: string | null;
}) {
  return api.post<KnowledgePublication>("/api/v1/knowledge/publications", body);
}
export function getKnowledgePublication(id: number) {
  return api.get<KnowledgePublication>(`/api/v1/knowledge/publications/${id}`);
}
export function getKnowledgePublicationByApproval(approvalId: number) {
  return api.get<KnowledgePublication | null>(
    `/api/v1/knowledge/publications/by-approval/${approvalId}`,
  );
}
export function retryKnowledgePublication(id: number, body: { actor_type?: string; published_by?: string | null }) {
  return api.post<KnowledgePublication>(`/api/v1/knowledge/publications/${id}/retry`, body);
}

// ---- Phase 5: AI Workflow Engine ----
export function startWorkflow(caseId: number) {
  return api.post<Workflow>("/api/v1/workflows", { case_id: caseId });
}
export function listWorkflows(params?: Record<string, QueryValue>) {
  return api.get<WorkflowListResponse>(`/api/v1/workflows${buildQuery(params)}`);
}
export function getWorkflow(id: number) {
  return api.get<WorkflowDetail>(`/api/v1/workflows/${id}`);
}
export function getCaseWorkflow(caseId: number) {
  return api.get<WorkflowDetail>(`/api/v1/cases/${caseId}/workflow`);
}
export function collectWorkflowEvidence(id: number) {
  return api.post<Workflow>(`/api/v1/workflows/${id}/collect-evidence`);
}
export function provideWorkflowEvidence(id: number, name: string) {
  return api.post<Workflow>(`/api/v1/workflows/${id}/evidence`, { name });
}
export function completeWorkflowEvidence(id: number) {
  return api.post<Workflow>(`/api/v1/workflows/${id}/complete-evidence`);
}
export function reviewWorkflowKnowledge(id: number, query: string) {
  return api.post<Workflow>(`/api/v1/workflows/${id}/knowledge-review`, { query });
}
export function submitWorkflowRecommendation(id: number, body: Record<string, unknown>) {
  return api.post<Workflow>(`/api/v1/workflows/${id}/recommendation`, body);
}
export function decideWorkflow(id: number, body: { decision: string; actor_type?: string; comment?: string | null }) {
  return api.post<Workflow>(`/api/v1/workflows/${id}/decision`, body);
}
export function executeWorkflow(id: number) {
  return api.post<Workflow>(`/api/v1/workflows/${id}/execute`);
}
export function closeWorkflow(id: number) {
  return api.post<Workflow>(`/api/v1/workflows/${id}/close`);
}

// ---- Phase 6: Controlled Learning System ----
export function getLearningSummary() {
  return api.get<LearningSummary>("/api/v1/learning/summary");
}
export function getLearningMetrics() {
  return api.get<LearningMetrics>("/api/v1/learning/metrics");
}
export function getAgentLearningProfile(id: number) {
  return api.get<AgentLearningProfile>(`/api/v1/learning/agents/${id}/profile`);
}
export function listLessons(params?: Record<string, QueryValue>) {
  return api.get<LessonListResponse>(`/api/v1/lessons${buildQuery(params)}`);
}
export function getLesson(id: number) {
  return api.get<Lesson>(`/api/v1/lessons/${id}`);
}
export function generateLesson(caseId: number, body: Record<string, unknown>) {
  return api.post<LessonGenerateResponse>(`/api/v1/lessons/generate/${caseId}`, body);
}
export function triageLesson(id: number, body?: Record<string, unknown>) {
  return api.post<Lesson>(`/api/v1/lessons/${id}/triage`, body ?? {});
}
export function approveLessonForProposal(id: number) {
  return api.post<Lesson>(`/api/v1/lessons/${id}/approve-for-proposal`, { actor_type: "human" });
}
export function rejectLesson(id: number) {
  return api.post<Lesson>(`/api/v1/lessons/${id}/reject`, { actor_type: "human" });
}
export function listKnowledgeChangeProposals(params?: Record<string, QueryValue>) {
  return api.get<KnowledgeChangeProposalListResponse>(`/api/v1/knowledge-change-proposals${buildQuery(params)}`);
}
export function getKnowledgeChangeProposal(id: number) {
  return api.get<KnowledgeChangeProposal>(`/api/v1/knowledge-change-proposals/${id}`);
}
export function listKnowledgeEffectiveness() {
  return api.get<{ items: KnowledgeEffectiveness[]; total: number }>("/api/v1/knowledge-effectiveness");
}

// ---- Phase 7: Cumora Agent Office & Dashboard ----
export function getCumoraHealth() {
  return api.get<{ mode: string; available: boolean; healthy: boolean }>("/api/v1/integrations/cumora/health");
}
export function getCumoraChannels() {
  return api.get<Record<string, unknown>[]>("/api/v1/integrations/cumora/channels");
}
export function listAgentOfficeRooms() {
  return api.get<{ items: unknown[]; total: number }>("/api/v1/agent-office/rooms");
}
export function listAgentOfficeActivities() {
  return api.get<{ items: unknown[]; total: number }>("/api/v1/agent-office/activities");
}
export function getDashboardExecutive() {
  return api.get<{ metrics: { metric_code: string; display_name: string; value: number | string; unit: string; data_source: string; as_of: string }[]; as_of: string; is_demo: boolean }>("/api/v1/dashboard/executive");
}
export function getIntegrationHealth() {
  return api.get<{ business_system: { status: string }; knowledge: { mode: string; available: boolean }; collaboration: { mode: string; available: boolean } }>("/api/v1/dashboard/integration-health");
}
export function listOutboxEvents(params?: Record<string, QueryValue>) {
  return api.get<{ items: unknown[]; total: number }>(`/api/v1/integration-outbox${buildQuery(params)}`);
}

// ---- Phase 8: LLM Intelligence Layer ----
export function listLlmProviders() {
  return api.get<LLMProvider[]>("/api/v1/llm/providers");
}
export function getLlmHealth() {
  return api.get<LLMHealthSummary>("/api/v1/llm/health");
}
export function testLlmProvider(provider: string) {
  return api.post<LLMProvider>(`/api/v1/llm/providers/${provider}/test`);
}
export function listLlmModels() {
  return api.get<LLMModel[]>("/api/v1/llm/models");
}
export function refreshLlmModels(provider?: string) {
  const q = provider ? `?provider=${encodeURIComponent(provider)}` : "";
  return api.post<{ providers: unknown[] }>(`/api/v1/llm/models/refresh${q}`);
}
export function listRoutingPolicies() {
  return api.get<RoutingPolicy[]>("/api/v1/llm/routing-policies");
}
export function listPromptTemplates() {
  return api.get<PromptTemplate[]>("/api/v1/llm/prompt-templates");
}
export function listLlmTraces() {
  return api.get<LLMTrace[]>("/api/v1/llm/traces?limit=50");
}
export function listLlmUsage() {
  return api.get<LLMUsageRecord[]>("/api/v1/llm/usage?limit=50");
}
export function getLlmUsageSummary() {
  return api.get<LLMUsageSummary>("/api/v1/llm/usage-summary");
}
export function listLlmSafetyEvents() {
  return api.get<LLMSafetyEvent[]>("/api/v1/llm/safety-events?limit=50");
}

// ---- Phase 9: Human Interaction Hub ----
export function listHumanChannels() {
  return api.get<HumanChannel[]>("/api/v1/human-hub/channels");
}
export function listHumanUsers() {
  return api.get<HumanUser[]>("/api/v1/human-hub/users");
}
export function listHumanNotifications() {
  return api.get<HumanNotification[]>("/api/v1/human-hub/notifications");
}
export function listHumanInboundEvents() {
  return api.get<ChannelInboundEvent[]>("/api/v1/human-hub/inbound-events");
}

// ---- Phase 10: Execution Governance Layer ----
export function listExecutionActions() {
  return api.get<ExecutionAction[]>("/api/v1/execution/actions");
}
export function listExecutionRequests() {
  return api.get<ExecutionRequest[]>("/api/v1/execution/requests");
}
export function getExecutionRequest(id: number) {
  return api.get<ExecutionRequest>(`/api/v1/execution/requests/${id}`);
}
export function getExecutionDashboard() {
  return api.get<ExecutionDashboard>("/api/v1/execution/dashboard");
}
export function getBrowserHealth() {
  return api.get<BrowserHealth>("/api/v1/browser/health");
}
export function listBrowserSessions() {
  return api.get<BrowserSession[]>("/api/v1/browser/sessions");
}

// ---- Phase 11: Marketplace Interaction Layer ----
export function listMarketplaceProfiles() {
  return api.get<MarketplaceProfile[]>("/api/v1/marketplace/profiles");
}
export function listMarketplaceSkills() {
  return api.get<MarketplaceSkill[]>("/api/v1/marketplace/skills");
}
export function listMarketplaceChanges() {
  return api.get<MarketplaceChange[]>("/api/v1/marketplace/changes");
}
export function getMarketplaceDashboard() {
  return api.get<MarketplaceDashboard>("/api/v1/marketplace/dashboard");
}

export function listTwinStates(params?: { platform?: string; state_kind?: string }) {
  const q = params
    ? `?${Object.entries(params).filter(([, v]) => v).map(([k, v]) => `${k}=${encodeURIComponent(String(v))}`).join("&")}`
    : "";
  return api.get<MarketplaceTwinState[]>(`/api/v1/marketplace/twin${q}`);
}
export function listMarketplaceEvents() {
  return api.get<MarketplaceEvent[]>("/api/v1/marketplace/events");
}
export function listMarketplaceSelectors() {
  return api.get<MarketplaceSelector[]>("/api/v1/marketplace/selectors");
}
export function listMarketplaceSessions() {
  return api.get<MarketplaceSession[]>("/api/v1/marketplace/sessions");
}
export function getMarketplaceEnvironment() {
  return api.get<{ environment: string }>("/api/v1/marketplace/environment");
}

// ---- Phase 12: Autonomous Operations Center ----
export function getOperationsCommandCenter() {
  return api.get<CommandCenter>("/api/v1/operations/command-center");
}
export function listOperationalGoals() {
  return api.get<OperationalGoal[]>("/api/v1/operations/goals");
}
export function listOperationalMemory() {
  return api.get<OperationalMemory[]>("/api/v1/operations/memory");
}
export function listCollaborations() {
  return api.get<CollaborationRequest[]>("/api/v1/operations/collaborations");
}
export function listOperationalPlans() {
  return api.get<OperationalPlan[]>("/api/v1/operations/plans");
}
export function getOperationsQueues() {
  return api.get<Record<string, number>>("/api/v1/operations/queues");
}

// ---- Customer Service workbench (agent.tiojose.es) ----
export function getCsStatus() {
  return api.get<CsStatusResponse>("/api/v1/cs/status");
}
export function getCsMetrics() {
  return api.get<CsMetrics>("/api/v1/cs/metrics");
}
export function listCsConversations(params?: Record<string, QueryValue>) {
  return api.get<{ items: CsConversation[]; total: number }>(
    `/api/v1/cs/conversations${buildQuery(params)}`,
  );
}
export function getCsConversation(id: number) {
  return api.get<CsConversation>(`/api/v1/cs/conversations/${id}`);
}
export function createCsConversation(body: {
  platform: string;
  customer_name: string;
  message: string;
  language?: string;
  order_reference?: string | null;
  intent?: string | null;
  assigned_to?: string | null;
}) {
  return api.post<CsConversation>("/api/v1/cs/conversations", body);
}
export function updateCsConversation(
  id: number,
  body: { status?: string; intent?: string | null; assigned_to?: string | null },
) {
  return api.patch<CsConversation>(`/api/v1/cs/conversations/${id}`, body);
}
export function draftCsReply(id: number) {
  return api.post<{
    conversation: CsConversation;
    reply: CsConversation["latest_reply"];
    knowledge_used: number;
  }>(`/api/v1/cs/conversations/${id}/draft`);
}
export function markCsReplySent(
  id: number,
  body: { final_text: string; sent_by: string; reply_id?: number },
) {
  return api.post<{
    conversation: CsConversation;
    reply: CsConversation["latest_reply"];
  }>(`/api/v1/cs/conversations/${id}/sent`, body);
}
export function syncCsReply(replyId: number) {
  return api.post<CsConversation["latest_reply"]>(
    `/api/v1/cs/replies/${replyId}/sync`,
  );
}
