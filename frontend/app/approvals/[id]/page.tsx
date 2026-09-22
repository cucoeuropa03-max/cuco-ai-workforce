"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import Badge from "@/components/common/Badge";
import { useI18n } from "@/components/i18n/I18nProvider";
import {
  approveApproval,
  createKnowledgePublication,
  getApproval,
  getApprovalHistory,
  getKnowledgePublicationByApproval,
  needInfoApproval,
  rejectApproval,
  retryKnowledgePublication,
} from "@/lib/api";
import { approvalStatusTone, formatDate, publicationStatusTone, riskTone } from "@/lib/format";
import type { Approval, AuditLog, KnowledgePublication } from "@/types";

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

function InfoItem({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div>
      <div className="text-xs uppercase text-slate-400">{label}</div>
      <div className="mt-0.5 text-sm text-slate-700">{value}</div>
    </div>
  );
}

function compactJson(data: Record<string, unknown> | null): string {
  if (!data) return "—";
  const s = JSON.stringify(data);
  return s.length > 70 ? `${s.slice(0, 70)}…` : s;
}

export default function ApprovalDetailPage() {
  const { id } = useParams<{ id: string }>();
  const approvalId = Number(id);
  const { t } = useI18n();

  const [approval, setApproval] = useState<Approval | null>(null);
  const [history, setHistory] = useState<AuditLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  const [comment, setComment] = useState("");
  const [actionLoading, setActionLoading] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  const [publication, setPublication] = useState<KnowledgePublication | null>(null);
  const [pubLoading, setPubLoading] = useState(false);
  const [pubError, setPubError] = useState<string | null>(null);

  useEffect(() => {
    if (!approvalId) return;
    let cancelled = false;
    setLoading(true);
    Promise.all([getApproval(approvalId), getApprovalHistory(approvalId)])
      .then(([a, h]) => {
        if (!cancelled) {
          setApproval(a);
          setHistory(h);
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
  }, [approvalId, reloadKey]);

  useEffect(() => {
    if (!approvalId || !approval || approval.approval_type !== "KNOWLEDGE_APPROVAL") return;
    let cancelled = false;
    getKnowledgePublicationByApproval(approvalId)
      .then((p) => {
        if (!cancelled) setPublication(p);
      })
      .catch(() => {
        if (!cancelled) setPublication(null);
      });
    return () => {
      cancelled = true;
    };
  }, [approvalId, approval]);

  if (loading) return <div className="p-6 text-slate-500">{t("common.loading")}</div>;
  if (error)
    return (
      <div className="p-6 text-red-600">
        {t("common.error")}: {error}
      </div>
    );
  if (!approval) return <div className="p-6 text-slate-500">{t("approvalDetail.notFound")}</div>;

  const actionable = approval.status === "PENDING" || approval.status === "UNDER_REVIEW";
  const payloadEntries = Object.entries(approval.payload ?? {});

  async function handleDecision(action: "approve" | "reject" | "need-info") {
    setActionLoading(true);
    setActionError(null);
    try {
      const body = { actor_type: "human", comment: comment || null };
      if (action === "approve") await approveApproval(approvalId, body);
      else if (action === "reject") await rejectApproval(approvalId, body);
      else await needInfoApproval(approvalId, body);
      setComment("");
      setReloadKey((k) => k + 1);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : String(err));
    } finally {
      setActionLoading(false);
    }
  }

  async function handlePublish() {
    setPubLoading(true);
    setPubError(null);
    try {
      const pub = await createKnowledgePublication({ approval_id: approvalId, actor_type: "human" });
      setPublication(pub);
    } catch (err) {
      setPubError(err instanceof Error ? err.message : String(err));
    } finally {
      setPubLoading(false);
    }
  }

  async function handleRetry() {
    if (!publication) return;
    setPubLoading(true);
    setPubError(null);
    try {
      const pub = await retryKnowledgePublication(publication.id, { actor_type: "human" });
      setPublication(pub);
    } catch (err) {
      setPubError(err instanceof Error ? err.message : String(err));
    } finally {
      setPubLoading(false);
    }
  }

  return (
    <div>
      <Link href="/approvals" className="text-sm text-secondary hover:underline">
        ← {t("approvalDetail.back")}
      </Link>

      <div className="mt-2 flex flex-wrap items-center gap-3">
        <h1 className="text-2xl font-semibold text-primary">{approval.title}</h1>
        <span className="font-mono text-sm text-slate-400">{approval.approval_number}</span>
        <Badge tone={approvalStatusTone(approval.status)}>{t(`approvalStatus.${approval.status}`)}</Badge>
        <Badge tone="gray">{t(`approvalType.${approval.approval_type}`)}</Badge>
      </div>

      <div className="mt-6 rounded-lg border border-slate-200 bg-white p-4">
        <div className="flex flex-wrap items-end gap-3">
          <div className="flex-1">
            <label className="mb-1 block text-sm font-medium text-slate-600">
              {t("approvalDetail.comment")}
            </label>
            <input
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              className="w-full rounded-md border border-slate-200 bg-white px-3 py-1.5 text-sm text-slate-700 outline-none transition focus:border-secondary focus:ring-1 focus:ring-secondary"
              placeholder={t("approvalDetail.commentPlaceholder")}
            />
          </div>
          <button
            onClick={() => handleDecision("approve")}
            disabled={!actionable || actionLoading}
            className="rounded-md bg-success px-4 py-2 text-sm font-medium text-white transition hover:bg-success/90 disabled:opacity-40"
          >
            {t("approvalDetail.approve")}
          </button>
          <button
            onClick={() => handleDecision("reject")}
            disabled={!actionable || actionLoading}
            className="rounded-md bg-danger px-4 py-2 text-sm font-medium text-white transition hover:bg-danger/90 disabled:opacity-40"
          >
            {t("approvalDetail.reject")}
          </button>
          <button
            onClick={() => handleDecision("need-info")}
            disabled={!actionable || actionLoading}
            className="rounded-md bg-warning px-4 py-2 text-sm font-medium text-white transition hover:bg-warning/90 disabled:opacity-40"
          >
            {t("approvalDetail.needInfo")}
          </button>
        </div>
        {actionError && <div className="mt-2 text-sm text-red-600">{actionError}</div>}
      </div>

      <Section title={t("approvalDetail.basicInfo")}>
        <div className="grid grid-cols-2 gap-x-6 gap-y-4 md:grid-cols-3">
          <InfoItem label={t("approvalDetail.risk")} value={<Badge tone={riskTone(approval.risk_level)}>{approval.risk_level}</Badge>} />
          <InfoItem label={t("approvalDetail.priority")} value={t(`priority.${approval.priority}`)} />
          <InfoItem
            label={t("approvalDetail.amount")}
            value={approval.amount != null ? `${approval.amount.toFixed(2)} ${approval.currency}` : "—"}
          />
          <InfoItem label={t("approvalDetail.reviewer")} value={approval.assigned_reviewer ?? "—"} />
          <InfoItem label={t("approvalDetail.createdBy")} value={approval.created_by ?? "—"} />
          <InfoItem label={t("approvalDetail.createdByAgent")} value={approval.created_by_agent ?? "—"} />
          <InfoItem label={t("approvalDetail.requestedAt")} value={formatDate(approval.requested_at)} />
          <InfoItem label={t("approvalDetail.expiresAt")} value={formatDate(approval.expires_at)} />
        </div>
        {approval.summary && <p className="mt-4 text-sm text-slate-600">{approval.summary}</p>}
      </Section>

      {approval.case_id != null && (
        <Section title={t("approvalDetail.caseInfo")}>
          <Link href={`/cases/${approval.case_id}`} className="text-sm text-secondary hover:underline">
            {t("approvalDetail.viewCase")} #{approval.case_id}
          </Link>
        </Section>
      )}

      <Section title={t("approvalDetail.payload")}>
        {payloadEntries.length === 0 ? (
          <p className="text-sm text-slate-500">{t("approvalDetail.noPayload")}</p>
        ) : (
          <dl className="grid grid-cols-1 gap-x-6 gap-y-2 md:grid-cols-2">
            {payloadEntries.map(([key, value]) => (
              <div key={key} className="flex gap-2 text-sm">
                <dt className="w-44 shrink-0 font-medium text-slate-500">{key}</dt>
                <dd className="text-slate-700">{String(value)}</dd>
              </div>
            ))}
          </dl>
        )}
      </Section>

      {approval.approval_type === "KNOWLEDGE_APPROVAL" && (
        <Section title={t("knowledge.publication")}>
          <div className="grid grid-cols-2 gap-x-6 gap-y-4 md:grid-cols-3">
            <InfoItem label={t("knowledge.targetScope")} value={(approval.payload?.target_scope_code as string) ?? "—"} />
            <InfoItem label={t("knowledge.caseType")} value={(approval.payload?.operation_type as string) ?? "—"} />
          </div>
          {approval.payload?.new_content ? (
            <div className="mt-4">
              <div className="text-xs uppercase text-slate-400">{t("knowledge.proposedChange")}</div>
              <p className="mt-1 text-sm text-slate-600">{String(approval.payload.new_content)}</p>
            </div>
          ) : null}

          <div className="mt-4 border-t border-slate-100 pt-4">
            {!publication ? (
              <div>
                <p className="text-sm text-slate-500">{t("knowledge.noPublication")}</p>
                <button
                  onClick={handlePublish}
                  disabled={pubLoading || approval.status !== "APPROVED"}
                  className="mt-2 rounded-md bg-secondary px-4 py-2 text-sm font-medium text-white transition hover:bg-secondary/90 disabled:opacity-40"
                >
                  {pubLoading ? t("common.saving") : t("knowledge.publish")}
                </button>
              </div>
            ) : (
              <div className="space-y-3">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-xs uppercase text-slate-400">{t("knowledge.publicationStatus")}</span>
                  <Badge tone={publicationStatusTone(publication.status)}>
                    {t(`publicationStatus.${publication.status}`)}
                  </Badge>
                  <span className="font-mono text-xs text-slate-400">{publication.publication_number}</span>
                </div>
                <InfoItem label={t("knowledge.externalOperationId")} value={publication.external_operation_id ?? "—"} />
                {publication.error_message && (
                  <div>
                    <div className="text-xs uppercase text-slate-400">{t("knowledge.errorInfo")}</div>
                    <div className="mt-0.5 text-sm text-red-600">{publication.error_message}</div>
                  </div>
                )}
                {publication.status === "FAILED" && (
                  <button
                    onClick={handleRetry}
                    disabled={pubLoading}
                    className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-white transition hover:bg-primary/90 disabled:opacity-50"
                  >
                    {pubLoading ? t("common.saving") : t("knowledge.retry")}
                  </button>
                )}
              </div>
            )}
          </div>
          {pubError && <div className="mt-2 text-sm text-red-600">{pubError}</div>}
        </Section>
      )}

      <Section title={t("approvalDetail.decisionHistory")}>
        <div className="grid grid-cols-2 gap-x-6 gap-y-4 md:grid-cols-3">
          <InfoItem label={t("approvalDetail.decision")} value={approval.decision ?? "—"} />
          <InfoItem label={t("approvalDetail.decisionComment")} value={approval.decision_comment ?? "—"} />
          <InfoItem label={t("approvalDetail.approvedAt")} value={formatDate(approval.approved_at)} />
          <InfoItem label={t("approvalDetail.rejectedAt")} value={formatDate(approval.rejected_at)} />
        </div>
      </Section>

      <Section title={t("approvalDetail.timeline")}>
        {history.length === 0 ? (
          <p className="text-sm text-slate-500">{t("approvalDetail.noHistory")}</p>
        ) : (
          <ol className="space-y-3">
            {[...history].reverse().map((entry) => {
              const before = entry.before_data?.status as string | undefined;
              const after = entry.after_data?.status as string | undefined;
              return (
                <li key={entry.id} className="flex items-start gap-3 text-sm">
                  <span className="mt-1 h-2 w-2 shrink-0 rounded-full bg-secondary" />
                  <div>
                    <div className="font-medium text-slate-700">
                      {entry.action}
                      {after && (
                        <span className="text-slate-500">
                          {" "}
                          {before ? `${before} → ` : ""}
                          {after}
                        </span>
                      )}
                    </div>
                    <div className="text-xs text-slate-400">
                      {entry.performed_by} · {formatDate(entry.timestamp)}
                    </div>
                  </div>
                </li>
              );
            })}
          </ol>
        )}
      </Section>
    </div>
  );
}
