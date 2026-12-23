import Link from "next/link";
import { notFound } from "next/navigation";
import { StatementRecovery } from "@/components/workspace/statement-recovery";
import { requireUser } from "@/lib/auth";

export default async function RecoveryPage({ params }: { params: Promise<{ id: string }> }) {
  await requireUser();
  const { id } = await params;
  if (!/^[1-9][0-9]*$/.test(id) || !Number.isSafeInteger(Number(id))) notFound();
  return <main className="shell">
    <Link href="/workspace">Back to businesses</Link>
    <StatementRecovery documentId={Number(id)} />
  </main>;
}
