"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: "▦" },
  { href: "/employees", label: "AI Employees", icon: "◉" },
  { href: "/cases", label: "Cases", icon: "▤" },
  { href: "/approvals", label: "Approvals", icon: "✓" },
  { href: "/tasks", label: "Tasks", icon: "☑" },
  { href: "/knowledge", label: "Knowledge", icon: "◈" },
  { href: "/learning", label: "Learning", icon: "✎" },
  { href: "/settings", label: "Settings", icon: "⚙" },
];

export default function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="flex w-60 shrink-0 flex-col bg-primary text-white">
      <div className="flex h-16 items-center gap-2 border-b border-white/10 px-4 text-sm font-semibold">
        <span className="text-lg text-secondary">◆</span>
        <span>CUCO AI Workforce</span>
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto py-3">
        {NAV_ITEMS.map((item) => {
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
              {item.label}
            </Link>
          );
        })}
      </nav>

      <div className="border-t border-white/10 px-4 py-3 text-xs text-white/50">
        Phase 0 · Foundation
      </div>
    </aside>
  );
}
