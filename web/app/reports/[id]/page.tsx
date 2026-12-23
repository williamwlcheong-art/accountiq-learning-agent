import Link from "next/link";
import { notFound, redirect } from "next/navigation";
import { ReportStatusCard } from "@/components/wizard/report-status-card";
import { requireUser } from "@/lib/auth";
import { serverApiFetch, ServerApiError } from "@/lib/server-api";
import type { ReportStatus } from "@/types/domain";

export default async function ReportPage({ params }: { params: Promise<{ id: string }> }) {
  const user = await requireUser();
  const { id } = await params;
  if (!/^[1-9]\d*$/.test(id)) notFound();
  try {
    await serverApiFetch<ReportStatus>(`/wizard/report/${id}/status`);
  } catch (error) {
    if (error instanceof ServerApiError) {
      if (error.status === 401) redirect("/login");
      if (error.status === 403 || error.status === 404) notFound();
    }
    // The status card retries temporary service and connection failures.
  }
  return <main className="wizard-shell">
    <Link href="/account">Back to my reports</Link>
    <ReportStatusCard reportId={Number(id)} userEmail={user.email} />
  </main>;
}
