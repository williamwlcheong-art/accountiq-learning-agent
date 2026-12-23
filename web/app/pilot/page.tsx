import Link from "next/link";
import type { Metadata } from "next";
import { getRequestPilotEnquiryHref } from "@/lib/request-pilot-enquiry";
import { formatPrice, valuationTiers } from "@/lib/report-pricing";
import { PilotDraftCopy } from "@/components/marketing/pilot-draft-copy";
import { PilotScopePlanner } from "@/components/marketing/pilot-scope-planner";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "AccountIQ | Private pilot proposal",
  robots: { index: false, follow: false },
};

export default async function PilotOfferPage() {
  const pilotEnquiryHref = await getRequestPilotEnquiryHref();

  return (
    <>
      <nav className="top-nav">
        <Link className="nav-brand nav-brand-link" href="/pilot"><strong>AccountIQ</strong><span>Private pilot proposal</span></Link>
        <Link href="/login">Operator sign in</Link>
      </nav>
      <main className="shell" style={{ maxWidth: 960 }}>
        <section className="panel">
          <span className="eyebrow">Draft for review · Applications and payments are not open</span>
          <h1>Indicative SME Valuation and Exit-Readiness Review</h1>
          <p>Understand what the accounts suggest about business value, which assumptions matter, and what to prepare before a sale conversation.</p>
          <p>Proposed for New Zealand business owners and advisers: one business, up to three financial years, a manually reviewed report and a review conversation.</p>
          <p className="field-note"><strong>Proposed valuation fee: from NZ${formatPrice(valuationTiers[0].price)} excluding GST</strong> · under NZ$2m annual turnover, subject to scope. This is a price hypothesis, not a live offer.</p>
          {pilotEnquiryHref ? (
            <div className="pilot-enquiry-cta">
              <a className="button button-primary" href={pilotEnquiryHref}>Ask about a private pilot</a>
              <small className="muted">This opens your email app for a scope discussion only. No secure record-intake channel is approved yet, so do not attach or send financial statements, client information or account credentials.</small>
              <PilotDraftCopy href={pilotEnquiryHref} />
            </div>
          ) : null}
          <div className="alert-actions">
            <a className="button button-secondary" href="/pilot-synthetic-sample-2026-12-15-r1.pdf" target="_blank" rel="noreferrer">Inspect the fictional sample</a>
            <Link className="button button-secondary" href="/sample-guide">Read the sample reports guide</Link>
          </div>
          <div className="alert alert-info">
            <strong>Proposed valuation fee bands</strong>
            <p>The NZ$2m–$10m band is NZ${formatPrice(valuationTiers[1].price)}; above NZ$10m starts at NZ${formatPrice(valuationTiers[2].price)}, subject to scope. All exclude GST where applicable. <Link href="/#pricing">See proposed service fees.</Link></p>
            <p>GST treatment, contracting entity, reviewer credentials, terms and delivery timing require approval before any engagement. Human review does not establish formal independent sign-off.</p>
          </div>
        </section>
        <PilotScopePlanner enquiryHref={pilotEnquiryHref} />
        <section className="panel">
          <h2>What the proposed review includes</h2>
          <ul>
            <li>An indicative valuation range, financial trends, earnings adjustments and sensitivity to assumptions.</li>
            <li>A short practical summary of the evidence gaps and steps that could improve exit readiness.</li>
            <li>A conversation to explain the findings, after a human reviewer has checked the sources and final report.</li>
          </ul>
          <p>The first pilot uses documented model assumptions and supplied evidence. Market multiples and discount rates are not independently verified unless the report identifies supporting research.</p>
        </section>
        <section className="panel">
          <h2>Inputs needed for a useful result</h2>
          <p>If the pilot proceeds after its information-handling arrangements are approved, useful inputs may include complete financial statements for the last two or three years, recent management accounts, debt and cash balances, owner remuneration, proposed adjustments and the business website.</p>
          <div className="alert alert-info">
            <strong>Financial records are not being accepted yet</strong>
            <p>No secure intake channel is currently approved for this pilot. An enquiry is scope-only. Before any records are requested, the operator must confirm the approved channel, access controls, privacy notice, retention and backup arrangements, and engagement terms. Do not email statements, client information or credentials.</p>
          </div>
          <p>The operator would confirm the valuation purpose, owner dependency, customer concentration, recurring revenue and outlook. Missing or conflicting information would be resolved or disclosed before delivery.</p>
          <h2>Scope and limits</h2>
          <p>The proposal covers a first-stage owner discussion. It excludes an audit, formal independent valuation, sale-price guarantee, tax or legal advice, lender approval and transaction execution. The sample uses entirely fictional data and is not a client engagement.</p>
          <p><strong>Bank credit papers are a separate service.</strong> AccountIQ also prepares source-linked credit screening papers. They are not included in this valuation proposal or fee; any credit engagement requires a separate suitability, facility scope, reviewer, fee and terms discussion. A credit paper is not lender approval or loan placement. <Link href="/#credit-paper">See the separately proposed credit-paper service.</Link></p>
          <p><strong>No checkout, customer upload or approved financial-record intake is available.</strong> An initial enquiry is only a scope discussion. Work cannot begin until the secure channel, information-handling arrangements and engagement terms are approved and agreed.</p>
        </section>
      </main>
    </>
  );
}
