"use client";

import { useEffect, useState } from "react";
import Badge from "@/components/common/Badge";
import { listRoutingPolicies } from "@/lib/api";
import type { RoutingPolicy } from "@/types";

export default function ModelRoutingPage() {
  const [policies, setPolicies] = useState<RoutingPolicy[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listRoutingPolicies()
      .then(setPolicies)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-6 text-slate-500">Loading…</div>;
  if (error) return <div className="p-6 text-red-600">Error: {error}</div>;

  return (
    <div className="p-6">
      <h1 className="text-2xl font-semibold text-slate-900">Model Routing</h1>
      <p className="mb-4 text-sm text-slate-500">
        Agent model policies — which provider/model serves each task type. All output requires human review.
      </p>
      <div className="overflow-hidden rounded-lg border border-slate-200">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-slate-600">
            <tr>
              <th className="px-4 py-2">Task Type</th>
              <th className="px-4 py-2">Primary</th>
              <th className="px-4 py-2">Fallback</th>
              <th className="px-4 py-2">Human Review</th>
              <th className="px-4 py-2">Knowledge</th>
              <th className="px-4 py-2">Enabled</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {policies.map((p) => (
              <tr key={p.id}>
                <td className="px-4 py-2 font-medium">{p.task_type}</td>
                <td className="px-4 py-2">
                  {p.primary_provider}/{p.primary_model_id}
                </td>
                <td className="px-4 py-2">
                  {p.fallback_provider ? `${p.fallback_provider}/${p.fallback_model_id}` : "—"}
                </td>
                <td className="px-4 py-2">
                  <Badge tone={p.human_review_required ? "green" : "red"}>
                    {p.human_review_required ? "Required" : "Not required"}
                  </Badge>
                </td>
                <td className="px-4 py-2">{p.knowledge_required ? "Required" : "Optional"}</td>
                <td className="px-4 py-2">
                  <Badge tone={p.enabled ? "green" : "gray"}>{p.enabled ? "Enabled" : "Disabled"}</Badge>
                </td>
              </tr>
            ))}
            {policies.length === 0 && (
              <tr>
                <td colSpan={6} className="px-4 py-6 text-center text-slate-500">
                  No routing policies configured.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
