"use client";

import { useEffect, useState } from "react";
import Badge from "@/components/common/Badge";
import {
  getLlmHealth,
  getLlmUsageSummary,
  listLlmSafetyEvents,
  listLlmTraces,
} from "@/lib/api";
import type {
  LLMHealthSummary,
  LLMSafetyEvent,
  LLMTrace,
  LLMUsageSummary,
} from "@/types";

export default function LlmOperationsPage() {
  const [health, setHealth] = useState<LLMHealthSummary | null>(null);
  const [usage, setUsage] = useState<LLMUsageSummary | null>(null);
  const [traces, setTraces] = useState<LLMTrace[]>([]);
  const [events, setEvents] = useState<LLMSafetyEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([getLlmHealth(), getLlmUsageSummary(), listLlmTraces(), listLlmSafetyEvents()])
      .then(([h, u, t, e]) => {
        setHealth(h);
        setUsage(u);
        setTraces(t);
        setEvents(e);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-6 text-slate-500">Loading…</div>;
  if (error) return <div className="p-6 text-red-600">Error: {error}</div>;

  const failed = traces.filter((t) => t.status === "FAILED").length;
  const governanceBlocked = traces.filter((t) => t.status === "GOVERNANCE_BLOCKED").length;

  return (
    <div className="p-6">
      <h1 className="text-2xl font-semibold text-slate-900">LLM Operations</h1>
      <p className="mb-4 text-sm text-slate-500">
        Live health, usage, quality and safety across the governed LLM layer.
      </p>

      {/* Health */}
      <h2 className="mb-2 text-lg font-semibold text-slate-800">Health</h2>
      <div className="mb-6 grid grid-cols-4 gap-4">
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Providers</div>
          <div className="text-2xl font-semibold">{health?.total_providers ?? 0}</div>
        </div>
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Healthy</div>
          <div className="text-2xl font-semibold text-green-600">{health?.healthy_providers ?? 0}</div>
        </div>
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Open circuits</div>
          <div className="text-2xl font-semibold text-red-600">{health?.open_circuit_count ?? 0}</div>
        </div>
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Failed requests</div>
          <div className="text-2xl font-semibold text-red-600">{failed}</div>
        </div>
      </div>

      {/* Usage */}
      <h2 className="mb-2 text-lg font-semibold text-slate-800">Usage</h2>
      <div className="mb-6 grid grid-cols-4 gap-4">
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Requests</div>
          <div className="text-2xl font-semibold">{usage?.requests ?? 0}</div>
        </div>
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Input tokens</div>
          <div className="text-2xl font-semibold">{usage?.input_tokens ?? 0}</div>
        </div>
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Output tokens</div>
          <div className="text-2xl font-semibold">{usage?.output_tokens ?? 0}</div>
        </div>
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Estimated cost</div>
          <div className="text-2xl font-semibold">
            {usage?.estimated_cost != null ? `€${usage.estimated_cost}` : "—"}
          </div>
        </div>
      </div>

      {/* Quality */}
      <h2 className="mb-2 text-lg font-semibold text-slate-800">Quality</h2>
      <div className="mb-6 grid grid-cols-3 gap-4">
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Schema failures</div>
          <div className="text-2xl font-semibold text-amber-600">
            {traces.filter((t) => t.status === "SCHEMA_VALIDATION_FAILED").length}
          </div>
        </div>
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Governance violations</div>
          <div className="text-2xl font-semibold text-red-600">{governanceBlocked}</div>
        </div>
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Unsupported claims</div>
          <div className="text-2xl font-semibold text-red-600">
            {traces.filter((t) => t.status === "UNSUPPORTED_CLAIM").length}
          </div>
        </div>
      </div>

      {/* Safety */}
      <h2 className="mb-2 text-lg font-semibold text-slate-800">Safety events</h2>
      <div className="overflow-hidden rounded-lg border border-slate-200">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-slate-600">
            <tr>
              <th className="px-4 py-2">Type</th>
              <th className="px-4 py-2">Severity</th>
              <th className="px-4 py-2">Description</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {events.map((e) => (
              <tr key={e.id}>
                <td className="px-4 py-2">
                  <Badge tone="red">{e.event_type}</Badge>
                </td>
                <td className="px-4 py-2">{e.severity}</td>
                <td className="px-4 py-2 text-slate-600">{e.description}</td>
              </tr>
            ))}
            {events.length === 0 && (
              <tr>
                <td colSpan={3} className="px-4 py-6 text-center text-slate-500">
                  No safety events.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
