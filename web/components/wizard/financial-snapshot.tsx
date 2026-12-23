import { useState } from "react";
import { FinancialScenario, type FinancialScenarioDraft } from "@/components/wizard/financial-scenario";
import { buildFinancialSourceRegister, buildReconciliationRegister } from "@/lib/financial-source-register";

export type FinancialRow = {
  document_id: number;
  source_filename: string;
  statement?: string;
  row_key: string;
  row_label?: string;
  raw_label?: string;
  period: string;
  period_label?: string;
  source_page?: number;
  value: number;
  currency: string | null;
};

type FinancialRatioTable = { headers: string[]; rows: string[][] };

type FinancialReviewCheck = {
  name: string;
  status: string;
  difference: number;
  tolerance?: number;
  liability_presentation?: "negative_credit_balances";
};

type BalanceSheetReview = {
  periods: Array<{ period: string; period_label?: string; checks: FinancialReviewCheck[] }>;
};

type CashFlowReview = {
  periods: Array<{
    period: string;
    period_label?: string;
    classifications: Array<{
      key: string;
      label: string;
      value: number | null;
      currency?: string;
    }>;
    missing_categories: string[];
    checks: FinancialReviewCheck[];
    separate_exchange_source?: boolean;
    operating_cash_conversion: number | null;
    operating_cash_conversion_status?: string;
  }>;
};

type IncomeStatementReview = {
  ready: boolean;
  warnings: string[];
  issues: string[];
  periods: Array<{
    period: string;
    period_label?: string;
    checks: Array<{ name: string; status: string; difference: number; tolerance?: number }>;
  }>;
};

type FinancialAnalysisModel = {
  periods: string[];
  period_labels?: Record<string, string>;
  warnings?: string[];
  annual_movements?: {
    status: "available" | "not_comparable";
    basis?: "dated" | "reported_year_comparative";
    previous_label?: string;
    current_label?: string;
    rows: Array<{ key: string; label: string; currency: string; previous: number; current: number;
      change: number; change_pct: number | null }>;
  };
  metrics: Array<{
    key: string;
    label: string;
    kind: "amount" | "multiple";
    values: Record<string, number | null>;
    statuses: Record<string, string>;
    currencies: Record<string, string | null>;
  }>;
};

const metrics = [
  ["pnl", "revenue", "Sales / revenue"], ["pnl", "gross_profit", "Gross profit"],
  ["pnl", "pbt", "Profit before tax"], ["pnl", "net_profit", "Profit after tax"],
  ["bs", "cash_and_bank", "Cash and bank"], ["bs", "total_assets", "Total assets"],
  ["bs", "total_liabilities", "Total liabilities"],
] as const;

const cashFlowLines = [
  ["operating_cashflow", "Net cash from operating activities"],
  ["investing_cashflow", "Net cash from investing activities"],
  ["financing_cashflow", "Net cash from financing activities"],
  ["net_change_in_cash", "Net change in cash"],
] as const;

function displayPeriod(period: string, rows: FinancialRow[]) {
  const labels = [...new Set(rows
    .filter((row) => row.period === period)
    .map((row) => row.period_label?.trim())
    .filter((label): label is string => Boolean(label)))];
  if (labels.length === 1) return labels[0];
  if (labels.some((label) => label !== period)) return `${period} (mixed source periods)`;
  return period;
}

function formatAmount(value: number, currency?: string | null, decimals = 0) {
  const identifiedCurrency = currency?.trim().toUpperCase();
  if (!identifiedCurrency) {
    return `${value.toLocaleString("en-NZ", { maximumFractionDigits: decimals })} (currency not identified)`;
  }
  try {
    return new Intl.NumberFormat("en-NZ", {
      style: "currency",
      currency: identifiedCurrency,
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    }).format(value);
  } catch {
    return `${identifiedCurrency} ${value.toLocaleString("en-NZ", { maximumFractionDigits: decimals })}`;
  }
}

function sourceHref(documentId: number, sourcePage?: number) {
  const page = typeof sourcePage === "number" && Number.isInteger(sourcePage) && sourcePage > 0
    ? `#page=${sourcePage}`
    : "";
  return `/api/backend/wizard/document/${documentId}/source${page}`;
}

function conflictingMetricSourceRows(metricKey: string, period: string, rows: FinancialRow[]) {
  const cash = ["cash_and_bank", "cash_and_equivalents", "cash"];
  const liabilities = ["total_current_liab", "total_current_liabilities"];
  const debt = ["total_debt", "borrowings", "bank_debt", "short_term_debt", "current_debt",
    "current_borrowings", "long_term_debt", "non_current_debt", "noncurrent_debt",
    "non_current_borrowings", "debt_maturity_unspecified"];
  const earnings = ["ebitda", "ebit", "operating_profit", "pbt", "profit_before_tax",
    "net_profit_before_tax", "net_profit", "net_profit_after_tax", "tax",
    "total_taxation_adjustments", "interest_expense", "interest_income",
    "depreciation_amortisation", "depreciation"];
  const inputs: Record<string, Record<string, string[]>> = {
    working_capital: { bs: ["total_current_assets", "current_assets", ...liabilities] },
    cash: { bs: cash },
    cash_ratio: { bs: [...cash, ...liabilities] },
    gross_debt: { bs: debt },
    net_debt: { bs: [...debt, ...cash] },
    gross_debt_to_ebitda: { bs: debt, pnl: earnings, cf: ["depreciation_addback"] },
    net_debt_to_ebitda: { bs: [...debt, ...cash], pnl: earnings, cf: ["depreciation_addback"] },
    operating_cash_flow: { cf: ["operating_cashflow"] },
    operating_plus_investing_cash_flow: { cf: ["operating_cashflow", "investing_cashflow"] },
    operating_cash_flow_to_ebitda: { cf: ["operating_cashflow", "depreciation_addback"], pnl: earnings },
  };
  const selected = inputs[metricKey];
  return selected ? rows.filter((row) => row.period === period && row.document_id > 0
    && selected[row.statement ?? ""]?.includes(row.row_key)) : [];
}

function financialMetricSourceRows(metricKey: string, period: string, rows: FinancialRow[]) {
  const periodRows = rows.filter((row) => row.period === period);
  const first = (statement: string, keys: string[]) => keys
    .map((key) => periodRows.find((row) => row.statement === statement && row.row_key === key))
    .find((row): row is FinancialRow => Boolean(row));
  const all = (...sources: Array<FinancialRow | undefined>) => sources.filter(
    (row): row is FinancialRow => Boolean(row && Number.isInteger(row.document_id) && row.document_id > 0),
  );
  const cash = () => first("bs", ["cash_and_bank", "cash_and_equivalents", "cash"]);
  const currentAssets = () => first("bs", ["total_current_assets", "current_assets"]);
  const currentLiabilities = () => first("bs", ["total_current_liab", "total_current_liabilities"]);
  const grossDebt = () => {
    const reported = first("bs", ["total_debt", "borrowings", "bank_debt"]);
    if (reported) return [reported];
    const shortTerm = first("bs", ["short_term_debt", "current_debt", "current_borrowings"]);
    const longTerm = first("bs", ["long_term_debt", "non_current_debt", "noncurrent_debt", "non_current_borrowings"]);
    const unspecified = first("bs", ["debt_maturity_unspecified"]);
    if (unspecified || (shortTerm && longTerm)) return all(shortTerm, longTerm, unspecified);
    return [];
  };
  const ebitda = () => {
    const reported = first("pnl", ["ebitda"]);
    if (reported && reported.document_id > 0) return [reported];

    // Match the backend EBITDA bridge: prefer P&L D&A, then use D&A from an
    // explicitly identified supporting cash-flow reconciliation.
    const depreciation = first("pnl", ["depreciation_amortisation", "depreciation"])
      ?? first("cf", ["depreciation_addback"]);
    const interestExpense = first("pnl", ["interest_expense"]);
    const interestIncome = first("pnl", ["interest_income"]);
    const pbt = first("pnl", ["pbt", "profit_before_tax", "net_profit_before_tax"]);
    if (reported && reported.document_id === 0) {
      return pbt && interestExpense && depreciation
        ? all(pbt, interestExpense, depreciation, interestIncome)
        : [];
    }

    const ebit = first("pnl", ["ebit", "operating_profit"]);
    if (ebit && depreciation) return all(ebit, depreciation);
    if (pbt) {
      return interestExpense && depreciation
        ? all(pbt, interestExpense, depreciation, interestIncome)
        : [];
    }

    const netProfit = first("pnl", ["net_profit", "net_profit_after_tax"]);
    const tax = first("pnl", ["total_taxation_adjustments", "tax"]);
    return netProfit && tax && interestExpense && depreciation
      ? all(netProfit, tax, interestExpense, depreciation, interestIncome)
      : [];
  };

  switch (metricKey) {
    case "working_capital":
      return all(currentAssets(), currentLiabilities());
    case "cash":
      return all(cash());
    case "cash_ratio":
      return all(cash(), currentLiabilities());
    case "gross_debt":
      return grossDebt();
    case "net_debt":
      return all(...grossDebt(), cash());
    case "gross_debt_to_ebitda":
      return all(...grossDebt(), ...ebitda());
    case "net_debt_to_ebitda":
      return all(...grossDebt(), cash(), ...ebitda());
    case "operating_cash_flow":
      return all(first("cf", ["operating_cashflow"]));
    case "operating_plus_investing_cash_flow":
      return all(first("cf", ["operating_cashflow"]), first("cf", ["investing_cashflow"]));
    case "operating_cash_flow_to_ebitda":
      return all(first("cf", ["operating_cashflow"]), ...ebitda());
    default:
      return [];
  }
}

export function FinancialSnapshot({
  rows,
  financialRatioTable,
  financialAnalysisModel,
  balanceSheetReview,
  cashFlowReview,
  incomeStatementReview,
  analysisSourceLinksCurrent = true,
  scenarioSourceReady = true,
  financialScenarioDraft,
  onFinancialScenarioDraftChange,
  scenarioReportType,
  scenarioOpenRequest,
}: {
  rows: FinancialRow[];
  financialRatioTable?: FinancialRatioTable;
  financialAnalysisModel?: FinancialAnalysisModel;
  balanceSheetReview?: BalanceSheetReview;
  cashFlowReview?: CashFlowReview;
  incomeStatementReview?: IncomeStatementReview;
  analysisSourceLinksCurrent?: boolean;
  scenarioSourceReady?: boolean;
  financialScenarioDraft?: FinancialScenarioDraft | null;
  onFinancialScenarioDraftChange?: (draft: FinancialScenarioDraft) => void;
  scenarioReportType?: string | null;
  scenarioOpenRequest?: number;
}) {
  const [scenarioJump, setScenarioJump] = useState(0);
  const periods = [...new Set(rows.map((row) => row.period))].sort().reverse();
  if (!periods.length) return null;
  const ratioHeaders = financialRatioTable?.headers ?? [];
  const ratioRows = financialRatioTable?.rows ?? [];
  const modelMetrics = financialAnalysisModel?.metrics ?? [];
  const modelPeriods = financialAnalysisModel?.periods ?? [];
  const balancePeriods = balanceSheetReview?.periods ?? [];
  const cashFlowPeriods = cashFlowReview?.periods ?? [];
  const incomeStatementPeriods = incomeStatementReview?.periods ?? [];

  const reconciliationStatements = [
    { statement: "pnl" as const, periods: incomeStatementPeriods },
    { statement: "bs" as const, periods: balancePeriods },
    { statement: "cf" as const, periods: cashFlowPeriods },
  ];
  const hasReconciliationChecks = reconciliationStatements.some(({ periods }) =>
    periods.some((period) => period.checks.length > 0));

  function downloadRegister(content: string, filename: string) {
    const file = new Blob([content], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(file);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  return <section className="wizard-card" aria-label="Your financial picture">
    <h2>Check your financial picture</h2>
    <p className="field-hint"><a href="/guide#terms" target="_blank" rel="noreferrer">Financial terms (opens in a new tab)</a></p>
    <p>Do these figures look like your accounts? Each amount opens its source statement, and jumps to the page when AccountIQ can identify it.
      Missing figures appear as “Unavailable”. If an account does not identify its currency, AccountIQ leaves it unlabelled rather than guessing. Use the account classifications below to correct an allocation.</p>
    <p className="table-scroll-help">On a phone, swipe financial tables sideways to see all periods and source details.</p>
    <nav className="financial-review-nav" aria-label="Financial review sections">
      <a href="#reported-financial-figures">Reported figures</a>
      <a href="#balance-sheet-analysis">Balance-sheet analysis</a>
      <a href="#historical-cash-flow">Historical cash flow</a>
      <button type="button" disabled={!scenarioSourceReady} onClick={() => setScenarioJump((count) => count + 1)}>Open financial scenario</button>
    </nav>
    <div className="field-hint">
      <div className="alert-actions">
      <button className="button button-secondary" type="button" disabled={!analysisSourceLinksCurrent}
        onClick={() => downloadRegister(buildFinancialSourceRegister(rows), "accountiq-financial-source-register.csv")}>
        Download source register (CSV)
      </button>
      {hasReconciliationChecks ? <button className="button button-secondary" type="button" disabled={!analysisSourceLinksCurrent}
        onClick={() => downloadRegister(buildReconciliationRegister(rows, reconciliationStatements), "accountiq-reconciliation-checks.csv")}>
        Download reconciliation checks (CSV)
      </button> : null}
      </div>
      <p>{analysisSourceLinksCurrent
        ? "The source register contains selected figures and their statement references. The checks register includes results, differences and available review tolerances. Check the original pages before sharing either file."
        : "Apply your source selections before downloading the register."}</p>
    </div>
    {incomeStatementPeriods.length || incomeStatementReview?.warnings.length ? (
      <section
        className={incomeStatementReview?.issues.length ? "alert alert-error" : "alert alert-info"}
        aria-label="Income statement reconciliation"
        role={incomeStatementReview?.issues.length ? "alert" : "status"}
      >
        <h3>Income statement arithmetic check</h3>
        <p>
          {incomeStatementReview?.issues.length
            ? "Revenue less cost of sales does not agree with reported gross profit. Check the linked original pages and upload a clearer or corrected statement before preparing either report. AccountIQ does not change or infer statement amounts."
            : incomeStatementReview?.warnings.length
              ? "AccountIQ could not complete this arithmetic check for every available period. Missing or incompatible statement lines remain unavailable; no amount has been inferred."
              : "AccountIQ checked revenue less cost of sales against reported gross profit. This arithmetic check can reveal some extraction errors; it does not prove every extracted figure is correct."}
        </p>
        {incomeStatementReview?.warnings.length ? <ul>
          {incomeStatementReview.warnings.map((warning) => <li key={warning}>{warning}</li>)}
        </ul> : null}
        {incomeStatementPeriods.length ? <div className="report-table-wrap financial-table-scroll" role="group" aria-label="Income statement calculation check" tabIndex={0}><table>
          <caption>Source amounts are linked to their original statement pages where available. Cost of sales is shown as an absolute amount for this calculation.</caption>
          <thead><tr>
            <th scope="col">Period</th>
            <th scope="col">Revenue</th>
            <th scope="col">Cost of sales</th>
            <th scope="col">Calculated gross profit</th>
            <th scope="col">Reported gross profit</th>
            <th scope="col">Difference</th>
            <th scope="col">Check</th>
          </tr></thead>
          <tbody>{incomeStatementPeriods.flatMap((period) => period.checks.map((check) => {
            const periodRows = rows.filter((row) => row.period === period.period && row.statement === "pnl");
            const sourceRow = (key: string) => periodRows.find((row) => row.row_key === key);
            const revenue = sourceRow("revenue");
            const costOfSales = sourceRow("cogs");
            const grossProfit = sourceRow("gross_profit");
            const calculatedGrossProfit = revenue && costOfSales
              ? revenue.value - Math.abs(costOfSales.value)
              : null;
            const linkedAmount = (row: FinancialRow | undefined, value = row?.value) => {
              if (!row || value === undefined) return "Unavailable";
              return row.document_id > 0
                ? <a href={sourceHref(row.document_id, row.source_page)} target="_blank" rel="noreferrer">{formatAmount(value, row.currency)}</a>
                : formatAmount(value, row.currency);
            };
            return <tr key={`${period.period}-${check.name}`}>
              <th scope="row">{period.period_label ?? displayPeriod(period.period, rows)}</th>
              <td>{linkedAmount(revenue)}</td>
              <td>{linkedAmount(costOfSales, costOfSales ? Math.abs(costOfSales.value) : undefined)}</td>
              <td>{calculatedGrossProfit === null
                ? "Unavailable"
                : formatAmount(calculatedGrossProfit, revenue?.currency)}</td>
              <td>{linkedAmount(grossProfit)}</td>
              <td>{formatAmount(check.difference, revenue?.currency)}</td>
              <td>{check.status}{check.tolerance !== undefined
                ? <span className="field-hint">Rounding tolerance: {formatAmount(check.tolerance, revenue?.currency)}</span>
                : null}</td>
            </tr>;
          }))}</tbody>
        </table></div> : null}
      </section>
    ) : null}
    <h3 id="reported-financial-figures" tabIndex={-1}>Reported financial figures</h3>
    <div className="report-table-wrap financial-table-scroll" role="group" aria-label="Reported financial statement figures" tabIndex={0}><table>
      <caption>Figures are shown in whole currency units where identified; source values reported in thousands or millions are converted before analysis.</caption>
      <thead><tr><th scope="col">From your accounts</th>{periods.map((period) => <th scope="col" key={period}>{displayPeriod(period, rows)}</th>)}</tr></thead>
      <tbody>{metrics.map(([statement, key, label]) => <tr key={key}>
        <th scope="row">{label}</th>
        {periods.map((period) => {
          const row = rows.find((entry) => entry.statement === statement && entry.row_key === key && entry.period === period);
          return <td key={period}>{row ? row.document_id > 0 ? <a
            href={sourceHref(row.document_id, row.source_page)} target="_blank" rel="noreferrer"
            title={row.source_filename}
          >{formatAmount(row.value, row.currency)}</a> : formatAmount(row.value, row.currency) : "Unavailable"}</td>;
        })}
      </tr>)}</tbody>
    </table></div>

    <section aria-label="Financial analysis model">
      <h3 id="balance-sheet-analysis" tabIndex={-1}>Balance-sheet and cash-flow analysis</h3>
      <p>These calculations use matching statement periods only. {analysisSourceLinksCurrent
        ? "Expand “Show source inputs” below an available calculation to trace it to the selected statement lines."
        : "Source inputs are hidden until your changed selections are rechecked; the figures below still show the last checked analysis."} They are historical indicators, not lender covenants or a cash-flow forecast.</p>
      {ratioRows.length > 0 ? <>
        <h4>Margins, liquidity and leverage</h4>
        <p>Current ratio = total current assets ÷ total current liabilities. Quick ratio = (cash + trade receivables) ÷ total current liabilities; it excludes inventory and other current assets. These are point-in-time balance-sheet measures, not cash-flow coverage or lender covenants. Liabilities / equity is a balance-sheet leverage measure. “Not comparable” means the source dates or reporting durations differ; “Review source lines” means recognised captions disagree; a currency warning means source amounts cannot be combined. “Not available” means a required input was not extracted, and “N/M” means the ratio is not meaningful for that period.</p>
        <div className="report-table-wrap financial-table-scroll" role="group" aria-label="Historical financial ratios" tabIndex={0}><table>
          <caption>AccountIQ-calculated ratios from same-period reported figures. No industry benchmark is applied.</caption>
          <thead><tr>{ratioHeaders.map((header, index) => <th scope="col" key={header}>{index === 0 ? header : displayPeriod(header, rows)}</th>)}</tr></thead>
          <tbody>{ratioRows.map((row) => <tr key={row[0]}>
            {row.map((cell, index) => index === 0
              ? <th scope="row" key={`${row[0]}-${index}`}>{cell}</th>
              : <td key={`${row[0]}-${index}`}>{cell}</td>)}
          </tr>)}</tbody>
        </table></div>
      </> : <p>Balance-sheet ratios are unavailable until the required same-period lines are extracted.</p>}

      {modelMetrics.length > 0 ? <>
        <h4>Working capital, debt and cash generation</h4>
        <p>These are historical indicators. AccountIQ calculates a measure only when its inputs cover matching reporting periods; “Not comparable” means the dates or durations differ. “Currency mismatch” or “Currency not identified” means source amounts cannot be combined. “Review source lines” means duplicate statement captions disagree; check each affected line against its original statement page before relying on the measure. Debt measures require a reported debt total or both short-term and long-term debt lines. Operating plus investing cash flow is a subtotal, not free cash flow. This model is not a forecast or lender covenant.</p>
        <p><strong>Working capital basis.</strong> Here, net working capital is total current assets less total current liabilities. It includes cash, current debt and any grouped current balances; it is not the operating working capital used in forecasts, valuation or NTOA.</p>
        {analysisSourceLinksCurrent && financialAnalysisModel?.annual_movements?.status === "available" ? <>
          <h4>Year-on-year movements</h4>
          <p>{financialAnalysisModel.annual_movements.basis === "reported_year_comparative"
            ? "Some prior source columns give only a year. For those measures, both columns come from the same document, but the prior cutoff is unconfirmed. Check the original comparative headings and any restatements before relying on the change."
            : "Changes compare the latest two dated cutoffs one year apart. Income and cash flows must cover full years."} A positive change means the reported amount increased. Reported EBITDA follows the source definition and has not been independently normalized. Percentage change is shown only when the prior amount is positive and the current amount is non-negative.</p>
          <div className="report-table-wrap financial-table-scroll" role="region" aria-label="Year-on-year movements" tabIndex={0}><table>
            <caption>{financialAnalysisModel.annual_movements.previous_label} compared with {financialAnalysisModel.annual_movements.current_label}</caption>
            <thead><tr><th scope="col">Measure</th><th scope="col">Prior</th><th scope="col">Latest</th><th scope="col">Change</th><th scope="col">Change (%)</th></tr></thead>
            <tbody>{financialAnalysisModel.annual_movements.rows.map((movement) => <tr key={movement.key}>
              <th scope="row">{movement.label}</th>
              <td>{formatAmount(movement.previous, movement.currency, 2)}</td><td>{formatAmount(movement.current, movement.currency, 2)}</td>
              <td>{formatAmount(movement.change, movement.currency, 2)}</td>
              <td>{movement.change_pct === null ? "Not meaningful" : `${movement.change_pct.toFixed(2)}%`}</td>
            </tr>)}</tbody>
          </table></div>
          <p className="field-hint">Use “Show source inputs” in the historical measures below to check the underlying figures.</p>
        </> : financialAnalysisModel?.annual_movements && <p className="field-hint">Year-on-year movements are unavailable until source selections, reporting periods and matching currencies can be checked.</p>}
        <div className="report-table-wrap financial-table-scroll" role="group" aria-label="Historical working capital, debt and cash flow metrics" tabIndex={0}><table>
          <caption>Calculated from extracted statements for each reported period.</caption>
          <thead><tr><th scope="col">Metric</th>{modelPeriods.map((period) => <th scope="col" key={period}>{financialAnalysisModel?.period_labels?.[period] ?? displayPeriod(period, rows)}</th>)}</tr></thead>
          <tbody>{modelMetrics.map((metric) => <tr key={metric.key}>
            <th scope="row">{metric.label}</th>
            {modelPeriods.map((period) => {
              const value = metric.values[period];
              const state = metric.statuses[period];
              const currency = metric.currencies[period];
              const sourceRows = value === null || value === undefined || !analysisSourceLinksCurrent
                ? []
                : financialMetricSourceRows(metric.key, period, rows);
              const conflictRows = state === "source_conflict" && analysisSourceLinksCurrent
                ? conflictingMetricSourceRows(metric.key, period, rows) : [];
              return <td key={period}>
                {value === null || value === undefined
                  ? state === "not_meaningful" ? "N/M"
                    : state === "period_mismatch" ? "Not comparable"
                      : state === "currency_mismatch" ? "Currency mismatch"
                        : state === "currency_unidentified" ? "Currency not identified"
                          : state === "source_conflict" ? "Review source lines"
                          : "Unavailable"
                  : <>
                    {metric.kind === "amount" ? formatAmount(value, currency) : `${value.toFixed(2)}x`}
                    {sourceRows.length ? <details className="financial-metric-sources">
                      <summary>Show source inputs ({sourceRows.length})</summary>
                      <ul>
                        {sourceRows.map((source) => {
                          const label = source.raw_label?.trim() || source.row_label?.trim() || source.row_key.replaceAll("_", " ");
                          const key = `${source.document_id}-${source.row_key}-${source.source_page ?? "source"}`;
                          return <li key={key}>
                            <a href={sourceHref(source.document_id, source.source_page)} target="_blank" rel="noreferrer">
                              {label}: {formatAmount(source.value, source.currency)}
                            </a>
                            <span className="field-hint">{source.source_filename}{source.source_page ? ` · page ${source.source_page}` : ""}</span>
                          </li>;
                        })}
                      </ul>
                    </details> : null}
                  </>}
                {conflictRows.length > 0 && <details className="financial-metric-sources">
                  <summary>Review source inputs ({conflictRows.length})</summary>
                  <p>Compare these lines with the original statements and correct the source selection before relying on this measure.</p>
                  <ul>{conflictRows.map((source, index) => <li key={`${source.document_id}-${source.row_key}-${index}`}>
                    <a href={sourceHref(source.document_id, source.source_page)} target="_blank" rel="noreferrer">
                      {source.raw_label?.trim() || source.row_label?.trim() || source.row_key.replaceAll("_", " ")}: {source.value.toLocaleString("en-NZ", { maximumFractionDigits: 20 })}{source.currency ? ` (${source.currency})` : " (currency not identified)"}
                    </a>
                    <span className="field-hint">{source.source_filename}{source.source_page ? ` · page ${source.source_page}` : ""}</span>
                  </li>)}</ul>
                </details>}
              </td>;
            })}
          </tr>)}</tbody>
        </table></div>
        {financialAnalysisModel?.warnings?.length ? <ul className="alert alert-warning" aria-label="Financial analysis warnings">
          {financialAnalysisModel.warnings.map((warning) => <li key={warning}>{warning}</li>)}
        </ul> : null}
      </> : null}

      {balancePeriods.some((period) => period.checks.length > 0) ? <>
        <h4>Balance-sheet reconciliation checks</h4>
        <div className="report-table-wrap financial-table-scroll" role="group" aria-label="Balance-sheet reconciliation checks" tabIndex={0}><table>
          <caption>Checks compare extracted balance-sheet totals. Any accepted difference and its review tolerance are shown.</caption>
          <thead><tr><th scope="col">Period</th><th scope="col">Check</th><th scope="col">Result</th><th scope="col">Difference</th><th scope="col">Review tolerance</th></tr></thead>
          <tbody>{balancePeriods.flatMap((period) => period.checks.map((check) => <tr key={`${period.period}-${check.name}`}>
            <th scope="row">{period.period_label ?? displayPeriod(period.period, rows)}</th><td>{check.name}</td><td>
              {check.status === "within_review_tolerance"
                ? "Within 0.5% review tolerance"
                : check.status === "unbalanced" ? "Does not balance"
                  : check.status === "review" ? "Needs review"
                    : check.status === "balanced" ? "Balances"
                      : check.status === "reconciled" ? "Within check tolerance"
                        : check.status}
              {check.liability_presentation === "negative_credit_balances" ? (
                <span className="field-hint">Source liabilities carry a negative sign; the identity check uses their reported magnitude.</span>
              ) : null}
            </td>
            <td>{formatAmount(check.difference, rows.find((row) => row.period === period.period)?.currency)}</td>
            <td>{check.tolerance === undefined
              ? "Not specified"
              : formatAmount(check.tolerance, rows.find((row) => row.period === period.period)?.currency)}</td>
          </tr>))}</tbody>
        </table></div>
      </> : null}

      <h4 id="historical-cash-flow" tabIndex={-1}>Historical cash flow</h4>
      {cashFlowPeriods.length ? <>
        <p>Operating cash flow ÷ net profit is shown as a cash-conversion indicator only; it is not debt-service coverage. Investing cash flow is not assumed to equal maintenance capital expenditure or free cash flow.</p>
        <div className="report-table-wrap financial-table-scroll" role="group" aria-label="Historical cash-flow statement" tabIndex={0}><table>
          <caption>Extracted activity lines and same-period net-profit cash conversion.</caption>
          <thead><tr><th scope="col">Cash-flow line</th>{cashFlowPeriods.map((period) => <th scope="col" key={period.period}>{period.period_label ?? displayPeriod(period.period, rows)}</th>)}</tr></thead>
          <tbody>{cashFlowLines.map(([key, label]) => <tr key={key}>
            <th scope="row">{label}</th>
            {cashFlowPeriods.map((period) => {
              const classification = period.classifications.find((item) => item.key === key);
              const source = rows.find((row) => row.statement === "cf" && row.row_key === key && row.period === period.period);
              return <td key={period.period}>{classification?.value === null || classification?.value === undefined
                ? "Unavailable"
                : source
                  ? <a href={sourceHref(source.document_id, source.source_page)} target="_blank" rel="noreferrer">{formatAmount(classification.value, classification.currency ?? source.currency)}</a>
                  : formatAmount(classification.value, classification.currency)}</td>;
            })}
          </tr>)}
          <tr><th scope="row">Operating cash flow / net profit</th>{cashFlowPeriods.map((period) => <td key={period.period}>
            {period.operating_cash_conversion_status === "period_mismatch"
              ? "Not comparable"
              : period.operating_cash_conversion_status === "source_mismatch"
                ? "Different source files"
                : period.operating_cash_conversion_status === "not_meaningful"
                  ? "Not meaningful"
                  : period.operating_cash_conversion === null ? "Unavailable" : `${period.operating_cash_conversion.toFixed(2)}x`}
          </td>)}</tr></tbody>
        </table></div>
        {cashFlowPeriods.some((period) => period.operating_cash_conversion_status === "source_mismatch") &&
          <p>Confirm that operating cash flow and net profit cover the same reporting entity and scope before comparing them.</p>}
        {cashFlowPeriods.filter((period) => period.separate_exchange_source).map((period) =>
          <p className="alert alert-warning" key={period.period}>
            {period.period_label ?? displayPeriod(period.period, rows)}: the exchange-rate effect comes from a separate file.
            Confirm it covers the same cash-flow statement and reporting entity before comparing cash movements.
          </p>)}
        {cashFlowPeriods.some((period) => period.checks.length > 0) ? <div className="report-table-wrap financial-table-scroll" role="group" aria-label="Cash-flow reconciliation checks" tabIndex={0}><table>
          <caption>Cash-flow reconciliation status; investigate any item marked review.</caption>
          <thead><tr><th scope="col">Period</th><th scope="col">Check</th><th scope="col">Result</th><th scope="col">Difference</th></tr></thead>
          <tbody>{cashFlowPeriods.flatMap((period) => period.checks.map((check) => <tr key={`${period.period}-${check.name}`}>
            <th scope="row">{period.period_label ?? displayPeriod(period.period, rows)}</th><td>{check.name}</td><td>{check.status}</td>
            <td>{formatAmount(check.difference, rows.find((row) => row.period === period.period)?.currency)}</td>
          </tr>))}</tbody>
        </table></div> : null}
      </> : <p>No cash-flow statement periods were extracted. Historical cash generation and cash conversion cannot be modelled from the uploaded statements. Add a cash-flow statement or provide a supported cash budget during credit intake.</p>}
      {scenarioSourceReady ? <FinancialScenario
        rows={rows}
        openRequest={(scenarioOpenRequest ?? 0) + scenarioJump}
        draft={financialScenarioDraft}
        onDraftChange={onFinancialScenarioDraftChange}
        includeInReportAvailable={scenarioReportType === "valuation_advisory" || scenarioReportType === "bank_credit_paper"}
        creditScopeAvailable={scenarioReportType === "bank_credit_paper"}
      /> : <p className="alert alert-warning" role="status">
        Resolve and recheck the statement sources before running a financial scenario. Saved scenario inputs remain in your application.
      </p>}
    </section>
  </section>;
}
