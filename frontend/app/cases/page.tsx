import PageHeader from "@/components/common/PageHeader";
import { getTranslations } from "@/lib/i18n/server";

export default async function CasesPage() {
  const t = await getTranslations();
  return (
    <PageHeader
      title={t("pages.cases.title")}
      description={t("pages.cases.description")}
    />
  );
}
