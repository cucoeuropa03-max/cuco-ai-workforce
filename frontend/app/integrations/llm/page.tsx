"use client";

import { useEffect, useState } from "react";
import Badge from "@/components/common/Badge";
import { getLlmHealth } from "@/lib/api";
import type { LLMHealthSummary } from "@/types";

export default function LlmIntegrationPage() {
  const [health, setHealth] = useState<LLMHealthSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getLlmHealth()
      .then(setHealth)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-6 text-slate-500">Loading…</div>;
  if (error) return <div className="p-6 text-red-600">Error: {error}</div>;
  if (!health) return null;

  const mockOnly = health.providers.every((p) => p.mode === "MOCK");

  return (
    <div className="p-6">
      <div className="mb-4 flex items-center gap-3">
        <h1 className="text-2xl font-semibold text-slate-900">LLM Intelligence Layer</h1>
        {mockOnly && <Badge tone="amber">MOCK MODE</Badge>}
      </div>
      <p className="mb-4 text-sm text-slate-500">
        Governed LLM integration — Claude + DeepSeek behind a unified provider abstraction.
        {mockOnly && " Running in Mock mode: no real model is called."}
      </p>

      <div className="mb-6 grid grid-cols-3 gap-4">
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Providers</div>
          <div className="text-2xl font-semibold">{health.total_providers}</div>
        </div>
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Healthy</div>
          <div className="text-2xl font-semibold text-green-600">{health.healthy_providers}</div>
        </div>
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Open circuits</div>
          <div className="text-2xl font-semibold text-red-600">{health.open_circuit_count}</div>
        </div>
      </div>

      <div className="overflow-hidden rounded-lg border border-slate-200">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-slate-600">
            <tr>
              <th className="px-4 py-2">Provider</th>
              <th className="px-4 py-2">Mode</th>
              <th className="px-4 py-2">Health</th>
              <th className="px-4 py-2">Circuit</th>
              <th className="px-4 py-2">Key</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {health.providers.map((p) => (
              <tr key={p.provider}>
                <td className="px-4 py-2 font-medium">{p.provider}</td>
                <td className="px-4 py-2">{p.mode}</td>
                <td className="px-4 py-2">
                  <Badge tone={p.healthy && p.available ? "green" : "red"}>
                    {p.healthy && p.available ? "Healthy" : "Unavailable"}
                  </Badge>
                </td>
                <td className="px-4 py-2">{p.circuit_state ?? "—"}</td>
                <td className="px-4 py-2">{p.api_key_configured ? "Yes" : "No"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
