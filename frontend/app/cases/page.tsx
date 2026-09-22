"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import PageHeader from "@/components/common/PageHeader";
import Badge from "@/components/common/Badge";
import Modal from "@/components/common/Modal";
import CaseForm from "@/components/cases/CaseForm";
import { useI18n } from "@/components/i18n/I18nProvider";
import { createCase, listAgents, listCases } from "@/lib/api";
import {
  CASE_PRIORITIES,
  CASE_STATUSES,
  CASE_TYPES,
  PLATFORMS,
  RISK_LEVELS,
} from "@/lib/enums";
import { caseStatusTone, formatDateShort, priorityTone, riskTone } from "@/lib/format";
import type { Case, CaseCreateInput, Employee } from "@/types";

const inputCls =
  "rounded-md border border-slate-200 bg-white px-3 py-1.5 text-sm text-slate-700 outline-none transition focus:border-secondary focus:ring-1 focus:ring-secondary";

export default function CasesPage() {
  const { t } = useI18n();
  const [cases, setCases] = useState<Case[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState("");
  const [caseType, setCaseType] = useState("");
  const [status, setStatus] = useState("");
  const [risk, setRisk] = useState("");
  const [priority, setPriority] = useState("");
  const [platform, setPlatform] = useState("");
  const [reloadKey, setReloadKey] = useState(0);

  const [agents, setAgents] = useState<Employee[]>([]);
  const [showCreate, setShowCreate] = useState(false);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    listCases({
      search: search || undefined,
      case_type: caseType || undefined,
      status: status || undefined,
      risk_level: risk || undefined,
      priority: priority || undefined,
      platform: platform || undefined,
      limit: 200,
    })
      .then((res) => {
        if (!cancelled) {
          setCases(res.items);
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
  }, [search, caseType, status, risk, priority, platform, reloadKey]);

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

  async function handleCreate(values: CaseCreateInput) {
    await createCase(values);
    setShowCreate(false);
    setReloadKey((k) => k + 1);
  }

  return (
    <div>
      <div className="flex items-start justify-between gap-4">
        <PageHeader title={t("pages.cases.title")} description={t("pages.cases.description")} />
        <button
          onClick={() => setShowCreate(true)}
          className="shrink-0 rounded-md bg-primary px-4 py-2 text-sm font-medium text-white transition hover:bg-primary/90"
        >
          + {t("cases.newCase")}
        </button>
      </div>

      <div className="mt-6 flex flex-wrap items-center gap-3">
        <input
          type="search"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder={t("cases.searchPlaceholder")}
          className={`${inputCls} w-64`}
        />
        <select value={caseType} onChange={(e) => setCaseType(e.target.value)} className={inputCls}>
          <option value="">{t("cases.filter.type")}</option>
          {CASE_TYPES.map((v) => (
            <option key={v} value={v}>{t(`type.${v}`)}</option>
          ))}
        </select>
        <select value={status} onChange={(e) => setStatus(e.target.value)} className={inputCls}>
          <option value="">{t("cases.filter.status")}</option>
          {CASE_STATUSES.map((v) => (
            <option key={v} value={v}>{t(`status.${v}`)}</option>
          ))}
        </select>
        <select value={risk} onChange={(e) => setRisk(e.target.value)} className={inputCls}>
          <option value="">{t("cases.filter.risk")}</option>
          {RISK_LEVELS.map((v) => (
            <option key={v} value={v}>{v}</option>
          ))}
        </select>
        <select value={priority} onChange={(e) => setPriority(e.target.value)} className={inputCls}>
          <option value="">{t("cases.filter.priority")}</option>
          {CASE_PRIORITIES.map((v) => (
            <option key={v} value={v}>{t(`priority.${v}`)}</option>
          ))}
        </select>
        <select value={platform} onChange={(e) => setPlatform(e.target.value)} className={inputCls}>
          <option value="">{t("cases.filter.platform")}</option>
          {PLATFORMS.map((v) => (
            <option key={v} value={v}>{v}</option>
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
        ) : cases.length === 0 ? (
          <div className="p-6 text-slate-500">{t("cases.empty")}</div>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">{t("cases.columns.caseNumber")}</th>
                <th className="px-4 py-3">{t("cases.columns.title")}</th>
                <th className="px-4 py-3">{t("cases.columns.platform")}</th>
                <th className="px-4 py-3">{t("cases.columns.type")}</th>
                <th className="px-4 py-3">{t("cases.columns.status")}</th>
                <th className="px-4 py-3">{t("cases.columns.risk")}</th>
                <th className="px-4 py-3">{t("cases.columns.priority")}</th>
                <th className="px-4 py-3">{t("cases.columns.owner")}</th>
                <th className="px-4 py-3">{t("cases.columns.created")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {cases.map((c) => (
                <tr key={c.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-mono text-xs">
                    <Link href={`/cases/${c.id}`} className="text-secondary hover:underline">
                      {c.case_number}
                    </Link>
                  </td>
                  <td className="px-4 py-3">
                    <Link href={`/cases/${c.id}`} className="font-medium text-primary hover:underline">
                      {c.title}
                    </Link>
                  </td>
                  <td className="px-4 py-3 text-slate-600">{c.platform ?? "—"}</td>
                  <td className="px-4 py-3 text-slate-700">{t(`type.${c.case_type}`)}</td>
                  <td className="px-4 py-3">
                    <Badge tone={caseStatusTone(c.status)}>{t(`status.${c.status}`)}</Badge>
                  </td>
                  <td className="px-4 py-3">
                    <Badge tone={riskTone(c.risk_level)}>{c.risk_level}</Badge>
                  </td>
                  <td className="px-4 py-3">
                    <Badge tone={priorityTone(c.priority)}>{t(`priority.${c.priority}`)}</Badge>
                  </td>
                  <td className="px-4 py-3 text-slate-600">{c.owner ?? "—"}</td>
                  <td className="px-4 py-3 text-slate-500">{formatDateShort(c.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <Modal open={showCreate} title={t("caseForm.createTitle")} onClose={() => setShowCreate(false)}>
        <CaseForm
          onSubmit={handleCreate}
          onCancel={() => setShowCreate(false)}
          agents={agents}
        />
      </Modal>
    </div>
  );
}
