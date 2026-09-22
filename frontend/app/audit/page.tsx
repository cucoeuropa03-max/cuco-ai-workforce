"use client";

import { useEffect, useState } from "react";
import PageHeader from "@/components/common/PageHeader";
import { useI18n } from "@/components/i18n/I18nProvider";
import { listAudit } from "@/lib/api";
import { formatDate } from "@/lib/format";
import type { AuditLog } from "@/types";

const inputCls =
  "rounded-md border border-slate-200 bg-white px-3 py-1.5 text-sm text-slate-700 outline-none transition focus:border-secondary focus:ring-1 focus:ring-secondary";

function compactJson(data: Record<string, unknown> | null): string {
  if (!data) return "—";
  const s = JSON.stringify(data);
  return s.length > 70 ? `${s.slice(0, 70)}…` : s;
}

export default function AuditPage() {
  const { t } = useI18n();
  const [audit, setAudit] = useState<AuditLog[]>([]);
  const [entityType, setEntityType] = useState("");
  const [entityId, setEntityId] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    listAudit({
      entity_type: entityType || undefined,
      entity_id: entityId ? Number(entityId) : undefined,
      limit: 200,
    })
      .then((res) => {
        if (!cancelled) {
          setAudit(res.items);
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
  }, [entityType, entityId]);

  return (
    <div>
      <PageHeader title={t("pages.audit.title")} description={t("pages.audit.description")} />

      <div className="mt-6 flex flex-wrap items-center gap-3">
        <select value={entityType} onChange={(e) => setEntityType(e.target.value)} className={inputCls}>
          <option value="">{t("audit.filter.entityType")}</option>
          <option value="case">{t("audit.entity.case")}</option>
          <option value="task">{t("audit.entity.task")}</option>
        </select>
        <input
          type="number"
          value={entityId}
          onChange={(e) => setEntityId(e.target.value)}
          placeholder={t("audit.filter.entityId")}
          className={`${inputCls} w-40`}
        />
      </div>

      <div className="mt-4 overflow-x-auto rounded-lg border border-slate-200 bg-white">
        {loading ? (
          <div className="p-6 text-slate-500">{t("common.loading")}</div>
        ) : error ? (
          <div className="p-6 text-red-600">
            {t("common.error")}: {error}
          </div>
        ) : audit.length === 0 ? (
          <div className="p-6 text-slate-500">{t("audit.empty")}</div>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">{t("audit.columns.who")}</th>
                <th className="px-4 py-3">{t("audit.columns.action")}</th>
                <th className="px-4 py-3">{t("audit.columns.entity")}</th>
                <th className="px-4 py-3">{t("audit.columns.timestamp")}</th>
                <th className="px-4 py-3">{t("audit.columns.before")}</th>
                <th className="px-4 py-3">{t("audit.columns.after")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {audit.map((entry) => (
                <tr key={entry.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 text-slate-700">{entry.performed_by ?? "—"}</td>
                  <td className="px-4 py-3 font-medium text-slate-700">{entry.action}</td>
                  <td className="px-4 py-3 font-mono text-xs text-slate-500">
                    {entry.entity_type} #{entry.entity_id}
                  </td>
                  <td className="px-4 py-3 text-slate-500">{formatDate(entry.timestamp)}</td>
                  <td className="px-4 py-3 font-mono text-xs text-slate-500" title={compactJson(entry.before_data)}>
                    {compactJson(entry.before_data)}
                  </td>
                  <td className="px-4 py-3 font-mono text-xs text-slate-500" title={compactJson(entry.after_data)}>
                    {compactJson(entry.after_data)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
