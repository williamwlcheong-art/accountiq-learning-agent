import Link from "next/link";

import { LogoutButton } from "@/components/auth/logout-button";
import { ReportHistory, type ReportHistoryPage } from "@/components/workspace/report-history";
import { requireUser } from "@/lib/auth";
import { serverApiFetch } from "@/lib/server-api";

function formatAccountDate(value: string | null | undefined) {
  if (!value) return "-";
  const timestamp = value.includes("T") ? value : `${value.replace(" ", "T")}Z`;
  const date = new Date(timestamp);
  if (Number.isNaN(date.valueOf())) return "-";
  return new Intl.DateTimeFormat("en-NZ", {
    dateStyle: "medium",
    timeZone: "Pacific/Auckland",
  }).format(date);
}

export default async function AccountPage() {
  const user = await requireUser();
  const history = await serverApiFetch<ReportHistoryPage>("/wizard/report-history").catch(() => null);
  const created = formatAccountDate(user.created_at);

  return (
    <>
      <nav className="top-nav">
        <Link className="nav-brand nav-brand-link" href={user.is_admin ? "/admin" : "/workspace"}>
          <strong>AccountIQ</strong>
          <span>{user.is_admin ? "Admin" : "Workspace"}</span>
        </Link>
        <div className="nav-user">
          <span>{user.email}</span>
          <LogoutButton />
        </div>
      </nav>
      <main className="shell">
        <section className="panel">
          <h1>Account</h1>
          <dl className="detail-list">
            <div>
              <dt>Email address</dt>
              <dd>{user.email}</dd>
            </div>
            <div>
              <dt>Member since</dt>
              <dd>{created}</dd>
            </div>
          </dl>
        </section>
        <ReportHistory initial={history} />
      </main>
    </>
  );
}
