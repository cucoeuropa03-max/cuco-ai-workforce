"use client";

import { useEffect, useState } from "react";
import Badge from "@/components/common/Badge";
import {
  getOperationsCommandCenter,
  listCollaborations,
  listOperationalGoals,
  listOperationalMemory,
} from "@/lib/api";
import type {
  CollaborationRequest,
  CommandCenter,
  OperationalGoal,
  OperationalMemory,
} from "@/types";

export default function OperationsPage() {
  const [center, setCenter] = useState<CommandCenter | null>(null);
  const [goals, setGoals] = useState<OperationalGoal[]>([]);
  const [memory, setMemory] = useState<OperationalMemory[]>([]);
  const [collaborations, setCollaborations] = useState<CollaborationRequest[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      getOperationsCommandCenter(),
      listOperationalGoals(),
      listOperationalMemory(),
      listCollaborations(),
    ])
      .then(([c, g, m, col]) => {
        setCenter(c);
        setGoals(g);
        setMemory(m);
        setCollaborations(col);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-6 text-slate-500">Loading…</div>;
  if (error) return <div className="p-6 text-red-600">Error: {error}</div>;

  return (
    <div className="p-6">
      <h1 className="text-2xl font-semibold text-slate-900">Operations Command Center</h1>
      <p className="mb-6 text-sm text-slate-500">
        Autonomous operations loop — observe, analyze, plan, execute, verify, learn,
        improve. Nothing bypasses approval, execution governance or knowledge governance.
      </p>

      <div className="mb-6 grid grid-cols-4 gap-4">
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Goals</div>
          <div className="text-2xl font-semibold">{center?.goals.total ?? 0}</div>
        </div>
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Active goals</div>
          <div className="text-2xl font-semibold text-green-600">{center?.goals.active ?? 0}</div>
        </div>
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">At-risk goals</div>
          <div className="text-2xl font-semibold text-amber-600">{center?.goals.at_risk ?? 0}</div>
        </div>
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Approval backlog</div>
          <div className="text-2xl font-semibold text-red-600">{center?.queues.approval_queue ?? 0}</div>
        </div>
      </div>

      <h2 className="mb-2 text-lg font-semibold text-slate-800">Goals</h2>
      <div className="mb-6 overflow-hidden rounded-lg border border-slate-200">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-slate-600">
            <tr>
              <th className="px-4 py-2">Goal</th>
              <th className="px-4 py-2">Owner</th>
              <th className="px-4 py-2">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {goals.map((g) => (
              <tr key={g.id}>
                <td className="px-4 py-2 font-medium">{g.title}</td>
                <td className="px-4 py-2">{g.goal_owner ?? "—"}</td>
                <td className="px-4 py-2">
                  <Badge tone={g.status === "ACTIVE" ? "green" : g.status === "AT_RISK" ? "amber" : "gray"}>
                    {g.status}
                  </Badge>
                </td>
              </tr>
            ))}
            {goals.length === 0 && (
              <tr>
                <td colSpan={3} className="px-4 py-6 text-center text-slate-500">No goals.</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <h2 className="mb-2 text-lg font-semibold text-slate-800">Collaborations</h2>
      <div className="mb-6 overflow-hidden rounded-lg border border-slate-200">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-slate-600">
            <tr>
              <th className="px-4 py-2">Type</th>
              <th className="px-4 py-2">Target</th>
              <th className="px-4 py-2">Status</th>
              <th className="px-4 py-2">Summary</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {collaborations.map((c) => (
              <tr key={c.id}>
                <td className="px-4 py-2">{c.request_type}</td>
                <td className="px-4 py-2">{c.target_agent_code}</td>
                <td className="px-4 py-2">
                  <Badge tone={c.status === "RESOLVED" ? "green" : c.status === "OPEN" ? "blue" : "gray"}>
                    {c.status}
                  </Badge>
                </td>
                <td className="px-4 py-2 text-slate-600">{c.summary}</td>
              </tr>
            ))}
            {collaborations.length === 0 && (
              <tr>
                <td colSpan={4} className="px-4 py-6 text-center text-slate-500">No collaboration requests.</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <h2 className="mb-2 text-lg font-semibold text-slate-800">Operational memory</h2>
      <div className="overflow-hidden rounded-lg border border-slate-200">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-slate-600">
            <tr>
              <th className="px-4 py-2">Kind</th>
              <th className="px-4 py-2">Subject</th>
              <th className="px-4 py-2">Detail</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {memory.map((m) => (
              <tr key={m.id}>
                <td className="px-4 py-2">
                  <Badge tone="gray">{m.memory_kind}</Badge>
                </td>
                <td className="px-4 py-2 font-medium">{m.subject}</td>
                <td className="px-4 py-2 text-slate-600">{m.detail ?? "—"}</td>
              </tr>
            ))}
            {memory.length === 0 && (
              <tr>
                <td colSpan={3} className="px-4 py-6 text-center text-slate-500">No operational memory.</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
