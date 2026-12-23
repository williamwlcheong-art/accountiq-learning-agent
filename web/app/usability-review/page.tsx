/* eslint-disable @next/next/no-html-link-for-pages -- Leaving this in-memory review must trigger the browser's unsaved-data warning. */
import { headers } from "next/headers";
import { notFound } from "next/navigation";
import { FacilitatorReview } from "@/components/usability/facilitator-review";
import { SelfGuidedReview } from "@/components/usability/self-guided-review";
import { SelfReviewCollector } from "@/components/usability/self-review-collector";

export const dynamic = "force-dynamic";
export const metadata = {
  title: "AccountIQ | Local usability review",
  robots: { index: false, follow: false },
};

export default async function UsabilityReviewPage() {
  const localSandbox = process.env.ACCOUNTIQ_USABILITY_SANDBOX === "true"
    && process.env.ACCOUNTIQ_DEPLOYMENT_ENV === "test"
    && process.env.ACCOUNTIQ_E2E_MODE === "true"
    && process.env.ACCOUNTIQ_SELF_REGISTRATION_ENABLED === "true"
    && process.env.ACCOUNTIQ_E2E_REAL_INGESTION === "true";
  if (!localSandbox) notFound();
  const host = (await headers()).get("host") ?? "";
  if (!/^(127\.0\.0\.1|localhost)(:\d+)?$/i.test(host)) notFound();
  return <>
    <nav className="top-nav">
      <a className="nav-brand nav-brand-link" href="/"><strong>AccountIQ</strong><span>Local usability review</span></a>
      <a href="/">Return to homepage</a>
    </nav>
    <main id="main-content" className="shell" style={{ maxWidth: 960 }}>
      <h1>Local usability reviews</h1>
      <p>Try a self-guided check or use the facilitator sheets to record anonymous observations from first-time owner and adviser sessions.</p>
      <SelfGuidedReview />
      <SelfReviewCollector />
      <FacilitatorReview />
    </main>
  </>;
}
