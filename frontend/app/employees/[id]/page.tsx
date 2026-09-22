"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import Badge from "@/components/common/Badge";
import { useI18n } from "@/components/i18n/I18nProvider";
import {
  getAgent,
  getAgentCapabilities,
  getAgentKnowledgeScopes,
  getAgentKpis,
  getAgentLearningProfile,
  getAgentPermissions,
  getAgentTimeline,
  listCases,
  updateAgentStatus,
} from "@/lib/api";
import { AGENT_STATUSES } from "@/lib/enums";
import { agentStatusTone, caseStatusTone, formatDate, priorityTone } from "@/lib/format";
import type {
  AgentCapabilities,
  AgentKnowledgeScope,
  AgentLearningProfile,
  AgentTimeline,
  Case,
  Employee,
  KpiDefinition,
  Permission,
} from "@/types";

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

export default function EmployeeDetailPage() {
  const { id } = useParams<{ id: string }>();
  const agentId = Number(id);
  const { t } = useI18n();

  const [agent, setAgent] = useState<Employee | null>(null);
  const [permissions, setPermissions] = useState<Permission[]>([]);
  const [capabilities, setCapabilities] = useState<AgentCapabilities | null>(null);
  const [timeline, setTimeline] = useState<AgentTimeline[]>([]);
  const [kpis, setKpis] = useState<KpiDefinition[]>([]);
  const [knowledgeScopes, setKnowledgeScopes] = useState<AgentKnowledgeScope[]>([]);
  const [profile, setProfile] = useState<AgentLearningProfile | null>(null);
  const [assignedCases, setAssignedCases] = useState<Case[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [statusValue, setStatusValue] = useState("");
  const [statusLoading, setStatusLoading] = useState(false);
  const [statusError, setStatusError] = useState<string | null>(null);

  useEffect(() => {
    if (!agentId) return;
    let cancelled = false;
    setLoading(true);
    Promise.all([
      getAgent(agentId),
      getAgentPermissions(agentId),
      getAgentCapabilities(agentId),
      getAgentTimeline(agentId),
      getAgentKpis(agentId),
      getAgentKnowledgeScopes(agentId),
      listCases({ limit: 200 }),
    ])
      .then(([a, p, c, tl, kp, ks, cs]) => {
        if (!cancelled) {
          setAgent(a);
          setPermissions(p);
          setCapabilities(c);
          setTimeline(tl);
          setKpis(kp);
          setKnowledgeScopes(ks);
          setAssignedCases(cs.items.filter((x) => x.assigned_agent === a.employee_code));
          setStatusValue(a.status);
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
  }, [agentId, reloadKey]);

  useEffect(() => {
    if (!agentId) return;
    let cancelled = false;
    getAgentLearningProfile(agentId)
      .then((p) => {
        if (!cancelled) setProfile(p);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [agentId, reloadKey]);

  async function handleStatusChange() {
    setStatusLoading(true);
    setStatusError(null);
    try {
      await updateAgentStatus(agentId, statusValue);
      setReloadKey((k) => k + 1);
    } catch (err) {
      setStatusError(err instanceof Error ? err.message : String(err));
    } finally {
      setStatusLoading(false);
    }
  }

  if (loading) return <div className="p-6 text-slate-500">{t("common.loading")}</div>;
  if (error)
    return (
      <div className="p-6 text-red-600">
        {t("common.error")}: {error}
      </div>
    );
  if (!agent) return <div className="p-6 text-slate-500">{t("employeeDetail.notFound")}</div>;

  return (
    <div>
      <Link href="/employees" className="text-sm text-secondary hover:underline">
        ← {t("employeeDetail.back")}
      </Link>

      <div className="mt-2 flex flex-wrap items-center gap-3">
        <h1 className="text-2xl font-semibold text-primary">{agent.name}</h1>
        <span className="font-mono text-sm text-slate-400">{agent.employee_code}</span>
        <Badge tone={agentStatusTone(agent.status)}>{t(`agentStatus.${agent.status}`)}</Badge>
        <Badge tone="gray">{t(`agentMode.${agent.mode}`)}</Badge>
      </div>

      <Section title={t("employeeDetail.profile")}>
        <div className="grid grid-cols-2 gap-x-6 gap-y-4 md:grid-cols-3">
          <div>
            <div className="text-xs uppercase text-slate-400">{t("employeeDetail.department")}</div>
            <div className="mt-0.5 text-sm text-slate-700">{agent.department}</div>
          </div>
          <div>
            <div className="text-xs uppercase text-slate-400">{t("employeeDetail.manager")}</div>
            <div className="mt-0.5 text-sm text-slate-700">{agent.manager_name ?? "—"}</div>
          </div>
          <div>
            <div className="text-xs uppercase text-slate-400">{t("employeeDetail.version")}</div>
            <div className="mt-0.5 text-sm text-slate-700">v{agent.version}</div>
          </div>
        </div>
        {agent.description && (
          <p className="mt-4 text-sm text-slate-600">{agent.description}</p>
        )}
        <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-4">
          <span className="text-sm font-medium text-slate-600">
            {t("employeeDetail.changeStatus")}:
          </span>
          <select
            value={statusValue}
            onChange={(e) => setStatusValue(e.target.value)}
            className="rounded-md border border-slate-200 bg-white px-3 py-1.5 text-sm text-slate-700 outline-none transition focus:border-secondary focus:ring-1 focus:ring-secondary"
          >
            {AGENT_STATUSES.map((s) => (
              <option key={s} value={s}>
                {t(`agentStatus.${s}`)}
              </option>
            ))}
          </select>
          <button
            onClick={handleStatusChange}
            disabled={statusLoading || statusValue === agent.status}
            className="rounded-md bg-primary px-3 py-1.5 text-sm font-medium text-white transition hover:bg-primary/90 disabled:opacity-50"
          >
            {statusLoading ? t("common.saving") : t("caseDetail.apply")}
          </button>
        </div>
        {statusError && <div className="mt-2 text-sm text-red-600">{statusError}</div>}
      </Section>

      <Section title={t("employeeDetail.responsibilities")}>
        <ul className="list-inside list-disc space-y-1 text-sm text-slate-700">
          {(capabilities?.responsibilities ?? []).map((r, i) => (
            <li key={i}>{r}</li>
          ))}
        </ul>
        {(capabilities?.restrictions ?? []).length > 0 && (
          <>
            <h3 className="mt-4 text-xs font-semibold uppercase tracking-wide text-slate-500">
              {t("employeeDetail.restrictions")}
            </h3>
            <ul className="mt-1 list-inside list-disc space-y-1 text-sm text-danger">
              {(capabilities?.restrictions ?? []).map((r, i) => (
                <li key={i}>{r}</li>
              ))}
            </ul>
          </>
        )}
      </Section>

      <Section title={t("employeeDetail.permissions")}>
        {permissions.length === 0 ? (
          <p className="text-sm text-slate-500">{t("employeeDetail.noPermissions")}</p>
        ) : (
          <div className="flex flex-wrap gap-2">
            {permissions.map((p) => (
              <span key={p.permission_code} className="rounded-full bg-secondary/10 px-3 py-1 text-xs font-medium text-secondary">
                {p.permission_code}
              </span>
            ))}
          </div>
        )}
      </Section>

      <Section title={t("knowledge.knowledgeScopes")}>
        {knowledgeScopes.length === 0 ? (
          <p className="text-sm text-slate-500">{t("knowledge.noResults")}</p>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
              <tr>
                <th className="py-2 pr-4">{t("knowledge.scopeCode")}</th>
                <th className="py-2 pr-4">{t("knowledge.canSearch")}</th>
                <th className="py-2 pr-4">{t("knowledge.canViewSource")}</th>
                <th className="py-2 pr-4">{t("knowledge.canProposeChange")}</th>
                <th className="py-2">{t("knowledge.canPublish")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {knowledgeScopes.map((s) => (
                <tr key={s.scope_code}>
                  <td className="py-2 pr-4 font-mono text-xs text-secondary">{s.scope_code}</td>
                  <td className="py-2 pr-4">{s.can_search ? "✓" : "—"}</td>
                  <td className="py-2 pr-4">{s.can_view_source ? "✓" : "—"}</td>
                  <td className="py-2 pr-4">{s.can_propose_change ? "✓" : "—"}</td>
                  <td className="py-2">{s.can_publish ? "✓" : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Section>

      <Section title={t("learning.profile")}>
        {!profile ? (
          <p className="text-sm text-slate-500">{t("learning.noLessons")}</p>
        ) : (
          <div className="grid grid-cols-2 gap-x-6 gap-y-4 md:grid-cols-4">
            <div>
              <div className="text-xs uppercase text-slate-400">{t("learning.pendingLessons")}</div>
              <div className="text-lg font-semibold text-slate-700">{profile.lesson_candidate_count}</div>
            </div>
            <div>
              <div className="text-xs uppercase text-slate-400">{t("humanAction.APPROVED_UNCHANGED")}</div>
              <div className="text-lg font-semibold text-slate-700">{profile.approved_unchanged_count}</div>
            </div>
            <div>
              <div className="text-xs uppercase text-slate-400">{t("humanAction.APPROVED_WITH_EDIT")}</div>
              <div className="text-lg font-semibold text-slate-700">{profile.approved_with_edit_count}</div>
            </div>
            <div>
              <div className="text-xs uppercase text-slate-400">{t("humanAction.REJECTED")}</div>
              <div className="text-lg font-semibold text-slate-700">{profile.rejected_count}</div>
            </div>
            <div>
              <div className="text-xs uppercase text-slate-400">{t("learning.missedEscalations")}</div>
              <div className="text-lg font-semibold text-slate-700">{profile.missed_escalation_count}</div>
            </div>
            <div>
              <div className="text-xs uppercase text-slate-400">{t("learning.knowledgeGaps")}</div>
              <div className="text-lg font-semibold text-slate-700">{profile.knowledge_gap_count}</div>
            </div>
            <div>
              <div className="text-xs uppercase text-slate-400">{t("learning.unauthorizedAttempts")}</div>
              <div className="text-lg font-semibold text-slate-700">{profile.unauthorized_action_attempt_count}</div>
            </div>
            <div>
              <div className="text-xs uppercase text-slate-400">{t("learning.recurringErrors")}</div>
              <div className="text-lg font-semibold text-slate-700">{profile.classification_error_count + profile.sop_selection_error_count + profile.risk_assessment_error_count}</div>
            </div>
          </div>
        )}
      </Section>

      <Section title={t("employeeDetail.assignedCases")}>
        {assignedCases.length === 0 ? (
          <p className="text-sm text-slate-500">{t("employeeDetail.noAssignedCases")}</p>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
              <tr>
                <th className="py-2 pr-4">{t("cases.columns.caseNumber")}</th>
                <th className="py-2 pr-4">{t("cases.columns.title")}</th>
                <th className="py-2 pr-4">{t("cases.columns.status")}</th>
                <th className="py-2">{t("cases.columns.priority")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {assignedCases.map((c) => (
                <tr key={c.id}>
                  <td className="py-2 pr-4 font-mono text-xs">
                    <Link href={`/cases/${c.id}`} className="text-secondary hover:underline">
                      {c.case_number}
                    </Link>
                  </td>
                  <td className="py-2 pr-4 text-slate-700">{c.title}</td>
                  <td className="py-2 pr-4">
                    <Badge tone={caseStatusTone(c.status)}>{t(`status.${c.status}`)}</Badge>
                  </td>
                  <td className="py-2">
                    <Badge tone={priorityTone(c.priority)}>{t(`priority.${c.priority}`)}</Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Section>

      <Section title={t("employeeDetail.kpis")}>
        {kpis.length === 0 ? (
          <p className="text-sm text-slate-500">{t("employeeDetail.noKpis")}</p>
        ) : (
          <ul className="list-inside list-disc space-y-1 text-sm text-slate-700">
            {kpis.map((kpi) => (
              <li key={kpi.id}>{kpi.name}</li>
            ))}
          </ul>
        )}
      </Section>

      <Section title={t("employeeDetail.timeline")}>
        {timeline.length === 0 ? (
          <p className="text-sm text-slate-500">{t("employeeDetail.noTimeline")}</p>
        ) : (
          <ol className="space-y-3">
            {timeline.map((entry) => (
              <li key={entry.id} className="flex items-start gap-3 text-sm">
                <span className="mt-1 h-2 w-2 shrink-0 rounded-full bg-secondary" />
                <div>
                  <div className="font-medium text-slate-700">
                    {t(`agentEvent.${entry.event_type}`)}
                  </div>
                  <div className="text-slate-600">{entry.description}</div>
                  <div className="text-xs text-slate-400">{formatDate(entry.timestamp)}</div>
                </div>
              </li>
            ))}
          </ol>
        )}
      </Section>
    </div>
  );
}
