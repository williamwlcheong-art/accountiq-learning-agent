"use client";

import { useState } from "react";

import { apiFetch, postDownload, postJson } from "@/lib/api-client";
import { ScenarioReading } from "@/components/scenario-reading";
import { SampleCashTiming, type SampleTiming } from "@/components/marketing/sample-cash-timing";
import { SampleReserveStress } from "@/components/marketing/sample-reserve-stress";
import type { AnnualCashFlow } from "@/lib/monthly-cash-timing";

type CashFlowProjection = AnnualCashFlow & {
  year: number;
  period_label: string;
  revenue: number;
  ebitda: number;
  change_in_operating_working_capital?: number;
  cash_flow_from_operations: number;
  cash_flow_from_investing: number;
  cash_flow_from_financing: number;
  net_cash_movement: number;
  cash_available_for_debt_service: number;
  modelled_debt_service: number;
  cash_available_to_debt_service_coverage: number | null;
  closing_cash: number;
  opening_interest_bearing_debt: number;
  interest: number;
  principal_repayment: number;
  net_debt: number | null;
  closing_interest_bearing_debt: number;
  closing_gross_debt_to_ebitda: number | null;
  closing_net_debt_to_ebitda: number | null;
  ebit_to_modelled_interest_cover: number | null;
};

type BalanceSheetProjection = {
  year: number;
  period_label: string;
  total_assets: number;
  total_liabilities: number;
  closing_equity: number;
  total_liabilities_and_equity: number;
  balance_check: number;
  status: string;
};

type IncomeProjection = {
  year: number;
  period_label: string;
  revenue: number;
  ebitda: number;
  depreciation_amortisation: number;
  ebit: number;
  interest_expense: number;
  profit_before_tax: number;
  estimated_cash_tax: number;
  net_profit_after_tax: number;
};

type ScenarioView = {
  income_statement?: IncomeProjection[];
  cash_flow: CashFlowProjection[];
  balance_sheet: {
    available: boolean;
    status: string;
    projections: BalanceSheetProjection[];
  };
  alerts: Array<{ year: number; key: string; message: string }>;
};

type SampleScenarioResponse = {
  fictional: boolean;
  currency: string;
  source_period: string;
  balance_sheet_period: string;
  opening_figures: Record<string, number>;
  base_assumptions: Record<string, number>;
  downside_changes: Record<string, number>;
  model_limitations: string[];
  exploration: {
    selected: SampleChoices;
    options: Record<keyof SampleChoices, Array<{ value: string; label: string }>>;
  };
  scenarios: {
    base: ScenarioView;
    downside: ScenarioView;
  };
};

type SampleChoices = { growth: string; margin: string; investment: string };

const choiceLabels: Record<keyof SampleChoices, string> = {
  growth: "Revenue growth",
  margin: "EBITDA margin",
  investment: "Capital expenditure",
};

const openingLabels: Record<string, string> = {
  revenue: "Annual revenue",
  ebitda: "Annual EBITDA",
  cash: "Cash and bank",
  debt: "Interest-bearing debt",
  operating_working_capital: "Net operating working capital",
  total_assets: "Total assets",
  total_liabilities: "Total liabilities",
  equity: "Shareholders’ equity",
};

const assumptionLabels: Record<string, string> = {
  revenue_growth_pct: "Annual revenue growth",
  ebitda_margin_pct: "EBITDA margin",
  depreciation_pct: "Depreciation and amortisation / revenue",
  cash_tax_rate_pct: "Cash tax rate",
  capex_pct: "Capital expenditure / revenue",
  operating_working_capital_pct: "Net operating working capital / revenue",
  operating_current_assets_pct: "Operating current assets / revenue",
  operating_current_liabilities_pct: "Operating current liabilities / revenue",
  interest_rate_pct: "Interest rate",
  annual_principal_repayment: "Annual principal repayment",
  annual_owner_distributions: "Owner distributions",
};

function formatNZD(value: number) {
  const amount = Math.round(Math.abs(value)).toLocaleString("en-NZ");
  return value < 0 ? `(NZ$${amount})` : `NZ$${amount}`;
}

function formatBalanceDifference(value: number) {
  const amount = Math.abs(value).toLocaleString("en-NZ", { maximumFractionDigits: 2 });
  return value < 0 ? `(NZ$${amount})` : `NZ$${amount}`;
}

function formatPercent(value: number) {
  return `${value.toLocaleString("en-NZ", { maximumFractionDigits: 2 })}%`;
}

function formatAssumption(key: string, value: number) {
  return key.endsWith("_pct") ? formatPercent(value) : formatNZD(value);
}

function formatRatio(value: number | null) {
  return value == null ? "Not calculated" : `${value.toFixed(2)}x`;
}

export function SampleScenario() {
  const [sample, setSample] = useState<SampleScenarioResponse | null>(null);
  const [baseline, setBaseline] = useState<SampleScenarioResponse | null>(null);
  const [choices, setChoices] = useState<SampleChoices | null>(null);
  const [selected, setSelected] = useState<"base" | "downside">("base");
  const [timing, setTiming] = useState<SampleTiming>("even");
  const [timingYear, setTimingYear] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [downloading, setDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState("");

  async function loadSample() {
    setLoading(true);
    setError("");
    try {
      const result = await apiFetch<SampleScenarioResponse>("/public/sample-scenario");
      setSample(result);
      setBaseline(result);
      setChoices(result.exploration.selected);
    } catch {
      setError(
        "The interactive model is temporarily unavailable. Please try again later. The fictional sample reports above remain available.",
      );
    } finally {
      setLoading(false);
    }
  }

  async function updateSample() {
    if (!choices) return;
    setLoading(true);
    setError("");
    try {
      setSample(await postJson<SampleScenarioResponse>("/public/sample-scenario/explore", choices));
    } catch {
      setError("The fictional scenario could not be updated. Your previous results are still shown. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  function resetSample() {
    if (!baseline) return;
    setSample(baseline);
    setChoices(baseline.exploration.selected);
    setSelected("base");
    setTiming("even");
    setTimingYear(0);
    setError("");
    setDownloadError("");
  }

  async function downloadWorkbook() {
    if (!sample) return;
    setDownloading(true);
    setDownloadError("");
    try {
      const file = await postDownload("/public/sample-scenario/workbook", { ...sample.exploration.selected, timing });
      const url = URL.createObjectURL(file);
      const link = document.createElement("a");
      link.href = url;
      link.download = "accountiq-fictional-scenario.xlsx";
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch {
      setDownloadError("The fictional workbook could not be downloaded. Please try again.");
    } finally {
      setDownloading(false);
    }
  }

  const scenario = sample?.scenarios[selected];
  const income = scenario?.income_statement ?? [];
  const scenarioLabel = selected === "base" ? "Base case" : "Downside sensitivity";

  return (
    <section className="panel" aria-labelledby="sample-scenario-title" aria-busy={loading}>
      <p className="eyebrow">Fictional model walkthrough · No account or upload required</p>
      <h2 id="sample-scenario-title">Try a three-year cash-flow and balance-sheet scenario</h2>
      <p>
        Compare a base case with a predefined downside sensitivity using the same calculation
        engine used in the owner workflow. This example uses fictional figures from the year
        ended 31 March 2026 and its matching balance sheet.
      </p>

      {!sample && (
        <button className="button button-primary" type="button" onClick={loadSample} disabled={loading}>
          {loading ? "Loading the sample model…" : "Load the fictional model"}
        </button>
      )}

      {loading && <p role="status">Loading the fictional cash-flow and balance-sheet schedules.</p>}
      {error && !sample && (
        <div className="alert alert-warning" role="alert">
          <p>{error}</p>
          <button className="button button-secondary" type="button" onClick={loadSample} disabled={loading}>
            Try again
          </button>
        </div>
      )}

      {sample && scenario && (
        <div className="sample-scenario-results">
          <p className="alert alert-info">
            <strong>Fictional sample only.</strong> Choose from preset assumptions. No business records
            are collected. These scenarios are illustrative, not a probability-weighted forecast, valuation,
            covenant test or lending recommendation.
          </p>

          {choices && (
            <form className="sample-scenario-explorer" onSubmit={(event) => { event.preventDefault(); void updateSample(); }}>
              <fieldset disabled={loading}>
                <legend>Explore fictional assumptions</legend>
                <p>Choose how the fictional business grows and invests. The published PDF samples remain unchanged.</p>
                <div className="form-grid">
                  {(Object.keys(choiceLabels) as Array<keyof SampleChoices>).map((key) => (
                    <label key={key} htmlFor={`sample-choice-${key}`}>
                      {choiceLabels[key]}
                      <select id={`sample-choice-${key}`} value={choices[key]}
                        onChange={(event) => setChoices({ ...choices, [key]: event.target.value })}>
                        {sample.exploration.options[key].map((option) => (
                          <option key={option.value} value={option.value}>{option.label}</option>
                        ))}
                      </select>
                    </label>
                  ))}
                </div>
                <div className="alert-actions">
                  <button className="button button-primary" type="submit">Update fictional scenario</button>
                  <button className="button button-secondary" type="button" onClick={resetSample}>Reset to published example</button>
                </div>
              </fieldset>
              {error && <p className="alert alert-warning" role="alert">{error}</p>}
              <p className="field-hint" role="status">
                Applied base assumptions · Growth {formatPercent(sample.base_assumptions.revenue_growth_pct)} · EBITDA margin{" "}
                {formatPercent(sample.base_assumptions.ebitda_margin_pct)} · Capital expenditure {formatPercent(sample.base_assumptions.capex_pct)}.
                {Object.keys(choiceLabels).some((key) => choices[key as keyof SampleChoices] !== sample.exploration.selected[key as keyof SampleChoices])
                  ? " Update to apply your selections." : ""}
              </p>
            </form>
          )}

          <dl className="sample-scenario-periods">
            <div><dt>Income statement period</dt><dd>{sample.source_period}</dd></div>
            <div><dt>Opening balance sheet</dt><dd>{sample.balance_sheet_period}</dd></div>
          </dl>

          <div className="alert-actions">
            <button className="button button-secondary" type="button" onClick={() => void downloadWorkbook()}
              disabled={loading || downloading || !choices || (Object.keys(choiceLabels) as Array<keyof SampleChoices>)
                .some((key) => choices[key] !== sample.exploration.selected[key])}>
              {downloading ? "Preparing workbook…" : "Download fictional Excel model"}
            </button>
          </div>
          <p className="field-hint">The workbook contains the applied assumptions, both base and downside cases, and the selected monthly timing for all three years. In Excel, change the case on the Inputs sheet to update the Forecast and Monthly cash timing sheets.</p>
          {downloadError && <p role="alert" className="alert alert-warning">{downloadError}</p>}

          <div role="group" aria-label="Select sample scenario" className="sample-scenario-switcher">
            <button
              className={selected === "base" ? "button button-primary" : "button button-secondary"}
              type="button"
              aria-pressed={selected === "base"}
              onClick={() => setSelected("base")}
            >
              Base case
            </button>
            <button
              className={selected === "downside" ? "button button-primary" : "button button-secondary"}
              type="button"
              aria-pressed={selected === "downside"}
              onClick={() => setSelected("downside")}
            >
              Downside sensitivity
            </button>
          </div>
          <p aria-live="polite"><strong>Showing: {scenarioLabel}.</strong></p>
          {selected === "downside" && (
            <p>
              Revenue growth is reduced by {Math.abs(sample.downside_changes.revenue_growth_percentage_points)}
              {" "}percentage points, EBITDA margin by {Math.abs(sample.downside_changes.ebitda_margin_percentage_points)}
              {" "}points, and the interest rate is increased by {sample.downside_changes.interest_rate_percentage_points}
              {" "}points. Other assumptions stay fixed.
            </p>
          )}

          <ScenarioReading currency={sample.currency} cashComparison={{
            base: sample.scenarios.base.cash_flow, downside: sample.scenarios.downside.cash_flow,
          }} cases={[{
            label: scenarioLabel, projections: scenario.cash_flow.map((cash) => {
              const income = scenario.income_statement?.find((row) => row.year === cash.year && row.period_label === cash.period_label);
              return { ...cash, net_profit_after_tax: income?.net_profit_after_tax,
                depreciation_amortisation: income?.depreciation_amortisation, interest_expense: income?.interest_expense };
            }), alerts: scenario.alerts, balanceSheet: scenario.balance_sheet,
          }]} />
          <SampleCashTiming projections={scenario.cash_flow} currency={sample.currency} cases={[
            { label: "Base case", projections: sample.scenarios.base.cash_flow },
            { label: "Downside sensitivity", projections: sample.scenarios.downside.cash_flow },
          ]}
            year={timingYear} setYear={setTimingYear} timing={timing} setTiming={setTiming} />
          <SampleReserveStress key={JSON.stringify(sample.exploration.selected)} choices={sample.exploration.selected} />

          {income.length > 0 && <>
          <p className="field-hint">The income schedule shows how EBITDA flows through depreciation, interest and estimated cash tax to indicative profit.</p>
          <div className="table-wrap" role="region" tabIndex={0} aria-labelledby="sample-income-caption" aria-describedby="sample-scenario-scroll-hint">
            <table>
              <caption id="sample-income-caption">{scenarioLabel} · indicative income statement · {sample.currency}</caption>
              <thead><tr><th scope="col">Measure</th>{income.map((row) => <th scope="col" key={row.year}>{row.period_label}</th>)}</tr></thead>
              <tbody>{([
                ["revenue", "Revenue"], ["ebitda", "EBITDA"],
                ["depreciation_amortisation", "Depreciation and amortisation"], ["ebit", "EBIT"],
                ["interest_expense", "Interest expense"], ["profit_before_tax", "Profit before tax"],
                ["estimated_cash_tax", "Estimated cash tax"], ["net_profit_after_tax", "Indicative net profit after tax"],
              ] as const).map(([key, label]) => <tr key={key}><th scope="row">{label}</th>
                {income.map((row) => <td key={row.year}>{formatNZD(row[key])}</td>)}
              </tr>)}</tbody>
            </table>
          </div>
          </>}

          <p id="sample-scenario-scroll-hint" className="table-scroll-hint">
            Scroll or swipe horizontally to see every column. Focus a table and use the arrow keys on a keyboard.
          </p>
          <div
            className="table-wrap"
            role="region"
            tabIndex={0}
            aria-labelledby="sample-scenario-cash-caption"
            aria-describedby="sample-scenario-scroll-hint"
          >
            <table>
              <caption id="sample-scenario-cash-caption">
                {scenarioLabel} · cash-flow summary · {sample.currency}
              </caption>
              <thead>
                <tr>
                  <th scope="col">Forecast year</th>
                  <th scope="col">Revenue</th>
                  <th scope="col">EBITDA</th>
                  <th scope="col">Operating cash flow</th>
                  <th scope="col">Investing cash flow</th>
                  <th scope="col">Financing cash flow</th>
                  <th scope="col">Closing cash</th>
                  <th scope="col">Cash available for debt service</th>
                  <th scope="col">Net cash movement</th>
                </tr>
              </thead>
              <tbody>
                {scenario.cash_flow.map((row) => (
                  <tr key={row.year}>
                    <th scope="row">{row.period_label}</th>
                    <td>{formatNZD(row.revenue)}</td>
                    <td>{formatNZD(row.ebitda)}</td>
                    <td>{formatNZD(row.cash_flow_from_operations)}</td>
                    <td>{formatNZD(row.cash_flow_from_investing)}</td>
                    <td>{formatNZD(row.cash_flow_from_financing)}</td>
                    <td>{formatNZD(row.closing_cash)}</td>
                    <td>{formatNZD(row.cash_available_for_debt_service)}</td>
                    <td>{formatNZD(row.net_cash_movement)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div
            className="table-wrap"
            role="region"
            tabIndex={0}
            aria-labelledby="sample-scenario-debt-caption"
            aria-describedby="sample-scenario-scroll-hint"
          >
            <table>
              <caption id="sample-scenario-debt-caption">
                {scenarioLabel} · debt and cash roll-forward · {sample.currency}
              </caption>
              <thead>
                <tr>
                  <th scope="col">Measure</th>
                  {scenario.cash_flow.map((row) => <th scope="col" key={row.year}>{row.period_label}</th>)}
                </tr>
              </thead>
              <tbody>
                {([
                  ["opening_interest_bearing_debt", "Opening interest-bearing debt", "amount"],
                  ["interest", "Modelled interest", "amount"],
                  ["principal_repayment", "Scheduled principal repayment", "amount"],
                  ["modelled_debt_service", "Modelled debt service", "amount"],
                  ["closing_interest_bearing_debt", "Closing interest-bearing debt", "amount"],
                  ["closing_cash", scenario.alerts.some((alert) => alert.key === "negative_closing_cash")
                    ? "Closing cash position before additional funding" : "Closing cash and bank", "amount"],
                  ["net_debt", "Net debt / (net cash)", "amount"],
                  ["closing_gross_debt_to_ebitda", "Closing gross debt / EBITDA", "ratio"],
                  ["closing_net_debt_to_ebitda", "Closing net debt / EBITDA · negative means net cash", "ratio"],
                  ["ebit_to_modelled_interest_cover", "EBIT / modelled interest", "ratio"],
                  ["cash_available_to_debt_service_coverage", "Cash available / modelled debt service", "ratio"],
                ] as const).map(([key, label, format]) => (
                  <tr key={key}>
                    <th scope="row">{label}</th>
                    {scenario.cash_flow.map((row) => {
                      const value = row[key];
                      return <td key={row.year}>{value == null ? "Not calculated" : format === "ratio"
                        ? formatRatio(value as number | null)
                        : formatNZD(value as number)}</td>;
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="field-hint">
            Modelled debt service is the assumed interest plus scheduled principal repayment. The coverage proxy divides cash available for debt service by that amount. Both use this fictional case’s assumptions and may omit other facilities, fees, lease payments, refinancing, or lender-specific adjustments; they are not a lending decision.
          </p>

          {!scenario.balance_sheet.available && (
            <p className="alert alert-warning" role="status">
              Selected balance-sheet projections are unavailable for this case.{" "}
              {scenario.balance_sheet.status === "projected_negative_closing_cash"
                ? "The model projects a cash shortfall and does not automatically add funding. Review the cash-flow alerts or choose a different assumption."
                : "The opening balances or assumptions do not support a balanced roll-forward. Review the model limitations or choose a different assumption."}
              {" "}Income and cash-flow results remain available.
            </p>
          )}
          {scenario.balance_sheet.available && (
            <div
              className="table-wrap"
              role="region"
              tabIndex={0}
              aria-labelledby="sample-scenario-balance-caption"
              aria-describedby="sample-scenario-scroll-hint"
            >
              <table>
                <caption id="sample-scenario-balance-caption">
                  {scenarioLabel} · selected balance-sheet roll-forward · {sample.currency}
                </caption>
                <thead>
                  <tr>
                    <th scope="col">Forecast year</th>
                    <th scope="col">Total assets</th>
                    <th scope="col">Total liabilities</th>
                    <th scope="col">Closing equity</th>
                    <th scope="col">Balance check</th>
                  </tr>
                </thead>
                <tbody>
                  {scenario.balance_sheet.projections.map((row) => (
                    <tr key={row.year}>
                      <th scope="row">{row.period_label}</th>
                      <td>{formatNZD(row.total_assets)}</td>
                      <td>{formatNZD(row.total_liabilities)}</td>
                      <td>{formatNZD(row.closing_equity)}</td>
                      <td>{row.status === "balanced" && row.balance_check === 0
                        ? "Balanced · NZ$0"
                        : `${row.status.replaceAll("_", " ")} · ${formatBalanceDifference(row.balance_check)}`}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {scenario.alerts.length > 0 && (
            <div className="alert alert-warning" role="status">
              <strong>Scenario alerts</strong>
              <ul>{scenario.alerts.map((alert) => <li key={`${alert.year}-${alert.message}`}>{alert.message}</li>)}</ul>
            </div>
          )}

          <details className="sample-scenario-details">
            <summary>Fictional opening figures and assumptions</summary>
            <dl>
              {Object.entries(sample.opening_figures).map(([key, value]) => (
                <div key={key}><dt>{openingLabels[key] ?? key}</dt><dd>{formatNZD(value)}</dd></div>
              ))}
              {Object.entries(sample.base_assumptions).map(([key, value]) => (
                <div key={key}><dt>{assumptionLabels[key] ?? key}</dt><dd>{formatAssumption(key, value)}</dd></div>
              ))}
            </dl>
          </details>

          <details className="sample-scenario-details">
            <summary>Model limitations</summary>
            <ul>{sample.model_limitations.map((warning) => <li key={warning}>{warning}</li>)}</ul>
          </details>
        </div>
      )}
    </section>
  );
}
