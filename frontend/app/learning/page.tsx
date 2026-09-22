import PageHeader from "@/components/common/PageHeader";
import { getTranslations } from "@/lib/i18n/server";

export default async function LearningPage() {
  const t = await getTranslations();
  return (
    <PageHeader
      title={t("pages.learning.title")}
      description={t("pages.learning.description")}
    />
  );
}
