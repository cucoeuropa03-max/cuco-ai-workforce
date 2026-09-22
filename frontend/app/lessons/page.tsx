"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import Badge from "@/components/common/Badge";
import { useI18n } from "@/components/i18n/I18nProvider";
import { listLessons } from "@/lib/api";
import { formatDate, lessonStatusTone, riskTone } from "@/lib/format";
import type { Lesson } from "@/types";

export default function LessonsPage() {
  const { t } = useI18n();
  const [items, setItems] = useState<Lesson[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    listLessons({ limit: 200 })
      .then((res) => {
        if (!cancelled) setItems(res.items);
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
      <Link href="/learning" className="text-sm text-secondary hover:underline">
        ← {t("learning.title")}
      </Link>
      <h1 className="mt-2 text-2xl font-semibold text-primary">{t("learning.lessons")}</h1>

      {items.length === 0 ? (
        <p className="mt-6 text-sm text-slate-500">{t("learning.noLessons")}</p>
      ) : (
        <div className="mt-6 overflow-hidden rounded-lg border border-slate-200 bg-white">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-2">{t("learning.pendingLessons")}</th>
                <th className="px-4 py-2">{t("workflow.agent")}</th>
                <th className="px-4 py-2">{t("workflow.state")}</th>
                <th className="px-4 py-2">{t("workflow.risk")}</th>
                <th className="px-4 py-2">{t("workflow.started")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {items.map((l) => (
                <tr key={l.id}>
                  <td className="px-4 py-2">
                    <Link href={`/lessons/${l.id}`} className="text-secondary hover:underline">
                      <span className="font-mono text-xs">{l.lesson_number}</span>
                      <div className="text-slate-700">{l.title}</div>
                    </Link>
                  </td>
                  <td className="px-4 py-2 text-slate-600">{l.agent_id ?? "—"}</td>
                  <td className="px-4 py-2">
                    <Badge tone={lessonStatusTone(l.status)}>{t(`lessonStatus.${l.status}`)}</Badge>
                  </td>
                  <td className="px-4 py-2">
                    <Badge tone={riskTone(l.risk_level)}>{l.risk_level}</Badge>
                  </td>
                  <td className="px-4 py-2 text-slate-500">{formatDate(l.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
