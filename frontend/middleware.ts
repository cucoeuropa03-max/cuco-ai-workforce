import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

/**
 * HTTP Basic auth for the deployment. Enabled only when BASIC_AUTH_USER and
 * BASIC_AUTH_PASSWORD are configured, so local development stays open.
 */
export function middleware(request: NextRequest) {
  const path = request.nextUrl.pathname;
  const modules = (process.env.NEXT_PUBLIC_APP_MODULES ?? "all")
    .split(",")
    .map((m) => m.trim().toLowerCase());
  const customerServiceOnly = !(modules.length === 0 || modules.includes("all"));
  if (
    customerServiceOnly &&
    !path.startsWith("/customer-service") &&
    !path.startsWith("/api/") &&
    !path.startsWith("/_next") &&
    path !== "/healthz" &&
    path !== "/favicon.ico"
  ) {
    return NextResponse.redirect(new URL("/customer-service", request.url));
  }

  // Health probes are public so Container Apps can check the service.
  if (path === "/healthz" || path === "/api/health") {
    return NextResponse.next();
  }

  const user = process.env.BASIC_AUTH_USER;
  const password = process.env.BASIC_AUTH_PASSWORD;
  if (!user || !password) {
    return NextResponse.next();
  }

  const header = request.headers.get("authorization") ?? "";
  if (header.startsWith("Basic ")) {
    try {
      const decoded = atob(header.slice(6));
      const separator = decoded.indexOf(":");
      if (
        separator >= 0 &&
        decoded.slice(0, separator) === user &&
        decoded.slice(separator + 1) === password
      ) {
        return NextResponse.next();
      }
    } catch {
      // fall through to 401
    }
  }

  return new NextResponse("Authentication required", {
    status: 401,
    headers: { "WWW-Authenticate": 'Basic realm="CUCO AI Workforce", charset="UTF-8"' },
  });
}

export const config = {
  matcher: ["/((?!healthz|_next/static|_next/image|favicon.ico).*)"],
};
