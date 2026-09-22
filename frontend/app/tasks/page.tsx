"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import PageHeader from "@/components/common/PageHeader";
import Badge from "@/components/common/Badge";
import Modal from "@/components/common/Modal";
import TaskForm from "@/components/tasks/TaskForm";
import { useI18n } from "@/components/i18n/I18nProvider";
import { completeTask, createTask, listAgents, listCases, listTasks } from "@/lib/api";
import { KANBAN_COLUMNS } from "@/lib/enums";
import { formatDateShort, priorityTone, taskStatusTone } from "@/lib/format";
import type { Case, Employee, Task, TaskCreateInput } from "@/types";

export default function TasksPage() {
  const { t } = useI18n();
  const [tasks, setTasks] = useState<Task[]>([]);
  const [cases, setCases] = useState<Case[]>([]);
  const [agents, setAgents] = useState<Employee[]>([]);
  const [caseMap, setCaseMap] = useState<Record<number, string>>({});
  const [view, setView] = useState<"table" | "board">("table");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);
  const [actionError, setActionError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    Promise.all([listTasks({ limit: 200 }), listCases({ limit: 200 }), listAgents({ limit: 200 })])
      .then(([taskRes, caseRes, agentRes]) => {
        if (!cancelled) {
          setTasks(taskRes.items);
          setCases(caseRes.items);
          setAgents(agentRes.items);
          const map: Record<number, string> = {};
          for (const c of caseRes.items) map[c.id] = c.case_number;
          setCaseMap(map);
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
  }, [reloadKey]);

  const grouped = useMemo(() => {
    const g: Record<string, Task[]> = {};
    for (const col of KANBAN_COLUMNS) g[col] = [];
    for (const task of tasks) {
      (g[task.status] ??= []).push(task);
    }
    return g;
  }, [tasks]);

  async function handleCreate(values: TaskCreateInput) {
    await createTask(values);
    setShowCreate(false);
    setReloadKey((k) => k + 1);
  }

  async function handleComplete(taskId: number) {
    setActionError(null);
    try {
      await completeTask(taskId);
      setReloadKey((k) => k + 1);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : String(err));
    }
  }

  const isDone = (task: Task) => task.status === "DONE" || task.status === "CANCELLED";

  return (
    <div>
      <div className="flex items-start justify-between gap-4">
        <PageHeader title={t("pages.tasks.title")} description={t("pages.tasks.description")} />
        <div className="flex shrink-0 items-center gap-2">
          <div className="flex rounded-md border border-slate-200 bg-white p-0.5">
            <button
              onClick={() => setView("table")}
              className={`rounded px-3 py-1.5 text-sm ${view === "table" ? "bg-primary text-white" : "text-slate-600"}`}
            >
              {t("tasks.view.table")}
            </button>
            <button
              onClick={() => setView("board")}
              className={`rounded px-3 py-1.5 text-sm ${view === "board" ? "bg-primary text-white" : "text-slate-600"}`}
            >
              {t("tasks.view.board")}
            </button>
          </div>
          <button
            onClick={() => setShowCreate(true)}
            className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-white transition hover:bg-primary/90"
          >
            + {t("tasks.newTask")}
          </button>
        </div>
      </div>

      {actionError && (
        <div className="mt-4 rounded-md border border-danger/30 bg-danger/5 px-4 py-2 text-sm text-danger">
          {actionError}
        </div>
      )}

      {loading ? (
        <div className="mt-6 p-6 text-slate-500">{t("common.loading")}</div>
      ) : error ? (
        <div className="mt-6 p-6 text-red-600">
          {t("common.error")}: {error}
        </div>
      ) : view === "table" ? (
        <div className="mt-6 overflow-x-auto rounded-lg border border-slate-200 bg-white">
          {tasks.length === 0 ? (
            <div className="p-6 text-slate-500">{t("tasks.empty")}</div>
          ) : (
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">{t("tasks.columns.taskNumber")}</th>
                  <th className="px-4 py-3">{t("tasks.columns.title")}</th>
                  <th className="px-4 py-3">{t("tasks.columns.case")}</th>
                  <th className="px-4 py-3">{t("tasks.columns.status")}</th>
                  <th className="px-4 py-3">{t("tasks.columns.priority")}</th>
                  <th className="px-4 py-3">{t("tasks.columns.assignee")}</th>
                  <th className="px-4 py-3">{t("tasks.columns.created")}</th>
                  <th className="px-4 py-3">{t("tasks.columns.actions")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {tasks.map((task) => (
                  <tr key={task.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-mono text-xs text-slate-500">{task.task_number}</td>
                    <td className="px-4 py-3 font-medium text-primary">{task.title}</td>
                    <td className="px-4 py-3 font-mono text-xs">
                      <Link href={`/cases/${task.case_id}`} className="text-secondary hover:underline">
                        {caseMap[task.case_id] ?? `#${task.case_id}`}
                      </Link>
                    </td>
                    <td className="px-4 py-3">
                      <Badge tone={taskStatusTone(task.status)}>{t(`taskStatus.${task.status}`)}</Badge>
                    </td>
                    <td className="px-4 py-3">
                      <Badge tone={priorityTone(task.priority)}>{t(`priority.${task.priority}`)}</Badge>
                    </td>
                    <td className="px-4 py-3 text-slate-600">{task.assigned_to ?? "—"}</td>
                    <td className="px-4 py-3 text-slate-500">{formatDateShort(task.created_at)}</td>
                    <td className="px-4 py-3">
                      <button
                        onClick={() => handleComplete(task.id)}
                        disabled={isDone(task)}
                        className="rounded-md bg-success px-2.5 py-1 text-xs font-medium text-white transition hover:bg-success/90 disabled:cursor-not-allowed disabled:opacity-40"
                      >
                        {t("tasks.complete")}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      ) : (
        <div className="mt-6 grid grid-cols-1 gap-4 md:grid-cols-3 xl:grid-cols-5">
          {KANBAN_COLUMNS.map((col) => (
            <div key={col} className="rounded-lg border border-slate-200 bg-slate-50">
              <div className="flex items-center justify-between border-b border-slate-200 px-3 py-2">
                <span className="text-sm font-semibold text-slate-700">{t(`taskStatus.${col}`)}</span>
                <span className="rounded-full bg-white px-2 py-0.5 text-xs text-slate-500">
                  {grouped[col]?.length ?? 0}
                </span>
              </div>
              <div className="space-y-2 p-2">
                {(grouped[col] ?? []).map((task) => (
                  <div key={task.id} className="rounded-md border border-slate-200 bg-white p-2.5 shadow-sm">
                    <div className="text-sm font-medium text-primary">{task.title}</div>
                    <div className="mt-1 font-mono text-xs text-slate-400">{task.task_number}</div>
                    <div className="mt-2 flex items-center justify-between">
                      <Badge tone={priorityTone(task.priority)}>{t(`priority.${task.priority}`)}</Badge>
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-slate-500">{task.assigned_to ?? "—"}</span>
                        {!isDone(task) && (
                          <button
                            onClick={() => handleComplete(task.id)}
                            title={t("tasks.complete")}
                            className="rounded bg-success/10 px-1.5 py-0.5 text-xs font-medium text-success transition hover:bg-success/20"
                          >
                            ✓
                          </button>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
                {(grouped[col] ?? []).length === 0 && (
                  <div className="py-4 text-center text-xs text-slate-400">{t("tasks.empty")}</div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      <Modal open={showCreate} title={t("taskForm.createTitle")} onClose={() => setShowCreate(false)}>
        <TaskForm cases={cases} agents={agents} onSubmit={handleCreate} onCancel={() => setShowCreate(false)} />
      </Modal>
    </div>
  );
}
