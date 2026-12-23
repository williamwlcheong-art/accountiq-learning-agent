import Link from "next/link";
import { redirect } from "next/navigation";

import { LogoutButton } from "@/components/auth/logout-button";
import { WorkspaceClient } from "@/components/workspace/workspace-client";
import { requireUser } from "@/lib/auth";
import { getPilotConfig } from "@/lib/pilot-config";
import { PilotConfigUnavailable } from "@/components/pilot/config-unavailable";

export default async function WorkspacePage() {
  const user = await requireUser();
  if (user.is_admin) redirect("/admin");

  const pilot = await getPilotConfig();
  if (!pilot) return <PilotConfigUnavailable retryPath="/workspace" />;
  if (pilot.operator_only) return <main className="shell"><section className="panel">
    <h1>Private operator-run pilot</h1>
    <p>Customer workspace access is not open. The operator handles the agreed document intake, review and delivery.</p>
    <div className="wizard-delivery-actions">
      <Link className="button button-primary" href="/pilot">Review the private pilot proposal</Link>
    </div>
  </section></main>;

  return <>
    <nav className="top-nav">
      <Link className="nav-brand nav-brand-link" href="/workspace"><strong>AccountIQ</strong><span>Businesses &amp; clients</span></Link>
      <div className="nav-user"><span>{user.email}</span><LogoutButton /></div>
    </nav>
    <WorkspaceClient />
  </>;
}
