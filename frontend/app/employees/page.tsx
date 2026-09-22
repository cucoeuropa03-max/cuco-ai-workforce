import PageHeader from "@/components/common/PageHeader";
import { getTranslations } from "@/lib/i18n/server";

export default async function EmployeesPage() {
  const t = await getTranslations();
  return (
    <PageHeader
      title={t("pages.employees.title")}
      description={t("pages.employees.description")}
    />
  );
}
