"use client";

import { useRef, useState } from "react";
import sampleReport from "@/lib/sample-report.json";
import styles from "./marketing.module.css";

const valuationSample = sampleReport.valuation;
const compactNZD = (amount: number) => `NZ$${Math.round(amount / 1000).toLocaleString("en-NZ")}k`;
const compactMillions = (amount: number) => `NZ$${(amount / 1_000_000).toFixed(2)}m`;

export function ReportPreview() {
  const [active, setActive] = useState(0);
  const tabs = useRef<Array<HTMLButtonElement | null>>([]);
  return <figure className={styles.preview} aria-label="Illustrative report preview">
    <div className={styles.previewTabs} role="tablist" aria-label="Preview a report" onKeyDown={(event) => {
      let next = active;
      if (event.key === "ArrowRight" || event.key === "ArrowLeft") next = 1 - active;
      else if (event.key === "Home") next = 0;
      else if (event.key === "End") next = 1;
      else return;
      event.preventDefault(); setActive(next); tabs.current[next]?.focus();
    }}>
      {["Valuation", "Credit paper"].map((label, index) => <button key={label} ref={(element) => { tabs.current[index] = element; }} role="tab" id={`preview-tab-${index}`} aria-controls={`preview-panel-${index}`} aria-selected={active === index} tabIndex={active === index ? 0 : -1} onClick={() => setActive(index)}>{label}</button>)}
    </div>
    {[0, 1].map((index) => <div key={index} hidden={active !== index} className={styles.paper} role="tabpanel" id={`preview-panel-${index}`} aria-labelledby={`preview-tab-${index}`} tabIndex={0}>
      <div className={styles.paperTop}><span>ACCOUNTIQ / REPORT OVERVIEW</span><span className={styles.paperStamp}>Illustrative</span></div>
      <div className={styles.paperHeading}><span className={styles.miniLabel}>Fictional Workshop Ltd</span><h2>{index === 0 ? "A clearer picture of value." : "A clearer lending story."}</h2></div>
      {index === 0 ? <>
        <div className={styles.range}><span>Indicative equity range · DCF scenario</span><strong>{compactNZD(valuationSample.equityValueAfterMarketability.low)} <i aria-hidden="true">—</i> {compactNZD(valuationSample.equityValueAfterMarketability.high)}</strong><small>NZD · fictional sample, rounded</small></div>
        <div className={styles.chart} aria-label={`Illustrative revenue: ${valuationSample.financialHistory.map((row) => `${row.period} NZ$${row.revenue.toLocaleString("en-NZ")}`).join(", ")}`}>
          {valuationSample.financialHistory.map((row) => <div key={row.period}><span>{compactMillions(row.revenue)}</span><div className={styles.barTrack}><i style={{ height: `${(row.revenue / valuationSample.financialHistory[2].revenue) * 100}%` }} /></div><small>{row.period}</small></div>)}
        </div>
        <div className={styles.paperFoot}><span><b>01</b> Financial history</span><span><b>02</b> Assumptions & sensitivity</span></div>
      </> : <>
        <div className={styles.creditIntro}><span>From financial accounts to a structured</span><strong>Credit assessment</strong><small>A first draft for your adviser or lender</small></div>
        <ol className={styles.creditOutline}>
          <li><b>01</b><div>Business & borrowing purpose<small>Client background and facility request</small></div></li>
          <li><b>02</b><div>Repayment capacity<small>Earnings, debt service and downside scenarios</small></div></li>
          <li><b>03</b><div>Security & conditions<small>Risks, evidence gaps and next steps</small></div></li>
        </ol>
      </>}
      <div className={styles.sourceBadge}><span aria-hidden="true">↳</span> Financial inputs + supporting sources + explicit assumptions</div>
    </div>)}
    <figcaption>Illustrative layout, not a client result. The valuation sample uses model assumptions; its multiples cross-check gives a different range.</figcaption>
  </figure>;
}
