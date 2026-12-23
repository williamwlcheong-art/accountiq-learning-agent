import Link from "next/link";
import { creditPaperPrice, formatPrice, valuationTiers } from "@/lib/report-pricing";
import { getRequestPilotEnquiryHref } from "@/lib/request-pilot-enquiry";
import { ReportPreview } from "./report-preview";
import { SiteHeader } from "./site-header";
import styles from "./marketing.module.css";

const Arrow = () => <span aria-hidden="true">↗</span>;
const Tick = () => <span className={styles.tick} aria-hidden="true">✓</span>;

const faqs = [
  ["Is this a formal business valuation?", "The proposed service combines an indicative report with a human check of the financial inputs and assumptions, and a findings discussion. It supports planning and an informed conversation. This is not a formal independent valuation opinion or professional sign-off. A suitably qualified valuer must be engaged separately where a transaction, dispute, tax decision or other formal reliance requires that standard."],
  ["What financial information do I need?", "The current private pilot is operator-run and focused on valuations, but it is not accepting financial records yet because an approved secure intake channel is not available. Use an initial email for a scope discussion only; do not email or attach statements, client information or credentials. If the pilot can proceed, the operator must first confirm the secure channel, access, privacy, retention, backup and engagement terms. Only then will the operator confirm which statements and supporting schedules are needed."],
  ["Where does the supporting information come from?", "Your financial statements, supplied through the agreed intake, anchor the analysis. Your business website and other public links provide company and sector context where they can be retrieved. The operator asks you or your adviser for private facts, such as owner dependency or the purpose of a loan. The report identifies sources and separates those inputs from model assumptions. Paid transaction databases are not included automatically."],
  ["What if a figure or website cannot be read?", "The operator checks extracted figures against the supplied statements. Unfamiliar account labels and conflicting figures are shown for review; missing information and unavailable websites are disclosed instead of silently filled with invented facts. You may be asked to confirm the source or provide a clearer copy before analysis continues."],
  ["Will a credit paper get my loan approved?", "It helps organise the information behind a funding request: the business, its financial performance, repayment capacity, security and risks. It is a first draft for review, not a lender decision. Your lender may require additional documents, its own assessment and different terms. Loan placement or lender negotiation is not included."],
  ["Can I buy a report today?", "The prices shown are proposed fees, excluding GST where applicable, and are not a live offer. The current private pilot is an operator-run valuation service by arrangement; customer registration, uploads and online checkout are closed. The reviewer, scope, final total and timing must be agreed before engagement. Credit-paper work requires a separate agreement."],
  ["Are my accounts used in the public sample?", "No. The sample is an entirely fictional business and contains no client records. No secure record-intake channel has been approved for the current pilot, so it cannot accept financial statements yet. Do not email statements, client information or credentials. Before any records are requested, the operator must confirm an approved channel and the access, privacy, retention and backup arrangements."],
];

export async function MarketingHome({ localUsabilitySandbox = false }: { localUsabilitySandbox?: boolean }) {
  const pilotEnquiryHref = await getRequestPilotEnquiryHref();

  return <div className={styles.site}>
    <a className={styles.skipLink} href="#main-content">Skip to content</a>
    <SiteHeader localUsabilitySandbox={localUsabilitySandbox} />
    {localUsabilitySandbox ? <div className={`${styles.container} ${styles.sandboxNotice}`} role="status">
      <div>
        <strong>Local usability sandbox</strong>
        <p>Start by downloading the fictional statement PDF. Then create a disposable test account and upload that file. Never enter real business or client records. Email sending and live AI are disabled; an enquiry link only opens an unsent draft. This test account and its files are erased when the sandbox stops.</p>
      </div>
      <div className={styles.sandboxActions}>
        <Link href="/api/test-fixtures/statement-pack">Download fictional statement sample (PDF)</Link>
        <Link href="/login?mode=register">Create a test account</Link>
        {pilotEnquiryHref ? <a href={pilotEnquiryHref}>Preview the unsent enquiry draft</a> : null}
        <Link href="/usability-review#self-review-title">Try a self-guided review</Link>
        <Link href="/usability-review">Facilitator observation sheets</Link>
      </div>
    </div> : null}
    <main id="main-content">
      <section className={`${styles.container} ${styles.hero}`} aria-labelledby="hero-title">
        <div className={styles.heroCopy}>
          <p className={styles.eyebrow}><span className={styles.dot} /> Financial clarity for New Zealand businesses</p>
          <h1 id="hero-title">Your numbers.<br />A clearer<br /><em>next move.</em></h1>
          <p className={styles.heroDescription}>Understand a business&apos;s potential value and funding story. Give owners and advisers a clearer starting point for the next conversation.</p>
          <p className={styles.heroDetail}>{localUsabilitySandbox
            ? "Try account setup, statement review, financial analysis and scenario modeling with the fictional statement pack. This local test is separate from customer access."
            : "The current private pilot is an operator-run valuation service by arrangement. Customer registration, uploads and checkout are closed, and no secure record-intake channel is approved yet, so the pilot cannot accept financial statements. No documents are needed for a scope enquiry; please do not email statements, client information or credentials. Credit papers require a separate agreement."}</p>
          <div className={styles.actions}>{localUsabilitySandbox
            ? <Link className={styles.primary} href="/login?mode=register">Start a test account <Arrow /></Link>
            : pilotEnquiryHref
              ? <a className={styles.primary} href={pilotEnquiryHref}>Ask about the private pilot <Arrow /></a>
              : <a className={styles.primary} href="#reports">Explore report options <Arrow /></a>}
            <a className={styles.textLink} href="#sample">See a sample report format <span aria-hidden="true">↓</span></a>
          </div>
          <div className={styles.heroNotes}><span><Tick /> Your financial statements</span><span><Tick /> Sources you can trace</span><span><Tick /> Clear assumptions</span></div>
        </div>
        <ReportPreview />
      </section>
      <div className={styles.principles}><div className={styles.container}><p>Built for decisions that matter</p><span>Business owners</span><span>Accountants & advisers</span><span>Finance conversations</span></div></div>

      <section id="reports" className={`${styles.container} ${styles.section}`} aria-labelledby="reports-title">
        <div className={styles.sectionHeading}><div><p className={styles.eyebrow}>Two reports. One financial starting point.</p><h2 id="reports-title">What’s your next move?</h2></div><p>The same financial statements can support two different questions. Choose the report that fits the decision ahead.</p></div>
        <div className={styles.productGrid}>
          <article id="valuation" className={`${styles.product} ${styles.valuationProduct}`}>
            <div className={styles.productTop}><span className={styles.productNumber}>01 / UNDERSTAND VALUE</span><span className={styles.productIcon} aria-hidden="true">↗</span></div>
            <h3>Business valuation</h3><p className={styles.productLead}>What could my business be worth?</p>
            <p>Get an indicative range of business value, with the financial story and assumptions behind it. A useful starting point for a sale, succession plan or conversation with your adviser.</p>
            <ul><li><Tick /> Multi-year earnings and financial trends</li><li><Tick /> Cash-flow valuation and earnings-multiple cross-check</li><li><Tick /> Cash, debt and the bridge to equity value</li><li><Tick /> Sensitivity, key risks and a retained source trail</li></ul>
            <div className={styles.productBottom}><span>Best for <strong>planning your next chapter</strong></span><a href="#pricing">See proposed pricing <Arrow /></a></div>
          </article>
          <article id="credit-paper" className={`${styles.product} ${styles.creditProduct}`}>
            <div className={styles.productTop}><span className={styles.productNumber}>02 / EXPLAIN THE FUNDING CASE</span><span className={styles.productIcon} aria-hidden="true">≡</span></div>
            <h3>Credit paper</h3><p className={styles.productLead}>How do I explain my borrowing request?</p>
            <p>Turn financial information and proposed loan terms into a structured credit memo. Bring the business, repayment capacity and risks into one document for a lender or adviser to review. Credit-paper work is outside the current valuation pilot and requires separate agreement.</p>
            <ul><li><Tick /> Business background and borrowing purpose</li><li><Tick /> Financial performance and debt-service analysis</li><li><Tick /> Proposed security and downside scenarios</li><li><Tick /> Risks, conditions and information still needed</li></ul>
            <div className={styles.productBottom}><span>Best for <strong>preparing a lending discussion</strong></span><a href="#pricing">See proposed pricing <Arrow /></a></div>
          </article>
        </div>
        <p className={styles.sectionNote}>AccountIQ prepares each draft; the proposed service adds a human review and findings discussion. A valuation is not a sale-price guarantee, and a credit paper is not a lending approval.</p>
      </section>

      <section id="sources" className={styles.evidenceSection} aria-labelledby="sources-title">
        <div className={`${styles.container} ${styles.evidenceGrid}`}>
          <div className={styles.evidenceCopy}><p className={styles.eyebrow}>The evidence behind the answer</p><h2 id="sources-title">Real inputs.<br />A traceable story.</h2><p>A useful report should let you see how the conclusion was reached. AccountIQ connects your numbers with the business behind them, and makes the evidence visible.</p><a href="#how-it-works" className={styles.lightLink}>Follow the process <Arrow /></a></div>
          <div className={styles.sources}>
            {[
              ["01", "Your financial statements", "Financial records are not being accepted yet: no secure intake channel is approved for the pilot. If an engagement can proceed, the operator must confirm the secure channel and information-handling terms before requesting statements. Overlapping years and unfamiliar labels are then reviewed before they flow into a report.", "FINANCIAL FOUNDATION"],
              ["02", "Your business, in context", "Relevant information from your company website and public links is read and adapted into the business background. Your answers supply the private facts that a website cannot establish.", "COMPANY CONTEXT"],
              ["03", "Supporting public evidence", "Available public publications can add economic and sector context. The report identifies the sources used and their dates, and labels model conventions where independent market evidence is missing.", "RESEARCH & ASSUMPTIONS"],
            ].map(([number, title, text, tag]) => <div className={styles.sourceRow} key={number}><span className={styles.sourceNumber}>{number}</span><div><span className={styles.sourceTag}>{tag}</span><h3>{title}</h3><p>{text}</p></div></div>)}
            <p className={styles.evidenceNote}>Website claims are context, not independent verification. Comparable transactions and live market benchmarks are included only when actually available and identified in the report.</p>
          </div>
        </div>
      </section>

      <section id="how-it-works" className={`${styles.container} ${styles.section}`} aria-labelledby="process-title">
        <div className={styles.sectionHeading}><div><p className={styles.eyebrow}>From accounts to understanding</p><h2 id="process-title">Start with a scope discussion.<br />Build the bigger picture.</h2></div><p>The current private pilot is limited to scope discussions. No approved secure intake channel is available, so financial records cannot be accepted yet. The operator must confirm the channel, privacy, access, retention, backup and engagement terms before requesting any records.</p></div>
        <ol className={styles.steps}>
          {[
            ["Scope first; records remain closed", "A scope enquiry needs no documents. The pilot cannot accept financial records until an approved secure channel and the access, privacy, retention, backup and engagement terms are confirmed. Do not email statements, client information or credentials.", "No records are requested at this stage"],
            ["Check the financial picture", "If the scope and approved secure intake are in place, the operator reviews extracted figures, classifications, periods, signs and units against the statements. Unresolved items are raised before report generation.", "A source-checked starting point"],
            ["Add the business context", "For an approved engagement, the operator gathers website and public context, then asks you or your adviser about owner dependency, customer concentration and outlook.", "The story behind the numbers"],
            ["Review the report together", "For an approved engagement, a human reviewer checks the sources and assumptions before the report and practical summary are delivered through the agreed channel and discussed with you.", "A considered next step"],
          ].map(([title, text, caption], index) => <li key={title}><span className={styles.stepNumber}>0{index + 1}</span><h3>{title}</h3><p>{text}</p><small>{caption}</small></li>)}
        </ol>
      </section>

      <section id="sample" className={`${styles.container} ${styles.sample}`} aria-labelledby="sample-title">
        <div className={styles.sampleCover} aria-hidden="true"><span>ACCOUNTIQ</span><div><small>ILLUSTRATIVE REPORT</small><strong>Business<br />valuation</strong><p>Fictional Workshop Ltd</p><span className={styles.sampleRule} /><small>SYNTHETIC SAMPLE</small></div><span>FINANCIALS / EVIDENCE / ASSUMPTIONS</span></div>
        <div className={styles.sampleCopy}><p className={styles.eyebrow}>Look inside before you decide</p><h2 id="sample-title">See what sits<br />behind the number.</h2><p>Explore complete report formats produced by the application: financial history, valuation calculations, sensitivity analysis, credit screening, and the sources and assumptions supporting each result.</p><p className={styles.sampleDisclaimer}>Both examples use entirely fictional businesses and are for demonstration only. The valuation shows DCF and multiple cross-check ranges; the credit paper is screening-only and is not a lending recommendation. Both use New Zealand market context checked on 15 December 2026.</p><Link className={styles.textLink} href="/sample-guide">Read the sample reports guide <Arrow /></Link><a className={styles.primary} href="/pilot-synthetic-sample-2026-12-15-r1.pdf" target="_blank" rel="noreferrer">Open the sample valuation report <Arrow /></a><span className={styles.sampleMeta}>PDF · 41 pages · Fictional data · Opens in a new tab</span><a className={`${styles.textLink} ${styles.sampleCreditLink}`} href="/bank-credit-synthetic-sample-2026-12-15-r2.pdf" target="_blank" rel="noreferrer">Preview a fictional bank credit paper <Arrow /></a><span className={styles.sampleMeta}>PDF · 29 pages · Demonstration only · Not for reliance</span></div>
      </section>

      <section id="pricing" className={`${styles.container} ${styles.section}`} aria-labelledby="pricing-title">
        <div className={styles.pricingHeading}><p className={styles.eyebrow}>Proposed service pricing</p><h2 id="pricing-title">A clear report.<br />A considered investment.</h2><p>One-off fees for a report, human review and findings discussion. Prices exclude GST where applicable.</p></div>
        <div className={styles.pricingGrid}>
          <article className={styles.priceCard} aria-label="Valuation proposed pricing"><span className={styles.priceLabel}>BUSINESS VALUATION · FROM</span><div className={styles.price}><small>NZ$</small><strong>{formatPrice(valuationTiers[0].price)}</strong><span>excl. GST</span></div><p>Entry fee for an operating business under NZ$2m annual turnover.</p><ul><li><Tick /> One business, up to three financial years</li><li><Tick /> Indicative valuation and sensitivity</li><li><Tick /> Financial, business and source analysis</li><li><Tick /> Human review and one findings discussion</li><li><Tick /> Browser report and downloadable PDF</li></ul><a className={styles.outlineButton} href="#valuation">Explore the valuation report <Arrow /></a></article>
          <article className={`${styles.priceCard} ${styles.creditPrice}`} aria-label="Credit paper proposed pricing"><span className={styles.priceLabel}>CREDIT PAPER · PROVISIONAL FEE</span><div className={styles.price}><small>NZ$</small><strong>{formatPrice(creditPaperPrice)}</strong><span>excl. GST</span></div><p>For a standard business funding request with complete accounts.</p><ul><li><Tick /> One borrower, one proposed facility</li><li><Tick /> Up to three financial years analysed</li><li><Tick /> Repayment, security and risk assessment</li><li><Tick /> Human review and one findings discussion</li><li><Tick /> Browser report and downloadable PDF</li></ul><a className={styles.outlineButton} href="#credit-paper">Explore the credit paper <Arrow /></a></article>
        </div>
        <div className={styles.valuationFees} aria-label="Proposed valuation fee bands"><h3>Valuation fees by business size</h3><div className={styles.feeBands}>{valuationTiers.map((tier) => <div key={tier.label}><strong>{tier.label}</strong><span>{tier.turnover}</span><b>{tier.from ? "From " : ""}NZ${formatPrice(tier.price)}</b><small>Excluding GST{tier.from ? " · subject to scope" : ""}</small></div>)}</div></div>
        <div className={styles.pricingNote}><strong>Transparent about what’s included.</strong><p>These are proposed NZD service fees, not a live offer. They include a human check of inputs and assumptions plus one findings discussion. The reviewer, suitability, scope, final total including any applicable GST, and timing must be agreed before engagement. Human review is not an independent valuation opinion or professional sign-off. Online checkout is not open.</p><p>Complex groups, start-ups, disputes, formal sign-off, paid third-party data and loan arrangement require separate scoping. The credit-paper fee is a provisional commercial proposal. The <Link href="/pilot">valuation pilot</Link> follows these proposed valuation fees; credit-paper service availability depends on the agreed engagement.</p></div>
      </section>

      <section id="questions" className={`${styles.container} ${styles.faqSection}`} aria-labelledby="faq-title"><div><p className={styles.eyebrow}>Before you get started</p><h2 id="faq-title">Good questions.<br />Clear answers.</h2><p>Know what to provide, what to expect and where the report’s limits sit.</p></div><div className={styles.faqs}>{faqs.map(([question, answer]) => <details key={question}><summary>{question}<span aria-hidden="true">+</span></summary><p>{answer}</p></details>)}</div></section>
      <section className={`${styles.container} ${styles.closing}`} aria-labelledby="closing-title">
        <div>
          <p className={styles.eyebrow}>Make the next conversation a better one</p>
          <h2 id="closing-title">Start with a clearer<br />understanding.</h2>
          <p>
            {pilotEnquiryHref
              ? "Review the fictional sample or ask about the private pilot. No documents are needed for an initial scope discussion."
              : "Review the fictional sample. Private pilot enquiry details are not currently available on this site."}
          </p>
        </div>
        <div className={styles.closingActions}>
          <Link href="/login" className={styles.primary}>{localUsabilitySandbox ? "Test account sign in" : "Operator sign in"} <Arrow /></Link>
          <a href="#sample" className={styles.textLink}>Take a look at the sample <Arrow /></a>
          {pilotEnquiryHref ? <>
            <a href={pilotEnquiryHref} className={styles.textLink}>Ask about the private valuation pilot <Arrow /></a>
            <small>No secure record-intake channel is approved yet. Use this email draft for a scope discussion only; do not send financial statements, client information or account credentials.</small>
          </> : null}
          <small>{localUsabilitySandbox
            ? "This local test account and uploaded fictional statements are deleted when the sandbox stops."
            : "Customer registration and uploads are closed. Current access follows the agreed pilot arrangements."}</small>
        </div>
      </section>
    </main>
    <footer className={`${styles.container} ${styles.footer}`}><div><Link href="/" className={styles.footerBrand}>AccountIQ</Link><p>Financial clarity, grounded in evidence.</p></div><nav aria-label="Footer navigation"><a href="#reports">Reports</a><a href="#pricing">Proposed pricing</a><Link href="/guide">Owner and adviser guide</Link><Link href="/sample-guide">Sample report guide</Link><a href="#questions">Questions</a><Link href="/login">{localUsabilitySandbox ? "Test account sign in" : "Operator sign in"}</Link></nav><div className={styles.footerBottom}><span>© {new Date().getFullYear()} AccountIQ</span><span>Indicative analysis for informed conversations.</span></div></footer>
  </div>;
}
