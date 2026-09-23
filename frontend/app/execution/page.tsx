"use client";

import { useEffect, useState } from "react";
import Badge from "@/components/common/Badge";
import {
  getBrowserHealth,
  getExecutionDashboard,
  listExecutionActions,
  listExecutionRequests,
} from "@/lib/api";
import type {
  BrowserHealth,
  ExecutionAction,
  ExecutionDashboard,
  ExecutionRequest,
} from "@/types";

function statusTone(status: string) {
  if (status === "SUCCEEDED") return "green";
  if (status === "REJECTED" || status === "FAILED" || status === "BLOCKED") return "red";
  if (status === "APPROVAL_PENDING" || status === "MANUAL_COMPLETION_REQUIRED") return "amber";
  if (status === "AUTHORIZED" || status === "DRY_RUN_COMPLETED") return "teal";
  return "gray";
}

export default function ExecutionPage() {
  const [dashboard, setDashboard] = useState<ExecutionDashboard | null>(null);
  const [actions, setActions] = useState<ExecutionAction[]>([]);
  const [requests, setRequests] = useState<ExecutionRequest[]>([]);
  const [browser, setBrowser] = useState<BrowserHealth | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      getExecutionDashboard(),
      listExecutionActions(),
      listExecutionRequests(),
      getBrowserHealth(),
    ])
      .then(([d, a, r, b]) => {
        setDashboard(d);
        setActions(a);
        setRequests(r);
        setBrowser(b);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-6 text-slate-500">Loading…</div>;
  if (error) return <div className="p-6 text-red-600">Error: {error}</div>;

  const l4Pending = requests.filter((r) => r.status === "APPROVAL_PENDING").length;
  const l5Human = requests.filter((r) => r.status === "MANUAL_COMPLETION_REQUIRED").length;

  return (
    <div className="p-6">
      <div className="mb-4 flex items-center gap-3">
        <h1 className="text-2xl font-semibold text-slate-900">Execution Governance</h1>
        {browser?.mode === "MOCK" && <Badge tone="amber">MOCK MODE</Badge>}
      </div>
      <p className="mb-6 text-sm text-slate-500">
        Governed execution for Browser / API / File / Desktop channels. Nothing executes
        without registered actions, risk classification, policy, dry run, approval and a
        one-time token.
      </p>

      <div className="mb-6 grid grid-cols-4 gap-4">
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Requests</div>
          <div className="text-2xl font-semibold">{dashboard?.requests_total ?? 0}</div>
        </div>
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">L4 pending approvals</div>
          <div className="text-2xl font-semibold text-amber-600">{l4Pending}</div>
        </div>
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">L5 human confirmation</div>
          <div className="text-2xl font-semibold text-red-600">{l5Human}</div>
        </div>
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Registered actions</div>
          <div className="text-2xl font-semibold">{actions.length}</div>
        </div>
      </div>

      <h2 className="mb-2 text-lg font-semibold text-slate-800">Execution requests</h2>
      <div className="overflow-hidden rounded-lg border border-slate-200">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-slate-600">
            <tr>
              <th className="px-4 py-2">Number</th>
              <th className="px-4 py-2">Action</th>
              <th className="px-4 py-2">Risk</th>
              <th className="px-4 py-2">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {requests.map((r) => (
              <tr key={r.id}>
                <td className="px-4 py-2 font-medium">{r.execution_number}</td>
                <td className="px-4 py-2">{r.action_code}</td>
                <td className="px-4 py-2">{r.risk_level}</td>
                <td className="px-4 py-2">
                  <Badge tone={statusTone(r.status)}>{r.status}</Badge>
                </td>
              </tr>
            ))}
            {requests.length === 0 && (
              <tr>
                <td colSpan={4} className="px-4 py-6 text-center text-slate-500">
                  No execution requests yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
