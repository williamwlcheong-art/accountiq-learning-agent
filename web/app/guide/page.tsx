import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Using AccountIQ | Owner and adviser guide",
  description: "A plain-language guide to AccountIQ’s financial review, scenarios and indicative reports.",
};

export default function GuidePage() {
  return <>
    <nav className="top-nav">
      <Link className="nav-brand nav-brand-link" href="/"><strong>AccountIQ</strong><span>User guide</span></Link>
      <Link href="/pilot">Private pilot proposal</Link>
    </nav>
    <main id="main-content" className="shell" style={{ maxWidth: 960 }}>
      <header className="panel">
        <p className="eyebrow">Owner and adviser guide</p>
        <h1>Using AccountIQ</h1>
        <p>Follow the figures from financial statements through review, scenarios and an indicative report.</p>
        <nav className="alert-actions" aria-label="Choose your guide">
          <a className="button button-secondary" href="#owner">For business owners</a>
          <a className="button button-secondary" href="#adviser">For advisers</a>
          <a className="button button-secondary" href="#workflow">Review steps</a>
          <a className="button button-secondary" href="#terms">Financial terms</a>
        </nav>
      </header>
      <section className="panel" id="owner" aria-labelledby="owner-title">
        <h2 id="owner-title">For business owners</h2>
        <p>Start with the question you want to explore, such as understanding value or preparing for a future sale. Check the business name, reporting dates and currency on the statements.</p>
        <p>Review any flagged figures against the original pages. In the optional scenario, try a change in growth or interest and compare closing cash and debt. Discuss the assumptions and information gaps with your reviewer.</p>
      </section>
      <section className="panel" id="adviser" aria-labelledby="adviser-title">
        <h2 id="adviser-title">For advisers</h2>
        <p>Keep each client’s work in its own business workspace. Confirm authority to use the records, the reporting basis, earnings adjustments, debt scope and intended report purpose.</p>
        <p>Review source conflicts and model assumptions before attaching a scenario. Check the enterprise-to-equity bridge for valuations and the facility and existing-debt limitations for credit screening. The workspace does not share records between accounts.</p>
        <p>Use Download source register in the financial review to inspect selected figures, periods and statement references in a spreadsheet. Check the original pages and share the file only through an agreed secure channel.</p>
      </section>
      <section className="panel" id="workflow" aria-labelledby="workflow-title">
        <h2 id="workflow-title">How the review works</h2>
        <ol>
          <li><strong>Check the statements.</strong> Match periods, units and source pages. Resolve missing or conflicting figures before relying on the analysis.</li>
          <li><strong>Review the financial picture.</strong> Look at cash, debt, working capital and any reconciliation warnings.</li>
          <li><strong>Explore a scenario.</strong> Enter assumptions for income, cash flow and the selected balance sheet. You can set tax and interest by year, compare a downside and export an editable Excel model.</li>
          <li><strong>Read the report.</strong> Check assumptions, evidence gaps and limitations. A scenario is included only when explicitly attached. Valuation ranges are indicative and credit screens do not establish lending approval.</li>
        </ol>
      </section>
      <section className="panel" id="terms" aria-labelledby="terms-title">
        <h2 id="terms-title">Financial terms in plain language</h2>
        <dl>
          <dt><strong>EBITDA</strong></dt>
          <dd>Earnings before interest, tax, depreciation and amortisation. It helps compare operating earnings, but excludes cash needed for investment, tax and debt payments.</dd>
          <dt><strong>Balance sheet</strong></dt>
          <dd>A snapshot of assets, liabilities and equity at a date. Assets should equal liabilities plus equity.</dd>
          <dt><strong>Cash flow</strong></dt>
          <dd>Cash moving in and out over a period. Operating, investing and financing activities explain different sources and uses of cash.</dd>
          <dt><strong>Operating working capital</strong></dt>
          <dd>Operating current assets less operating current liabilities. The scenario excludes cash and interest-bearing debt from this measure. An increase generally uses cash.</dd>
          <dt><strong>Enterprise value and equity value</strong></dt>
          <dd>Enterprise value estimates the value of operating activities. The bridge to equity value accounts for debt, cash and other stated adjustments to estimate the value attributable to shareholders.</dd>
          <dt><strong>Debt service</strong></dt>
          <dd>Interest and principal repayments. The scenario’s coverage measure compares modelled cash available with modelled debt service. Check which obligations are included.</dd>
          <dt><strong>Discount rate</strong></dt>
          <dd>The rate used to convert future cash flows into present value. A higher rate generally reduces the present value of the same future cash flows.</dd>
          <dt><strong>Downside scenario</strong></dt>
          <dd>A comparison using weaker growth or margins and higher interest as entered. It shows the effect of those assumptions and does not predict the likelihood of an outcome.</dd>
        </dl>
      </section>
      <section className="panel" aria-labelledby="next-title">
        <h2 id="next-title">Explore the fictional examples</h2>
        <p>The private pilot is proposed and operator-run. Customer registration, uploads and checkout are closed. Do not send financial records or credentials by email.</p>
        <div className="alert-actions">
          <Link className="button button-primary" href="/sample-guide">Read the sample reports guide</Link>
          <Link className="button button-secondary" href="/pilot">Review the pilot proposal</Link>
        </div>
      </section>
    </main>
  </>;
}
