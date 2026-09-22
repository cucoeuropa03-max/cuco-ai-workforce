import PageHeader from "@/components/common/PageHeader";
import { getTranslations } from "@/lib/i18n/server";

export default async function TasksPage() {
  const t = await getTranslations();
  return (
    <PageHeader
      title={t("pages.tasks.title")}
      description={t("pages.tasks.description")}
    />
  );
}
