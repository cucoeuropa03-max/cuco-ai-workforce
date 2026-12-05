import { NextResponse } from "next/server";
import { OAUTH_STATE_COOKIE } from "@/lib/auth";
import { publicUrl } from "@/lib/public-url";

export async function GET(request: Request) {
  const clientId = process.env.AZURE_AD_CLIENT_ID;
  const tenant = process.env.AZURE_AD_TENANT_ID;
  const secret = process.env.AUTH_SECRET;
  if (!clientId || !tenant || !secret) {
    return NextResponse.redirect(publicUrl(request, "/login?error=microsoft"));
  }

  const origin = publicUrl(request, "/").origin;
  const redirectUri =
    process.env.AZURE_AD_REDIRECT_URI ?? `${origin}/api/auth/microsoft/callback`;
  const state = crypto.randomUUID();
  const params = new URLSearchParams({
    client_id: clientId,
    response_type: "code",
    redirect_uri: redirectUri,
    response_mode: "query",
    scope: "openid profile email User.Read",
    state,
  });

  const response = NextResponse.redirect(
    `https://login.microsoftonline.com/${encodeURIComponent(tenant)}/oauth2/v2.0/authorize?${params.toString()}`,
  );
  response.cookies.set(OAUTH_STATE_COOKIE, state, {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax",
    path: "/",
    maxAge: 600,
  });
  return response;
}
