import PageHeader from "@/components/common/PageHeader";
import { getTranslations } from "@/lib/i18n/server";

export default async function DashboardPage() {
  const t = await getTranslations();
  return (
    <PageHeader
      title={t("pages.dashboard.title")}
      description={t("pages.dashboard.description")}
    />
  );
}
