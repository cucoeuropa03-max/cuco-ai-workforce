"use client";

import { useEffect, useState } from "react";
import Badge from "@/components/common/Badge";
import {
  listHumanChannels,
  listHumanInboundEvents,
  listHumanNotifications,
  listHumanUsers,
} from "@/lib/api";
import type {
  ChannelInboundEvent,
  HumanChannel,
  HumanNotification,
  HumanUser,
} from "@/types";

export default function HumanHubPage() {
  const [channels, setChannels] = useState<HumanChannel[]>([]);
  const [users, setUsers] = useState<HumanUser[]>([]);
  const [notifications, setNotifications] = useState<HumanNotification[]>([]);
  const [events, setEvents] = useState<ChannelInboundEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      listHumanChannels(),
      listHumanUsers(),
      listHumanNotifications(),
      listHumanInboundEvents(),
    ])
      .then(([c, u, n, e]) => {
        setChannels(c);
        setUsers(u);
        setNotifications(n);
        setEvents(e);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-6 text-slate-500">Loading…</div>;
  if (error) return <div className="p-6 text-red-600">Error: {error}</div>;

  const mockOnly = channels.every((c) => c.mode === "MOCK");

  return (
    <div className="p-6">
      <div className="mb-4 flex items-center gap-3">
        <h1 className="text-2xl font-semibold text-slate-900">Human Interaction Hub</h1>
        {mockOnly && <Badge tone="amber">MOCK MODE</Badge>}
      </div>
      <p className="mb-6 text-sm text-slate-500">
        Connects the AI workforce to humans over DingTalk, WhatsApp, Teams, Email and
        internal notifications. Channels only notify — they never execute actions.
      </p>

      <h2 className="mb-2 text-lg font-semibold text-slate-800">Channels</h2>
      <div className="mb-6 grid grid-cols-5 gap-4">
        {channels.map((c) => (
          <div key={c.channel} className="rounded-lg border border-slate-200 p-4">
            <div className="text-sm font-medium capitalize">{c.channel}</div>
            <Badge tone={c.healthy && c.available ? "green" : "red"}>
              {c.healthy && c.available ? "Healthy" : "Unavailable"}
            </Badge>
          </div>
        ))}
      </div>

      <h2 className="mb-2 text-lg font-semibold text-slate-800">Humans</h2>
      <div className="mb-6 overflow-hidden rounded-lg border border-slate-200">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-slate-600">
            <tr>
              <th className="px-4 py-2">User</th>
              <th className="px-4 py-2">Name</th>
              <th className="px-4 py-2">Role</th>
              <th className="px-4 py-2">Email</th>
              <th className="px-4 py-2">Phone</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {users.map((u) => (
              <tr key={u.id}>
                <td className="px-4 py-2 font-medium">{u.user_code}</td>
                <td className="px-4 py-2">{u.name}</td>
                <td className="px-4 py-2">{u.role}</td>
                <td className="px-4 py-2">{u.email ?? "—"}</td>
                <td className="px-4 py-2">{u.phone ?? "—"}</td>
              </tr>
            ))}
            {users.length === 0 && (
              <tr>
                <td colSpan={5} className="px-4 py-6 text-center text-slate-500">
                  No human users.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <h2 className="mb-2 text-lg font-semibold text-slate-800">Recent notifications</h2>
      <div className="mb-6 overflow-hidden rounded-lg border border-slate-200">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-slate-600">
            <tr>
              <th className="px-4 py-2">Subject</th>
              <th className="px-4 py-2">Category</th>
              <th className="px-4 py-2">Priority</th>
              <th className="px-4 py-2">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {notifications.map((n) => (
              <tr key={n.id}>
                <td className="px-4 py-2 font-medium">{n.subject}</td>
                <td className="px-4 py-2">{n.category}</td>
                <td className="px-4 py-2">
                  <Badge tone={n.priority === "CRITICAL" || n.priority === "HIGH" ? "red" : "gray"}>
                    {n.priority}
                  </Badge>
                </td>
                <td className="px-4 py-2">{n.status}</td>
              </tr>
            ))}
            {notifications.length === 0 && (
              <tr>
                <td colSpan={4} className="px-4 py-6 text-center text-slate-500">
                  No notifications yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <h2 className="mb-2 text-lg font-semibold text-slate-800">Inbound actions</h2>
      <div className="overflow-hidden rounded-lg border border-slate-200">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-slate-600">
            <tr>
              <th className="px-4 py-2">Action</th>
              <th className="px-4 py-2">Channel</th>
              <th className="px-4 py-2">Entity</th>
              <th className="px-4 py-2">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {events.map((e) => (
              <tr key={e.id}>
                <td className="px-4 py-2">
                  <Badge tone="blue">{e.action}</Badge>
                </td>
                <td className="px-4 py-2">{e.channel_code}</td>
                <td className="px-4 py-2">
                  {e.entity_type}/{e.entity_id}
                </td>
                <td className="px-4 py-2">{e.status}</td>
              </tr>
            ))}
            {events.length === 0 && (
              <tr>
                <td colSpan={4} className="px-4 py-6 text-center text-slate-500">
                  No inbound actions yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
