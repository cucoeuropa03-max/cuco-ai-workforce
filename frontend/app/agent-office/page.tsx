"use client";

import { useEffect, useState } from "react";
import Badge from "@/components/common/Badge";
import PageHeader from "@/components/common/PageHeader";
import { useI18n } from "@/components/i18n/I18nProvider";
import {
  getCumoraChannels,
  getCumoraHealth,
  getIntegrationHealth,
  listAgentOfficeActivities,
  listAgentOfficeRooms,
  listOutboxEvents,
} from "@/lib/api";

function modeBadge(mode: string | undefined): "green" | "amber" | "red" {
  if (mode === "MOCK") return "amber";
  if (mode === "REMOTE" || mode === "LOCAL") return "green";
  return "red";
}

// The real Cumora deployment (side-by-side). Override with
// NEXT_PUBLIC_CUMORA_URL when hosted elsewhere.
const CUMORA_URL = process.env.NEXT_PUBLIC_CUMORA_URL ?? "http://localhost:5181";

export default function AgentOfficePage() {
  const { t } = useI18n();
  const [health, setHealth] = useState<{ mode: string; available: boolean } | null>(null);
  const [channels, setChannels] = useState<Record<string, unknown>[]>([]);
  const [rooms, setRooms] = useState<{ items: unknown[]; total: number }>({ items: [], total: 0 });
  const [activities, setActivities] = useState<{ items: unknown[]; total: number }>({ items: [], total: 0 });
  const [outbox, setOutbox] = useState<{ items: unknown[]; total: number }>({ items: [], total: 0 });
  const [integration, setIntegration] = useState<{ collaboration: { mode: string; available: boolean }; knowledge: { mode: string; available: boolean } } | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    Promise.all([
      getCumoraHealth(),
      getCumoraChannels(),
      listAgentOfficeRooms(),
      listAgentOfficeActivities(),
      listOutboxEvents({ limit: 100 }),
      getIntegrationHealth(),
    ])
      .then(([h, ch, rm, act, ob, ig]) => {
        if (!cancelled) {
          setHealth(h);
          setChannels(ch);
          setRooms(rm);
          setActivities(act);
          setOutbox(ob);
          setIntegration(ig);
        }
      })
      .catch(() => {})
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  if (loading) return <div className="p-6 text-slate-500">{t("common.loading")}</div>;

  return (
    <div>
      <PageHeader title="Agent Office" description="Cumora collaboration layer (MOCK by default)." />

      <a
        href={CUMORA_URL}
        target="_blank"
        rel="noreferrer"
        className="mt-4 inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 transition-colors hover:bg-slate-50"
      >
        <span aria-hidden>◈</span> Open Cumora
        <span className="text-slate-400" aria-hidden>↗</span>
      </a>

      <div className="mt-4 flex flex-wrap items-center gap-3 rounded-lg border border-slate-200 bg-white p-4">
        <span className="text-sm font-medium text-slate-600">Cumora:</span>
        <Badge tone={modeBadge(health?.mode)}>{health?.mode ?? "—"}</Badge>
        <span className="text-sm text-slate-600">WeKnora:</span>
        <Badge tone={modeBadge(integration?.knowledge.mode)}>{integration?.knowledge.mode ?? "—"}</Badge>
        <span className="text-sm text-slate-600">Outbox events: {outbox.total}</span>
      </div>

      <h2 className="mt-6 text-sm font-semibold uppercase tracking-wide text-slate-500">Channels</h2>
      <div className="mt-2 grid grid-cols-2 gap-3 md:grid-cols-4">
        {channels.map((c) => (
          <div key={String(c.channel_code)} className="rounded-lg border border-slate-200 bg-white p-3">
            <div className="font-mono text-xs text-secondary">{String(c.channel_code)}</div>
            <div className="text-sm font-medium text-slate-700">{String(c.display_name)}</div>
          </div>
        ))}
      </div>

      <h2 className="mt-6 text-sm font-semibold uppercase tracking-wide text-slate-500">Case Rooms ({rooms.total})</h2>
      <p className="mt-2 text-sm text-slate-500">
        {rooms.total === 0 ? "No rooms yet — start a workflow on a case to create a room." : "Rooms are mapped to cases via the transactional outbox."}
      </p>

      <h2 className="mt-6 text-sm font-semibold uppercase tracking-wide text-slate-500">Activity Feed ({activities.total})</h2>
      {activities.total === 0 ? (
        <p className="mt-2 text-sm text-slate-500">No activities yet.</p>
      ) : (
        <ul className="mt-2 space-y-1 text-sm text-slate-700">
          {(activities.items as { id: number; summary: string }[]).slice(0, 10).map((a) => (
            <li key={a.id} className="border-b border-slate-100 py-1">{a.summary}</li>
          ))}
        </ul>
      )}
    </div>
  );
}
