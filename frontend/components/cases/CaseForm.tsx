"use client";

import { useState } from "react";
import { useI18n } from "@/components/i18n/I18nProvider";
import { CASE_PRIORITIES, CASE_TYPES, PLATFORMS, RISK_LEVELS } from "@/lib/enums";
import type { CaseCreateInput, Employee } from "@/types";

const inputCls =
  "w-full rounded-md border border-slate-200 bg-white px-3 py-1.5 text-sm text-slate-700 outline-none transition focus:border-secondary focus:ring-1 focus:ring-secondary";

interface FormState {
  title: string;
  description: string;
  platform: string;
  case_type: string;
  risk_level: string;
  priority: string;
  owner: string;
  assigned_agent: string;
}

const INITIAL: FormState = {
  title: "",
  description: "",
  platform: "",
  case_type: "OTHER",
  risk_level: "L1",
  priority: "NORMAL",
  owner: "",
  assigned_agent: "",
};

export default function CaseForm({
  onSubmit,
  onCancel,
  initial,
  submitLabel,
  agents = [],
}: {
  onSubmit: (values: CaseCreateInput) => Promise<void>;
  onCancel: () => void;
  initial?: Partial<FormState> | null;
  submitLabel?: string;
  agents?: Employee[];
}) {
  const { t } = useI18n();
  const [values, setValues] = useState<FormState>(() => ({
    ...INITIAL,
    ...(initial ?? {}),
  }));
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function set<K extends keyof FormState>(key: K, value: string) {
    setValues((prev) => ({ ...prev, [key]: value }));
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!values.title.trim()) {
      setError(t("caseForm.titleRequired"));
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      await onSubmit({
        title: values.title.trim(),
        description: values.description || null,
        platform: values.platform || null,
        case_type: values.case_type as CaseCreateInput["case_type"],
        risk_level: values.risk_level as CaseCreateInput["risk_level"],
        priority: values.priority as CaseCreateInput["priority"],
        owner: values.owner || null,
        assigned_agent: values.assigned_agent || null,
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
          {t("caseForm.title")} *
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
          {t("caseForm.description")}
        </label>
        <textarea
          value={values.description}
          onChange={(e) => set("description", e.target.value)}
          rows={3}
          className={inputCls}
        />
      </div>

      <div className="grid grid-cols-2 gap-3">
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-600">
            {t("caseForm.type")}
          </label>
          <select
            value={values.case_type}
            onChange={(e) => set("case_type", e.target.value)}
            className={inputCls}
          >
            {CASE_TYPES.map((v) => (
              <option key={v} value={v}>
                {t(`type.${v}`)}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-600">
            {t("caseForm.platform")}
          </label>
          <select
            value={values.platform}
            onChange={(e) => set("platform", e.target.value)}
            className={inputCls}
          >
            <option value="">—</option>
            {PLATFORMS.map((v) => (
              <option key={v} value={v}>
                {v}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-600">
            {t("caseForm.priority")}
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
            {t("caseForm.risk")}
          </label>
          <select
            value={values.risk_level}
            onChange={(e) => set("risk_level", e.target.value)}
            className={inputCls}
          >
            {RISK_LEVELS.map((v) => (
              <option key={v} value={v}>
                {v}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-600">
            {t("caseForm.owner")}
          </label>
          <input
            value={values.owner}
            onChange={(e) => set("owner", e.target.value)}
            className={inputCls}
          />
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-600">
            {t("caseForm.assignedAgent")}
          </label>
          <select
            value={values.assigned_agent}
            onChange={(e) => set("assigned_agent", e.target.value)}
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
          {t("caseForm.cancel")}
        </button>
        <button
          type="submit"
          disabled={submitting}
          className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-white transition hover:bg-primary/90 disabled:opacity-50"
        >
          {submitting ? t("common.saving") : (submitLabel ?? t("caseForm.submit"))}
        </button>
      </div>
    </form>
  );
}
