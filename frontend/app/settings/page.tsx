"use client";

import Link from "next/link";

const SETTINGS_ITEMS = [
  { href: "/settings/providers", title: "LLM Providers", description: "Provider health, circuit state and configuration (no secrets)." },
  { href: "/settings/models", title: "LLM Models", description: "Discovered models, tiers, capabilities and enable/disable." },
  { href: "/settings/model-routing", title: "Model Routing", description: "Agent model policies — primary, fallback and human review." },
  { href: "/settings/prompts", title: "Prompt Templates", description: "Versioned, governed system-prompt templates." },
];

export default function SettingsPage() {
  return (
    <div className="p-6">
      <h1 className="text-2xl font-semibold text-slate-900">Settings</h1>
      <p className="mb-6 text-sm text-slate-500">
        LLM Intelligence Layer and Human Interaction Hub configuration.
      </p>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        {SETTINGS_ITEMS.map((item) => (
          <Link
            key={item.href}
            href={item.href}
            className="rounded-lg border border-slate-200 p-4 transition-colors hover:border-slate-400 hover:bg-slate-50"
          >
            <div className="text-base font-medium text-slate-900">{item.title}</div>
            <div className="mt-1 text-sm text-slate-500">{item.description}</div>
          </Link>
        ))}
      </div>
    </div>
  );
}
