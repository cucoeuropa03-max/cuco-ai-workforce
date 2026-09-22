import { en } from "@/messages/en";
import { es } from "@/messages/es";
import { zh, type Translations } from "@/messages/zh";
import type { Locale } from "./config";

export type { Translations };

export const messages: Record<Locale, Translations> = { zh, es, en };

/** Look up a translation by dot-path, e.g. translate("zh", "nav.dashboard"). */
export function translate(locale: Locale, path: string): string {
  let current: unknown = messages[locale];
  for (const key of path.split(".")) {
    if (current && typeof current === "object") {
      current = (current as Record<string, unknown>)[key];
    } else {
      current = undefined;
      break;
    }
  }
  return typeof current === "string" ? current : path;
}
