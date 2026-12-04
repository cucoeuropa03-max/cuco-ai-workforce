"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useI18n } from "@/components/i18n/I18nProvider";
import { CUSTOMER_SERVICE_ONLY } from "@/lib/modules";

const CS_NAV_ITEMS = [
  { href: "/customer-service", key: "customerService", icon: "☏" },
];

const NAV_ITEMS = [
  { href: "/dashboard", key: "dashboard", icon: "▦" },
  { href: "/agent-office", key: "agentOffice", icon: "◈" },
  { href: "/employees", key: "employees", icon: "◉" },
  { href: "/cases", key: "cases", icon: "▤" },
  { href: "/workflows", key: "workflows", icon: "⇄" },
  { href: "/approvals", key: "approvals", icon: "✓" },
  { href: "/tasks", key: "tasks", icon: "☑" },
  { href: "/audit", key: "audit", icon: "▣" },
  { href: "/knowledge", key: "knowledge", icon: "◈" },
  { href: "/learning", key: "learning", icon: "✎" },
  { href: "/llm-operations", key: "llmOperations", icon: "✦" },
  { href: "/human-hub", key: "humanHub", icon: "☏" },
  { href: "/execution", key: "execution", icon: "▣" },
  { href: "/marketplace", key: "marketplace", icon: "▤" },
  { href: "/operations", key: "operations", icon: "◈" },
  { href: "/settings", key: "settings", icon: "⚙" },
];

export default function Sidebar() {
  const pathname = usePathname();
  const { t } = useI18n();
  const items = CUSTOMER_SERVICE_ONLY ? CS_NAV_ITEMS : NAV_ITEMS;

  return (
    <aside className="flex w-60 shrink-0 flex-col bg-primary text-white">
      <div className="flex h-16 items-center gap-2 border-b border-white/10 px-4 text-sm font-semibold">
        <span className="text-lg text-secondary">◆</span>
        <span>{t("common.appName")}</span>
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto py-3">
        {items.map((item) => {
          const active =
            pathname === item.href || pathname.startsWith(item.href + "/");
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`mx-2 flex items-center gap-3 rounded-md px-3 py-2.5 text-sm transition-colors ${
                active
                  ? "bg-secondary font-medium text-white"
                  : "text-white/70 hover:bg-white/10 hover:text-white"
              }`}
            >
              <span className="w-5 text-center">{item.icon}</span>
              {t(`nav.${item.key}`)}
            </Link>
          );
        })}
      </nav>

      <div className="border-t border-white/10 px-4 py-3 text-xs text-white/50">
        {t("common.phaseFooter")}
      </div>
    </aside>
  );
}
