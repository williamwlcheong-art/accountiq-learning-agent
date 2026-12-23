"use client";

import { useRef, useState } from "react";
import { MonthlyFundingOverview } from "@/components/monthly-funding-overview";
import {
  calculateMonthlyCash, cashFlowKeys, defaultTimingWeights,
  defaultFinancingSchedule, financingKeys, financingScheduleToWeights, financingWeightsToSchedule,
  type FinancingKey, type FinancingTimingSchedule, type FinancingTimingWeights,
  type AnnualCashFlow, type CashFlowKey, type MonthlyTimingSchedule,
  weightsToSchedule, type TimingWeights,
} from "@/lib/monthly-cash-timing";

type TimingProjection = AnnualCashFlow & { year: number; period_label?: string; cash_timing_month_labels?: string[] | null };
type TimingCase = { label: string; projections: TimingProjection[] };

const activityLabels: Record<CashFlowKey, string> = {
  cash_flow_from_operations: "Operating",
  cash_flow_from_investing: "Investing",
  cash_flow_from_financing: "Financing",
};

function money(value: number, currency: string) {
  const amount = Math.abs(value).toLocaleString("en-NZ", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const unit = currency === "NZD" ? "NZ$" : currency ? currency + " " : "";
  const formatted = unit + amount + (currency ? "" : " (currency not identified)");
  return value < 0 ? "−" + formatted : formatted;
}

function TimingEditor({ projection, currency, weights, setWeights, disabled, financing }: {
  projection: TimingProjection; currency: string; weights: TimingWeights;
  setWeights: React.Dispatch<React.SetStateAction<TimingWeights>>;
  disabled: boolean; financing?: FinancingTimingSchedule[number] | null;
}) {
  const calculation = calculateMonthlyCash(projection, weights, financing);
  const months = "months" in calculation ? calculation.months : null;
  const lowest = months?.reduce((a, b) => b.closing < a.closing ? b : a);
  const firstShortfall = months?.find((month) => month.closing < 0);
  const monthLabel = (month: number) => {
    const name = projection.cash_timing_month_labels?.[month - 1];
    return `Month ${month}${name ? ` · ${name}` : ""}`;
  };

  return <>
    <p>Allocate each annual net cash-flow activity across 12 months. Each activity must total 100%. Month 1 is the first month of the selected forecast year.</p>
    <p className="field-hint">Timing does not recalculate interest, borrowing or the balance sheet. Net operating and investing flows can conceal offsetting movements. Month-end balances can conceal within-month shortfalls.</p>
    <details>
      <summary>Edit monthly allocations</summary>
      <div className="report-table-wrap financial-table-scroll" role="region" aria-label="Monthly allocation inputs" tabIndex={0}>
        <table className="report-table">
          <thead><tr><th scope="col">Month</th>{cashFlowKeys.map((key) => <th key={key} scope="col">{activityLabels[key]} (%)</th>)}</tr></thead>
          <tbody>{weights.map((row, index) => <tr key={index}>
            <th scope="row">{monthLabel(index + 1)}</th>
            {cashFlowKeys.map((key) => <td key={key}>
              {key === "cash_flow_from_financing" && financing ? "By component" :
              <input type="number" min="0" max="100" step="0.01" disabled={disabled}
                aria-label={`Month ${index + 1} ${activityLabels[key].toLowerCase()} allocation (%)`}
                value={row[key]} onChange={(event) => {
                  const value = event.target.value;
                  if (value.length > 32) return;
                  setWeights((current) => current.map((item, i) => i === index ? { ...item, [key]: value } : item));
                }} />}
            </td>)}
          </tr>)}</tbody>
        </table>
      </div>
      <button type="button" className="button button-secondary" disabled={disabled} onClick={() => setWeights(defaultTimingWeights())}>Reset allocations</button>
    </details>
    {"error" in calculation ? <p className="alert alert-warning" role="status">{calculation.error}</p> : null}
    {months && lowest ? <>
      <dl className="timing-summary">
        <div><dt>Lowest month-end cash</dt><dd>{money(lowest.closing, currency)} · {monthLabel(lowest.month)}</dd></div>
        <div><dt>First month-end shortfall</dt><dd>{firstShortfall ? monthLabel(firstShortfall.month) : "None in this allocation"}</dd></div>
        <div><dt>Cash needed to avoid a month-end shortfall</dt><dd>{money(Math.max(0, -lowest.closing), currency)}</dd></div>
        <div><dt>Year-end cash</dt><dd>{money(projection.closing_cash, currency)}</dd></div>
      </dl>
      <p className="field-hint">Cash needed is the amount that would lift the lowest month-end balance to zero if available throughout this year. It excludes financing costs and within-month needs.</p>
      {firstShortfall ? <p className="alert alert-warning">Negative cash indicates an unfunded shortfall under these allocations. Review funding and payment timing.</p> : null}
      {("roundingAdjustment" in calculation && calculation.roundingAdjustment !== undefined && calculation.roundingAdjustment !== 0) ? <p className="field-hint">The final month includes an annual rounding adjustment of {money(calculation.roundingAdjustment, currency)}.</p> : null}
      <div className="report-table-wrap financial-table-scroll" role="region" aria-label="Monthly cash timing results" tabIndex={0}>
        <table className="report-table">
          <caption>Illustrative monthly cash movements</caption>
          <thead><tr><th scope="col">Month</th><th scope="col">Opening cash</th><th scope="col">Operating</th><th scope="col">Investing</th><th scope="col">Financing</th>
            {financing ? financingKeys.map((key) => <th scope="col" key={key}>{financingLabels[key]}</th>) : null}<th scope="col">Closing cash</th></tr></thead>
          <tbody>{months.map((month) => <tr key={month.month}>
            <th scope="row">{monthLabel(month.month)}</th><td>{money(month.opening, currency)}</td>
            <td>{money(month.operations, currency)}</td><td>{money(month.investing, currency)}</td>
            <td>{money(month.financing, currency)}</td>
            {month.financingComponents ? financingKeys.map((key) => <td key={key}>{money(month.financingComponents![key], currency)}</td>) : null}
            <td>{money(month.closing, currency)}</td>
          </tr>)}</tbody>
        </table>
      </div>
    </> : null}
  </>;
}

const financingLabels: Record<FinancingKey, string> = {
  new_borrowing: "New borrowing", owner_capital_contributions: "Owner capital",
  interest: "Interest", principal_repayment: "Principal", owner_distributions: "Distributions",
};

export function MonthlyCashTiming({ cases, currency, savedSchedule, savedFinancing, weights, onWeightsChange, onSave, onDiscard, dirty,
  financingWeights, onFinancingWeightsChange }: {
  cases: TimingCase[]; currency: string; savedSchedule: MonthlyTimingSchedule | null;
  savedFinancing: FinancingTimingSchedule | null;
  weights: TimingWeights[]; onWeightsChange: (weights: TimingWeights[]) => void; dirty: boolean;
  onSave: (schedule: MonthlyTimingSchedule | null, financing: FinancingTimingSchedule | null) => Promise<void>;
  onDiscard: () => void;
  financingWeights: FinancingTimingWeights[] | null;
  onFinancingWeightsChange: (weights: FinancingTimingWeights[] | null) => void;
}) {
  const [caseIndex, setCaseIndex] = useState(0);
  const [yearIndex, setYearIndex] = useState(0);
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState("");
  const previousFinancing = useRef<FinancingTimingWeights[] | null>(null);
  const selected = cases[caseIndex];
  const projection = selected?.projections[yearIndex];
  const entries = weights.map(weightsToSchedule);
  const valid = entries.every((entry) => entry !== null);
  const schedule = valid ? entries as MonthlyTimingSchedule : null;
  const financingEntries = financingWeights?.map(financingWeightsToSchedule) ?? null;
  const financingValid = !financingEntries || financingEntries.every((entry) => entry !== null);
  const financing = financingValid && financingEntries ? financingEntries as FinancingTimingSchedule : null;
  if (!projection) return null;
  async function save(remove = false) {
    if (!remove && (!schedule || !financingValid)) return;
    setSaving(true);
    setNotice("");
    try {
      await onSave(remove ? null : schedule, remove ? null : financing);
      setNotice(remove ? "Monthly timing removed from the scenario." : "Monthly timing saved. It is included in the Excel model and optional report appendix.");
    } catch (cause) {
      setNotice(cause instanceof Error ? cause.message : "Monthly timing could not be saved.");
    } finally {
      setSaving(false);
    }
  }
  return <details className="scenario-reading">
    <summary>Explore monthly cash timing</summary>
    {financingValid ? <MonthlyFundingOverview cases={cases} currency={currency} weights={weights} financing={financing} />
      : <p role="status" className="alert alert-warning">Complete the financing allocations to update the funding overview.</p>}
    <label>Forecast case
      <select value={caseIndex} onChange={(event) => setCaseIndex(Number(event.target.value))}>
        {cases.map((item, index) => <option key={item.label} value={index}>{item.label}</option>)}
      </select>
    </label>
    <label>Forecast year
      <select value={yearIndex} onChange={(event) => setYearIndex(Number(event.target.value))}>
        {selected.projections.map((item, index) => <option key={item.year} value={index}>{item.period_label || `Forecast year ${item.year}`}</option>)}
      </select>
    </label>
    <p className="field-hint">Allocation edits are saved as draft answers. Save monthly timing to apply all three years to the scenario. Reports include applied allocations only when the scenario appendix is selected.</p>
    <label><input type="checkbox" checked={financingWeights !== null} disabled={saving} onChange={(event) => {
      if (!event.target.checked) {
        previousFinancing.current = financingWeights;
        onFinancingWeightsChange(null);
      } else {
        onFinancingWeightsChange(previousFinancing.current
          ?? savedFinancing?.map(financingScheduleToWeights)
          ?? defaultFinancingSchedule().map(financingScheduleToWeights));
      }
    }} />
      Allocate financing by component
    </label>
    {financingWeights ? <details>
      <summary>Edit financing component allocations</summary>
      <p>Allocate borrowing, owner capital, interest, principal and distributions separately. Each column must total 100% for the selected year.</p>
      <div className="report-table-wrap financial-table-scroll" role="region" aria-label="Financing allocation inputs" tabIndex={0}>
        <table className="report-table">
          <thead><tr><th scope="col">Month</th>{financingKeys.map((key) => <th scope="col" key={key}>{financingLabels[key]} (%)</th>)}</tr></thead>
          <tbody>{financingWeights[yearIndex].map((row, month) => <tr key={month}>
            <th scope="row">Month {month + 1}</th>
            {financingKeys.map((key) => <td key={key}><input type="number" min="0" max="100" step="0.01"
              aria-label={`Month ${month + 1} ${financingLabels[key]} allocation (%)`} value={row[key]} disabled={saving}
              onChange={(event) => {
                const value = event.target.value;
                if (value.length > 32) return;
                onFinancingWeightsChange(financingWeights.map((year, index) => index !== yearIndex ? year :
                  year.map((item, i) => i === month ? { ...item, [key]: value } : item)));
              }} /></td>)}
          </tr>)}</tbody>
        </table>
      </div>
    </details> : <p className="field-hint">Net financing allocations can conceal borrowing and repayments in different months.</p>}
    {financingValid ? <TimingEditor projection={projection} currency={currency} weights={weights[yearIndex]} disabled={saving} financing={financing?.[yearIndex]}
      setWeights={(update) => {
        setNotice("");
        onWeightsChange(weights.map((entry, index) => index === yearIndex
          ? typeof update === "function" ? update(entry) : update : entry));
      }} /> : null}
    <div className="scenario-actions">
      <button type="button" className="button button-secondary" disabled={saving || !valid || !financingValid || (!dirty && !!savedSchedule)}
        onClick={() => void save()}>{saving ? "Saving…" : "Save monthly timing"}</button>
      {dirty && <button type="button" className="button button-secondary" disabled={saving}
        onClick={() => { previousFinancing.current = null; onDiscard(); setNotice("Unsaved allocation edits discarded."); }}>Discard allocation edits</button>}
      {savedSchedule && <button type="button" className="button button-secondary" disabled={saving}
        onClick={() => void save(true)}>Remove saved monthly timing</button>}
    </div>
    {(!valid || !financingValid) && <p className="alert alert-warning" role="status">Every year and activity must total 100% before saving.</p>}
    {notice && <p role="status">{notice}</p>}
  </details>;
}
