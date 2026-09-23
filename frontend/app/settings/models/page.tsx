"use client";

import { useEffect, useState } from "react";
import Badge from "@/components/common/Badge";
import { listLlmModels, refreshLlmModels } from "@/lib/api";
import type { LLMModel } from "@/types";

export default function LlmModelsPage() {
  const [models, setModels] = useState<LLMModel[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const load = () => listLlmModels().then(setModels);

  useEffect(() => {
    load()
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const onRefresh = () => {
    setRefreshing(true);
    refreshLlmModels()
      .then(() => load())
      .catch((e) => setError(e.message))
      .finally(() => setRefreshing(false));
  };

  if (loading) return <div className="p-6 text-slate-500">Loading…</div>;
  if (error) return <div className="p-6 text-red-600">Error: {error}</div>;

  return (
    <div className="p-6">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">LLM Models</h1>
          <p className="text-sm text-slate-500">Discovered models from each provider. Tiers are admin-configured.</p>
        </div>
        <button
          onClick={onRefresh}
          disabled={refreshing}
          className="rounded bg-slate-900 px-3 py-1.5 text-sm text-white disabled:opacity-50"
        >
          {refreshing ? "Refreshing…" : "Refresh discovery"}
        </button>
      </div>
      <div className="overflow-hidden rounded-lg border border-slate-200">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-slate-600">
            <tr>
              <th className="px-4 py-2">Provider</th>
              <th className="px-4 py-2">Model</th>
              <th className="px-4 py-2">Quality</th>
              <th className="px-4 py-2">Cost</th>
              <th className="px-4 py-2">Enabled</th>
              <th className="px-4 py-2">Structured</th>
              <th className="px-4 py-2">Streaming</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {models.map((m) => (
              <tr key={m.id}>
                <td className="px-4 py-2">{m.provider_code}</td>
                <td className="px-4 py-2 font-medium">{m.model_id}</td>
                <td className="px-4 py-2">{m.quality_tier ?? "—"}</td>
                <td className="px-4 py-2">{m.cost_tier ?? "—"}</td>
                <td className="px-4 py-2">
                  <Badge tone={m.enabled ? "green" : "gray"}>{m.enabled ? "Enabled" : "Disabled"}</Badge>
                </td>
                <td className="px-4 py-2">{m.supports_structured_output ? "Yes" : "No"}</td>
                <td className="px-4 py-2">{m.supports_streaming ? "Yes" : "No"}</td>
              </tr>
            ))}
            {models.length === 0 && (
              <tr>
                <td colSpan={7} className="px-4 py-6 text-center text-slate-500">
                  No models discovered yet. Click “Refresh discovery”.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
