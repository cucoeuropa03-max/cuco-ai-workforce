"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import Badge from "@/components/common/Badge";
import { useI18n } from "@/components/i18n/I18nProvider";
import { listAgents, searchKnowledge } from "@/lib/api";
import { CASE_TYPES, LANGUAGES, PLATFORMS } from "@/lib/enums";
import { knowledgeStatusTone } from "@/lib/format";
import type { Employee, KnowledgeHit, KnowledgeSearchResult } from "@/types";

const inputCls =
  "w-full rounded-md border border-slate-200 bg-white px-3 py-1.5 text-sm text-slate-700 outline-none transition focus:border-secondary focus:ring-1 focus:ring-secondary";

function resultBannerTone(status: string): "amber" | "red" | "green" {
  if (status === "KNOWLEDGE_CONFLICT") return "red";
  if (status === "NO_RELIABLE_KNOWLEDGE" || status === "KNOWLEDGE_SERVICE_UNAVAILABLE") return "amber";
  return "green";
}

export default function KnowledgeSearchPage() {
  const { t } = useI18n();
  const [agents, setAgents] = useState<Employee[]>([]);
  const [question, setQuestion] = useState("");
  const [agentId, setAgentId] = useState("");
  const [platform, setPlatform] = useState("");
  const [caseType, setCaseType] = useState("");
  const [language, setLanguage] = useState("");
  const [result, setResult] = useState<KnowledgeSearchResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    listAgents({ limit: 200 })
      .then((res) => {
        if (!cancelled) {
          setAgents(res.items);
          if (res.items.length > 0) setAgentId(String(res.items[0].id));
        }
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, []);

  async function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    if (!question.trim() || !agentId) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await searchKnowledge({
        agent_id: Number(agentId),
        original_question: question.trim(),
        platform: platform || null,
        case_type: caseType || null,
        language: language || null,
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoading(false);
    }
  }

  const banner = result
    ? result.status === "KNOWLEDGE_CONFLICT"
      ? t("knowledge.conflictDetected")
      : result.status === "NO_RELIABLE_KNOWLEDGE"
        ? t("knowledge.noReliable")
        : result.status === "KNOWLEDGE_SERVICE_UNAVAILABLE"
          ? t("knowledge.serviceUnavailable")
          : null
    : null;

  return (
    <div>
      <Link href="/knowledge" className="text-sm text-secondary hover:underline">
        ← {t("knowledge.overviewTitle")}
      </Link>
      <h1 className="mt-2 text-2xl font-semibold text-primary">{t("knowledge.searchTitle")}</h1>
      <p className="mt-2 text-sm text-slate-500">{t("knowledge.searchDescription")}</p>

      <form onSubmit={handleSearch} className="mt-6 rounded-lg border border-slate-200 bg-white p-4">
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          <div className="md:col-span-2">
            <label className="mb-1 block text-sm font-medium text-slate-600">
              {t("knowledge.searchPlaceholder")}
            </label>
            <input
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              className={inputCls}
              placeholder={t("knowledge.searchPlaceholder")}
            />
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium text-slate-600">{t("knowledge.agent")}</label>
            <select value={agentId} onChange={(e) => setAgentId(e.target.value)} className={inputCls}>
              {agents.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.employee_code} — {a.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium text-slate-600">{t("knowledge.platform")}</label>
            <select value={platform} onChange={(e) => setPlatform(e.target.value)} className={inputCls}>
              <option value="">—</option>
              {PLATFORMS.map((p) => (
                <option key={p} value={p}>{p}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium text-slate-600">{t("knowledge.caseType")}</label>
            <select value={caseType} onChange={(e) => setCaseType(e.target.value)} className={inputCls}>
              <option value="">—</option>
              {CASE_TYPES.map((c) => (
                <option key={c} value={c}>{t(`type.${c}`)}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium text-slate-600">{t("knowledge.language")}</label>
            <select value={language} onChange={(e) => setLanguage(e.target.value)} className={inputCls}>
              <option value="">—</option>
              {LANGUAGES.map((l) => (
                <option key={l} value={l}>{l}</option>
              ))}
            </select>
          </div>
        </div>
        <button
          type="submit"
          disabled={loading || !question.trim() || !agentId}
          className="mt-4 rounded-md bg-secondary px-4 py-2 text-sm font-medium text-white transition hover:bg-secondary/90 disabled:opacity-50"
        >
          {loading ? t("common.saving") : t("knowledge.search")}
        </button>
      </form>

      {error && <div className="mt-4 text-sm text-red-600">{error}</div>}

      {result && (
        <div className="mt-6">
          <div className="flex flex-wrap items-center gap-3">
            <Badge tone={resultBannerTone(result.status)}>{t(`knowledgeQueryStatus.${result.status}`)}</Badge>
            <span className="font-mono text-xs text-slate-400">{result.query_number}</span>
          </div>
          {banner && (
            <div
              className={`mt-3 rounded-lg border px-4 py-3 text-sm font-medium ${
                result.status === "KNOWLEDGE_CONFLICT"
                  ? "border-red-200 bg-red-50 text-red-700"
                  : "border-amber-200 bg-amber-50 text-amber-800"
              }`}
            >
              {banner}
            </div>
          )}

          <div className="mt-4">
            <span className="text-xs uppercase text-slate-400">{t("knowledge.appliedScopes")}: </span>
            <span className="text-sm text-slate-600">{result.applied_scopes.join(", ") || "—"}</span>
          </div>

          <h2 className="mt-6 text-sm font-semibold uppercase tracking-wide text-slate-500">
            {t("knowledge.results")} ({result.hits.length})
          </h2>

          {result.hits.length === 0 ? (
            <p className="mt-2 text-sm text-slate-500">{t("knowledge.noResults")}</p>
          ) : (
            <ul className="mt-2 space-y-3">
              {result.hits.map((h: KnowledgeHit) => (
                <li key={`${h.external_knowledge_id}-${h.version ?? ""}`} className="rounded-lg border border-slate-200 bg-white p-4">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-medium text-slate-700">{h.title}</span>
                    <Badge tone={knowledgeStatusTone(h.status)}>{t(`knowledgeStatus.${h.status}`)}</Badge>
                    {h.conflicting && <Badge tone="red">{t("knowledge.conflict")}</Badge>}
                  </div>
                  <div className="mt-1 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-500">
                    <span className="font-mono text-secondary">{h.scope_code ?? "—"}</span>
                    <span>{t("knowledge.version")}: {h.version ?? "—"}</span>
                    <span>{t("knowledge.score")}: {h.relevance_score.toFixed(3)}</span>
                    {h.source_url && (
                      <a href={h.source_url} target="_blank" rel="noreferrer" className="text-secondary hover:underline">
                        {t("knowledge.source")} ↗
                      </a>
                    )}
                  </div>
                  <p className="mt-2 text-sm text-slate-600">{h.quoted_text}</p>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
