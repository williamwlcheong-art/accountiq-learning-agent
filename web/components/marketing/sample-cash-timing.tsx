"use client";

import { calculateMonthlyCash, sampleTimingWeights, type AnnualCashFlow } from "@/lib/monthly-cash-timing";
import { MonthlyFundingOverview } from "@/components/monthly-funding-overview";

type Projection = AnnualCashFlow & { year: number; period_label: string };
export type SampleTiming = "even" | "early";

function money(value: number, currency: string) {
  return `${value < 0 ? "−" : ""}${currency === "NZD" ? "NZ$" : currency + " "}${Math.abs(value).toLocaleString("en-NZ", { maximumFractionDigits: 2 })}`;
}

export function SampleCashTiming({ projections, cases, currency, year, setYear, timing, setTiming }: {
  projections: Projection[]; currency: string; year: number; setYear: (year: number) => void;
  cases: Array<{ label: string; projections: Projection[] }>;
  timing: SampleTiming; setTiming: (timing: SampleTiming) => void;
}) {
  const projection = projections[year];
  if (!projection) return null;
  const result = calculateMonthlyCash(projection, sampleTimingWeights(timing));
  const months = "months" in result ? result.months : null;
  const lowest = months?.reduce((a, b) => b.closing < a.closing ? b : a);
  const shortfall = months?.find((month) => month.closing < 0);

  return <section aria-labelledby="sample-cash-timing-title">
    <h3 id="sample-cash-timing-title">Explore monthly cash timing</h3>
    <p>Allocate the fictional annual net cash flows across months to see how timing can affect cash on hand. These allocations are illustrative and do not change the annual forecast, borrowing or interest.</p>
    <MonthlyFundingOverview cases={cases} currency={currency} illustrative
      weights={projections.map(() => sampleTimingWeights(timing))} />
    <div className="scenario-actions">
      <label>Forecast year
        <select value={year} onChange={(event) => setYear(Number(event.target.value))}>
          {projections.map((item, index) => <option key={item.year} value={index}>{item.period_label}</option>)}
        </select>
      </label>
      <label>Cash timing assumption
        <select value={timing} onChange={(event) => setTiming(event.target.value as "even" | "early")}>
          <option value="even">Even allocation</option>
          <option value="early">Invest in month 1, operating cash from month 4</option>
        </select>
      </label>
    </div>
    <p className="field-hint">The second example spreads net operating cash over months 4–12 and assigns net investing cash to month 1. Financing cash is spread evenly in both examples. Actual receipts and payments may differ. The workbook uses this timing assumption for all three years.</p>
    {"error" in result && <p role="status" className="alert alert-warning">{result.error}</p>}
    {months && lowest && <>
      <dl className="timing-summary" aria-live="polite">
        <div><dt>Lowest month-end cash</dt><dd>{money(lowest.closing, currency)} · Month {lowest.month}</dd></div>
        <div><dt>First month-end shortfall</dt><dd>{shortfall ? `Month ${shortfall.month}` : "None in this allocation"}</dd></div>
        <div><dt>Cash needed to avoid a month-end shortfall</dt><dd>{money(Math.max(0, -lowest.closing), currency)}</dd></div>
        <div><dt>Year-end cash</dt><dd>{money(projection.closing_cash, currency)}</dd></div>
      </dl>
      <p className="field-hint">Cash needed would lift the lowest month-end balance to zero if available throughout the year. It excludes financing costs and within-month needs.</p>
      {shortfall && <p className="alert alert-warning">This allocation shows an unfunded month-end shortfall. Review the timing and funding assumptions. The model does not arrange additional funding.</p>}
      {"roundingAdjustment" in result && result.roundingAdjustment !== 0 &&
        <p className="field-hint">Month 12 includes an annual rounding adjustment of {money(result.roundingAdjustment ?? 0, currency)}.</p>}
      <details>
        <summary>View monthly cash movements</summary>
        <div className="table-wrap" role="region" aria-label="Fictional monthly cash movements" tabIndex={0}>
          <table>
            <caption>Illustrative month-end cash · {currency}</caption>
            <thead><tr><th scope="col">Month</th><th scope="col">Opening</th><th scope="col">Operating</th><th scope="col">Investing</th><th scope="col">Financing</th><th scope="col">Closing</th></tr></thead>
            <tbody>{months.map((month) => <tr key={month.month}>
              <th scope="row">{month.month}</th><td>{money(month.opening, currency)}</td>
              <td>{money(month.operations, currency)}</td><td>{money(month.investing, currency)}</td>
              <td>{money(month.financing, currency)}</td><td>{money(month.closing, currency)}</td>
            </tr>)}</tbody>
          </table>
        </div>
      </details>
    </>}
  </section>;
}
