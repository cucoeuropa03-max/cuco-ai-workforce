"use client";

import { useI18n } from "@/components/i18n/I18nProvider";
import LocaleSwitcher from "@/components/i18n/LocaleSwitcher";

export default function TopBar() {
  const { t } = useI18n();

  return (
    <header className="flex h-16 items-center justify-between border-b border-slate-200 bg-white px-6">
      <div className="flex items-center gap-3">
        <span className="text-base font-semibold text-primary">
          {t("common.appName")}
        </span>
        <span className="rounded-full bg-secondary/10 px-2 py-0.5 text-xs font-medium text-secondary">
          {t("common.environment")}
        </span>
      </div>

      <div className="flex items-center gap-4">
        <input
          type="search"
          placeholder={t("common.search")}
          aria-label={t("common.search")}
          className="w-64 rounded-md border border-slate-200 px-3 py-1.5 text-sm text-slate-700 outline-none transition focus:border-secondary focus:ring-1 focus:ring-secondary"
        />
        <LocaleSwitcher />
        <button
          type="button"
          onClick={async () => {
            await fetch("/api/auth/logout", { method: "POST" });
            window.location.href = "/login";
          }}
          className="rounded-md border border-slate-200 px-3 py-1.5 text-xs text-slate-600 transition hover:bg-slate-100"
        >
          退出
        </button>
        <button
          type="button"
          aria-label={t("common.notifications")}
          className="relative rounded-md p-2 text-slate-500 transition hover:bg-slate-100"
        >
          <span className="text-lg">🔔</span>
          <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-danger" />
        </button>
      </div>
    </header>
  );
}
