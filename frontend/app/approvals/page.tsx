"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import PageHeader from "@/components/common/PageHeader";
import Badge from "@/components/common/Badge";
import { useI18n } from "@/components/i18n/I18nProvider";
import { listApprovals, listCases } from "@/lib/api";
import {
  APPROVAL_STATUSES,
  APPROVAL_TYPES,
  CASE_PRIORITIES,
  RISK_LEVELS,
} from "@/lib/enums";
import { approvalStatusTone, formatDateShort, riskTone } from "@/lib/format";
import type { Approval } from "@/types";

const inputCls =
  "rounded-md border border-slate-200 bg-white px-3 py-1.5 text-sm text-slate-700 outline-none transition focus:border-secondary focus:ring-1 focus:ring-secondary";

export default function ApprovalsPage() {
  const { t } = useI18n();
  const [approvals, setApprovals] = useState<Approval[]>([]);
  const [caseMap, setCaseMap] = useState<Record<number, string>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [approvalType, setApprovalType] = useState("");
  const [status, setStatus] = useState("");
  const [risk, setRisk] = useState("");
  const [priority, setPriority] = useState("");

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    Promise.all([
      listApprovals({
        approval_type: approvalType || undefined,
        status: status || undefined,
        risk_level: risk || undefined,
        priority: priority || undefined,
        limit: 200,
      }),
      listCases({ limit: 200 }),
    ])
      .then(([approvalRes, caseRes]) => {
        if (!cancelled) {
          setApprovals(approvalRes.items);
          const map: Record<number, string> = {};
          for (const c of caseRes.items) map[c.id] = c.case_number;
          setCaseMap(map);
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
  }, [approvalType, status, risk, priority]);

  return (
    <div>
      <PageHeader title={t("pages.approvals.title")} description={t("pages.approvals.description")} />

      <div className="mt-6 flex flex-wrap items-center gap-3">
        <select value={approvalType} onChange={(e) => setApprovalType(e.target.value)} className={inputCls}>
          <option value="">{t("approvals.filter.type")}</option>
          {APPROVAL_TYPES.map((v) => (
            <option key={v} value={v}>{t(`approvalType.${v}`)}</option>
          ))}
        </select>
        <select value={status} onChange={(e) => setStatus(e.target.value)} className={inputCls}>
          <option value="">{t("approvals.filter.status")}</option>
          {APPROVAL_STATUSES.map((v) => (
            <option key={v} value={v}>{t(`approvalStatus.${v}`)}</option>
          ))}
        </select>
        <select value={risk} onChange={(e) => setRisk(e.target.value)} className={inputCls}>
          <option value="">{t("approvals.filter.risk")}</option>
          {RISK_LEVELS.map((v) => (
            <option key={v} value={v}>{v}</option>
          ))}
        </select>
        <select value={priority} onChange={(e) => setPriority(e.target.value)} className={inputCls}>
          <option value="">{t("approvals.filter.priority")}</option>
          {CASE_PRIORITIES.map((v) => (
            <option key={v} value={v}>{t(`priority.${v}`)}</option>
          ))}
        </select>
      </div>

      <div className="mt-4 overflow-x-auto rounded-lg border border-slate-200 bg-white">
        {loading ? (
          <div className="p-6 text-slate-500">{t("common.loading")}</div>
        ) : error ? (
          <div className="p-6 text-red-600">
            {t("common.error")}: {error}
          </div>
        ) : approvals.length === 0 ? (
          <div className="p-6 text-slate-500">{t("approvals.empty")}</div>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">{t("approvals.columns.number")}</th>
                <th className="px-4 py-3">{t("approvals.columns.type")}</th>
                <th className="px-4 py-3">{t("approvals.columns.case")}</th>
                <th className="px-4 py-3">{t("approvals.columns.status")}</th>
                <th className="px-4 py-3">{t("approvals.columns.risk")}</th>
                <th className="px-4 py-3">{t("approvals.columns.amount")}</th>
                <th className="px-4 py-3">{t("approvals.columns.reviewer")}</th>
                <th className="px-4 py-3">{t("approvals.columns.created")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {approvals.map((a) => (
                <tr key={a.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-mono text-xs">
                    <Link href={`/approvals/${a.id}`} className="text-secondary hover:underline">
                      {a.approval_number}
                    </Link>
                  </td>
                  <td className="px-4 py-3 text-slate-700">{t(`approvalType.${a.approval_type}`)}</td>
                  <td className="px-4 py-3 font-mono text-xs">
                    {a.case_id ? (
                      <Link href={`/cases/${a.case_id}`} className="text-secondary hover:underline">
                        {caseMap[a.case_id] ?? `#${a.case_id}`}
                      </Link>
                    ) : (
                      "—"
                    )}
                  </td>
                  <td className="px-4 py-3">
                    <Badge tone={approvalStatusTone(a.status)}>{t(`approvalStatus.${a.status}`)}</Badge>
                  </td>
                  <td className="px-4 py-3">
                    <Badge tone={riskTone(a.risk_level)}>{a.risk_level}</Badge>
                  </td>
                  <td className="px-4 py-3 text-slate-600">
                    {a.amount != null ? `${a.amount.toFixed(2)} ${a.currency}` : "—"}
                  </td>
                  <td className="px-4 py-3 text-slate-600">{a.assigned_reviewer ?? "—"}</td>
                  <td className="px-4 py-3 text-slate-500">{formatDateShort(a.requested_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
