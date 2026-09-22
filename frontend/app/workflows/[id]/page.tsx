"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import Badge from "@/components/common/Badge";
import { useI18n } from "@/components/i18n/I18nProvider";
import {
  closeWorkflow,
  collectWorkflowEvidence,
  completeWorkflowEvidence,
  decideWorkflow,
  executeWorkflow,
  getWorkflow,
  provideWorkflowEvidence,
  reviewWorkflowKnowledge,
  submitWorkflowRecommendation,
} from "@/lib/api";
import { formatDate, riskTone, slaLevelTone, workflowStateTone } from "@/lib/format";
import type { WorkflowDetail } from "@/types";

const inputCls =
  "w-full rounded-md border border-slate-200 bg-white px-3 py-1.5 text-sm text-slate-700 outline-none transition focus:border-secondary focus:ring-1 focus:ring-secondary";

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="mt-6">
      <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-slate-500">
        {title}
      </h2>
      <div className="rounded-lg border border-slate-200 bg-white p-4">{children}</div>
    </div>
  );
}

export default function WorkflowDetailPage() {
  const { id } = useParams<{ id: string }>();
  const workflowId = Number(id);
  const { t } = useI18n();

  const [detail, setDetail] = useState<WorkflowDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [actionLoading, setActionLoading] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  const [query, setQuery] = useState("");
  const [recommendation, setRecommendation] = useState("");

  useEffect(() => {
    if (!workflowId) return;
    let cancelled = false;
    setLoading(true);
    getWorkflow(workflowId)
      .then((d) => {
        if (!cancelled) {
          setDetail(d);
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
  }, [workflowId, reloadKey]);

  async function run(action: () => Promise<unknown>) {
    setActionLoading(true);
    setActionError(null);
    try {
      await action();
      setReloadKey((k) => k + 1);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : String(err));
    } finally {
      setActionLoading(false);
    }
  }

  if (loading) return <div className="p-6 text-slate-500">{t("common.loading")}</div>;
  if (error)
    return (
      <div className="p-6 text-red-600">
        {t("common.error")}: {error}
      </div>
    );
  if (!detail) return <div className="p-6 text-slate-500">{t("workflow.noWorkflow")}</div>;

  const wf = detail.workflow;
  const allProvided = detail.evidence.length > 0 && detail.evidence.every((e) => e.status === "PROVIDED");

  return (
    <div>
      <Link href="/workflows" className="text-sm text-secondary hover:underline">
        ← {t("workflow.title")}
      </Link>

      <div className="mt-2 flex flex-wrap items-center gap-3">
        <h1 className="text-2xl font-semibold text-primary">
          {t("workflow.title")} #{wf.id}
        </h1>
        <Badge tone={workflowStateTone(wf.current_state)}>{t(`workflowState.${wf.current_state}`)}</Badge>
        <Badge tone={slaLevelTone(wf.sla_level)}>{t(`slaLevel.${wf.sla_level}`)}</Badge>
      </div>

      <div className="mt-6 grid grid-cols-2 gap-x-6 gap-y-4 rounded-lg border border-slate-200 bg-white p-4 md:grid-cols-3">
        <div>
          <div className="text-xs uppercase text-slate-400">{t("cases.columns.caseNumber")}</div>
          <Link href={`/cases/${wf.case_id}`} className="text-sm text-secondary hover:underline">
            #{wf.case_id}
          </Link>
        </div>
        <div>
          <div className="text-xs uppercase text-slate-400">{t("workflow.agent")}</div>
          <div className="text-sm text-slate-700">{wf.assigned_agent ?? "—"}</div>
        </div>
        <div>
          <div className="text-xs uppercase text-slate-400">{t("workflow.slaDue")}</div>
          <div className="text-sm text-slate-700">{formatDate(wf.sla_due_at)}</div>
        </div>
        <div>
          <div className="text-xs uppercase text-slate-400">{t("workflow.escalation")}</div>
          <div className="text-sm text-slate-700">
            {wf.escalation_level > 0 ? `L${wf.escalation_level}${wf.escalation_reason ? ` · ${wf.escalation_reason}` : ""}` : "—"}
          </div>
        </div>
        <div>
          <div className="text-xs uppercase text-slate-400">{t("workflow.started")}</div>
          <div className="text-sm text-slate-700">{formatDate(wf.started_at)}</div>
        </div>
      </div>

      <div className="mt-6 rounded-lg border border-slate-200 bg-white p-4">
        <div className="flex flex-wrap items-center gap-2">
          {wf.current_state === "ASSIGNED" && (
            <button
              onClick={() => run(() => collectWorkflowEvidence(workflowId))}
              disabled={actionLoading}
              className="rounded-md bg-secondary px-3 py-1.5 text-sm font-medium text-white hover:bg-secondary/90 disabled:opacity-50"
            >
              {t("workflow.collectEvidence")}
            </button>
          )}

          {wf.current_state === "COLLECTING_EVIDENCE" && (
            <button
              onClick={() => run(() => completeWorkflowEvidence(workflowId))}
              disabled={actionLoading || !allProvided}
              className="rounded-md bg-secondary px-3 py-1.5 text-sm font-medium text-white hover:bg-secondary/90 disabled:opacity-50"
            >
              {t("workflow.completeEvidence")}
            </button>
          )}

          {wf.current_state === "KNOWLEDGE_REVIEW" && (
            <div className="flex flex-1 items-center gap-2">
              <input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                className={inputCls}
                placeholder={t("workflow.queryPlaceholder")}
              />
              <button
                onClick={() => run(() => reviewWorkflowKnowledge(workflowId, query || "return policy"))}
                disabled={actionLoading}
                className="rounded-md bg-secondary px-3 py-1.5 text-sm font-medium text-white hover:bg-secondary/90 disabled:opacity-50"
              >
                {t("workflow.knowledgeReview")}
              </button>
            </div>
          )}

          {wf.current_state === "RECOMMENDATION_READY" && (
            <div className="flex flex-1 items-center gap-2">
              <input
                value={recommendation}
                onChange={(e) => setRecommendation(e.target.value)}
                className={inputCls}
                placeholder={t("workflow.recommendationPlaceholder")}
              />
              <button
                onClick={() =>
                  run(() =>
                    submitWorkflowRecommendation(workflowId, {
                      recommendation: recommendation || "Proceed with the case",
                      confidence: 0.8,
                      risk_level: "L2",
                    }),
                  )
                }
                disabled={actionLoading}
                className="rounded-md bg-secondary px-3 py-1.5 text-sm font-medium text-white hover:bg-secondary/90 disabled:opacity-50"
              >
                {t("workflow.submitRecommendation")}
              </button>
            </div>
          )}

          {wf.current_state === "APPROVAL_PENDING" && (
            <>
              <button
                onClick={() => run(() => decideWorkflow(workflowId, { decision: "approve", actor_type: "human" }))}
                disabled={actionLoading}
                className="rounded-md bg-success px-3 py-1.5 text-sm font-medium text-white hover:bg-success/90 disabled:opacity-50"
              >
                {t("workflow.approve")}
              </button>
              <button
                onClick={() => run(() => decideWorkflow(workflowId, { decision: "reject", actor_type: "human" }))}
                disabled={actionLoading}
                className="rounded-md bg-danger px-3 py-1.5 text-sm font-medium text-white hover:bg-danger/90 disabled:opacity-50"
              >
                {t("workflow.reject")}
              </button>
            </>
          )}

          {wf.current_state === "APPROVED" && (
            <button
              onClick={() => run(() => executeWorkflow(workflowId))}
              disabled={actionLoading}
              className="rounded-md bg-primary px-3 py-1.5 text-sm font-medium text-white hover:bg-primary/90 disabled:opacity-50"
            >
              {t("workflow.execute")}
            </button>
          )}

          {wf.current_state === "EXECUTED" && (
            <button
              onClick={() => run(() => closeWorkflow(workflowId))}
              disabled={actionLoading}
              className="rounded-md bg-primary px-3 py-1.5 text-sm font-medium text-white hover:bg-primary/90 disabled:opacity-50"
            >
              {t("workflow.close")}
            </button>
          )}
        </div>
        {actionError && <div className="mt-2 text-sm text-red-600">{actionError}</div>}
      </div>

      <Section title={t("workflow.evidence")}>
        {detail.evidence.length === 0 ? (
          <p className="text-sm text-slate-500">{t("workflow.noEvidence")}</p>
        ) : (
          <ul className="space-y-2">
            {detail.evidence.map((e) => (
              <li key={e.id} className="flex items-center justify-between rounded-md border border-slate-100 px-3 py-2">
                <div>
                  <span className="text-sm text-slate-700">{e.name}</span>
                  <Badge tone={e.status === "PROVIDED" ? "green" : "amber"}>
                    {t(e.status === "PROVIDED" ? "workflow.provided" : "workflow.required")}
                  </Badge>
                </div>
                {e.status !== "PROVIDED" && wf.current_state === "COLLECTING_EVIDENCE" && (
                  <button
                    onClick={() => run(() => provideWorkflowEvidence(workflowId, e.name))}
                    disabled={actionLoading}
                    className="rounded-md border border-slate-200 px-3 py-1 text-xs text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                  >
                    {t("workflow.provideEvidence")}
                  </button>
                )}
              </li>
            ))}
          </ul>
        )}
      </Section>

      <Section title={t("workflow.recommendation")}>
        {detail.recommendation ? (
          <div>
            <p className="text-sm text-slate-700">{detail.recommendation.recommendation}</p>
            <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-500">
              <span>{t("workflow.confidence")}: {detail.recommendation.confidence.toFixed(2)}</span>
              <span>
                {t("workflow.risk")}:{" "}
                <Badge tone={riskTone(detail.recommendation.risk_level)}>{detail.recommendation.risk_level}</Badge>
              </span>
              <span>{t(`recommendationStatus.${detail.recommendation.status}`)}</span>
            </div>
          </div>
        ) : (
          <p className="text-sm text-slate-500">{t("workflow.noRecommendation")}</p>
        )}
      </Section>

      <Section title={t("workflow.timeline")}>
        {detail.events.length === 0 ? (
          <p className="text-sm text-slate-500">{t("workflow.noTimeline")}</p>
        ) : (
          <ol className="space-y-3">
            {[...detail.events].reverse().map((ev) => (
              <li key={ev.id} className="flex items-start gap-3 text-sm">
                <span className="mt-1 h-2 w-2 shrink-0 rounded-full bg-secondary" />
                <div>
                  <div className="font-medium text-slate-700">
                    {t(`workflowEvent.${ev.event_type}`)}
                    {ev.to_state && ev.from_state !== ev.to_state && (
                      <span className="text-slate-500">
                        {" "}
                        {ev.from_state ? `${t(`workflowState.${ev.from_state}`)} → ` : ""}
                        {t(`workflowState.${ev.to_state}`)}
                      </span>
                    )}
                  </div>
                  {ev.description && <div className="text-slate-600">{ev.description}</div>}
                  <div className="text-xs text-slate-400">
                    {ev.performed_by ?? "—"} · {formatDate(ev.timestamp)}
                  </div>
                </div>
              </li>
            ))}
          </ol>
        )}
      </Section>
    </div>
  );
}
