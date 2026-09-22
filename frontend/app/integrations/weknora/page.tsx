"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import Badge from "@/components/common/Badge";
import StatCard from "@/components/common/StatCard";
import { useI18n } from "@/components/i18n/I18nProvider";
import { getKnowledgeMappingStatus, getWeKnoraHealth, getWeKnoraKnowledgeBases } from "@/lib/api";
import type { WeKnoraHealth, WeKnoraKnowledgeBase } from "@/types";

function modeLabel(mode: string, t: (k: string) => string): string {
  if (mode === "MOCK") return t("knowledge.modeMock");
  if (mode === "LOCAL") return t("knowledge.modeLocal");
  if (mode === "REMOTE") return t("knowledge.modeRemote");
  if (mode === "DISABLED") return t("knowledge.modeDisabled");
  return mode;
}

export default function WeKnoraIntegrationPage() {
  const { t } = useI18n();
  const [health, setHealth] = useState<WeKnoraHealth | null>(null);
  const [bases, setBases] = useState<WeKnoraKnowledgeBase[]>([]);
  const [mapping, setMapping] = useState<{
    total_collections: number;
    configured_collections: number;
    pending_configuration: number;
  } | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    Promise.all([getWeKnoraHealth(), getWeKnoraKnowledgeBases(), getKnowledgeMappingStatus()])
      .then(([h, b, m]) => {
        if (!cancelled) {
          setHealth(h);
          setBases(b);
          setMapping(m);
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

  if (loading) return <div className="p-6 text-slate-500">{t("common.loading")}</div>;
  if (error)
    return (
      <div className="p-6 text-red-600">
        {t("common.error")}: {error}
      </div>
    );

  return (
    <div>
      <Link href="/knowledge" className="text-sm text-secondary hover:underline">
        ← {t("knowledge.overviewTitle")}
      </Link>
      <h1 className="mt-2 text-2xl font-semibold text-primary">{t("knowledge.integrationLink")}</h1>
      <p className="mt-2 text-sm text-slate-500">{t("knowledge.overviewDescription")}</p>

      <div className="mt-6 rounded-lg border border-slate-200 bg-amber-50 px-4 py-3 text-sm font-semibold text-amber-800">
        {health ? modeLabel(health.mode, t) : ""}
      </div>

      <div className="mt-4 grid grid-cols-2 gap-4 md:grid-cols-4">
        <StatCard label={t("knowledge.available")} value={health?.available ? "✓" : "✗"} tone={health?.available ? "success" : "danger"} />
        <StatCard label={t("knowledge.healthy")} value={health?.healthy ? "✓" : "✗"} tone={health?.healthy ? "success" : "danger"} />
        <StatCard label={t("knowledge.writeEnabled")} value={health?.write_enabled ? "✓" : "✗"} tone={health?.write_enabled ? "warning" : "primary"} />
        <StatCard label={t("knowledge.workspaceConfigured")} value={health?.workspace_configured ? "✓" : "✗"} tone={health?.workspace_configured ? "success" : "warning"} />
      </div>

      <div className="mt-6">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
          {t("knowledge.mappingStatus")}
        </h2>
        <div className="mt-2 grid grid-cols-3 gap-4">
          <StatCard label={t("knowledge.totalCollections")} value={mapping?.total_collections ?? "—"} />
          <StatCard label={t("knowledge.configuredCollections")} value={mapping?.configured_collections ?? "—"} tone="success" />
          <StatCard label={t("knowledge.pendingConfiguration")} value={mapping?.pending_configuration ?? "—"} tone="warning" />
        </div>
      </div>

      <div className="mt-6">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
          {t("knowledge.knowledgeBases")}
        </h2>
        <div className="mt-2 overflow-hidden rounded-lg border border-slate-200 bg-white">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-2">{t("knowledge.scopeCode")}</th>
                <th className="px-4 py-2">{t("knowledge.displayName")}</th>
                <th className="px-4 py-2">{t("knowledge.documentCount")}</th>
                <th className="px-4 py-2">{t("knowledge.connectionStatus")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {bases.map((kb) => (
                <tr key={kb.knowledge_base_id}>
                  <td className="px-4 py-2 font-mono text-xs text-secondary">{kb.knowledge_base_id}</td>
                  <td className="px-4 py-2 text-slate-700">{kb.name}</td>
                  <td className="px-4 py-2 text-slate-500">{kb.document_count ?? "—"}</td>
                  <td className="px-4 py-2">
                    <Badge tone={kb.knowledge_base_id === "REQUIRES_CONFIGURATION" ? "amber" : "green"}>
                      {kb.knowledge_base_id === "REQUIRES_CONFIGURATION"
                        ? t("knowledge.notConfigured")
                        : t("knowledge.configured")}
                    </Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
