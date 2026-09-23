"use client";

import { useEffect, useState } from "react";
import Badge from "@/components/common/Badge";
import {
  getMarketplaceDashboard,
  getMarketplaceEnvironment,
  listMarketplaceChanges,
  listMarketplaceEvents,
  listMarketplaceSelectors,
  listMarketplaceSessions,
  listMarketplaceSkills,
  listTwinStates,
} from "@/lib/api";
import type {
  MarketplaceChange,
  MarketplaceDashboard,
  MarketplaceEvent,
  MarketplaceSelector,
  MarketplaceSession,
  MarketplaceSkill,
  MarketplaceTwinState,
} from "@/types";

export default function MarketplacePage() {
  const [dashboard, setDashboard] = useState<MarketplaceDashboard | null>(null);
  const [environment, setEnvironment] = useState("MOCK");
  const [skills, setSkills] = useState<MarketplaceSkill[]>([]);
  const [changes, setChanges] = useState<MarketplaceChange[]>([]);
  const [twin, setTwin] = useState<MarketplaceTwinState[]>([]);
  const [events, setEvents] = useState<MarketplaceEvent[]>([]);
  const [selectors, setSelectors] = useState<MarketplaceSelector[]>([]);
  const [sessions, setSessions] = useState<MarketplaceSession[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      getMarketplaceDashboard(),
      getMarketplaceEnvironment(),
      listMarketplaceSkills(),
      listMarketplaceChanges(),
      listTwinStates(),
      listMarketplaceEvents(),
      listMarketplaceSelectors(),
      listMarketplaceSessions(),
    ])
      .then(([d, env, s, c, t, e, sel, sess]) => {
        setDashboard(d);
        setEnvironment(env.environment);
        setSkills(s);
        setChanges(c);
        setTwin(t);
        setEvents(e);
        setSelectors(sel);
        setSessions(sess);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-6 text-slate-500">Loading…</div>;
  if (error) return <div className="p-6 text-red-600">Error: {error}</div>;

  const selectorFailures = selectors.filter((s) => s.status !== "ACTIVE").length;

  return (
    <div className="p-6">
      <div className="mb-4 flex items-center gap-3">
        <h1 className="text-2xl font-semibold text-slate-900">Marketplace Interaction</h1>
        <Badge tone={environment === "MOCK" ? "amber" : environment === "SANDBOX" ? "blue" : "red"}>
          {environment} MODE
        </Badge>
      </div>
      <p className="mb-6 text-sm text-slate-500">
        Browser-first interaction with Miravia and AliExpress. Every operation routes
        through the Execution Governance layer — skills create structured tasks, never
        execute directly.
      </p>

      <div className="mb-6 grid grid-cols-4 gap-4">
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Twin states</div>
          <div className="text-2xl font-semibold">{twin.length}</div>
        </div>
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Events</div>
          <div className="text-2xl font-semibold">{events.length}</div>
        </div>
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Selector failures</div>
          <div className="text-2xl font-semibold text-red-600">{selectorFailures}</div>
        </div>
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Sessions</div>
          <div className="text-2xl font-semibold">{sessions.length}</div>
        </div>
      </div>

      <div className="mb-6 grid grid-cols-4 gap-4">
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Profiles</div>
          <div className="text-2xl font-semibold">{dashboard?.profiles ?? 0}</div>
        </div>
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Skills</div>
          <div className="text-2xl font-semibold">{dashboard?.skills ?? 0}</div>
        </div>
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Change alerts</div>
          <div className="text-2xl font-semibold text-red-600">{dashboard?.change_alerts ?? 0}</div>
        </div>
        <div className="rounded-lg border border-slate-200 p-4">
          <div className="text-sm text-slate-500">Sync lag</div>
          <div className="text-2xl font-semibold">{dashboard?.sync_lag_seconds ?? 0}s</div>
        </div>
      </div>

      <h2 className="mb-2 text-lg font-semibold text-slate-800">Digital Twin</h2>
      <div className="mb-6 overflow-hidden rounded-lg border border-slate-200">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-slate-600">
            <tr>
              <th className="px-4 py-2">Platform</th>
              <th className="px-4 py-2">Kind</th>
              <th className="px-4 py-2">Reference</th>
              <th className="px-4 py-2">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {twin.map((t) => (
              <tr key={t.id}>
                <td className="px-4 py-2">{t.platform}</td>
                <td className="px-4 py-2">{t.state_kind}</td>
                <td className="px-4 py-2 font-medium">{t.reference}</td>
                <td className="px-4 py-2">{t.status ?? "—"}</td>
              </tr>
            ))}
            {twin.length === 0 && (
              <tr>
                <td colSpan={4} className="px-4 py-6 text-center text-slate-500">
                  No twin states yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <h2 className="mb-2 text-lg font-semibold text-slate-800">Skills</h2>
      <div className="mb-6 overflow-hidden rounded-lg border border-slate-200">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-slate-600">
            <tr>
              <th className="px-4 py-2">Skill</th>
              <th className="px-4 py-2">Platform</th>
              <th className="px-4 py-2">Domain</th>
              <th className="px-4 py-2">Maps to action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {skills.map((s) => (
              <tr key={s.skill_code}>
                <td className="px-4 py-2 font-medium">{s.skill_code}</td>
                <td className="px-4 py-2">{s.platform}</td>
                <td className="px-4 py-2">{s.domain}</td>
                <td className="px-4 py-2 text-slate-500">{s.action_code}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h2 className="mb-2 text-lg font-semibold text-slate-800">Change alerts</h2>
      <div className="overflow-hidden rounded-lg border border-slate-200">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-slate-600">
            <tr>
              <th className="px-4 py-2">Platform</th>
              <th className="px-4 py-2">Change</th>
              <th className="px-4 py-2">Severity</th>
              <th className="px-4 py-2">Description</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {changes.map((c) => (
              <tr key={c.id}>
                <td className="px-4 py-2">{c.platform}</td>
                <td className="px-4 py-2">
                  <Badge tone="red">{c.change_type}</Badge>
                </td>
                <td className="px-4 py-2">{c.severity}</td>
                <td className="px-4 py-2 text-slate-600">{c.description}</td>
              </tr>
            ))}
            {changes.length === 0 && (
              <tr>
                <td colSpan={4} className="px-4 py-6 text-center text-slate-500">
                  No change alerts.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
