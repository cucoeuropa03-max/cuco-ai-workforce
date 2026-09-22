"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import StatCard from "@/components/common/StatCard";
import { useI18n } from "@/components/i18n/I18nProvider";
import { getLearningMetrics, getLearningSummary } from "@/lib/api";
import type { LearningMetrics, LearningSummary } from "@/types";

export default function LearningPage() {
  const { t } = useI18n();
  const [summary, setSummary] = useState<LearningSummary | null>(null);
  const [metrics, setMetrics] = useState<LearningMetrics | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    Promise.all([getLearningSummary(), getLearningMetrics()])
      .then(([s, m]) => {
        if (!cancelled) {
          setSummary(s);
          setMetrics(m);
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

  const pct = (r: number) => `${Math.round(r * 100)}%`;

  return (
    <div>
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-primary">{t("learning.title")}</h1>
          <p className="mt-2 text-sm text-slate-500">{t("learning.description")}</p>
        </div>
        <Link href="/lessons" className="rounded-md bg-secondary px-4 py-2 text-sm font-medium text-white hover:bg-secondary/90">
          {t("learning.lessons")} →
        </Link>
      </div>

      {summary?.demo && (
        <div className="mt-4 rounded-lg border border-slate-200 bg-amber-50 px-4 py-2 text-sm font-semibold text-amber-800">
          {t("learning.demoBanner")}
        </div>
      )}

      <h2 className="mt-6 text-sm font-semibold uppercase tracking-wide text-slate-500">
        {t("learning.title")}
      </h2>
      <div className="mt-2 grid grid-cols-2 gap-4 md:grid-cols-4">
        <StatCard label={t("learning.pendingLessons")} value={summary?.pending_lessons ?? 0} tone="warning" />
        <StatCard label={t("learning.underReview")} value={summary?.under_review ?? 0} tone="primary" />
        <StatCard label={t("learning.needInformation")} value={summary?.need_information ?? 0} tone="warning" />
        <StatCard label={t("learning.duplicateLessons")} value={summary?.duplicate_lessons ?? 0} />
        <StatCard label={t("learning.approvedForProposal")} value={summary?.approved_for_proposal ?? 0} tone="success" />
        <StatCard label={t("learning.proposalsPendingApproval")} value={summary?.proposals_pending_approval ?? 0} tone="warning" />
        <StatCard label={t("learning.recurringErrors")} value={summary?.recurring_errors ?? 0} tone="danger" />
        <StatCard label={t("learning.knowledgeGaps")} value={summary?.knowledge_gaps ?? 0} />
        <StatCard label={t("learning.missedEscalations")} value={summary?.missed_escalations ?? 0} tone="danger" />
        <StatCard label={t("learning.unauthorizedAttempts")} value={summary?.unauthorized_action_attempts ?? 0} tone="danger" />
        <StatCard label={t("learning.publicationFailures")} value={summary?.publication_failures ?? 0} tone="danger" />
      </div>

      <h2 className="mt-6 text-sm font-semibold uppercase tracking-wide text-slate-500">
        {t("learning.metrics")}
      </h2>
      <div className="mt-2 grid grid-cols-2 gap-4 md:grid-cols-4">
        <StatCard label={t("learning.acceptanceRate")} value={pct(metrics?.human_acceptance_rate ?? 0)} tone="success" />
        <StatCard label={t("learning.editRate")} value={pct(metrics?.human_edit_rate ?? 0)} />
        <StatCard label={t("learning.rejectionRate")} value={pct(metrics?.rejection_rate ?? 0)} tone="danger" />
        <StatCard label={t("learning.proposals")} value={metrics?.knowledge_proposal_count ?? 0} />
      </div>
    </div>
  );
}
