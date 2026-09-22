export default function TopBar() {
  return (
    <header className="flex h-16 items-center justify-between border-b border-slate-200 bg-white px-6">
      <div className="flex items-center gap-3">
        <span className="text-base font-semibold text-primary">
          CUCO AI Workforce
        </span>
        <span className="rounded-full bg-secondary/10 px-2 py-0.5 text-xs font-medium text-secondary">
          Development
        </span>
      </div>

      <div className="flex items-center gap-4">
        <input
          type="search"
          placeholder="Search…"
          aria-label="Search"
          className="w-64 rounded-md border border-slate-200 px-3 py-1.5 text-sm text-slate-700 outline-none transition focus:border-secondary focus:ring-1 focus:ring-secondary"
        />
        <button
          type="button"
          aria-label="Notifications"
          className="relative rounded-md p-2 text-slate-500 transition hover:bg-slate-100"
        >
          <span className="text-lg">🔔</span>
          <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-danger" />
        </button>
      </div>
    </header>
  );
}
