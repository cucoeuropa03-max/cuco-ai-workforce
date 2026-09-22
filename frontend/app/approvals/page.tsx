import PageHeader from "@/components/common/PageHeader";
import { getTranslations } from "@/lib/i18n/server";

export default async function ApprovalsPage() {
  const t = await getTranslations();
  return (
    <PageHeader
      title={t("pages.approvals.title")}
      description={t("pages.approvals.description")}
    />
  );
}
