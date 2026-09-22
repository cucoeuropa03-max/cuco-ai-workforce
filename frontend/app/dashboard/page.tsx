"use client";

import { useEffect, useState } from "react";
import PageHeader from "@/components/common/PageHeader";
import StatCard from "@/components/common/StatCard";
import { useI18n } from "@/components/i18n/I18nProvider";
import { listAgents, listApprovals, listAudit, listCases, listTasks } from "@/lib/api";
import { formatDate } from "@/lib/format";
import type { Approval, AuditLog, Case, Employee, Task } from "@/types";

export default function DashboardPage() {
  const { t } = useI18n();
  const [cases, setCases] = useState<Case[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [activities, setActivities] = useState<AuditLog[]>([]);
  const [agents, setAgents] = useState<Employee[]>([]);
  const [approvals, setApprovals] = useState<Approval[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    Promise.all([
      listCases({ limit: 500 }),
      listTasks({ limit: 500 }),
      listAudit({ limit: 10 }),
      listAgents({ limit: 200 }),
      listApprovals({ limit: 200 }),
    ])
      .then(([caseRes, taskRes, auditRes, agentRes, approvalRes]) => {
        if (!cancelled) {
          setCases(caseRes.items);
          setTasks(taskRes.items);
          setActivities(auditRes.items);
          setAgents(agentRes.items);
          setApprovals(approvalRes.items);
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
  }, []);

  const totalCases = cases.length;
  const openCases = cases.filter((c) => c.status !== "CLOSED" && c.status !== "REJECTED").length;
  const criticalCases = cases.filter((c) => c.priority === "CRITICAL").length;
  const totalTasks = tasks.length;
  const blockedTasks = tasks.filter((task) => task.status === "BLOCKED").length;
  const totalAgents = agents.length;
  const activeAgents = agents.filter((a) => a.status === "ACTIVE").length;
  const pausedAgents = agents.filter((a) => a.status === "PAUSED").length;
  const trainingAgents = agents.filter((a) => a.status === "TRAINING").length;
  const pendingApprovals = approvals.filter((a) => a.status === "PENDING").length;
  const criticalApprovals = approvals.filter((a) => a.risk_level === "L4" || a.risk_level === "L5").length;
  const expiredApprovals = approvals.filter((a) => a.status === "EXPIRED").length;
  const l5Approvals = approvals.filter((a) => a.risk_level === "L5").length;

  return (
    <div>
      <PageHeader
        title={t("pages.dashboard.title")}
        description={t("pages.dashboard.description")}
      />

      {loading ? (
        <div className="mt-6 p-6 text-slate-500">{t("common.loading")}</div>
      ) : error ? (
        <div className="mt-6 p-6 text-red-600">
          {t("common.error")}: {error}
        </div>
      ) : (
        <>
          <div className="mt-6 grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-5">
            <StatCard label={t("dashboard.totalCases")} value={totalCases} tone="primary" />
            <StatCard label={t("dashboard.openCases")} value={openCases} tone="secondary" />
            <StatCard label={t("dashboard.criticalCases")} value={criticalCases} tone="danger" />
            <StatCard label={t("dashboard.totalTasks")} value={totalTasks} tone="primary" />
            <StatCard label={t("dashboard.blockedTasks")} value={blockedTasks} tone="warning" />
          </div>

          <h2 className="mb-2 mt-8 text-sm font-semibold uppercase tracking-wide text-slate-500">
            {t("dashboard.aiEmployees")}
          </h2>
          <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
            <StatCard label={t("dashboard.totalAgents")} value={totalAgents} tone="primary" />
            <StatCard label={t("dashboard.activeAgents")} value={activeAgents} tone="success" />
            <StatCard label={t("dashboard.pausedAgents")} value={pausedAgents} tone="warning" />
            <StatCard label={t("dashboard.trainingAgents")} value={trainingAgents} tone="secondary" />
          </div>

          <h2 className="mb-2 mt-8 text-sm font-semibold uppercase tracking-wide text-slate-500">
            {t("dashboard.approvals")}
          </h2>
          <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
            <StatCard label={t("dashboard.pendingApprovals")} value={pendingApprovals} tone="warning" />
            <StatCard label={t("dashboard.criticalApprovals")} value={criticalApprovals} tone="danger" />
            <StatCard label={t("dashboard.expiredApprovals")} value={expiredApprovals} tone="secondary" />
            <StatCard label={t("dashboard.l5Approvals")} value={l5Approvals} tone="danger" />
          </div>

          <h2 className="mb-2 mt-8 text-sm font-semibold uppercase tracking-wide text-slate-500">
            {t("dashboard.latestActivities")}
          </h2>
          <div className="rounded-lg border border-slate-200 bg-white">
            {activities.length === 0 ? (
              <div className="p-6 text-slate-500">{t("common.noData")}</div>
            ) : (
              <ul className="divide-y divide-slate-100">
                {activities.map((a) => (
                  <li key={a.id} className="flex items-center justify-between px-4 py-3 text-sm">
                    <div>
                      <span className="font-medium text-slate-700">{a.action}</span>
                      <span className="text-slate-500">
                        {" "}
                        · {a.entity_type} #{a.entity_id}
                      </span>
                    </div>
                    <div className="text-slate-400">
                      {a.performed_by} · {formatDate(a.timestamp)}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </>
      )}
    </div>
  );
}
