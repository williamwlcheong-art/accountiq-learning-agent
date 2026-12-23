const PUBLIC_EMAIL_PATTERN = /^[A-Z0-9_%+-]+(?:\.[A-Z0-9_%+-]+)*@(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,63}$/i;

/**
 * Return a mailto link for local development or an explicitly approved public
 * production contact. Use dynamic environment lookups so the local NEXT_PUBLIC
 * test address is never inlined into production bundles.
 */
export function getPilotEnquiryHref(loopbackHost?: string): string | null {
  const isProductionBuild = process.env.NODE_ENV === "production";
  const publicContactApproved =
    process.env.ACCOUNTIQ_PUBLIC_PILOT_ENQUIRY_EMAIL_APPROVED?.trim().toLowerCase() === "true";

  const loopback = /^(127\.0\.0\.1|localhost)(:\d+)?$/i.test(loopbackHost ?? "");
  // The development address belongs to the local preview only.
  if (!isProductionBuild && !loopback) return null;
  const localTest = loopback
    && process.env.ACCOUNTIQ_USABILITY_SANDBOX === "true"
    && process.env.ACCOUNTIQ_DEPLOYMENT_ENV === "test"
    && process.env.ACCOUNTIQ_E2E_MODE === "true"
    && process.env.ACCOUNTIQ_SELF_REGISTRATION_ENABLED === "true"
    && process.env.ACCOUNTIQ_E2E_REAL_INGESTION === "true";
  if (isProductionBuild && !publicContactApproved && !localTest) return null;

  const addressVariable = localTest
    ? "ACCOUNTIQ_USABILITY_TEST_ENQUIRY_EMAIL"
    : isProductionBuild
    ? "ACCOUNTIQ_PUBLIC_PILOT_ENQUIRY_EMAIL"
    : "NEXT_PUBLIC_PILOT_ENQUIRY_EMAIL";
  const email = process.env[addressVariable];
  const address = email?.trim();
  if (!address || !PUBLIC_EMAIL_PATTERN.test(address)) return null;

  const subject = encodeURIComponent("AccountIQ private valuation pilot enquiry");
  const body = encodeURIComponent(
    [
      "Hello AccountIQ,",
      "",
      "I'd like to discuss the private valuation pilot.",
      "",
      "My role (business owner / adviser):",
      "Business size (optional):",
      "A good time for a short scope discussion:",
      "",
      "I understand this is an initial scope enquiry. I will not attach financial statements, client information or account credentials. Secure intake and engagement terms must be agreed before sharing records.",
      "",
      "Thanks,",
    ].join("\n"),
  );
  return `mailto:${address}?subject=${subject}&body=${body}`;
}
