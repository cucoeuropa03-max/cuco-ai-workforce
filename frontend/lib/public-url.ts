/**
 * Build a browser-facing URL.
 *
 * Next.js route handlers behind the Container Apps ingress see the request as
 * http://localhost:3000, so `new URL(path, request.url)` would redirect the
 * browser to localhost. Prefer APP_PUBLIC_URL, then the forwarded host headers.
 */
export function publicUrl(request: Request, path: string): URL {
  const configured = process.env.APP_PUBLIC_URL;
  if (configured) {
    return new URL(path, configured.endsWith("/") ? configured : `${configured}/`);
  }
  const headers = request.headers;
  const proto = headers.get("x-forwarded-proto") ?? "https";
  const host =
    headers.get("x-forwarded-host") ?? headers.get("host") ?? "agent.tiojose.es";
  return new URL(path, `${proto}://${host}`);
}
