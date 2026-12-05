import { NextResponse } from "next/server";

export function GET() {
  const microsoft = Boolean(
    process.env.AZURE_AD_CLIENT_ID &&
      process.env.AZURE_AD_CLIENT_SECRET &&
      process.env.AZURE_AD_TENANT_ID,
  );
  return NextResponse.json({ microsoft });
}
