import PageHeader from "@/components/common/PageHeader";
import { getTranslations } from "@/lib/i18n/server";

export default async function KnowledgePage() {
  const t = await getTranslations();
  return (
    <PageHeader
      title={t("pages.knowledge.title")}
      description={t("pages.knowledge.description")}
    />
  );
}
