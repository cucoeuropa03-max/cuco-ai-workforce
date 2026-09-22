import PageHeader from "@/components/common/PageHeader";
import { getTranslations } from "@/lib/i18n/server";

export default async function SettingsPage() {
  const t = await getTranslations();
  return (
    <PageHeader
      title={t("pages.settings.title")}
      description={t("pages.settings.description")}
    />
  );
}
