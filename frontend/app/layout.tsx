import type { Metadata } from "next";
import "./globals.css";
import Sidebar from "@/components/layout/Sidebar";
import TopBar from "@/components/layout/TopBar";
import { I18nProvider } from "@/components/i18n/I18nProvider";
import { getLocale } from "@/lib/i18n/server";

export const metadata: Metadata = {
  title: "CUCO AI Workforce",
  description: "AI 员工工作台 — CUCO EUROPA S.L.",
};

export default async function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const locale = await getLocale();

  return (
    <html lang={locale}>
      <body className="min-h-screen bg-background text-slate-800 antialiased">
        <I18nProvider locale={locale}>
          <div className="flex min-h-screen">
            <Sidebar />
            <div className="flex min-w-0 flex-1 flex-col">
              <TopBar />
              <main className="flex-1 p-6">{children}</main>
            </div>
          </div>
        </I18nProvider>
      </body>
    </html>
  );
}
