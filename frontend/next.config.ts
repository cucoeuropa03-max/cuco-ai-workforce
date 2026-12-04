import type { NextConfig } from "next";

// The browser always calls same-origin /api/*; Next.js proxies to the backend
// through its internal Container Apps FQDN (server-side only, no CORS).
const backendUrl = (process.env.BACKEND_URL ?? "").replace(/\/+$/, "");

const nextConfig: NextConfig = {
  poweredByHeader: false,
  async rewrites() {
    if (!backendUrl) return [];
    return [
      { source: "/api/health", destination: `${backendUrl}/health` },
      { source: "/api/:path*", destination: `${backendUrl}/api/:path*` },
    ];
  },
};

export default nextConfig;
