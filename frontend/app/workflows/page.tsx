"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import Badge from "@/components/common/Badge";
import PageHeader from "@/components/common/PageHeader";
import { useI18n } from "@/components/i18n/I18nProvider";
import { listWorkflows } from "@/lib/api";
import { formatDate, slaLevelTone, workflowStateTone } from "@/lib/format";
import type { Workflow } from "@/types";

export default function WorkflowsPage() {
  const { t } = useI18n();
  const [items, setItems] = useState<Workflow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    listWorkflows({ limit: 200 })
      .then((res) => {
        if (!cancelled) {
          setItems(res.items);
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

  return (
    <div>
      <PageHeader title={t("workflow.title")} description={t("workflow.description")} />

      {loading ? (
        <div className="mt-6 text-slate-500">{t("common.loading")}</div>
      ) : error ? (
        <div className="mt-6 text-red-600">
          {t("common.error")}: {error}
        </div>
      ) : items.length === 0 ? (
        <p className="mt-6 text-sm text-slate-500">{t("workflow.noWorkflow")}</p>
      ) : (
        <div className="mt-6 overflow-hidden rounded-lg border border-slate-200 bg-white">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-2">{t("cases.columns.caseNumber")}</th>
                <th className="px-4 py-2">{t("workflow.state")}</th>
                <th className="px-4 py-2">{t("workflow.agent")}</th>
                <th className="px-4 py-2">{t("workflow.slaLevel")}</th>
                <th className="px-4 py-2">{t("workflow.escalation")}</th>
                <th className="px-4 py-2">{t("workflow.started")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {items.map((w) => (
                <tr key={w.id}>
                  <td className="px-4 py-2">
                    <Link href={`/cases/${w.case_id}`} className="text-secondary hover:underline">
                      #{w.case_id}
                    </Link>
                  </td>
                  <td className="px-4 py-2">
                    <Link href={`/workflows/${w.id}`}>
                      <Badge tone={workflowStateTone(w.current_state)}>
                        {t(`workflowState.${w.current_state}`)}
                      </Badge>
                    </Link>
                  </td>
                  <td className="px-4 py-2 text-slate-700">{w.assigned_agent ?? "—"}</td>
                  <td className="px-4 py-2">
                    <Badge tone={slaLevelTone(w.sla_level)}>{t(`slaLevel.${w.sla_level}`)}</Badge>
                  </td>
                  <td className="px-4 py-2 text-slate-500">{w.escalation_level > 0 ? `L${w.escalation_level}` : "—"}</td>
                  <td className="px-4 py-2 text-slate-500">{formatDate(w.started_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
