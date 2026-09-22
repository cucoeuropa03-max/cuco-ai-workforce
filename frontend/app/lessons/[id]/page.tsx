"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import Badge from "@/components/common/Badge";
import { useI18n } from "@/components/i18n/I18nProvider";
import { approveLessonForProposal, getLesson, rejectLesson, triageLesson } from "@/lib/api";
import { formatDate, lessonStatusTone, riskTone } from "@/lib/format";
import type { Lesson } from "@/types";

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="mt-6">
      <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-slate-500">{title}</h2>
      <div className="rounded-lg border border-slate-200 bg-white p-4">{children}</div>
    </div>
  );
}

export default function LessonDetailPage() {
  const { id } = useParams<{ id: string }>();
  const lessonId = Number(id);
  const { t } = useI18n();

  const [lesson, setLesson] = useState<Lesson | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [actionError, setActionError] = useState<string | null>(null);

  useEffect(() => {
    if (!lessonId) return;
    let cancelled = false;
    getLesson(lessonId)
      .then((l) => {
        if (!cancelled) {
          setLesson(l);
          setError(null);
        }
      })
      .catch((e) => {
        if (!cancelled) setError(e.message);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [lessonId, reloadKey]);

  async function run(action: () => Promise<unknown>) {
    setActionError(null);
    try {
      await action();
      setReloadKey((k) => k + 1);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : String(err));
    }
  }

  if (loading) return <div className="p-6 text-slate-500">{t("common.loading")}</div>;
  if (error)
    return (
      <div className="p-6 text-red-600">
        {t("common.error")}: {error}
      </div>
    );
  if (!lesson) return <div className="p-6 text-slate-500">{t("learning.noLessons")}</div>;

  return (
    <div>
      <Link href="/lessons" className="text-sm text-secondary hover:underline">
        ← {t("learning.lessons")}
      </Link>

      <div className="mt-2 flex flex-wrap items-center gap-3">
        <h1 className="text-2xl font-semibold text-primary">{lesson.title}</h1>
        <span className="font-mono text-sm text-slate-400">{lesson.lesson_number}</span>
        <Badge tone={lessonStatusTone(lesson.status)}>{t(`lessonStatus.${lesson.status}`)}</Badge>
        <Badge tone={riskTone(lesson.risk_level)}>{lesson.risk_level}</Badge>
      </div>

      <div className="mt-6 grid grid-cols-2 gap-x-6 gap-y-4 rounded-lg border border-slate-200 bg-white p-4 md:grid-cols-3">
        <div>
          <div className="text-xs uppercase text-slate-400">{t("workflow.agent")}</div>
          <div className="text-sm text-slate-700">{lesson.agent_id ?? "—"}</div>
        </div>
        <div>
          <div className="text-xs uppercase text-slate-400">{t("knowledge.platform")}</div>
          <div className="text-sm text-slate-700">{lesson.platform ?? "—"}</div>
        </div>
        <div>
          <div className="text-xs uppercase text-slate-400">{t("knowledge.caseType")}</div>
          <div className="text-sm text-slate-700">{lesson.case_type ?? "—"}</div>
        </div>
        <div>
          <div className="text-xs uppercase text-slate-400">{t("workflow.state")}</div>
          <div className="text-sm text-slate-700">{lesson.human_action ? t(`humanAction.${lesson.human_action}`) : "—"}</div>
        </div>
        <div>
          <div className="text-xs uppercase text-slate-400">{t("knowledge.scopeCode")}</div>
          <div className="text-sm text-slate-700">{lesson.target_knowledge_scope ?? "—"}</div>
        </div>
      </div>

      <div className="mt-6 grid grid-cols-1 gap-4 md:grid-cols-2">
        <Section title={`AI ${t("workflow.recommendation")}`}>
          <p className="text-sm text-slate-700">{lesson.original_ai_output ?? "—"}</p>
        </Section>
        <Section title={t("learning.underReview")}>
          <p className="text-sm text-slate-700">{lesson.human_final_output ?? "—"}</p>
        </Section>
      </div>

      {lesson.human_feedback && (
        <Section title="Human Feedback">
          <p className="text-sm text-slate-700">{lesson.human_feedback}</p>
        </Section>
      )}
      {lesson.difference_summary && (
        <Section title="Difference">
          <p className="text-sm text-slate-600">{lesson.difference_summary}</p>
        </Section>
      )}
      {lesson.detected_problem_type && (
        <Section title="Detected Problem">
          <p className="text-sm text-slate-700">
            {lesson.detected_problem_type} · {lesson.root_cause_category ?? "UNKNOWN"}
          </p>
        </Section>
      )}

      {(lesson.status === "PROPOSED" || lesson.status === "TRIAGED" || lesson.status === "UNDER_REVIEW") && (
        <div className="mt-6 flex flex-wrap items-center gap-2 rounded-lg border border-slate-200 bg-white p-4">
          {lesson.status === "PROPOSED" && (
            <button
              onClick={() => run(() => triageLesson(lessonId))}
              className="rounded-md bg-secondary px-4 py-2 text-sm font-medium text-white hover:bg-secondary/90"
            >
              {t("lessonStatus.TRIAGED")}
            </button>
          )}
          {lesson.status !== "PROPOSED" && (
            <button
              onClick={() => run(() => approveLessonForProposal(lessonId))}
              className="rounded-md bg-success px-4 py-2 text-sm font-medium text-white hover:bg-success/90"
            >
              {t("lessonStatus.APPROVED_FOR_KNOWLEDGE_PROPOSAL")}
            </button>
          )}
          <button
            onClick={() => run(() => rejectLesson(lessonId))}
            className="rounded-md bg-danger px-4 py-2 text-sm font-medium text-white hover:bg-danger/90"
          >
            {t("lessonStatus.REJECTED")}
          </button>
          {actionError && <span className="text-sm text-red-600">{actionError}</span>}
        </div>
      )}
    </div>
  );
}
