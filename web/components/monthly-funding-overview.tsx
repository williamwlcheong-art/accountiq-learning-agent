import { summarizeMonthlyCash, type TimingWeights, type FinancingTimingSchedule } from "@/lib/monthly-cash-timing";

type FundingCase = { label: string; projections: Parameters<typeof summarizeMonthlyCash>[0] };

function money(value: number, currency: string) {
  const amount = Math.abs(value).toLocaleString("en-NZ", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const unit = currency === "NZD" ? "NZ$" : currency ? `${currency} ` : "";
  const formatted = `${unit}${amount}${currency ? "" : " (currency not identified)"}`;
  return value < 0 ? `−${formatted}` : formatted;
}

export function MonthlyFundingOverview({ cases, currency, weights, illustrative = false, financing }: {
  cases: FundingCase[]; currency: string; weights: TimingWeights[]; illustrative?: boolean; financing?: FinancingTimingSchedule | null;
}) {
  return <>
    <h4>Three-year funding overview</h4>
    <p>Compare the lowest month-end cash across each case. The same monthly allocations apply to both cases. {illustrative
      ? "These fictional allocations apply to all three years." : "This overview uses the allocations currently shown, including unsaved edits."}</p>
    <div className="report-table-wrap financial-table-scroll" role="region" aria-label="Three-year funding overview" tabIndex={0}>
      <table className="report-table">
        <thead><tr><th scope="col">Case</th><th scope="col">Lowest month-end cash</th><th scope="col">First shortfall</th><th scope="col">Cash needed</th></tr></thead>
        <tbody>{cases.map((item) => {
          const summary = summarizeMonthlyCash(item.projections, weights, financing);
          const period = (point: { period: string; month: number; monthLabel: string | null }) =>
            `${point.period} · ${point.monthLabel || `Month ${point.month}`}`;
          return <tr key={item.label}>
            <th scope="row">{item.label}</th>
            <td>{summary ? `${money(summary.lowest.cash, currency)} · ${period(summary.lowest)}` : "Unavailable"}</td>
            <td>{summary ? summary.first ? period(summary.first) : "None in this allocation" : "Check allocations and annual cash"}</td>
            <td>{summary ? money(summary.cashNeeded, currency) : "Unavailable"}</td>
          </tr>;
        })}</tbody>
      </table>
    </div>
    <p className="field-hint">Cash needed is the amount required throughout the forecast to bring the lowest month-end balance to zero. Financing costs and within-month needs are excluded.</p>
  </>;
}
