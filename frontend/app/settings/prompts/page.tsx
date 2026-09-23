"use client";

import { useEffect, useState } from "react";
import Badge from "@/components/common/Badge";
import { listPromptTemplates } from "@/lib/api";
import type { PromptTemplate } from "@/types";

function statusTone(status: string) {
  if (status === "APPROVED") return "green";
  if (status === "UNDER_REVIEW") return "amber";
  if (status === "SUPERSEDED") return "purple";
  if (status === "ARCHIVED") return "gray";
  return "blue";
}

export default function PromptsPage() {
  const [templates, setTemplates] = useState<PromptTemplate[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listPromptTemplates()
      .then(setTemplates)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-6 text-slate-500">Loading…</div>;
  if (error) return <div className="p-6 text-red-600">Error: {error}</div>;

  return (
    <div className="p-6">
      <h1 className="text-2xl font-semibold text-slate-900">Prompt Templates</h1>
      <p className="mb-4 text-sm text-slate-500">
        Versioned, governed system-prompt templates. Only APPROVED templates run in production.
      </p>
      <div className="overflow-hidden rounded-lg border border-slate-200">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-slate-600">
            <tr>
              <th className="px-4 py-2">Template</th>
              <th className="px-4 py-2">Task Type</th>
              <th className="px-4 py-2">Version</th>
              <th className="px-4 py-2">Status</th>
              <th className="px-4 py-2">Demo</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {templates.map((t) => (
              <tr key={t.id}>
                <td className="px-4 py-2 font-medium">{t.template_code}</td>
                <td className="px-4 py-2">{t.task_type}</td>
                <td className="px-4 py-2">v{t.template_version}</td>
                <td className="px-4 py-2">
                  <Badge tone={statusTone(t.status)}>{t.status}</Badge>
                </td>
                <td className="px-4 py-2">{t.is_demo ? "Yes" : "No"}</td>
              </tr>
            ))}
            {templates.length === 0 && (
              <tr>
                <td colSpan={5} className="px-4 py-6 text-center text-slate-500">
                  No prompt templates.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
