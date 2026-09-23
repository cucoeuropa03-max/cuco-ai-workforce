"use client";

import { useEffect, useState } from "react";
import Badge from "@/components/common/Badge";
import { listLlmProviders } from "@/lib/api";
import type { LLMProvider } from "@/types";

function healthyTone(healthy: boolean, available: boolean) {
  return healthy && available ? "green" : available ? "amber" : "red";
}

export default function LlmProvidersPage() {
  const [providers, setProviders] = useState<LLMProvider[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listLlmProviders()
      .then(setProviders)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-6 text-slate-500">Loading…</div>;
  if (error) return <div className="p-6 text-red-600">Error: {error}</div>;

  return (
    <div className="p-6">
      <h1 className="text-2xl font-semibold text-slate-900">LLM Providers</h1>
      <p className="mb-4 text-sm text-slate-500">
        Provider health, configuration and circuit state. API keys are never exposed.
      </p>
      <div className="overflow-hidden rounded-lg border border-slate-200">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-slate-600">
            <tr>
              <th className="px-4 py-2">Provider</th>
              <th className="px-4 py-2">Mode</th>
              <th className="px-4 py-2">Health</th>
              <th className="px-4 py-2">Circuit</th>
              <th className="px-4 py-2">API Key</th>
              <th className="px-4 py-2">Base URL</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {providers.map((p) => (
              <tr key={p.provider}>
                <td className="px-4 py-2 font-medium">{p.provider}</td>
                <td className="px-4 py-2">{p.mode}</td>
                <td className="px-4 py-2">
                  <Badge tone={healthyTone(p.healthy, p.available)}>
                    {p.healthy && p.available ? "Healthy" : p.available ? "Degraded" : "Unavailable"}
                  </Badge>
                </td>
                <td className="px-4 py-2">
                  <Badge tone={p.circuit_state === "OPEN" ? "red" : "gray"}>
                    {p.circuit_state ?? "—"}
                  </Badge>
                </td>
                <td className="px-4 py-2">{p.api_key_configured ? "Yes" : "No"}</td>
                <td className="px-4 py-2">{p.base_url_configured ? "Yes" : "No"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
