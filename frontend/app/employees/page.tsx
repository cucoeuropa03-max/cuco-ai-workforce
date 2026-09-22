"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import PageHeader from "@/components/common/PageHeader";
import Badge from "@/components/common/Badge";
import { useI18n } from "@/components/i18n/I18nProvider";
import { listAgents } from "@/lib/api";
import { AGENT_STATUSES } from "@/lib/enums";
import { agentStatusTone } from "@/lib/format";
import type { Employee } from "@/types";

const inputCls =
  "rounded-md border border-slate-200 bg-white px-3 py-1.5 text-sm text-slate-700 outline-none transition focus:border-secondary focus:ring-1 focus:ring-secondary";

export default function EmployeesPage() {
  const { t } = useI18n();
  const [agents, setAgents] = useState<Employee[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState("");
  const [department, setDepartment] = useState("");

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    listAgents({
      status: status || undefined,
      department: department || undefined,
      limit: 200,
    })
      .then((res) => {
        if (!cancelled) {
          setAgents(res.items);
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
  }, [status, department]);

  return (
    <div>
      <PageHeader title={t("pages.employees.title")} description={t("pages.employees.description")} />

      <div className="mt-6 flex flex-wrap items-center gap-3">
        <select value={status} onChange={(e) => setStatus(e.target.value)} className={inputCls}>
          <option value="">{t("employees.filter.status")}</option>
          {AGENT_STATUSES.map((s) => (
            <option key={s} value={s}>{t(`agentStatus.${s}`)}</option>
          ))}
        </select>
        <input
          type="text"
          value={department}
          onChange={(e) => setDepartment(e.target.value)}
          placeholder={t("employees.filter.department")}
          className={`${inputCls} w-56`}
        />
      </div>

      <div className="mt-4 overflow-x-auto rounded-lg border border-slate-200 bg-white">
        {loading ? (
          <div className="p-6 text-slate-500">{t("common.loading")}</div>
        ) : error ? (
          <div className="p-6 text-red-600">
            {t("common.error")}: {error}
          </div>
        ) : agents.length === 0 ? (
          <div className="p-6 text-slate-500">{t("employees.empty")}</div>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">{t("employees.columns.code")}</th>
                <th className="px-4 py-3">{t("employees.columns.name")}</th>
                <th className="px-4 py-3">{t("employees.columns.department")}</th>
                <th className="px-4 py-3">{t("employees.columns.status")}</th>
                <th className="px-4 py-3">{t("employees.columns.manager")}</th>
                <th className="px-4 py-3">{t("employees.columns.version")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {agents.map((agent) => (
                <tr key={agent.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-mono text-xs">
                    <Link href={`/employees/${agent.id}`} className="text-secondary hover:underline">
                      {agent.employee_code}
                    </Link>
                  </td>
                  <td className="px-4 py-3">
                    <Link href={`/employees/${agent.id}`} className="font-medium text-primary hover:underline">
                      {agent.name}
                    </Link>
                  </td>
                  <td className="px-4 py-3 text-slate-600">{agent.department}</td>
                  <td className="px-4 py-3">
                    <Badge tone={agentStatusTone(agent.status)}>{t(`agentStatus.${agent.status}`)}</Badge>
                  </td>
                  <td className="px-4 py-3 text-slate-600">{agent.manager_name ?? "—"}</td>
                  <td className="px-4 py-3 text-slate-500">v{agent.version}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
