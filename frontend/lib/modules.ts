const raw = process.env.NEXT_PUBLIC_APP_MODULES ?? "all";

export const MODULES = raw
  .split(",")
  .map((m) => m.trim().toLowerCase())
  .filter(Boolean);

export const FULL_PLATFORM = MODULES.length === 0 || MODULES.includes("all");
export const CUSTOMER_SERVICE_ONLY = !FULL_PLATFORM;
