"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import Badge from "@/components/common/Badge";
import StatCard from "@/components/common/StatCard";
import { useI18n } from "@/components/i18n/I18nProvider";
import { getKnowledgeMappingStatus, getWeKnoraHealth, listKnowledgeScopes } from "@/lib/api";
import type { KnowledgeCollection, WeKnoraHealth } from "@/types";

function modeLabel(mode: string, t: (k: string) => string): string {
  if (mode === "MOCK") return t("knowledge.modeMock");
  if (mode === "LOCAL") return t("knowledge.modeLocal");
  if (mode === "REMOTE") return t("knowledge.modeRemote");
  if (mode === "DISABLED") return t("knowledge.modeDisabled");
  return mode;
}

export default function KnowledgePage() {
  const { t } = useI18n();
  const [health, setHealth] = useState<WeKnoraHealth | null>(null);
  const [collections, setCollections] = useState<KnowledgeCollection[]>([]);
  const [mapping, setMapping] = useState<{
    configured_collections: number;
    pending_configuration: number;
    total_collections: number;
  } | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    Promise.all([getWeKnoraHealth(), listKnowledgeScopes(), getKnowledgeMappingStatus()])
      .then(([h, c, m]) => {
        if (!cancelled) {
          setHealth(h);
          setCollections(c);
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

  const banner = health ? modeLabel(health.mode, t) : "";

  return (
    <div>
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-primary">{t("knowledge.overviewTitle")}</h1>
          <p className="mt-2 text-sm text-slate-500">{t("knowledge.overviewDescription")}</p>
        </div>
        <Link
          href="/knowledge/search"
          className="rounded-md bg-secondary px-4 py-2 text-sm font-medium text-white transition hover:bg-secondary/90"
        >
          {t("knowledge.searchLink")}
        </Link>
      </div>

      <div className="mt-6 rounded-lg border border-slate-200 bg-amber-50 px-4 py-3 text-sm font-semibold text-amber-800">
        {banner}
      </div>

      <div className="mt-4 grid grid-cols-2 gap-4 md:grid-cols-4">
        <StatCard label={t("knowledge.mode")} value={health?.mode ?? "—"} />
        <StatCard label={t("knowledge.available")} value={health?.available ? "✓" : "✗"} tone={health?.available ? "success" : "danger"} />
        <StatCard
          label={t("knowledge.writeEnabled")}
          value={health?.write_enabled ? "✓" : "✗"}
          tone={health?.write_enabled ? "warning" : "primary"}
        />
        <StatCard
          label={t("knowledge.pendingConfiguration")}
          value={mapping?.pending_configuration ?? "—"}
          tone={mapping && mapping.pending_configuration > 0 ? "warning" : "success"}
        />
      </div>

      <div className="mt-6 flex items-center justify-between">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
          {t("knowledge.collections")}
        </h2>
        <Link href="/integrations/weknora" className="text-sm text-secondary hover:underline">
          {t("knowledge.integrationLink")} →
        </Link>
      </div>

      <div className="mt-2 overflow-hidden rounded-lg border border-slate-200 bg-white">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
            <tr>
              <th className="px-4 py-2">{t("knowledge.scopeCode")}</th>
              <th className="px-4 py-2">{t("knowledge.displayName")}</th>
              <th className="px-4 py-2">{t("knowledge.allowedAgents")}</th>
              <th className="px-4 py-2">{t("knowledge.searchable")}</th>
              <th className="px-4 py-2">{t("knowledge.writable")}</th>
              <th className="px-4 py-2">{t("knowledge.requiresApproval")}</th>
              <th className="px-4 py-2">{t("knowledge.connectionStatus")}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {collections.map((c) => (
              <tr key={c.local_scope_code}>
                <td className="px-4 py-2 font-mono text-xs text-secondary">{c.local_scope_code}</td>
                <td className="px-4 py-2 text-slate-700">{c.display_name ?? c.local_scope_code}</td>
                <td className="px-4 py-2 text-slate-500">{c.allowed_agents.join(", ")}</td>
                <td className="px-4 py-2">{c.searchable ? "✓" : "—"}</td>
                <td className="px-4 py-2">{c.writable ? "✓" : "—"}</td>
                <td className="px-4 py-2">{c.requires_approval ? "✓" : "—"}</td>
                <td className="px-4 py-2">
                  <Badge tone={c.configured ? "green" : "amber"}>
                    {c.configured ? t("knowledge.configured") : t("knowledge.notConfigured")}
                  </Badge>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
