"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  createCsConversation,
  draftCsReply,
  getCsMetrics,
  getCsStatus,
  listCsConversations,
  markCsReplySent,
  syncCsReply,
  updateCsConversation,
} from "@/lib/api";
import type {
  CsConversation,
  CsMetrics,
  CsPlatform,
  CsStatusResponse,
} from "@/types/cs";

const PLATFORMS: { value: CsPlatform; label: string }[] = [
  { value: "MIRAVIA", label: "Miravia" },
  { value: "ALIEXPRESS", label: "AliExpress" },
];

const STATUS_LABELS: Record<string, string> = {
  OPEN: "Nuevo",
  DRAFTED: "Borrador",
  SENT: "Enviado",
  CLOSED: "Cerrado",
};

const SYNC_LABELS: Record<string, string> = {
  PENDING: "Pendiente de sincronizar",
  SYNCED: "Sincronizado con la base de conocimiento",
  SKIPPED: "No sincronizado",
  FAILED: "Error de sincronización",
};

function badgeClass(status: string): string {
  const map: Record<string, string> = {
    OPEN: "bg-amber-100 text-amber-800",
    DRAFTED: "bg-blue-100 text-blue-800",
    SENT: "bg-emerald-100 text-emerald-800",
    CLOSED: "bg-slate-100 text-slate-600",
    SYNCED: "bg-emerald-100 text-emerald-800",
    FAILED: "bg-red-100 text-red-700",
    SKIPPED: "bg-slate-100 text-slate-600",
  };
  return map[status] ?? "bg-slate-100 text-slate-600";
}

export default function CustomerServicePage() {
  const [status, setStatus] = useState<CsStatusResponse | null>(null);
  const [metrics, setMetrics] = useState<CsMetrics | null>(null);
  const [conversations, setConversations] = useState<CsConversation[]>([]);
  const [selected, setSelected] = useState<CsConversation | null>(null);
  const [filter, setFilter] = useState({ status: "", platform: "", search: "" });
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [draftText, setDraftText] = useState("");
  const [staffName, setStaffName] = useState("");

  const [form, setForm] = useState({
    platform: "MIRAVIA" as CsPlatform,
    customer_name: "",
    order_reference: "",
    language: "es",
    intent: "",
    message: "",
  });

  useEffect(() => {
    setStaffName(localStorage.getItem("cuco-cs-staff") ?? "");
  }, []);

  const refresh = useCallback(async () => {
    const [s, m, list] = await Promise.all([
      getCsStatus(),
      getCsMetrics(),
      listCsConversations(filter),
    ]);
    setStatus(s);
    setMetrics(m);
    setConversations(list.items);
    if (selected) {
      const fresh = list.items.find((c) => c.id === selected.id);
      if (fresh) setSelected(fresh);
    }
  }, [filter, selected]);

  useEffect(() => {
    setLoading(true);
    refresh()
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filter]);

  const selectConversation = async (conversation: CsConversation) => {
    setSelected(conversation);
    setDraftText(
      conversation.latest_reply?.final_text ??
        conversation.latest_reply?.draft_text ??
        "",
    );
    setError(null);
  };

  const run = async (key: string, fn: () => Promise<void>) => {
    setBusy(key);
    setError(null);
    try {
      await fn();
      await refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(null);
    }
  };

  const createConversation = () =>
    run("create", async () => {
      if (!form.customer_name.trim() || !form.message.trim()) {
        throw new Error("Indica el nombre del cliente y el mensaje recibido.");
      }
      const created = await createCsConversation({
        platform: form.platform,
        customer_name: form.customer_name,
        message: form.message,
        language: form.language,
        order_reference: form.order_reference || null,
        intent: form.intent || null,
      });
      setForm({
        platform: form.platform,
        customer_name: "",
        order_reference: "",
        language: form.language,
        intent: "",
        message: "",
      });
      await selectConversation(created);
    });

  const generateDraft = () =>
    run("draft", async () => {
      if (!selected) return;
      const result = await draftCsReply(selected.id);
      setSelected(result.conversation);
      setDraftText(result.reply?.draft_text ?? "");
    });

  const markSent = () =>
    run("sent", async () => {
      if (!selected) return;
      if (draftText.trim().length < 5) {
        throw new Error("Escribe la respuesta que has enviado realmente.");
      }
      const name = staffName.trim() || "staff";
      localStorage.setItem("cuco-cs-staff", name);
      const result = await markCsReplySent(selected.id, {
        final_text: draftText,
        sent_by: name,
        reply_id: selected.latest_reply?.id,
      });
      setSelected(result.conversation);
    });

  const retrySync = () =>
    run("sync", async () => {
      if (!selected?.latest_reply) return;
      await syncCsReply(selected.latest_reply.id);
    });

  const closeConversation = () =>
    run("close", async () => {
      if (!selected) return;
      const updated = await updateCsConversation(selected.id, {
        status: "CLOSED",
      });
      setSelected(updated);
    });

  const sellerUrl = useMemo(() => {
    if (!selected || !status) return null;
    return status.seller_centers[selected.platform];
  }, [selected, status]);

  const latest = selected?.latest_reply ?? null;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">客服工作台</h1>
          <p className="mt-1 text-sm text-slate-500">
            粘贴 Miravia / AliExpress 买家消息 → AI 生成草稿 → 你在卖家后台发送 →
            标记已发送后自动写入 CUCO 知识库。
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className={`rounded-full px-3 py-1 ${badgeClass(status?.weknora.healthy ? "SYNCED" : "FAILED")}`}>
            知识库 {status?.weknora.healthy ? "已连接" : "未连接"}
          </span>
          <span className={`rounded-full px-3 py-1 ${badgeClass(status?.weknora.write_enabled ? "SYNCED" : "SKIPPED")}`}>
            写入 {status?.weknora.write_enabled ? "已开启" : "未开启"}
          </span>
          <span className="rounded-full bg-slate-100 px-3 py-1 text-slate-600">
            LLM {status?.llm_provider ?? "—"}
          </span>
        </div>
      </div>

      {metrics && (
        <div className="grid grid-cols-2 gap-3 md:grid-cols-6">
          {[
            ["会话", metrics.conversations],
            ["待处理", metrics.open],
            ["草稿", metrics.drafted],
            ["已发送", metrics.sent],
            ["已同步", metrics.synced_replies],
            ["待同步", metrics.pending_sync],
          ].map(([label, value]) => (
            <div key={String(label)} className="rounded-lg border border-slate-200 bg-white p-3">
              <div className="text-xs text-slate-500">{label}</div>
              <div className="text-xl font-semibold text-slate-800">{value}</div>
            </div>
          ))}
        </div>
      )}

      {error && (
        <div className="rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="grid gap-5 xl:grid-cols-[380px_minmax(0,1fr)]">
        <div className="space-y-4">
          <div className="rounded-lg border border-slate-200 bg-white p-4">
            <h2 className="mb-3 text-sm font-semibold text-slate-800">新建会话</h2>
            <div className="space-y-2">
              <div className="grid grid-cols-2 gap-2">
                <select
                  value={form.platform}
                  onChange={(e) =>
                    setForm({ ...form, platform: e.target.value as CsPlatform })
                  }
                  className="rounded-md border border-slate-200 px-2 py-1.5 text-sm"
                >
                  {PLATFORMS.map((p) => (
                    <option key={p.value} value={p.value}>{p.label}</option>
                  ))}
                </select>
                <select
                  value={form.language}
                  onChange={(e) => setForm({ ...form, language: e.target.value })}
                  className="rounded-md border border-slate-200 px-2 py-1.5 text-sm"
                >
                  <option value="es">Español</option>
                  <option value="en">English</option>
                  <option value="zh">中文</option>
                  <option value="fr">Français</option>
                  <option value="pt">Português</option>
                  <option value="it">Italiano</option>
                </select>
              </div>
              <input
                value={form.customer_name}
                onChange={(e) => setForm({ ...form, customer_name: e.target.value })}
                placeholder="客户名称 / 买家 ID"
                className="w-full rounded-md border border-slate-200 px-2 py-1.5 text-sm"
              />
              <div className="grid grid-cols-2 gap-2">
                <input
                  value={form.order_reference}
                  onChange={(e) => setForm({ ...form, order_reference: e.target.value })}
                  placeholder="订单号"
                  className="rounded-md border border-slate-200 px-2 py-1.5 text-sm"
                />
                <input
                  value={form.intent}
                  onChange={(e) => setForm({ ...form, intent: e.target.value })}
                  placeholder="意图（可留空）"
                  className="rounded-md border border-slate-200 px-2 py-1.5 text-sm"
                />
              </div>
              <textarea
                value={form.message}
                onChange={(e) => setForm({ ...form, message: e.target.value })}
                rows={4}
                placeholder="粘贴买家发来的原文"
                className="w-full rounded-md border border-slate-200 px-2 py-1.5 text-sm"
              />
              <button
                type="button"
                onClick={createConversation}
                disabled={busy === "create"}
                className="w-full rounded-md bg-primary px-3 py-2 text-sm font-medium text-white disabled:opacity-50"
              >
                {busy === "create" ? "保存中…" : "保存会话"}
              </button>
            </div>
          </div>

          <div className="rounded-lg border border-slate-200 bg-white p-4">
            <div className="mb-2 flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-800">会话列表</h2>
              {loading && <span className="text-xs text-slate-400">加载中…</span>}
            </div>
            <div className="mb-2 grid grid-cols-2 gap-2">
              <select
                value={filter.status}
                onChange={(e) => setFilter({ ...filter, status: e.target.value })}
                className="rounded-md border border-slate-200 px-2 py-1.5 text-xs"
              >
                <option value="">全部状态</option>
                {Object.entries(STATUS_LABELS).map(([k, v]) => (
                  <option key={k} value={k}>{v}</option>
                ))}
              </select>
              <select
                value={filter.platform}
                onChange={(e) => setFilter({ ...filter, platform: e.target.value })}
                className="rounded-md border border-slate-200 px-2 py-1.5 text-xs"
              >
                <option value="">全部平台</option>
                {PLATFORMS.map((p) => (
                  <option key={p.value} value={p.value}>{p.label}</option>
                ))}
              </select>
            </div>
            <input
              value={filter.search}
              onChange={(e) => setFilter({ ...filter, search: e.target.value })}
              placeholder="搜索客户、订单号或内容"
              className="mb-3 w-full rounded-md border border-slate-200 px-2 py-1.5 text-xs"
            />
            <div className="max-h-[520px] space-y-2 overflow-y-auto">
              {conversations.length === 0 && (
                <p className="py-6 text-center text-xs text-slate-400">暂无会话</p>
              )}
              {conversations.map((conversation) => (
                <button
                  key={conversation.id}
                  type="button"
                  onClick={() => selectConversation(conversation)}
                  className={`w-full rounded-md border p-3 text-left transition ${
                    selected?.id === conversation.id
                      ? "border-secondary bg-secondary/5"
                      : "border-slate-200 hover:border-slate-300"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="truncate text-sm font-medium text-slate-800">
                      {conversation.customer_name}
                    </span>
                    <span className={`rounded-full px-2 py-0.5 text-[10px] ${badgeClass(conversation.status)}`}>
                      {STATUS_LABELS[conversation.status] ?? conversation.status}
                    </span>
                  </div>
                  <div className="mt-1 text-xs text-slate-500">
                    {conversation.platform === "MIRAVIA" ? "Miravia" : "AliExpress"}
                    {conversation.order_reference ? ` · ${conversation.order_reference}` : ""}
                  </div>
                  <p className="mt-1 line-clamp-2 text-xs text-slate-500">
                    {conversation.message}
                  </p>
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="rounded-lg border border-slate-200 bg-white p-5">
          {!selected ? (
            <div className="flex h-full min-h-[400px] items-center justify-center text-sm text-slate-400">
              选择或新建一个会话开始
            </div>
          ) : (
            <div className="space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h2 className="text-lg font-semibold text-slate-900">
                    {selected.customer_name}
                  </h2>
                  <p className="text-xs text-slate-500">
                    {selected.platform === "MIRAVIA" ? "Miravia" : "AliExpress"}
                    {selected.order_reference ? ` · 订单 ${selected.order_reference}` : ""}
                    {selected.intent ? ` · ${selected.intent}` : ""}
                    {` · ${selected.language}`}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  {sellerUrl && (
                    <a
                      href={sellerUrl}
                      target="_blank"
                      rel="noreferrer noopener"
                      className="rounded-md border border-secondary px-3 py-1.5 text-xs font-medium text-secondary"
                    >
                      打开 {selected.platform === "MIRAVIA" ? "Miravia" : "AliExpress"} 卖家后台 ↗
                    </a>
                  )}
                  {selected.status !== "CLOSED" && (
                    <button
                      type="button"
                      onClick={closeConversation}
                      className="rounded-md border border-slate-200 px-3 py-1.5 text-xs text-slate-600"
                    >
                      关闭会话
                    </button>
                  )}
                </div>
              </div>

              <div className="rounded-md bg-slate-50 p-3">
                <div className="mb-1 text-xs font-medium text-slate-500">买家消息</div>
                <p className="whitespace-pre-wrap text-sm text-slate-800">{selected.message}</p>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={generateDraft}
                  disabled={busy === "draft"}
                  className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
                >
                  {busy === "draft" ? "生成中…" : latest?.draft_text ? "重新生成草稿" : "AI 生成回复草稿"}
                </button>
                <input
                  value={staffName}
                  onChange={(e) => setStaffName(e.target.value)}
                  placeholder="你的名字（记录发送人）"
                  className="w-44 rounded-md border border-slate-200 px-2 py-1.5 text-xs"
                />
                <span className="text-xs text-slate-400">
                  草稿不会发送；必须在卖家后台人工发送。
                </span>
              </div>

              {latest?.knowledge_hits?.length ? (
                <details className="rounded-md border border-slate-200 p-3">
                  <summary className="cursor-pointer text-xs font-medium text-slate-600">
                    知识库依据（{latest.knowledge_hits.length}）
                  </summary>
                  <ul className="mt-2 space-y-2">
                    {latest.knowledge_hits.map((hit, index) => (
                      <li key={`${hit.id}-${index}`} className="text-xs text-slate-600">
                        <span className="font-medium text-slate-800">[{index + 1}] {hit.title}</span>
                        <p className="mt-0.5 line-clamp-4 whitespace-pre-wrap">{hit.text}</p>
                      </li>
                    ))}
                  </ul>
                </details>
              ) : null}

              <div>
                <label className="mb-1 block text-xs font-medium text-slate-500">
                  回复内容（在卖家后台发送后，把最终发送的文本粘贴到这里）
                </label>
                <textarea
                  value={draftText}
                  onChange={(e) => setDraftText(e.target.value)}
                  rows={9}
                  className="w-full rounded-md border border-slate-200 p-3 text-sm leading-6"
                  placeholder="AI 草稿会显示在这里，可自由修改。"
                />
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={markSent}
                  disabled={busy === "sent"}
                  className="rounded-md bg-emerald-600 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
                >
                  {busy === "sent" ? "保存中…" : "我已在卖家后台发送"}
                </button>
                {latest && (
                  <span className={`rounded-full px-3 py-1 text-xs ${badgeClass(latest.kb_sync_status)}`}>
                    {SYNC_LABELS[latest.kb_sync_status] ?? latest.kb_sync_status}
                  </span>
                )}
                {latest?.kb_sync_status === "FAILED" && (
                  <button
                    type="button"
                    onClick={retrySync}
                    disabled={busy === "sync"}
                    className="rounded-md border border-amber-300 px-3 py-1.5 text-xs text-amber-700"
                  >
                    重试同步知识库
                  </button>
                )}
              </div>
              {latest?.kb_error && (
                <p className="text-xs text-red-600">{latest.kb_error}</p>
              )}

              {selected.replies && selected.replies.length > 0 && (
                <div className="border-t border-slate-100 pt-3">
                  <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-400">
                    历史记录
                  </h3>
                  <div className="space-y-2">
                    {[...selected.replies].reverse().map((reply) => (
                      <div key={reply.id} className="rounded-md bg-slate-50 p-3 text-xs">
                        <div className="mb-1 flex flex-wrap gap-2 text-slate-500">
                          <span>{new Date(reply.created_at).toLocaleString("es-ES")}</span>
                          {reply.sent_at && (
                            <span>发送：{new Date(reply.sent_at).toLocaleString("es-ES")} · {reply.sent_by}</span>
                          )}
                          <span className={`rounded-full px-2 py-0.5 ${badgeClass(reply.kb_sync_status)}`}>
                            {SYNC_LABELS[reply.kb_sync_status] ?? reply.kb_sync_status}
                          </span>
                        </div>
                        <p className="whitespace-pre-wrap text-slate-700">
                          {reply.final_text ?? reply.draft_text}
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
