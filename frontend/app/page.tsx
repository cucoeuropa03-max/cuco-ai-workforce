import { redirect } from "next/navigation";
import { CUSTOMER_SERVICE_ONLY } from "@/lib/modules";

export default function Home() {
  if (CUSTOMER_SERVICE_ONLY) {
    redirect("/customer-service");
  }
  redirect("/dashboard");
}
