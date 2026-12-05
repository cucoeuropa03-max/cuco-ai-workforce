import { NextResponse } from "next/server";
import {
  createSessionToken,
  OAUTH_STATE_COOKIE,
  SESSION_COOKIE,
  SESSION_MAX_AGE,
} from "@/lib/auth";
import { publicUrl } from "@/lib/public-url";

function emailAllowed(email: string): boolean {
  const normalized = email.trim().toLowerCase();
  const explicit = (process.env.AZURE_AD_ALLOWED_EMAILS ?? "")
    .split(",")
    .map((value) => value.trim().toLowerCase())
    .filter(Boolean);
  if (explicit.length > 0) return explicit.includes(normalized);
  const domain = (process.env.AZURE_AD_ALLOWED_DOMAIN ?? "cucoeuropa.com").toLowerCase();
  return normalized.endsWith(`@${domain}`);
}

export async function GET(request: Request) {
  const url = new URL(request.url);
  const code = url.searchParams.get("code");
  const state = url.searchParams.get("state");
  const expectedState = request.headers
    .get("cookie")
    ?.split(";")
    .map((value) => value.trim())
    .find((value) => value.startsWith(`${OAUTH_STATE_COOKIE}=`))
    ?.split("=")[1];

  const clientId = process.env.AZURE_AD_CLIENT_ID ?? "";
  const clientSecret = process.env.AZURE_AD_CLIENT_SECRET ?? "";
  const tenant = process.env.AZURE_AD_TENANT_ID ?? "";
  const authSecret = process.env.AUTH_SECRET ?? "";

  if (!code || !state || !expectedState || state !== expectedState) {
    return NextResponse.redirect(publicUrl(request, "/login?error=state"));
  }
  if (!clientId || !clientSecret || !tenant || !authSecret) {
    return NextResponse.redirect(publicUrl(request, "/login?error=microsoft"));
  }

  const redirectUri =
    process.env.AZURE_AD_REDIRECT_URI ??
    `${publicUrl(request, "/").origin}/api/auth/microsoft/callback`;

  const tokenResponse = await fetch(
    `https://login.microsoftonline.com/${encodeURIComponent(tenant)}/oauth2/v2.0/token`,
    {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: new URLSearchParams({
        client_id: clientId,
        client_secret: clientSecret,
        code,
        redirect_uri: redirectUri,
        grant_type: "authorization_code",
        scope: "openid profile email User.Read",
      }),
    },
  );
  if (!tokenResponse.ok) {
    return NextResponse.redirect(publicUrl(request, "/login?error=microsoft"));
  }
  const tokens = (await tokenResponse.json()) as {
    access_token?: string;
    id_token?: string;
  };

  // Prefer the ID token returned by Microsoft to this client: it needs no
  // extra Graph permission and carries the signed-in UPN/email.
  let email = "";
  if (tokens.id_token) {
    try {
      const payload = JSON.parse(
        Buffer.from(tokens.id_token.split(".")[1], "base64url").toString("utf8"),
      ) as {
        aud?: string;
        tid?: string;
        email?: string;
        preferred_username?: string;
        upn?: string;
      };
      if (payload.aud && payload.aud !== clientId) {
        return NextResponse.redirect(publicUrl(request, "/login?error=microsoft"));
      }
      if (payload.tid && payload.tid !== tenant) {
        return NextResponse.redirect(publicUrl(request, "/login?error=microsoft"));
      }
      email = (payload.email ?? payload.preferred_username ?? payload.upn ?? "").toLowerCase();
    } catch {
      email = "";
    }
  }

  if (!email && tokens.access_token) {
    const profileResponse = await fetch(
      "https://graph.microsoft.com/v1.0/me?$select=mail,userPrincipalName",
      { headers: { Authorization: `Bearer ${tokens.access_token}` } },
    );
    if (profileResponse.ok) {
      const profile = (await profileResponse.json()) as {
        mail?: string | null;
        userPrincipalName?: string | null;
      };
      email = (profile.mail ?? profile.userPrincipalName ?? "").toLowerCase();
    }
  }

  if (!email || !emailAllowed(email)) {
    return NextResponse.redirect(publicUrl(request, "/login?error=forbidden"));
  }

  const token = await createSessionToken(email, authSecret);
  const response = NextResponse.redirect(publicUrl(request, "/customer-service"));
  response.cookies.set(SESSION_COOKIE, token, {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax",
    path: "/",
    maxAge: SESSION_MAX_AGE,
  });
  response.cookies.set(OAUTH_STATE_COOKIE, "", { path: "/", maxAge: 0 });
  return response;
}
