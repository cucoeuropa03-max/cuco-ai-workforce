import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";
import { SESSION_COOKIE, verifySessionToken } from "@/lib/auth";

const PUBLIC_PATHS = [
  "/login",
  "/healthz",
  "/api/health",
  "/api/auth/login",
  "/api/auth/logout",
  "/api/auth/config",
  "/api/auth/microsoft",
];

function isPublic(path: string): boolean {
  if (path.startsWith("/_next") || path === "/favicon.ico") return true;
  if (path.startsWith("/api/auth/microsoft/")) return true;
  return PUBLIC_PATHS.some((p) => path === p);
}

function basicAuthOk(request: NextRequest): boolean {
  const user = process.env.BASIC_AUTH_USER;
  const password = process.env.BASIC_AUTH_PASSWORD;
  if (!user || !password) return false;
  const header = request.headers.get("authorization") ?? "";
  if (!header.startsWith("Basic ")) return false;
  try {
    const decoded = atob(header.slice(6));
    const separator = decoded.indexOf(":");
    return (
      separator >= 0 &&
      decoded.slice(0, separator) === user &&
      decoded.slice(separator + 1) === password
    );
  } catch {
    return false;
  }
}

export async function middleware(request: NextRequest) {
  const path = request.nextUrl.pathname;

  if (isPublic(path)) {
    return NextResponse.next();
  }

  // Signed session cookie (login page) or HTTP Basic (automation/probes).
  const session = await verifySessionToken(
    request.cookies.get(SESSION_COOKIE)?.value,
    process.env.AUTH_SECRET,
  );
  const authenticated = session !== null || basicAuthOk(request);

  if (!authenticated) {
    if (path.startsWith("/api/")) {
      return NextResponse.json({ detail: "Authentication required" }, { status: 401 });
    }
    const loginUrl = new URL("/login", request.url);
    loginUrl.searchParams.set("next", path);
    return NextResponse.redirect(loginUrl);
  }

  // Customer-service-only deployment: send every other page to the workbench.
  const modules = (process.env.NEXT_PUBLIC_APP_MODULES ?? "all")
    .split(",")
    .map((m) => m.trim().toLowerCase());
  const customerServiceOnly = !(modules.length === 0 || modules.includes("all"));
  if (
    customerServiceOnly &&
    !path.startsWith("/customer-service") &&
    !path.startsWith("/api/") &&
    path !== "/healthz"
  ) {
    return NextResponse.redirect(new URL("/customer-service", request.url));
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/((?!healthz|_next/static|_next/image|favicon.ico).*)"],
};
