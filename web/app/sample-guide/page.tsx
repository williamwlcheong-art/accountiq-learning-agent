import type { Metadata } from "next";
import Link from "next/link";

import sampleReport from "@/lib/sample-report.json";
import { SampleScenario } from "@/components/marketing/sample-scenario";
import { ReportReadingCheck } from "@/components/marketing/report-reading-check";

export const metadata: Metadata = {
  title: "How to Read the AccountIQ Sample Reports",
  description: "A plain-language guide to the fictional AccountIQ valuation and credit report samples, their figures, assumptions and limits.",
};

const valuation = sampleReport.valuation;
const credit = sampleReport.credit;

function formatNZD(amount: number) {
  return `NZ$${amount.toLocaleString("en-NZ")}`;
}

export default function SampleGuidePage() {
  return (
    <>
      <nav className="top-nav">
        <Link className="nav-brand nav-brand-link" href="/">
          <strong>AccountIQ</strong>
          <span>Sample report guide</span>
        </Link>
        <Link href="/pilot">Private pilot proposal</Link>
      </nav>

      <main id="main-content" className="shell" style={{ maxWidth: 960 }}>
        <header className="panel">
          <p className="eyebrow">Fictional examples · New Zealand dollars</p>
          <h1>How to read the AccountIQ sample reports</h1>
          <p>
            These examples show the structure of a valuation advisory report and a bank credit paper.
            Use this guide to follow the financial figures, model outputs and information gaps.
          </p>
          <div className="alert alert-info">
            <strong>Synthetic samples only</strong>
            <p>
              The businesses, statements, answers and assumptions are invented. The reports are not
              client work, an independent valuation opinion, a lending recommendation or professional
              sign-off. Do not rely on them for a transaction or lending decision.
            </p>
          </div>
          <div className="alert-actions">
            <a className="button button-secondary" href="/pilot-synthetic-sample-2026-12-15-r1.pdf" target="_blank" rel="noreferrer">
              Open the 41-page valuation sample
            </a>
            <a className="button button-secondary" href="/bank-credit-synthetic-sample-2026-12-15-r2.pdf" target="_blank" rel="noreferrer">
              Open the 29-page credit sample
            </a>
          </div>
          <p className="field-note">
            This sample set was generated on {credit.preparedDate}. Both reports use market-intelligence
            snapshot {credit.marketSnapshotId}, checked as at {credit.marketDataAsAt}. The valuation basis date printed
            in that report is {valuation.valuationDate}; the credit report is prepared on
            {` ${credit.preparedDate}`}. The credit example tests a proposed
            NZ$250,000 facility over five years at an assumed 8.5% funding cost.
          </p>
        </header>

        <section className="panel" id="valuation-guide" aria-labelledby="valuation-guide-title">
          <h2 id="valuation-guide-title">1. Business valuation</h2>
          <p>
            Start with the earnings history and check each period, unit and amount against the source
            statements. The sample uses a fictional business and applies no earnings normalisations.
          </p>
          <div
            className="table-wrap"
            role="region"
            tabIndex={0}
            aria-labelledby="valuation-history-caption"
          >
            <table>
              <caption id="valuation-history-caption">Selected financial history in the fictional valuation sample · NZD</caption>
              <thead>
                <tr><th scope="col">Period</th><th scope="col">Revenue</th><th scope="col">EBITDA</th><th scope="col">Net profit after tax</th></tr>
              </thead>
              <tbody>
                {valuation.financialHistory.map((row) => (
                  <tr key={row.period}>
                    <th scope="row">{row.period}</th>
                    <td>{formatNZD(row.revenue)}</td>
                    <td>{formatNZD(row.ebitda)}</td>
                    <td>{formatNZD(row.netProfitAfterTax)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <h3>Enterprise value and equity value answer different questions</h3>
          <p>
            The primary DCF scenario indicates enterprise value from {formatNZD(valuation.enterpriseValue.low)}{" "}
            to {formatNZD(valuation.enterpriseValue.high)}, with a midpoint of {formatNZD(valuation.enterpriseValue.midpoint)}.
            After the sample&apos;s NZ${(valuation.netDebt / 1000).toLocaleString("en-NZ")}k net-debt bridge and a
            marketability adjustment, the indicated equity range is {formatNZD(valuation.equityValueAfterMarketability.low)}{" "}
            to {formatNZD(valuation.equityValueAfterMarketability.high)}, with a midpoint of {formatNZD(valuation.equityValueAfterMarketability.midpoint)}.
          </p>
          <p>
            The sample reports NZ${(valuation.grossDebt / 1000).toLocaleString("en-NZ")}k gross debt and
            NZ${(valuation.cash / 1000).toLocaleString("en-NZ")}k cash. Check the debt, cash, surplus assets and reporting
            date before reading the equity figure as a possible value to shareholders. The indicated
            range is model output, not a promised sale price or a company-market-value quote.
          </p>
          <h3>The multiple cross-check is an assumption check</h3>
          <p>
            The {valuation.multipleCrossCheck.lowMultiple.toFixed(2)}x–{valuation.multipleCrossCheck.highMultiple.toFixed(2)}x
            EBITDA cross-check gives enterprise value from {formatNZD(valuation.multipleCrossCheck.enterpriseValueLow)}{" "}
            to {formatNZD(valuation.multipleCrossCheck.enterpriseValueHigh)}. In this fictional report, that range uses a
            documented model range; it is not independent transaction evidence. Review the forecast,
            discount rates, terminal value, marketability adjustment and sensitivity before drawing a conclusion.
            Do not average the methods or select a range endpoint mechanically.
          </p>
        </section>

        <section className="panel" id="credit-guide" aria-labelledby="credit-guide-title">
          <h2 id="credit-guide-title">2. Bank credit paper</h2>
          <p>
            The proposed facility is {formatNZD(credit.requestedFacility)} over {credit.termYears} years at an assumed
            {` ${credit.fundingRatePercent.toFixed(2)}%`} funding cost. The sample&apos;s proposed-facility EBITDA debt-service proxy is {credit.baseDscr.toFixed(2)}x,
            calculated from EBITDA against the proposed facility&apos;s scheduled service. It is an EBITDA screening
            proxy before tax, capital expenditure and working-capital needs, and it excludes existing debt service.
          </p>
          <p>
            The latest sample balance sheet reports {formatNZD(credit.grossDebt)} gross debt and {formatNZD(credit.cash)} cash,
            or {formatNZD(credit.netDebt)} net debt. The {formatNZD(credit.borrowingBaseProxy)} borrowing-base proxy is a
            separate screen based on stated asset haircuts; it is not a collateral valuation or lender-approved advance amount.
          </p>
          <div className="alert alert-info">
            <strong>Gross limit does not mean additional borrowing capacity</strong>
            <p>
            The gross screening debt ceiling is {formatNZD(credit.grossScreeningDebtCeiling)}{" "}before existing obligations.
              The sample&apos;s current debt schedule is incomplete, so additional borrowing headroom is not established.
              The ceiling is not a credit approval, bank commitment or amount available to draw.
            </p>
          </div>
          <h3>Historical cash flow is separate from the proposed-facility proxy</h3>
          <div
            className="table-wrap"
            role="region"
            tabIndex={0}
            aria-labelledby="credit-cash-flow-caption"
          >
            <table>
              <caption id="credit-cash-flow-caption">Fictional historical cash flow for {credit.cashFlow.period} · NZD</caption>
              <thead><tr><th scope="col">Operating</th><th scope="col">Investing</th><th scope="col">Financing</th><th scope="col">FX effect</th><th scope="col">Net cash movement</th></tr></thead>
              <tbody><tr>
                <td>{formatNZD(credit.cashFlow.operating)}</td>
                <td>({formatNZD(Math.abs(credit.cashFlow.investing))})</td>
                <td>({formatNZD(Math.abs(credit.cashFlow.financing))})</td>
                <td>{credit.cashFlow.exchangeRateEffect >= 0 ? "+" : "−"}{formatNZD(Math.abs(credit.cashFlow.exchangeRateEffect))}</td>
                <td>{formatNZD(credit.cashFlow.netMovement)} · Reconciled</td>
              </tr></tbody>
            </table>
          </div>
          <p>
            Operating cash flow divided by net profit is {credit.cashFlow.operatingCashFlowToNetProfit.toFixed(2)}x in this sample.
            It is a cash-conversion indicator, not DSCR or free cash flow. Investing cash flow is not assumed to equal
            maintenance capital expenditure.
          </p>
          <p>
            In the three-year scenario below, a negative net debt / EBITDA ratio means forecast closing cash exceeds
            interest-bearing debt. It represents net cash, not negative debt.
          </p>
        </section>

        <SampleScenario />

        <section className="panel" aria-labelledby="review-guide-title">
          <h2 id="review-guide-title">3. A practical review order</h2>
          <ol>
            <li><strong>Confirm the report basis.</strong> Check the business, purpose, reporting dates, currency and units.</li>
            <li><strong>Trace important numbers.</strong> Compare revenue, earnings, cash and debt with the relevant source pages.</li>
            <li><strong>Separate evidence from assumptions.</strong> Statements, owner answers, derived calculations and model inputs are different kinds of information.</li>
            <li><strong>Read the gaps and sensitivities.</strong> A missing schedule or unavailable ratio is an open question, not evidence that the risk is zero.</li>
            <li><strong>Discuss the result with a qualified adviser.</strong> A lender makes its own credit decision; a formal independent valuation requires a separate engagement.</li>
          </ol>
          <p>
            AccountIQ&apos;s private pilot is by arrangement. Customer uploads and checkout are closed; do not email
            statements, client information or account credentials. No secure intake channel is approved yet, so the pilot cannot accept financial records. Confirm scope, reviewer authority, information-handling terms and an approved secure channel before sharing any records.
          </p>
          <div className="alert-actions">
            <Link className="button button-primary" href="/pilot">Review the private pilot proposal</Link>
            <Link href="/">Back to AccountIQ</Link>
          </div>
        </section>
        <ReportReadingCheck />
      </main>
    </>
  );
}
