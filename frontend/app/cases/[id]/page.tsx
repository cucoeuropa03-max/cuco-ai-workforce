"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import Badge from "@/components/common/Badge";
import { useI18n } from "@/components/i18n/I18nProvider";
import { getCase, getCaseAudit, listTasks } from "@/lib/api";
import {
  caseStatusTone,
  formatDate,
  priorityTone,
  riskTone,
  taskStatusTone,
} from "@/lib/format";
import type { AuditLog, Case, Task } from "@/types";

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
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!caseId) return;
    let cancelled = false;
    setLoading(true);
    Promise.all([
      getCase(caseId),
      getCaseAudit(caseId),
      listTasks({ case_id: caseId, limit: 200 }),
    ])
      .then(([c, a, tk]) => {
        if (!cancelled) {
          setCaseData(c);
          setAudit(a);
          setTasks(tk.items);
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
  }, [caseId]);

  if (loading) return <div className="p-6 text-slate-500">{t("common.loading")}</div>;
  if (error)
    return (
      <div className="p-6 text-red-600">
        {t("common.error")}: {error}
      </div>
    );
  if (!caseData) return <div className="p-6 text-slate-500">{t("caseDetail.notFound")}</div>;

  const timeline = [...audit].reverse();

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
                <th className="py-2">{t("tasks.columns.assignee")}</th>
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
                  <td className="py-2 text-slate-600">{task.assigned_to ?? "—"}</td>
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
    </div>
  );
}
