"use client";

import { useState } from "react";
import { compareScenarioCash } from "@/lib/scenario-cash-comparison";

type ReadingProjection = {
  year: number;
  period_label?: string;
  closing_cash: number;
  opening_cash?: number;
  closing_interest_bearing_debt: number;
  cash_flow_from_operations: number;
  cash_flow_from_investing: number;
  cash_flow_from_financing: number;
  net_cash_movement: number;
  net_profit_after_tax?: number;
  depreciation_amortisation?: number;
  interest_expense?: number;
  change_in_operating_working_capital?: number;
  modelled_debt_service?: number;
  cash_available_to_debt_service_coverage?: number | null;
};

export type ScenarioReadingCase = {
  label: string;
  projections: ReadingProjection[];
  alerts: Array<{ year: number; key: string; message: string }>;
  balanceSheet: { available: boolean; projections: Array<{ status: string }> };
};

function periodLabel(row: ReadingProjection) {
  return row.period_label?.trim() || `Forecast year ${row.year}`;
}

function money(value: number, currency: string, decimals = 0) {
  const amount = Math.abs(value).toLocaleString("en-NZ", { maximumFractionDigits: decimals });
  if (!currency) return `${value < 0 ? "−" : ""}${amount} (currency not identified)`;
  const formatted = currency === "NZD" ? `NZ$${amount}` : `${currency} ${amount}`;
  return value < 0 ? `(${formatted})` : formatted;
}

function CashTrend({ cases, currency }: { cases: ScenarioReadingCase[]; currency: string }) {
  const values = cases.flatMap((item) => item.projections.map((row) => row.closing_cash));
  if (!values.length || values.some((value) => !Number.isFinite(value))) return null;
  const scale = Math.max(...values.map(Math.abs)) || 1;
  const low = Math.min(0, ...values.map((value) => value / scale));
  const high = Math.max(0, ...values.map((value) => value / scale));
  const range = high - low || 1;
  const zero = -low / range * 100;
  return <section className="cash-trend" aria-label="Year-end cash trend">
    <h4>Year-end cash trend</h4>
    <p>All bars share the same scale. The vertical line marks zero cash. Negative amounts show a funding gap before additional finance.</p>
    {cases.map((item, caseIndex) => <div className="cash-trend-case" key={item.label}>
      <strong>{item.label}</strong>
      <ul>{item.projections.map((row) => {
        const end = (row.closing_cash / scale - low) / range * 100;
        return <li key={row.year}>
          <span>{periodLabel(row)}</span>
          <span className="cash-trend-track" aria-hidden="true">
            <span className="cash-trend-zero" style={{ left: `${zero}%` }} />
            <span className={`cash-trend-bar ${row.closing_cash < 0 ? "cash-trend-negative" : ""} cash-trend-case-${caseIndex % 2}`}
              style={{ left: `${Math.min(zero, end)}%`, width: `${Math.abs(end - zero)}%` }} />
          </span>
          <strong>{money(row.closing_cash, currency, 2)}</strong>
        </li>;
      })}</ul>
    </div>)}
    <p className="field-hint">Year-end balances can conceal shortfalls during the year. Review monthly timing where available.</p>
  </section>;
}

function profitCashBridge(row: ReadingProjection) {
  const profit = row.net_profit_after_tax;
  const depreciation = row.depreciation_amortisation;
  const interest = row.interest_expense;
  const workingCapital = row.change_in_operating_working_capital;
  if (profit === undefined || depreciation === undefined || interest === undefined || workingCapital === undefined
    || ![profit, depreciation, interest, workingCapital, row.cash_flow_from_operations].every(Number.isFinite)) return null;
  const calculated = profit + depreciation + interest - workingCapital;
  const difference = Math.round((row.cash_flow_from_operations - calculated) * 100) / 100;
  return { profit, depreciation, interest, workingCapital, difference };
}

function CashDifferenceReading({ base, downside, currency }: {
  base: ReadingProjection[]; downside: ReadingProjection[]; currency: string;
}) {
  const [year, setYear] = useState<number | null>(null);
  const differences = compareScenarioCash(base, downside);
  if (!differences) return <p className="field-hint">The cash comparison is unavailable until matching periods and cash roll-forwards can be checked.</p>;
  const selected = differences.find((row) => row.year === year) ?? differences[0];
  return <section className="scenario-reading-case" aria-label="Cash difference between cases">
    <h4>Why closing cash differs</h4>
    <p>Each amount is the downside case less the base case for the selected period. Positive amounts increase downside cash relative to base. Negative amounts reduce it.</p>
    <label>Cash comparison period
      <select value={selected.year} onChange={(event) => setYear(Number(event.target.value))}>
        {differences.map((row) => <option key={row.year} value={row.year}>{row.label}</option>)}
      </select>
    </label>
    <dl>
      <div><dt>Opening cash difference</dt><dd>{money(selected.opening, currency, 2)}</dd></div>
      <div><dt>Operating cash-flow difference</dt><dd>{money(selected.operations, currency, 2)}</dd></div>
      <div><dt>Investing cash-flow difference</dt><dd>{money(selected.investing, currency, 2)}</dd></div>
      <div><dt>Financing cash-flow difference</dt><dd>{money(selected.financing, currency, 2)}</dd></div>
      {selected.rounding !== 0 && <div><dt>Displayed rounding difference</dt><dd>{money(selected.rounding, currency, 2)}</dd></div>}
      <div><dt>Closing cash difference</dt><dd>{money(selected.closing, currency, 2)}</dd></div>
    </dl>
    <p className="field-hint">Opening cash includes differences carried forward from earlier years. These are changes by cash-flow category under the entered assumptions.</p>
  </section>;
}

export function ScenarioReading({ cases, currency, cashComparison }: { cases: ScenarioReadingCase[]; currency: string;
  cashComparison?: { base: ReadingProjection[]; downside: ReadingProjection[] } }) {
  const [bridgeYears, setBridgeYears] = useState<Record<string, number>>({});
  const available = cases.filter((item) => item.projections.length > 0);
  if (!available.length) return null;
  const base = cashComparison?.base ?? available.find((item) => item.label === "Base case")?.projections;
  const downside = cashComparison?.downside ?? available.find((item) => item.label === "Downside sensitivity")?.projections;

  return <section className="scenario-reading" aria-label="Forecast in plain language">
    <h3>What the forecast shows</h3>
    <p>These are results under the entered assumptions. Debt-service checks cover only modelled payments. Review the detailed schedules and source figures before relying on them.</p>
    <CashTrend cases={available} currency={currency} />
    {base && downside && <CashDifferenceReading base={base} downside={downside} currency={currency} />}
    <div className="scenario-reading-grid">
      {available.map((item) => {
        const last = item.projections[item.projections.length - 1];
        const bridgeRow = item.projections.find((row) => row.year === bridgeYears[item.label]) ?? last;
        const bridge = profitCashBridge(bridgeRow);
        const firstFlag = (key: string) => {
          const flagged = new Set(item.alerts.filter((alert) => alert.key === key).map((alert) => alert.year));
          const first = item.projections.find((row) => flagged.has(row.year));
          return first ? periodLabel(first) : "No shortfall flagged";
        };
        const debtCoveragePeriods = item.projections.filter((row) =>
          typeof row.cash_available_to_debt_service_coverage === "number"
          && Number.isFinite(row.cash_available_to_debt_service_coverage));
        const noModelledDebtService = item.projections.every((row) =>
          row.modelled_debt_service === 0);
        const debtShortfall = item.alerts.some((alert) => alert.key === "debt_service_shortfall");
        const debtReview = debtShortfall ? firstFlag("debt_service_shortfall")
          : noModelledDebtService ? "No debt service modelled — coverage unavailable"
            : !debtCoveragePeriods.length ? "Coverage unavailable — check modelled payments"
              : debtCoveragePeriods.length < item.projections.length
                ? "No shortfall flagged in periods with modelled payments"
                : "No shortfall flagged";
        const balanceReview = !item.balanceSheet.available || !item.balanceSheet.projections.length
          ? "Unavailable — review opening balances and assumptions"
          : item.balanceSheet.projections.every((row) => row.status === "balanced")
            ? "Balanced within the model"
            : item.balanceSheet.projections.every((row) => ["balanced", "within_review_tolerance"].includes(row.status))
              ? "Difference within review tolerance — check the schedules"
              : "Review needed — check the balance-sheet schedules";
        const hasUnfundedCash = item.alerts.some((alert) => alert.key === "negative_closing_cash");
        const checks: string[] = [];
        if (hasUnfundedCash) checks.push("Review when cash runs short and whether funding is available. The model does not arrange finance or include its cost.");
        if (item.alerts.some((alert) => alert.key === "negative_equity")) {
          checks.push(`Indicative equity is first flagged below zero in ${firstFlag("negative_equity")}. Review losses, distributions and capital support with an adviser. This does not determine legal solvency.`);
        }
        if (debtShortfall) checks.push("Compare cash available for debt service with the interest and principal due in the flagged periods. Check the lender’s payment schedule.");
        if (item.alerts.some((alert) => alert.key === "principal_repayment_capped")) {
          checks.push("The model capped a principal repayment at opening debt. Check repayment dates and whether new borrowing can be repaid in a later period.");
        }
        if (!item.balanceSheet.available || !item.balanceSheet.projections.length) {
          checks.push("Check the opening balance sheet, working-capital assumptions and funding before relying on the balance-sheet projections.");
        } else if (item.balanceSheet.projections.some((row) => row.status !== "balanced")) {
          checks.push("Review the balance-check differences and opening balances in the detailed schedules.");
        }
        if (noModelledDebtService || debtReview.startsWith("Coverage unavailable")) {
          checks.push("Confirm interest and principal payments against the debt schedule before interpreting coverage.");
        }
        const peakShortfall = item.projections.reduce<ReadingProjection | null>(
          (peak, row) => row.closing_cash < 0 && (!peak || row.closing_cash < peak.closing_cash) ? row : peak,
          null,
        );
        return <div key={item.label} className="scenario-reading-case">
          <h4>{item.label}</h4>
          <dl>
            <div><dt>Final forecast period</dt><dd>{periodLabel(last)}</dd></div>
            <div><dt>{hasUnfundedCash ? "Closing cash position before additional funding" : "Closing cash"}</dt><dd>{money(last.closing_cash, currency)}</dd></div>
            <div><dt>Closing interest-bearing debt</dt><dd>{money(last.closing_interest_bearing_debt, currency)}</dd></div>
            <div><dt>First cash shortfall</dt><dd>{firstFlag("negative_closing_cash")}</dd></div>
            {peakShortfall && <div><dt>Largest year-end cash shortfall</dt>
              <dd>{money(Math.abs(peakShortfall.closing_cash), currency, 2)} · {periodLabel(peakShortfall)}</dd></div>}
            <div><dt>First debt-service shortfall</dt><dd>{debtReview}</dd></div>
            <div><dt>Balance-sheet check</dt><dd>{balanceReview}</dd></div>
          </dl>
          {noModelledDebtService && <p>Check the interest and principal assumptions against the debt schedule. A zero payment assumption does not establish that the business has no debt.</p>}
          <details>
            <summary>Explain the final period’s cash movement</summary>
            <p>Positive amounts add cash and negative amounts use cash. These figures cover the final forecast period only.</p>
            <dl>
              <div><dt>Operating activities</dt><dd>{money(last.cash_flow_from_operations, currency, 2)}</dd></div>
              <div><dt>Investing activities</dt><dd>{money(last.cash_flow_from_investing, currency, 2)}</dd></div>
              <div><dt>Financing activities</dt><dd>{money(last.cash_flow_from_financing, currency, 2)}</dd></div>
              <div><dt>Net cash movement</dt><dd>{money(last.net_cash_movement, currency, 2)}</dd></div>
            </dl>
          </details>
          {item.projections.some((row) => profitCashBridge(row) !== null) && <details>
            <summary>Why profit and operating cash differ</summary>
            <label>Profit and cash period
              <select value={bridgeRow.year} onChange={(event) => setBridgeYears((current) => ({ ...current, [item.label]: Number(event.target.value) }))}>
                {item.projections.map((row) => <option key={row.year} value={row.year}>{periodLabel(row)}</option>)}
              </select>
            </label>
            {bridge ? <><p>For {periodLabel(bridgeRow)}, the model adds back non-cash depreciation and interest classified in financing, then deducts increases in operating working capital. A decrease in working capital releases cash.</p>
            <dl>
              <div><dt>Indicative profit after tax</dt><dd>{money(bridge.profit, currency, 2)}</dd></div>
              <div><dt>Add depreciation and amortisation</dt><dd>{money(bridge.depreciation, currency, 2)}</dd></div>
              <div><dt>Add interest classified in financing</dt><dd>{money(bridge.interest, currency, 2)}</dd></div>
              <div><dt>Cash effect of working-capital change</dt><dd>{money(-bridge.workingCapital, currency, 2)}</dd></div>
              {bridge.difference !== 0 && <div><dt>{Math.abs(bridge.difference) <= 0.03 ? "Rounding difference" : "Unreconciled difference"}</dt><dd>{money(bridge.difference, currency, 2)}</dd></div>}
              <div><dt>Net cash from operating activities</dt><dd>{money(bridgeRow.cash_flow_from_operations, currency, 2)}</dd></div>
            </dl></> : <p>Details for this period are unavailable. Review the detailed forecast schedules.</p>}
          </details>}
          {peakShortfall && <p>This is the largest shortfall at a forecast year end. Intra-year funding needs and the cost of extra finance are outside this estimate.</p>}
          {checks.length > 0 && <div className="scenario-reading-checks">
            <h5>What to check next</h5>
            <ul>{checks.map((check) => <li key={check}>{check}</li>)}</ul>
          </div>}
        </div>;
      })}
    </div>
  </section>;
}
