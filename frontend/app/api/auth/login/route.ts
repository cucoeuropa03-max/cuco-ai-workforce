import { NextResponse } from "next/server";
import { timingSafeEqual } from "node:crypto";
import { createSessionToken, SESSION_COOKIE, SESSION_MAX_AGE } from "@/lib/auth";

function equals(a: string, b: string): boolean {
  const left = Buffer.from(a);
  const right = Buffer.from(b);
  return left.length === right.length && timingSafeEqual(left, right);
}

export async function POST(request: Request) {
  const adminEmail = process.env.AUTH_ADMIN_EMAIL ?? "";
  const adminPassword = process.env.AUTH_ADMIN_PASSWORD ?? "";
  const secret = process.env.AUTH_SECRET ?? "";
  if (!adminEmail || !adminPassword || !secret) {
    return NextResponse.json(
      { detail: "El inicio de sesión no está configurado." },
      { status: 500 },
    );
  }

  let body: { email?: string; password?: string };
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ detail: "Solicitud no válida." }, { status: 400 });
  }

  const email = (body.email ?? "").trim().toLowerCase();
  const password = body.password ?? "";
  if (!equals(email, adminEmail.toLowerCase()) || !equals(password, adminPassword)) {
    return NextResponse.json(
      { detail: "Correo o contraseña incorrectos." },
      { status: 401 },
    );
  }

  const token = await createSessionToken(adminEmail, secret);
  const response = NextResponse.json({ ok: true, email: adminEmail });
  response.cookies.set(SESSION_COOKIE, token, {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax",
    path: "/",
    maxAge: SESSION_MAX_AGE,
  });
  return response;
}
