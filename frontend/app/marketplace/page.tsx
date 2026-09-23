"use client";

import { useEffect, useState } from "react";
import Badge from "@/components/common/Badge";
import {
  getMarketplaceDashboard,
  listMarketplaceChanges,
  listMarketplaceProfiles,
  listMarketplaceSkills,
} from "@/lib/api";
import type {
  MarketplaceChange,
  MarketplaceDashboard,
  MarketplaceProfile,
  MarketplaceSkill,
} from "@/types";

export default function MarketplacePage() {
  const [dashboard, setDashboard] = useState<MarketplaceDashboard | null>(null);
  const [profiles, setProfiles] = useState<MarketplaceProfile[]>([]);
  const [skills, setSkills] = useState<MarketplaceSkill[]>([]);
  const [changes, setChanges] = useState<MarketplaceChange[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      getMarketplaceDashboard(),
      listMarketplaceProfiles(),
      listMarketplaceSkills(),
      listMarketplaceChanges(),
    ])
      .then(([d, p, s, c]) => {
        setDashboard(d);
        setProfiles(p);
        setSkills(s);
        setChanges(c);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-6 text-slate-500">Loading…</div>;
  if (error) return <div className="p-6 text-red-600">Error: {error}</div>;

  return (
    <div className="p-6">
      <div className="mb-4 flex items-center gap-3">
        <h1 className="text-2xl font-semibold text-slate-900">Marketplace Interaction</h1>
        <Badge tone="amber">MOCK MODE</Badge>
      </div>
      <p className="mb-6 text-sm text-slate-500">
        Browser-first interaction with Miravia and AliExpress. Every operation routes
        through the Execution Governance layer — skills create structured tasks, never
        execute directly.
      </p>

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
          <div className="text-sm text-slate-500">Platforms</div>
          <div className="text-2xl font-semibold">{dashboard?.platforms.join(", ") ?? "—"}</div>
        </div>
      </div>

      <h2 className="mb-2 text-lg font-semibold text-slate-800">Profiles</h2>
      <div className="mb-6 overflow-hidden rounded-lg border border-slate-200">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-slate-600">
            <tr>
              <th className="px-4 py-2">Profile</th>
              <th className="px-4 py-2">Platform</th>
              <th className="px-4 py-2">Status</th>
              <th className="px-4 py-2">Allowed actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {profiles.map((p) => (
              <tr key={p.profile_code}>
                <td className="px-4 py-2 font-medium">{p.profile_code}</td>
                <td className="px-4 py-2">{p.platform}</td>
                <td className="px-4 py-2">
                  <Badge tone={p.status === "ACTIVE" ? "green" : "gray"}>{p.status}</Badge>
                </td>
                <td className="px-4 py-2 text-slate-500">
                  {(p.allowed_actions ?? []).length} actions
                </td>
              </tr>
            ))}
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
