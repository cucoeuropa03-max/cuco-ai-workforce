"use client";

import { useState } from "react";
import { useI18n } from "@/components/i18n/I18nProvider";
import { CASE_PRIORITIES } from "@/lib/enums";
import type { Case, Employee, TaskCreateInput } from "@/types";

const inputCls =
  "w-full rounded-md border border-slate-200 bg-white px-3 py-1.5 text-sm text-slate-700 outline-none transition focus:border-secondary focus:ring-1 focus:ring-secondary";

interface TaskFormProps {
  cases: Case[];
  agents?: Employee[];
  onSubmit: (values: TaskCreateInput) => Promise<void>;
  onCancel: () => void;
}

export default function TaskForm({ cases, agents = [], onSubmit, onCancel }: TaskFormProps) {
  const { t } = useI18n();
  const [values, setValues] = useState({
    case_id: cases[0]?.id?.toString() ?? "",
    title: "",
    description: "",
    priority: "NORMAL",
    assigned_to: "",
    owner: "",
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function set<K extends keyof typeof values>(key: K, value: string) {
    setValues((prev) => ({ ...prev, [key]: value }));
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!values.title.trim()) {
      setError(t("taskForm.titleRequired"));
      return;
    }
    if (!values.case_id) {
      setError(t("taskForm.caseRequired"));
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      await onSubmit({
        case_id: Number(values.case_id),
        title: values.title.trim(),
        description: values.description || null,
        priority: values.priority as TaskCreateInput["priority"],
        assigned_to: values.assigned_to || null,
        owner: values.owner || null,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-3">
      <div>
        <label className="mb-1 block text-sm font-medium text-slate-600">
          {t("taskForm.case")} *
        </label>
        <select
          value={values.case_id}
          onChange={(e) => set("case_id", e.target.value)}
          className={inputCls}
        >
          {cases.map((c) => (
            <option key={c.id} value={c.id}>
              {c.case_number} — {c.title}
            </option>
          ))}
        </select>
      </div>

      <div>
        <label className="mb-1 block text-sm font-medium text-slate-600">
          {t("taskForm.title")} *
        </label>
        <input
          value={values.title}
          onChange={(e) => set("title", e.target.value)}
          className={inputCls}
          autoFocus
        />
      </div>

      <div>
        <label className="mb-1 block text-sm font-medium text-slate-600">
          {t("taskForm.description")}
        </label>
        <textarea
          value={values.description}
          onChange={(e) => set("description", e.target.value)}
          rows={2}
          className={inputCls}
        />
      </div>

      <div className="grid grid-cols-2 gap-3">
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-600">
            {t("taskForm.priority")}
          </label>
          <select
            value={values.priority}
            onChange={(e) => set("priority", e.target.value)}
            className={inputCls}
          >
            {CASE_PRIORITIES.map((v) => (
              <option key={v} value={v}>
                {t(`priority.${v}`)}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-600">
            {t("taskForm.assignee")}
          </label>
          <select
            value={values.assigned_to}
            onChange={(e) => set("assigned_to", e.target.value)}
            className={inputCls}
          >
            <option value="">—</option>
            {agents.map((a) => (
              <option key={a.id} value={a.employee_code}>
                {a.employee_code} — {a.name}
              </option>
            ))}
          </select>
        </div>
      </div>

      {error && <div className="text-sm text-red-600">{error}</div>}

      <div className="flex justify-end gap-2 pt-2">
        <button
          type="button"
          onClick={onCancel}
          className="rounded-md border border-slate-200 px-4 py-2 text-sm text-slate-600 transition hover:bg-slate-50"
        >
          {t("taskForm.cancel")}
        </button>
        <button
          type="submit"
          disabled={submitting}
          className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-white transition hover:bg-primary/90 disabled:opacity-50"
        >
          {submitting ? t("common.saving") : t("taskForm.submit")}
        </button>
      </div>
    </form>
  );
}
