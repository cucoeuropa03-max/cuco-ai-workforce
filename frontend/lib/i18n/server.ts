import { cookies, headers } from "next/headers";
import { defaultLocale, isLocale, type Locale } from "./config";
import { translate } from "./messages";

/** Resolve the active locale from the cookie, falling back to Accept-Language. */
export async function getLocale(): Promise<Locale> {
  const cookieStore = await cookies();
  const fromCookie = cookieStore.get("locale")?.value;
  if (fromCookie && isLocale(fromCookie)) return fromCookie;

  const headerStore = await headers();
  const acceptLanguage = headerStore.get("accept-language") ?? "";
  for (const part of acceptLanguage.split(",")) {
    const tag = part.trim().split(";")[0].toLowerCase();
    if (isLocale(tag)) return tag;
    const primary = tag.split("-")[0];
    if (isLocale(primary)) return primary;
  }

  return defaultLocale;
}

/** Server-side translation function for server components. */
export async function getTranslations() {
  const locale = await getLocale();
  return (path: string): string => translate(locale, path);
}
