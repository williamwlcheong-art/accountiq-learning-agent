import Link from "next/link";
import { notFound, redirect } from "next/navigation";

import { BusinessProfileEditor } from "@/components/workspace/business-profile-editor";
import { PilotConfigUnavailable } from "@/components/pilot/config-unavailable";
import { requireUser } from "@/lib/auth";
import { getPilotConfig } from "@/lib/pilot-config";

export default async function BusinessProfilePage({ params }: { params: Promise<{ companyId: string }> }) {
  const user = await requireUser();
  if (user.is_admin) redirect("/admin");
  const { companyId } = await params;
  if (!/^[1-9][0-9]*$/.test(companyId) || !Number.isSafeInteger(Number(companyId))) notFound();
  const pilot = await getPilotConfig();
  if (!pilot) return <PilotConfigUnavailable retryPath="/workspace" />;
  if (pilot.operator_only) redirect("/workspace");

  return <main className="shell">
    <nav aria-label="Breadcrumb"><Link href="/workspace">Businesses &amp; clients</Link> / Business profile</nav>
    <BusinessProfileEditor companyId={Number(companyId)} />
  </main>;
}
