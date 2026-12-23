import type { Metadata } from "next";
import { MarketingHome } from "@/components/marketing/marketing-home";

export const dynamic = "force-dynamic";

const homepageDescription = "Proposed valuation and credit-paper reports for New Zealand businesses. Private pilot by arrangement; financial records are not accepted. See proposed pricing.";

export const metadata: Metadata = {
  title: "AccountIQ | Business valuations & credit papers",
  description: homepageDescription,
  openGraph: {
    title: "AccountIQ | Your numbers. A clearer next move.",
    description: homepageDescription,
    type: "website",
    locale: "en_NZ",
  },
};

export default function HomePage() {
  const localUsabilitySandbox =
    process.env.ACCOUNTIQ_USABILITY_SANDBOX === "true" &&
    process.env.ACCOUNTIQ_DEPLOYMENT_ENV === "test" &&
    process.env.ACCOUNTIQ_SELF_REGISTRATION_ENABLED === "true" &&
    process.env.ACCOUNTIQ_E2E_REAL_INGESTION === "true";

  return <MarketingHome localUsabilitySandbox={localUsabilitySandbox} />;
}
