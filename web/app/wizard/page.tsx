import { Wizard } from "@/components/wizard/wizard";
import { requireUser } from "@/lib/auth";
import { getPilotConfig } from "@/lib/pilot-config";
import { PilotConfigUnavailable } from "@/components/pilot/config-unavailable";
import Link from "next/link";

export default async function WizardPage() {
  const user = await requireUser();
  const pilot = await getPilotConfig();
  if (!pilot) return <PilotConfigUnavailable retryPath="/wizard" />;
  if (pilot.operator_only && !user.is_admin) {
    return <main className="shell"><section className="panel">
      <h1>Private operator-run pilot</h1>
      <p>Customer intake is not open. The operator handles the agreed document intake, review and delivery.</p>
      <div className="wizard-delivery-actions">
        <Link className="button button-primary" href="/pilot">Review the private pilot proposal</Link>
      </div>
    </section></main>;
  }
  if (!user.is_admin && !pilot.checkout_available) {
    return (
      <main className="shell">
        <section className="panel">
          <h1>Valuation reports are available by arrangement</h1>
          <p>Checkout is not open, so you cannot upload statements or start a report here yet. The published scope and fees are proposals until an engagement is agreed.</p>
          <div className="wizard-delivery-actions">
            <Link className="button button-primary" href="/pilot">Review the private pilot proposal</Link>
            <Link className="button button-secondary" href="/#pricing">Review proposed scope and pricing</Link>
          </div>
        </section>
      </main>
    );
  }
  const localUsabilitySandbox = process.env.ACCOUNTIQ_USABILITY_SANDBOX === "true"
    && process.env.ACCOUNTIQ_DEPLOYMENT_ENV === "test"
    && process.env.ACCOUNTIQ_E2E_MODE === "true"
    && process.env.ACCOUNTIQ_SELF_REGISTRATION_ENABLED === "true"
    && process.env.ACCOUNTIQ_E2E_REAL_INGESTION === "true";
  return <Wizard user={user} pilotMode={pilot.operator_only} testCheckout={pilot.test_checkout}
    checkoutOpen={pilot.payments_enabled} localUsabilitySandbox={localUsabilitySandbox} />;
}
