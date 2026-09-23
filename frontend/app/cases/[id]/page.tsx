"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import Badge from "@/components/common/Badge";
import Modal from "@/components/common/Modal";
import CaseForm from "@/components/cases/CaseForm";
import { useI18n } from "@/components/i18n/I18nProvider";
import { assignCase, closeCase, completeTask, getCase, getCaseAudit, getCaseKnowledge, getCaseWorkflow, listAgents, listApprovals, listLessons, listTasks, startWorkflow, updateCase } from "@/lib/api";
import { CASE_TRANSITIONS } from "@/lib/enums";
import {
  approvalStatusTone,
  caseStatusTone,
  formatDate,
  knowledgeStatusTone,
  lessonStatusTone,
  priorityTone,
  riskTone,
  slaLevelTone,
  taskStatusTone,
  workflowStateTone,
} from "@/lib/format";
import type { Approval, AuditLog, Case, CaseCreateInput, CaseKnowledgeResponse, Employee, Lesson, Task, WorkflowDetail } from "@/types";

const inputCls =
  "w-full rounded-md border border-slate-200 bg-white px-3 py-1.5 text-sm text-slate-700 outline-none transition focus:border-secondary focus:ring-1 focus:ring-secondary";

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="mt-6">
      <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-slate-500">
        {title}
      </h2>
      <div className="rounded-lg border border-slate-200 bg-white p-4">{children}</div>
    </div>
  );
}

function InfoItem({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div>
      <div className="text-xs uppercase text-slate-400">{label}</div>
      <div className="mt-0.5 text-sm text-slate-700">{value}</div>
    </div>
  );
}

function compactJson(data: Record<string, unknown> | null): string {
  if (!data) return "—";
  const s = JSON.stringify(data);
  return s.length > 70 ? `${s.slice(0, 70)}…` : s;
}

export default function CaseDetailPage() {
  const { id } = useParams<{ id: string }>();
  const caseId = Number(id);
  const { t } = useI18n();

  const [caseData, setCaseData] = useState<Case | null>(null);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [audit, setAudit] = useState<AuditLog[]>([]);
  const [approvals, setApprovals] = useState<Approval[]>([]);
  const [knowledge, setKnowledge] = useState<CaseKnowledgeResponse | null>(null);
  const [lessons, setLessons] = useState<Lesson[]>([]);
  const [workflow, setWorkflow] = useState<WorkflowDetail | null>(null);
  const [workflowStarted, setWorkflowStarted] = useState(false);
  const [wfLoading, setWfLoading] = useState(false);
  const [wfError, setWfError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [agents, setAgents] = useState<Employee[]>([]);
  const [reloadKey, setReloadKey] = useState(0);

  const [assignOpen, setAssignOpen] = useState(false);
  const [closeOpen, setCloseOpen] = useState(false);
  const [editOpen, setEditOpen] = useState(false);
  const [assignAgent, setAssignAgent] = useState("");
  const [assignOwner, setAssignOwner] = useState("");
  const [nextStatus, setNextStatus] = useState("");
  const [actionLoading, setActionLoading] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  useEffect(() => {
    if (!caseId) return;
    let cancelled = false;
    setLoading(true);
    Promise.all([
      getCase(caseId),
      getCaseAudit(caseId),
      listTasks({ case_id: caseId, limit: 200 }),
      listApprovals({ case_id: caseId, limit: 200 }),
      getCaseKnowledge(caseId),
    ])
      .then(([c, a, tk, ap, kn]) => {
        if (!cancelled) {
          setCaseData(c);
          setAudit(a);
          setTasks(tk.items);
          setApprovals(ap.items);
          setKnowledge(kn);
          setNextStatus(CASE_TRANSITIONS[c.status][0] ?? "");
          setError(null);
        }
      })
      .catch((e) => {
        if (!cancelled) setError(e.message);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [caseId, reloadKey]);

  useEffect(() => {
    if (!caseId) return;
    let cancelled = false;
    listLessons({ case_id: caseId, limit: 200 })
      .then((res) => {
        if (!cancelled) setLessons(res.items);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [caseId, reloadKey]);

  useEffect(() => {
    if (!caseId) return;
    let cancelled = false;
    getCaseWorkflow(caseId)
      .then((d) => {
        if (!cancelled) {
          setWorkflow(d);
          setWorkflowStarted(true);
        }
      })
      .catch(() => {
        if (!cancelled) setWorkflowStarted(false);
      });
    return () => {
      cancelled = true;
    };
  }, [caseId, reloadKey]);

  useEffect(() => {
    let cancelled = false;
    listAgents({ limit: 200 })
      .then((res) => {
        if (!cancelled) setAgents(res.items);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, []);

  if (loading) return <div className="p-6 text-slate-500">{t("common.loading")}</div>;
  if (error)
    return (
      <div className="p-6 text-red-600">
        {t("common.error")}: {error}
      </div>
    );
  if (!caseData) return <div className="p-6 text-slate-500">{t("caseDetail.notFound")}</div>;

  const timeline = [...audit].reverse();
  const allowed = CASE_TRANSITIONS[caseData.status];
  const canClose = allowed.includes("CLOSED");

  async function handleStartWorkflow() {
    setWfLoading(true);
    setWfError(null);
    try {
      await startWorkflow(caseId);
      setReloadKey((k) => k + 1);
    } catch (err) {
      setWfError(err instanceof Error ? err.message : String(err));
    } finally {
      setWfLoading(false);
    }
  }

  async function handleStatusChange() {
    if (!nextStatus) return;
    setActionLoading(true);
    setActionError(null);
    try {
      await updateCase(caseId, { status: nextStatus });
      setReloadKey((k) => k + 1);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : String(err));
    } finally {
      setActionLoading(false);
    }
  }

  async function handleAssign(e: React.FormEvent) {
    e.preventDefault();
    setActionLoading(true);
    setActionError(null);
    try {
      await assignCase(caseId, {
        assigned_agent: assignAgent || null,
        owner: assignOwner || null,
      });
      setAssignOpen(false);
      setReloadKey((k) => k + 1);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : String(err));
    } finally {
      setActionLoading(false);
    }
  }

  async function handleClose() {
    setActionLoading(true);
    setActionError(null);
    try {
      await closeCase(caseId);
      setCloseOpen(false);
      setReloadKey((k) => k + 1);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : String(err));
    } finally {
      setActionLoading(false);
    }
  }

  async function handleEdit(values: CaseCreateInput) {
    setActionLoading(true);
    setActionError(null);
    try {
      await updateCase(caseId, { ...values });
      setEditOpen(false);
      setReloadKey((k) => k + 1);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : String(err));
    } finally {
      setActionLoading(false);
    }
  }

  async function handleCompleteTask(taskId: number) {
    setActionError(null);
    try {
      await completeTask(taskId);
      setReloadKey((k) => k + 1);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : String(err));
    }
  }

  function openAssign() {
    setAssignAgent(caseData!.assigned_agent ?? "");
    setAssignOwner(caseData!.owner ?? "");
    setActionError(null);
    setAssignOpen(true);
  }

  return (
    <div>
      <Link href="/cases" className="text-sm text-secondary hover:underline">
        ← {t("caseDetail.back")}
      </Link>

      <div className="mt-2 flex flex-wrap items-center gap-3">
        <h1 className="text-2xl font-semibold text-primary">{caseData.title}</h1>
        <span className="font-mono text-sm text-slate-400">{caseData.case_number}</span>
        <Badge tone={caseStatusTone(caseData.status)}>{t(`status.${caseData.status}`)}</Badge>
      </div>

      <div className="mt-6 grid grid-cols-2 gap-x-6 gap-y-4 rounded-lg border border-slate-200 bg-white p-4 md:grid-cols-3">
        <InfoItem label={t("caseDetail.platform")} value={caseData.platform ?? "—"} />
        <InfoItem label={t("caseDetail.type")} value={t(`type.${caseData.case_type}`)} />
        <InfoItem
          label={t("caseDetail.risk")}
          value={<Badge tone={riskTone(caseData.risk_level)}>{caseData.risk_level}</Badge>}
        />
        <InfoItem
          label={t("caseDetail.priority")}
          value={<Badge tone={priorityTone(caseData.priority)}>{t(`priority.${caseData.priority}`)}</Badge>}
        />
        <InfoItem label={t("caseDetail.owner")} value={caseData.owner ?? "—"} />
        <InfoItem label={t("caseDetail.assignedAgent")} value={caseData.assigned_agent ?? "—"} />
        <InfoItem label={t("caseDetail.createdBy")} value={caseData.created_by ?? "—"} />
        <InfoItem label={t("caseDetail.createdAt")} value={formatDate(caseData.created_at)} />
        <InfoItem label={t("caseDetail.closedAt")} value={formatDate(caseData.closed_at)} />
      </div>

      {caseData.description && (
        <p className="mt-4 text-sm text-slate-600">{caseData.description}</p>
      )}

      <div className="mt-6 rounded-lg border border-slate-200 bg-white p-4">
        <div className="flex flex-wrap items-center gap-3">
          <span className="text-sm font-semibold text-slate-700">
            {t("caseDetail.actions")}:
          </span>

          {allowed.length > 0 ? (
            <div className="flex items-center gap-2">
              <select
                value={nextStatus}
                onChange={(e) => setNextStatus(e.target.value)}
                className={inputCls}
                aria-label={t("caseDetail.advanceStatus")}
              >
                {allowed.map((s) => (
                  <option key={s} value={s}>
                    {t(`status.${s}`)}
                  </option>
                ))}
              </select>
              <button
                onClick={handleStatusChange}
                disabled={actionLoading}
                className="rounded-md bg-secondary px-3 py-1.5 text-sm font-medium text-white transition hover:bg-secondary/90 disabled:opacity-50"
              >
                {actionLoading ? t("common.saving") : t("caseDetail.apply")}
              </button>
            </div>
          ) : (
            <span className="text-sm text-slate-400">{t("caseDetail.terminal")}</span>
          )}

          <button
            onClick={() => {
              setActionError(null);
              setEditOpen(true);
            }}
            className="rounded-md border border-slate-200 px-3 py-1.5 text-sm text-slate-700 transition hover:bg-slate-50"
          >
            {t("caseDetail.edit")}
          </button>

          <button
            onClick={openAssign}
            className="rounded-md border border-slate-200 px-3 py-1.5 text-sm text-slate-700 transition hover:bg-slate-50"
          >
            {t("caseDetail.assign")}
          </button>

          <button
            onClick={() => {
              setActionError(null);
              setCloseOpen(true);
            }}
            disabled={!canClose}
            title={canClose ? undefined : t("caseDetail.closeNotAllowed")}
            className="rounded-md bg-danger px-3 py-1.5 text-sm font-medium text-white transition hover:bg-danger/90 disabled:cursor-not-allowed disabled:opacity-40"
          >
            {t("caseDetail.close")}
          </button>
        </div>
        {actionError && <div className="mt-2 text-sm text-red-600">{actionError}</div>}
      </div>

      <Section title={t("caseDetail.timeline")}>
        {timeline.length === 0 ? (
          <p className="text-sm text-slate-500">{t("caseDetail.noTimeline")}</p>
        ) : (
          <ol className="space-y-3">
            {timeline.map((entry) => {
              const before = entry.before_data?.status as string | undefined;
              const after = entry.after_data?.status as string | undefined;
              return (
                <li key={entry.id} className="flex items-start gap-3 text-sm">
                  <span className="mt-1 h-2 w-2 shrink-0 rounded-full bg-secondary" />
                  <div>
                    <div className="font-medium text-slate-700">
                      {entry.action}
                      {after && (
                        <span className="text-slate-500">
                          {" "}
                          {before ? `${t(`status.${before}`)} → ` : ""}
                          {t(`status.${after}`)}
                        </span>
                      )}
                    </div>
                    <div className="text-xs text-slate-400">
                      {entry.performed_by} · {formatDate(entry.timestamp)}
                    </div>
                  </div>
                </li>
              );
            })}
          </ol>
        )}
      </Section>

      <Section title={t("caseDetail.tasks")}>
        {tasks.length === 0 ? (
          <p className="text-sm text-slate-500">{t("caseDetail.noTasks")}</p>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
              <tr>
                <th className="py-2 pr-4">{t("tasks.columns.taskNumber")}</th>
                <th className="py-2 pr-4">{t("tasks.columns.title")}</th>
                <th className="py-2 pr-4">{t("tasks.columns.status")}</th>
                <th className="py-2 pr-4">{t("tasks.columns.priority")}</th>
                <th className="py-2 pr-4">{t("tasks.columns.assignee")}</th>
                <th className="py-2">{t("tasks.columns.actions")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {tasks.map((task) => (
                <tr key={task.id}>
                  <td className="py-2 pr-4 font-mono text-xs text-slate-500">{task.task_number}</td>
                  <td className="py-2 pr-4 text-slate-700">{task.title}</td>
                  <td className="py-2 pr-4">
                    <Badge tone={taskStatusTone(task.status)}>{t(`taskStatus.${task.status}`)}</Badge>
                  </td>
                  <td className="py-2 pr-4">
                    <Badge tone={priorityTone(task.priority)}>{t(`priority.${task.priority}`)}</Badge>
                  </td>
                  <td className="py-2 pr-4 text-slate-600">{task.assigned_to ?? "—"}</td>
                  <td className="py-2">
                    <button
                      onClick={() => handleCompleteTask(task.id)}
                      disabled={task.status === "DONE" || task.status === "CANCELLED"}
                      className="rounded-md bg-success px-2.5 py-1 text-xs font-medium text-white transition hover:bg-success/90 disabled:cursor-not-allowed disabled:opacity-40"
                    >
                      {t("tasks.complete")}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Section>

      <Section title={t("caseDetail.approvals")}>
        {approvals.length === 0 ? (
          <p className="text-sm text-slate-500">{t("caseDetail.noApprovals")}</p>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
              <tr>
                <th className="py-2 pr-4">{t("approvals.columns.number")}</th>
                <th className="py-2 pr-4">{t("approvals.columns.type")}</th>
                <th className="py-2 pr-4">{t("approvals.columns.status")}</th>
                <th className="py-2">{t("approvals.columns.risk")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {approvals.map((ap) => (
                <tr key={ap.id}>
                  <td className="py-2 pr-4 font-mono text-xs">
                    <Link href={`/approvals/${ap.id}`} className="text-secondary hover:underline">
                      {ap.approval_number}
                    </Link>
                  </td>
                  <td className="py-2 pr-4 text-slate-700">{t(`approvalType.${ap.approval_type}`)}</td>
                  <td className="py-2 pr-4">
                    <Badge tone={approvalStatusTone(ap.status)}>{t(`approvalStatus.${ap.status}`)}</Badge>
                  </td>
                  <td className="py-2">
                    <Badge tone={riskTone(ap.risk_level)}>{ap.risk_level}</Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Section>

      <Section title={t("caseDetail.audit")}>
        {audit.length === 0 ? (
          <p className="text-sm text-slate-500">{t("caseDetail.noAudit")}</p>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
              <tr>
                <th className="py-2 pr-4">{t("audit.columns.who")}</th>
                <th className="py-2 pr-4">{t("audit.columns.action")}</th>
                <th className="py-2 pr-4">{t("audit.columns.timestamp")}</th>
                <th className="py-2 pr-4">{t("audit.columns.before")}</th>
                <th className="py-2">{t("audit.columns.after")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {audit.map((entry) => (
                <tr key={entry.id}>
                  <td className="py-2 pr-4 text-slate-700">{entry.performed_by ?? "—"}</td>
                  <td className="py-2 pr-4 font-medium text-slate-700">{entry.action}</td>
                  <td className="py-2 pr-4 text-slate-500">{formatDate(entry.timestamp)}</td>
                  <td className="py-2 pr-4 font-mono text-xs text-slate-500" title={compactJson(entry.before_data)}>
                    {compactJson(entry.before_data)}
                  </td>
                  <td className="py-2 font-mono text-xs text-slate-500" title={compactJson(entry.after_data)}>
                    {compactJson(entry.after_data)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Section>

      <Section title={t("workflow.title")}>
        {workflowStarted && workflow ? (
          <div className="flex flex-wrap items-center gap-3">
            <Badge tone={workflowStateTone(workflow.workflow.current_state)}>
              {t(`workflowState.${workflow.workflow.current_state}`)}
            </Badge>
            <span className="text-sm text-slate-600">
              {t("workflow.agent")}: {workflow.workflow.assigned_agent ?? "—"}
            </span>
            <Badge tone={slaLevelTone(workflow.workflow.sla_level)}>
              {t(`slaLevel.${workflow.workflow.sla_level}`)}
            </Badge>
            <Link
              href={`/workflows/${workflow.workflow.id}`}
              className="text-sm text-secondary hover:underline"
            >
              {t("workflow.title")} #{workflow.workflow.id} →
            </Link>
          </div>
        ) : (
          <div>
            <p className="text-sm text-slate-500">{t("workflow.noWorkflow")}</p>
            <button
              onClick={handleStartWorkflow}
              disabled={wfLoading}
              className="mt-2 rounded-md bg-secondary px-4 py-2 text-sm font-medium text-white transition hover:bg-secondary/90 disabled:opacity-50"
            >
              {wfLoading ? t("common.saving") : t("workflow.startWorkflow")}
            </button>
            {wfError && <div className="mt-2 text-sm text-red-600">{wfError}</div>}
          </div>
        )}
      </Section>

      <Section title={t("learning.title")}>
        {lessons.length === 0 ? (
          <p className="text-sm text-slate-500">{t("learning.noLessons")}</p>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
              <tr>
                <th className="py-2 pr-4">{t("learning.lessons")}</th>
                <th className="py-2 pr-4">{t("workflow.state")}</th>
                <th className="py-2">{t("workflow.risk")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {lessons.map((l) => (
                <tr key={l.id}>
                  <td className="py-2 pr-4">
                    <Link href={`/lessons/${l.id}`} className="text-secondary hover:underline">
                      {l.title}
                    </Link>
                  </td>
                  <td className="py-2 pr-4">
                    <Badge tone={lessonStatusTone(l.status)}>{t(`lessonStatus.${l.status}`)}</Badge>
                  </td>
                  <td className="py-2">
                    <Badge tone={riskTone(l.risk_level)}>{l.risk_level}</Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Section>

      <Section title={t("knowledge.references")}>
        {!knowledge || knowledge.references.length === 0 ? (
          <p className="text-sm text-slate-500">{t("knowledge.noResults")}</p>
        ) : (
          <div className="space-y-3">
            {knowledge.references.map((ref) => (
              <div key={ref.id} className="rounded-md border border-slate-100 p-3">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-sm font-medium text-slate-700">{ref.title}</span>
                  <Badge tone={knowledgeStatusTone(ref.knowledge_status)}>
                    {t(`knowledgeStatus.${ref.knowledge_status}`)}
                  </Badge>
                </div>
                <div className="mt-1 flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-500">
                  <span className="font-mono text-secondary">{ref.scope_code ?? "—"}</span>
                  <span>{t("knowledge.version")}: {ref.knowledge_version ?? "—"}</span>
                  <span>{t("knowledge.score")}: {ref.relevance_score.toFixed(3)}</span>
                  <span>{formatDate(ref.retrieved_at)}</span>
                </div>
                {ref.quoted_text && <p className="mt-2 text-sm text-slate-600">{ref.quoted_text}</p>}
              </div>
            ))}
          </div>
        )}
      </Section>

      <Section title={t("knowledge.queryHistory")}>
        {!knowledge || knowledge.queries.length === 0 ? (
          <p className="text-sm text-slate-500">{t("knowledge.noResults")}</p>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
              <tr>
                <th className="py-2 pr-4">{t("knowledge.search")}</th>
                <th className="py-2 pr-4">{t("knowledge.status")}</th>
                <th className="py-2 pr-4">{t("knowledge.appliedScopes")}</th>
                <th className="py-2">{t("knowledge.score")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {knowledge.queries.map((q) => (
                <tr key={q.id}>
                  <td className="py-2 pr-4 text-slate-700">{q.search_text}</td>
                  <td className="py-2 pr-4">
                    <Badge tone="gray">{t(`knowledgeQueryStatus.${q.status}`)}</Badge>
                  </td>
                  <td className="py-2 pr-4 font-mono text-xs text-slate-500">
                    {(q.applied_scopes ?? []).join(", ") || "—"}
                  </td>
                  <td className="py-2 text-slate-500">{q.result_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Section>

      <Modal open={editOpen} title={t("caseDetail.edit")} onClose={() => setEditOpen(false)}>
        <CaseForm
          onSubmit={handleEdit}
          onCancel={() => setEditOpen(false)}
          submitLabel={t("common.save")}
          agents={agents}
          initial={{
            title: caseData.title,
            description: caseData.description ?? "",
            platform: caseData.platform ?? "",
            case_type: caseData.case_type,
            risk_level: caseData.risk_level,
            priority: caseData.priority,
            owner: caseData.owner ?? "",
            assigned_agent: caseData.assigned_agent ?? "",
          }}
        />
      </Modal>

      <Modal open={assignOpen} title={t("caseDetail.assignTitle")} onClose={() => setAssignOpen(false)}>
        <form onSubmit={handleAssign} className="space-y-3">
          <div>
            <label className="mb-1 block text-sm font-medium text-slate-600">
              {t("caseDetail.assignedAgent")}
            </label>
            <select
              value={assignAgent}
              onChange={(e) => setAssignAgent(e.target.value)}
              className={inputCls}
            >
              <option value="">—</option>
              {agents.map((a) => (
                <option key={a.id} value={a.employee_code}>
                  {a.employee_code} — {a.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium text-slate-600">
              {t("caseDetail.owner")}
            </label>
            <input
              value={assignOwner}
              onChange={(e) => setAssignOwner(e.target.value)}
              className={inputCls}
            />
          </div>
          {actionError && <div className="text-sm text-red-600">{actionError}</div>}
          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setAssignOpen(false)}
              className="rounded-md border border-slate-200 px-4 py-2 text-sm text-slate-600 transition hover:bg-slate-50"
            >
              {t("common.cancel")}
            </button>
            <button
              type="submit"
              disabled={actionLoading}
              className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-white transition hover:bg-primary/90 disabled:opacity-50"
            >
              {actionLoading ? t("common.saving") : t("caseDetail.apply")}
            </button>
          </div>
        </form>
      </Modal>

      <Modal open={closeOpen} title={t("caseDetail.close")} onClose={() => setCloseOpen(false)}>
        <p className="text-sm text-slate-600">{t("caseDetail.closeConfirm")}</p>
        {actionError && <div className="mt-2 text-sm text-red-600">{actionError}</div>}
        <div className="mt-4 flex justify-end gap-2">
          <button
            onClick={() => setCloseOpen(false)}
            className="rounded-md border border-slate-200 px-4 py-2 text-sm text-slate-600 transition hover:bg-slate-50"
          >
            {t("common.cancel")}
          </button>
          <button
            onClick={handleClose}
            disabled={actionLoading}
            className="rounded-md bg-danger px-4 py-2 text-sm font-medium text-white transition hover:bg-danger/90 disabled:opacity-50"
          >
            {actionLoading ? t("common.saving") : t("caseDetail.close")}
          </button>
        </div>
      </Modal>
    </div>
  );
}
