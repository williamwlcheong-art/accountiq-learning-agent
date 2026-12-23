"use client";

import { FormEvent, useCallback, useEffect, useRef, useState } from "react";

import { postDownload, postJson } from "@/lib/api-client";
import type { FinancialRow } from "@/components/wizard/financial-snapshot";
import { ScenarioReading } from "@/components/scenario-reading";
import { MonthlyCashTiming } from "@/components/monthly-cash-timing";
import { ScenarioReverseStress } from "@/components/wizard/scenario-reverse-stress";
import {
  defaultMonthlySchedule, readMonthlySchedule, readTimingEdits, scheduleToWeights, weightsToSchedule,
  financingScheduleToWeights, financingWeightsToSchedule,
  readFinancingEdits, readFinancingSchedule,
  type MonthlyTimingSchedule, type TimingWeights, type FinancingTimingSchedule, type FinancingTimingWeights,
} from "@/lib/monthly-cash-timing";
import { hasConsistentNetDebtAfterCashShortfall } from "@/lib/scenario-cash-integrity";
import { checkpointComparisonCsv, checkpointDrivers, type CheckpointComparison } from "@/lib/scenario-checkpoint-comparison";

type FormValues = Record<string, string>;

type ScenarioProjection = {
  cash_timing_month_labels?: string[] | null;
  year: number;
  period_label?: string;
  revenue: number;
  ebitda: number;
  ebit: number;
  depreciation_amortisation: number;
  interest_expense: number;
  profit_before_tax: number;
  estimated_cash_tax: number;
  net_profit_after_tax: number;
  change_in_operating_working_capital: number;
  closing_operating_working_capital: number;
  closing_operating_current_assets?: number | null;
  closing_operating_current_liabilities?: number | null;
  cash_flow_before_capex: number;
  cash_flow_from_operations: number;
  cash_flow_from_investing: number;
  cash_flow_from_financing: number;
  capital_expenditure: number;
  cash_available_for_debt_service: number;
  interest: number;
  principal_repayment: number;
  new_borrowing: number;
  owner_capital_contributions: number;
  owner_distributions: number;
  modelled_debt_service: number;
  net_cash_movement: number;
  opening_cash: number;
  closing_cash: number;
  closing_cash_shortfall?: number;
  opening_interest_bearing_debt?: number;
  closing_interest_bearing_debt: number;
  net_debt: number | null;
  closing_gross_debt_to_ebitda: number | null;
  closing_net_debt_to_ebitda: number | null;
  ebit_to_modelled_interest_cover: number | null;
  cash_available_to_debt_service_coverage: number | null;
};

type BalanceSheetProjection = {
  year: number;
  period_label?: string;
  closing_cash: number;
  closing_operating_current_assets: number;
  closing_operating_current_liabilities: number;
  closing_operating_working_capital: number;
  closing_fixed_assets: number;
  other_assets_held_constant?: number;
  other_liabilities_held_constant?: number;
  gross_interest_bearing_debt: number;
  total_assets: number;
  total_liabilities: number;
  opening_equity: number;
  net_profit_after_tax: number;
  owner_capital_contributions: number;
  owner_distributions: number;
  closing_equity: number;
  total_liabilities_and_equity: number;
  balance_check: number;
  balance_tolerance?: number;
  status: string;
};

type ScenarioCoreResult = {
  currency: string | null;
  pnl_period: string | null;
  balance_sheet_period: string | null;
  projections: ScenarioProjection[];
  cash_reserve?: {
    minimum_cash_reserve: number;
    years: Array<{ year: number; year_end_headroom: number; year_end_reserve_gap: number;
      lowest_month_end_headroom: number | null; lowest_month_end_reserve_gap: number | null; lowest_month: number | null;
      first_month_below_reserve?: number | null }>;
  };
  balance_sheet_projection: {
    available: boolean;
    status: string;
    missing_inputs: string[];
    opening_balance_difference: number | null;
    opening_balance_tolerance: number | null;
    projections: BalanceSheetProjection[];
  };
  alerts: Array<{ year: number; key: string; message: string }>;
  warnings: string[];
};

type ScenarioResult = ScenarioCoreResult & {
  downside_sensitivity?: {
    changes: {
      revenue_growth_percentage_points: number;
      ebitda_margin_percentage_points: number;
      interest_rate_percentage_points: number;
    };
    result: ScenarioCoreResult;
  };
};

export type FinancialScenarioDraft = {
  version: 1 | 2 | 3 | 4;
  basis_signature: string;
  values: FormValues;
  result: ScenarioResult | null;
  calculation_payload?: Record<string, unknown> | null;
  monthly_timing_schedule?: MonthlyTimingSchedule | null;
  monthly_timing_edits?: TimingWeights[] | null;
  monthly_financing_edits?: FinancingTimingWeights[] | null;
  monthly_financing_enabled?: boolean;
  include_in_report?: boolean;
  include_reverse_stress?: boolean;
  credit_scope?: CreditScenarioScope;
  checkpoints?: ScenarioCheckpoint[];
};

type ScenarioCheckpoint = {
  name: string;
  basis_signature: string;
  values: FormValues;
  calculation_payload: Record<string, unknown>;
};

type CreditScenarioScope = {
  requested_facility: "included" | "excluded" | "unsure";
  existing_debt: "all" | "partial" | "none" | "unsure";
  reference: string;
};

const defaultCreditScope: CreditScenarioScope = {
  requested_facility: "unsure", existing_debt: "unsure", reference: "",
};

type ScenarioBasis = {
  revenue: number | null;
  ebitda: number | null;
  ebitdaMethod: "reported" | "derived_ebit" | "derived_pbt" | null;
  depreciationSourceMismatch: boolean;
  cash: number | null;
  debt: number | null;
  operatingWorkingCapital: number | null;
  operatingCurrentAssets: number | null;
  operatingCurrentLiabilities: number | null;
  totalAssets: number | null;
  totalLiabilities: number | null;
  equity: number | null;
  fixedAssets: number | null;
  depreciationPct: number | null;
  ambiguousPnl: boolean;
  pnlSourceMismatch: boolean;
  currency: string;
  pnlPeriod: string;
  balanceSheetPeriod: string;
  debtMaturityUnspecified: boolean;
  cashReviewRequired: boolean;
  customerFundsPresent: boolean;
  pnlSource: string;
  balanceSheetSource: string;
  balanceSheetSourceMismatch: boolean;
  ambiguousBalanceSheetFields: string[];
  missingBalanceSheetFields: string[];
};

// Keep the PBT bridge aligned with EBITDA_BRIDGE_CAUTION_LABELS in
// backend/financial_reconciliation.py and financial_metrics.py.
const pbtBridgeCautionKeys = new Set([
  "fair_value_movement", "imputed_interest_income", "imputed_interest_charge",
  "finance_income", "other_finance_gain_loss",
]);

function requiresPbtBridgeReview(rows: FinancialRow[], period: string) {
  return rows.some((row) => row.statement === "pnl" && row.period === period
    && pbtBridgeCautionKeys.has(row.row_key.toLowerCase()) && Math.abs(row.value) > 1e-9);
}

const monthNumbers: Record<string, string> = {
  january: "01", jan: "01", february: "02", feb: "02", march: "03", mar: "03",
  april: "04", apr: "04", may: "05", june: "06", jun: "06", july: "07", jul: "07",
  august: "08", aug: "08", september: "09", sep: "09", sept: "09", october: "10", oct: "10",
  november: "11", nov: "11", december: "12", dec: "12",
};

function sourceLabel(row: FinancialRow) {
  return row.period_label?.trim() || row.period;
}

function sourceDate(label: string) {
  const iso = label.match(/\b(\d{4})-(\d{1,2})-(\d{1,2})\b/);
  if (iso) return `${iso[1]}-${iso[2].padStart(2, "0")}-${iso[3].padStart(2, "0")}`;
  const numeric = label.match(/\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b/);
  if (numeric) return `${numeric[3]}-${numeric[2].padStart(2, "0")}-${numeric[1].padStart(2, "0")}`;
  const dayMonth = label.match(/\b(\d{1,2})\s+([A-Za-z]+)\.?[,]?\s+(\d{4})\b/);
  if (dayMonth && monthNumbers[dayMonth[2].toLowerCase()]) {
    return `${dayMonth[3]}-${monthNumbers[dayMonth[2].toLowerCase()]}-${dayMonth[1].padStart(2, "0")}`;
  }
  const monthDay = label.match(/\b([A-Za-z]+)\.?\s+(\d{1,2}),?\s+(\d{4})\b/);
  if (monthDay && monthNumbers[monthDay[1].toLowerCase()]) {
    return `${monthDay[3]}-${monthNumbers[monthDay[1].toLowerCase()]}-${monthDay[2].padStart(2, "0")}`;
  }
  return null;
}

function isAnnual(label: string, period: string) {
  return /\b(?:financial year|fiscal year|calendar year|year ended|annual|12 months?)\b/i.test(label)
    || /\bFY\s*(?:19|20)\d{2}\b/i.test(label)
    || /\bFY\s*(?:19|20)\d{2}\b/i.test(period);
}

function sameAnnualPeriod(left: string, right: string) {
  const leftDate = sourceDate(left);
  const rightDate = sourceDate(right);
  return left.replace(/\s+/g, " ").trim().toLowerCase() === right.replace(/\s+/g, " ").trim().toLowerCase()
    || Boolean(leftDate && rightDate && leftDate === rightDate);
}

function matchingRows(rows: FinancialRow[], keys: string[], currency: string) {
  const acceptedKeys = new Set(keys.map((key) => key.toLowerCase()));
  return rows.filter((row) => acceptedKeys.has(row.row_key.toLowerCase())
    && (row.currency?.trim().toUpperCase() || "") === currency);
}

function matchingRow(rows: FinancialRow[], keys: string[], currency: string) {
  for (const key of keys) {
    const matches = matchingRows(rows, [key], currency);
    if (matches.length) return matches.length === 1 ? matches[0] : undefined;
  }
  return undefined;
}

function sameStatementSource(left: FinancialRow, right: FinancialRow) {
  const filename = left.source_filename?.trim();
  return Number.isInteger(left.document_id) && left.document_id > 0
    && left.document_id === right.document_id
    && Boolean(filename) && filename === right.source_filename?.trim();
}

type ScenarioSources = Record<string, FinancialRow[]>;

function inferScenarioBasis(rows: FinancialRow[], sources: ScenarioSources): ScenarioBasis {
  const pnl = rows.filter((row) => row.statement === "pnl");
  const revenueRows = pnl.filter((row) => row.row_key.toLowerCase() === "revenue");
  const ebitdaRows = pnl.filter((row) => row.row_key.toLowerCase() === "ebitda");
  const candidates: Array<{
    revenue: FinancialRow;
    ebitda: FinancialRow;
    currency: string;
    sameSourceDocument: boolean;
    method: NonNullable<ScenarioBasis["ebitdaMethod"]>;
    sourceRows: FinancialRow[];
  }> = [];

  for (const revenue of revenueRows) {
    const revenueLabel = sourceLabel(revenue);
    if (!isAnnual(revenueLabel, revenue.period)) continue;
    const currency = revenue.currency?.trim().toUpperCase() || "";
    for (const ebitda of ebitdaRows) {
      const ebitdaLabel = sourceLabel(ebitda);
      if (ebitda.period !== revenue.period
        || !isAnnual(ebitdaLabel, ebitda.period)
        || !sameAnnualPeriod(revenueLabel, ebitdaLabel)
        || (ebitda.currency?.trim().toUpperCase() || "") !== currency) continue;
      candidates.push({
        revenue,
        ebitda,
        currency,
        sameSourceDocument: sameStatementSource(revenue, ebitda),
        method: "reported",
        sourceRows: [ebitda],
      });
    }
  }

  // Match the backend EBITDA bridge for scenario prefill, but keep every input
  // inside the same uploaded source file, annual period and currency. This is
  // only a starting value; the scenario remains editable and separate from
  // report compilation.
  for (const revenue of revenueRows) {
    const revenueLabel = sourceLabel(revenue);
    const currency = revenue.currency?.trim().toUpperCase() || "";
    if (!isAnnual(revenueLabel, revenue.period)
      || ebitdaRows.some((row) => row.period === revenue.period)
      || !revenue.document_id
      || !revenue.source_filename?.trim()) continue;

    const sameSourceAnnualRow = (row: FinancialRow) => row.period === revenue.period
      && row.document_id === revenue.document_id
      && row.source_filename?.trim() === revenue.source_filename?.trim()
      && (row.currency?.trim().toUpperCase() || "") === currency
      && isAnnual(sourceLabel(row), row.period)
      && sameAnnualPeriod(revenueLabel, sourceLabel(row));
    const uniqueLine = (keys: string[]) => {
      const acceptedKeys = new Set(keys.map((key) => key.toLowerCase()));
      const matches = pnl.filter((row) => acceptedKeys.has(row.row_key.toLowerCase())
        && sameSourceAnnualRow(row));
      return matches.length === 1 ? matches[0] : undefined;
    };
    const depreciation = uniqueLine(["depreciation_amortisation", "depreciation"]);
    if (!depreciation) continue;

    const ebit = uniqueLine(["ebit", "operating_profit"]);
    if (ebit) {
      candidates.push({
        revenue,
        ebitda: { ...revenue, row_key: "ebitda", value: ebit.value + Math.abs(depreciation.value) },
        currency,
        sameSourceDocument: true,
        method: "derived_ebit",
        sourceRows: [ebit, depreciation],
      });
      continue;
    }

    if (requiresPbtBridgeReview(pnl, revenue.period)) continue;

    const pbt = uniqueLine(["pbt", "profit_before_tax", "net_profit_before_tax"]);
    const interestExpense = uniqueLine(["interest_expense"]);
    if (!pbt || !interestExpense) continue;

    const interestIncomeRows = pnl.filter((row) => row.row_key.toLowerCase() === "interest_income"
      && row.period === revenue.period);
    let interestIncome = 0;
    if (interestIncomeRows.length) {
      const sameSourceInterestIncome = interestIncomeRows.filter(sameSourceAnnualRow);
      if (sameSourceInterestIncome.length !== 1) continue;
      interestIncome = sameSourceInterestIncome[0].value;
    }
    candidates.push({
      revenue,
      ebitda: {
        ...revenue,
        row_key: "ebitda",
        value: pbt.value + Math.abs(depreciation.value) + Math.abs(interestExpense.value) - interestIncome,
      },
      currency,
      sameSourceDocument: true,
      method: "derived_pbt",
      sourceRows: [pbt, depreciation, interestExpense, ...interestIncomeRows.filter(sameSourceAnnualRow)],
    });
  }

  candidates.sort((a, b) => b.revenue.period.localeCompare(a.revenue.period, undefined, { numeric: true }));
  const latestPeriod = candidates[0]?.revenue.period;
  const latestCandidates = candidates.filter((candidate) => candidate.revenue.period === latestPeriod);
  const distinctLatestBases = new Set(latestCandidates.map((candidate) => {
    const periodDate = sourceDate(sourceLabel(candidate.revenue));
    const periodLabel = sourceLabel(candidate.revenue).replace(/\s+/g, " ").trim().toLowerCase();
    return JSON.stringify([
      candidate.revenue.value,
      candidate.ebitda.value,
      candidate.currency,
      periodDate ?? periodLabel,
    ]);
  }));
  const ambiguousPnl = distinctLatestBases.size > 1;
  const pnlSourceMismatch = latestCandidates.some((candidate) => !candidate.sameSourceDocument);
  const selected = ambiguousPnl || pnlSourceMismatch ? undefined : latestCandidates[0];
  const latestPair = latestCandidates[0];
  const pnlSourceFiles = [...new Set(latestCandidates.flatMap((candidate) => [
    candidate.revenue.source_filename?.trim(),
    candidate.ebitda.source_filename?.trim(),
  ]).filter((filename): filename is string => Boolean(filename)))].sort();
  const result: ScenarioBasis = {
    revenue: selected?.revenue.value ?? null,
    ebitda: selected?.ebitda.value ?? null,
    ebitdaMethod: selected?.method ?? null,
    depreciationSourceMismatch: false,
    cash: null,
    debt: null,
    operatingWorkingCapital: null,
    operatingCurrentAssets: null,
    operatingCurrentLiabilities: null,
    totalAssets: null,
    totalLiabilities: null,
    equity: null,
    fixedAssets: null,
    depreciationPct: null,
    ambiguousPnl,
    pnlSourceMismatch,
    currency: selected?.currency ?? (pnlSourceMismatch ? latestPair?.currency ?? "" : ""),
    pnlPeriod: selected
      ? sourceLabel(selected.revenue)
      : pnlSourceMismatch && latestPair ? sourceLabel(latestPair.revenue) : "",
    balanceSheetPeriod: "",
    debtMaturityUnspecified: false,
    cashReviewRequired: false,
    customerFundsPresent: false,
    pnlSource: selected?.revenue.source_filename ?? (pnlSourceMismatch
      ? `Source files: ${pnlSourceFiles.join(", ")}`
      : ""),
    balanceSheetSource: "",
    balanceSheetSourceMismatch: false,
    ambiguousBalanceSheetFields: [],
    missingBalanceSheetFields: [],
  };
  if (!selected || !Number.isFinite(selected.revenue.value) || selected.revenue.value <= 0) return result;
  sources.revenue = [selected.revenue];
  sources.ebitda = selected.sourceRows;
  sources.ebitda_margin_pct = [selected.revenue, ...selected.sourceRows];

  const depreciationRows = pnl.filter((row) => row.period === selected.revenue.period
    && sameAnnualPeriod(sourceLabel(row), result.pnlPeriod));
  const depreciationKeys = ["depreciation_amortisation", "depreciation"];
  const depreciation = matchingRow(
    depreciationRows.filter((row) => sameStatementSource(selected.revenue, row)),
    depreciationKeys,
    selected.currency,
  );
  if (depreciation) {
    result.depreciationPct = Math.abs(depreciation.value) / selected.revenue.value * 100;
    sources.depreciation_pct = [depreciation, selected.revenue];
  }
  else result.depreciationSourceMismatch = matchingRows(depreciationRows, depreciationKeys, selected.currency)
    .some((row) => !sameStatementSource(selected.revenue, row));

  const pnlEndDate = sourceDate(result.pnlPeriod);
  if (!pnlEndDate) return result;
  const balanceSheet = rows.filter((row) => row.statement === "bs"
    && row.period === selected.revenue.period
    && sourceDate(sourceLabel(row)) === pnlEndDate
    && (row.currency?.trim().toUpperCase() || "") === selected.currency);
  if (!balanceSheet.length) return result;
  const customerFundKeys = new Set(["customer_funds_cash", "customer_funds_current_deposits",
    "customer_funds_noncurrent_deposits", "customer_funds_liabilities"]);
  result.customerFundsPresent = balanceSheet.some((row) => customerFundKeys.has(row.row_key.toLowerCase()) && row.value !== 0);
  result.balanceSheetPeriod = sourceLabel(balanceSheet[0]);
  const balanceSheetSources = [...new Set(balanceSheet
    .map((row) => row.source_filename?.trim())
    .filter((filename): filename is string => Boolean(filename)))].sort();
  result.balanceSheetSource = balanceSheetSources.join(", ");
  const ambiguousFields = new Set<string>();
  const uniqueBalanceSheetRow = (keys: string[], field: string) => {
    const matches = matchingRows(balanceSheet, keys, selected.currency);
    if (matches.length > 1) ambiguousFields.add(field);
    return matches.length === 1 ? matches[0] : undefined;
  };

  const totalAssets = uniqueBalanceSheetRow(["total_assets"], "Total assets");
  const totalLiabilities = uniqueBalanceSheetRow(["total_liabilities"], "Total liabilities");
  const equity = uniqueBalanceSheetRow(["shareholders_equity", "net_assets"], "Equity / net assets");
  const fixedAssets = uniqueBalanceSheetRow(
    ["fixed_assets_net", "fixed_assets", "property_plant_equipment", "total_fixed_assets"],
    "Net fixed assets",
  );
  if (totalAssets) result.totalAssets = totalAssets.value;
  if (totalLiabilities) result.totalLiabilities = Math.abs(totalLiabilities.value);
  if (equity) result.equity = equity.value;
  if (fixedAssets) result.fixedAssets = fixedAssets.value;
  if (totalAssets) sources.opening_total_assets = [totalAssets];
  if (totalLiabilities) sources.opening_total_liabilities = [totalLiabilities];
  if (equity) sources.opening_equity = [equity];
  if (fixedAssets) sources.opening_fixed_assets = [fixedAssets];

  const cash = uniqueBalanceSheetRow(["cash_and_bank", "cash_and_equivalents", "cash"], "Cash and bank");
  result.cashReviewRequired = matchingRows(balanceSheet, ["cash_and_bank", "cash_and_equivalents", "cash"], selected.currency)
    .some((row) => row.value < 0) || ambiguousFields.has("Cash and bank");
  if (cash && cash.value >= 0) {
    result.cash = cash.value;
    sources.cash = [cash];
  }
  const statedDebt = uniqueBalanceSheetRow(["total_debt", "borrowings", "bank_debt"], "Interest-bearing debt");
  const shortDebt = uniqueBalanceSheetRow(["short_term_debt", "current_debt", "current_borrowings"], "Interest-bearing debt");
  const longDebt = uniqueBalanceSheetRow(["long_term_debt", "non_current_debt", "noncurrent_debt", "non_current_borrowings"], "Interest-bearing debt");
  const unspecifiedDebt = uniqueBalanceSheetRow(["debt_maturity_unspecified"], "Interest-bearing debt");
  if (!result.cashReviewRequired && !ambiguousFields.has("Interest-bearing debt")) {
    if (statedDebt) {
      result.debt = Math.abs(statedDebt.value);
      sources.debt = [statedDebt];
      result.debtMaturityUnspecified = Boolean(unspecifiedDebt || !shortDebt || !longDebt);
    } else if (unspecifiedDebt || (shortDebt && longDebt)) {
      sources.debt = [shortDebt, longDebt, unspecifiedDebt].filter((row): row is FinancialRow => row !== undefined);
      result.debt = [shortDebt, longDebt, unspecifiedDebt]
        .filter((row): row is FinancialRow => row !== undefined)
        .reduce((total, row) => total + Math.abs(row.value), 0);
      result.debtMaturityUnspecified = Boolean(unspecifiedDebt);
    }
  }

  const receivables = uniqueBalanceSheetRow(["trade_debtors", "accounts_receivable"], "Operating working-capital components");
  const inventory = uniqueBalanceSheetRow(["inventory", "stock"], "Operating working-capital components");
  const otherCurrentAssets = uniqueBalanceSheetRow(["other_current_assets"], "Operating working-capital components");
  const creditors = uniqueBalanceSheetRow(["trade_creditors", "accounts_payable"], "Operating working-capital components");
  const otherCurrentLiabilities = uniqueBalanceSheetRow(["other_current_liab"], "Operating working-capital components");
  if (!result.customerFundsPresent && !ambiguousFields.has("Operating working-capital components")
    && receivables && inventory && otherCurrentAssets && creditors && otherCurrentLiabilities) {
    result.operatingCurrentAssets = receivables.value + inventory.value + otherCurrentAssets.value;
    result.operatingCurrentLiabilities = Math.abs(creditors.value) + Math.abs(otherCurrentLiabilities.value);
    result.operatingWorkingCapital = receivables.value + inventory.value + otherCurrentAssets.value
      - Math.abs(creditors.value) - Math.abs(otherCurrentLiabilities.value);
    sources.opening_operating_current_assets = [receivables, inventory, otherCurrentAssets];
    sources.opening_operating_current_liabilities = [creditors, otherCurrentLiabilities];
    sources.operating_working_capital = [receivables, inventory, otherCurrentAssets, creditors, otherCurrentLiabilities];
    sources.operating_working_capital_pct = [receivables, inventory, otherCurrentAssets, creditors, otherCurrentLiabilities, selected.revenue];
    sources.operating_current_assets_pct = [receivables, inventory, otherCurrentAssets, selected.revenue];
    sources.operating_current_liabilities_pct = [creditors, otherCurrentLiabilities, selected.revenue];
    sources.opening_operating_current_assets = [receivables, inventory, otherCurrentAssets];
    sources.opening_operating_current_liabilities = [creditors, otherCurrentLiabilities];
  }
  // A matching date and currency do not establish a common reporting scope.
  // Only inspect rows actually used for opening figures, including components.
  const usedBalanceRows = Object.values(sources).flat().filter((row) => row.statement === "bs");
  if (usedBalanceRows.length > 1 && usedBalanceRows.some((row) => !sameStatementSource(usedBalanceRows[0], row))) {
    result.balanceSheetSourceMismatch = true;
    result.cash = result.debt = result.operatingWorkingCapital = null;
    result.operatingCurrentAssets = result.operatingCurrentLiabilities = null;
    result.totalAssets = result.totalLiabilities = result.equity = result.fixedAssets = null;
    result.debtMaturityUnspecified = false;
    for (const [key, sourceRows] of Object.entries(sources)) {
      if (sourceRows.some((row) => row.statement === "bs")) delete sources[key];
    }
  }
  result.ambiguousBalanceSheetFields = [...ambiguousFields].sort();
  const openingFields: Array<[number | null, string]> = [
    [result.cash, "Cash and bank"],
    [result.debt, "Interest-bearing debt"],
    [result.operatingWorkingCapital, "Operating working capital"],
    [result.totalAssets, "Total assets"],
    [result.totalLiabilities, "Total liabilities"],
    [result.equity, "Equity / net assets"],
    [result.fixedAssets, "Net fixed assets"],
    [result.operatingCurrentAssets, "Operating current assets excluding cash"],
    [result.operatingCurrentLiabilities, "Operating current liabilities"],
  ];
  result.missingBalanceSheetFields = openingFields
    .filter(([amount]) => amount === null)
    .map(([, label]) => label);
  return result;
}

function initialValues(basis: ScenarioBasis): FormValues {
  const value = (item: number | null) => item === null ? "" : String(item);
  const margin = basis.revenue && basis.ebitda !== null ? basis.ebitda / basis.revenue * 100 : null;
  const workingCapitalPct = basis.revenue && basis.operatingWorkingCapital !== null
    ? basis.operatingWorkingCapital / basis.revenue * 100 : null;
  const operatingCurrentAssetsPct = basis.revenue && basis.operatingCurrentAssets !== null
    ? basis.operatingCurrentAssets / basis.revenue * 100 : null;
  const operatingCurrentLiabilitiesPct = basis.revenue && basis.operatingCurrentLiabilities !== null
    ? basis.operatingCurrentLiabilities / basis.revenue * 100 : null;
  return {
    revenue: value(basis.revenue),
    ebitda: value(basis.ebitda),
    cash: value(basis.cash),
    debt: value(basis.debt),
    operating_working_capital: value(basis.operatingWorkingCapital),
    opening_operating_current_assets: value(basis.operatingCurrentAssets),
    opening_operating_current_liabilities: value(basis.operatingCurrentLiabilities),
    opening_total_assets: value(basis.totalAssets),
    opening_total_liabilities: value(basis.totalLiabilities),
    opening_equity: value(basis.equity),
    opening_fixed_assets: value(basis.fixedAssets),
    pnl_period: basis.pnlPeriod,
    balance_sheet_period: basis.balanceSheetPeriod,
    revenue_growth_pct: "0",
    ebitda_margin_pct: value(margin),
    depreciation_pct: value(basis.depreciationPct),
    cash_tax_rate_pct: "",
    minimum_cash_reserve: "",
    capex_pct: "",
    operating_working_capital_pct: value(workingCapitalPct),
    operating_current_assets_pct: value(operatingCurrentAssetsPct),
    operating_current_liabilities_pct: value(operatingCurrentLiabilitiesPct),
    interest_rate_pct: basis.debt === 0 ? "0" : "",
    annual_principal_repayment: basis.debt === 0 ? "0" : "",
    annual_new_borrowing: "0",
    annual_owner_capital_contributions: "0",
    annual_owner_distributions: "0",
    operating_schedule_enabled: "false",
    operating_schedule_initialized: "false",
    tax_interest_schedule_enabled: "false",
    tax_interest_schedule_initialized: "false",
    depreciation_schedule_enabled: "false",
    depreciation_schedule_initialized: "false",
    ...Object.fromEntries([1, 2, 3].map((year) => [`depreciation_year_${year}_depreciation_pct`, ""])),
    ...Object.fromEntries([1, 2, 3].flatMap((year) =>
      ["cash_tax_rate_pct", "interest_rate_pct"].map((key) => [`tax_interest_year_${year}_${key}`, ""]))),
    ...Object.fromEntries([1, 2, 3].flatMap((year) =>
      ["revenue_growth_pct", "ebitda_margin_pct", "capex_pct"].map((key) => [`operating_year_${year}_${key}`, ""]))),
    working_capital_schedule_enabled: "false",
    working_capital_schedule_initialized: "false",
    ...Object.fromEntries([1, 2, 3].flatMap((year) =>
      ["operating_current_assets_pct", "operating_current_liabilities_pct"].map((key) => [`working_capital_year_${year}_${key}`, ""]))),
    funding_schedule_enabled: "false",
    funding_schedule_initialized: "false",
    repayment_schedule_enabled: "false",
    repayment_schedule_initialized: "false",
    ...Object.fromEntries([1, 2, 3].flatMap((year) => [
      [`repayment_year_${year}_principal_repayment`, ""],
      [`repayment_year_${year}_owner_distributions`, "0"],
    ])),
    ...Object.fromEntries([1, 2, 3].flatMap((year) => [
      [`funding_year_${year}_new_borrowing`, "0"],
      [`funding_year_${year}_owner_capital_contributions`, "0"],
    ])),
    downside_sensitivity_enabled: "false",
    revenue_growth_reduction_pp: "",
    ebitda_margin_reduction_pp: "",
    interest_rate_increase_pp: "",
  };
}

function legacyScenarioBasisSignature(basis: ScenarioBasis) {
  return JSON.stringify({
    revenue: basis.revenue,
    ebitda: basis.ebitda,
    cash: basis.cash,
    debt: basis.debt,
    operatingWorkingCapital: basis.operatingWorkingCapital,
    depreciationPct: basis.depreciationPct,
    currency: basis.currency,
    pnlPeriod: basis.pnlPeriod,
    balanceSheetPeriod: basis.balanceSheetPeriod,
    debtMaturityUnspecified: basis.debtMaturityUnspecified,
    pnlSource: basis.pnlSource,
    balanceSheetSource: basis.balanceSheetSource,
  });
}

function previousScenarioBasisSignature(basis: ScenarioBasis) {
  const identity = Object.fromEntries(
    Object.entries(basis).filter(([key]) => key !== "ambiguousBalanceSheetFields"
      && key !== "pnlSourceMismatch" && key !== "ebitdaMethod" && key !== "depreciationSourceMismatch"
      && key !== "cashReviewRequired" && key !== "balanceSheetSourceMismatch"
      && (key !== "customerFundsPresent" || basis.customerFundsPresent)
      && key !== "operatingCurrentAssets" && key !== "operatingCurrentLiabilities"),
  );
  return JSON.stringify(identity);
}

function scenarioDraftMatchesBasis(
  basis: ScenarioBasis,
  draft: FinancialScenarioDraft | null,
  basisSignature: string,
) {
  if (!draft) return false;
  if (basis.cashReviewRequired && (draft.version === 1 || draft.version === 2)) return false;
  if (basis.customerFundsPresent && (draft.version === 1 || draft.version === 2)) return false;
  if (basis.customerFundsPresent && draft.result
    && (draft.calculation_payload?.base as { customer_funds_present?: unknown } | undefined)?.customer_funds_present !== true) return false;
  if (draft.version === 4 || draft.version === 3) return draft.basis_signature === basisSignature;
  if (draft.version === 2) return draft.basis_signature === previousScenarioBasisSignature(basis);
  return draft.version === 1 && draft.basis_signature === legacyScenarioBasisSignature(basis);
}

function scenarioBasisSignature(basis: ScenarioBasis) {
  const identity = Object.fromEntries(
    Object.entries(basis).filter(([key]) => key !== "ambiguousBalanceSheetFields"
      && key !== "pnlSourceMismatch" && key !== "ebitdaMethod" && key !== "depreciationSourceMismatch"
      && (key !== "cashReviewRequired" || basis.cashReviewRequired)
      && (key !== "balanceSheetSourceMismatch" || basis.balanceSheetSourceMismatch)
      && (key !== "customerFundsPresent" || basis.customerFundsPresent)),
  );
  return JSON.stringify(identity);
}

const requiredBaseFields = [
  ["revenue", "Base annual revenue"],
  ["ebitda", "Base annual EBITDA"],
  ["cash", "Opening cash and bank"],
  ["debt", "Opening interest-bearing debt"],
  ["operating_working_capital", "Opening operating working capital"],
] as const;

const balanceSheetBaseFields = [
  ["opening_total_assets", "Opening total assets"],
  ["opening_total_liabilities", "Opening total liabilities"],
  ["opening_equity", "Opening shareholders' equity / net assets"],
  ["opening_fixed_assets", "Opening net fixed assets"],
  ["opening_operating_current_assets", "Opening operating current assets excluding cash"],
  ["opening_operating_current_liabilities", "Opening operating current liabilities"],
] as const;

const assumptionFields = [
  ["revenue_growth_pct", "Annual revenue growth", -100, 200, "Revenue change in each forecast year."],
  ["ebitda_margin_pct", "EBITDA margin", -200, 200, "May start from the matched historical margin; edit for your scenario."],
  ["depreciation_pct", "Depreciation and amortisation / revenue", 0, 200, "Used to estimate EBIT for the cash-tax calculation."],
  ["cash_tax_rate_pct", "Cash tax rate", 0, 100, "Applied to positive EBIT after modelled interest."],
  ["capex_pct", "Capital expenditure / revenue", 0, 200, "Enter a supported capex assumption; investing cash flow is not used as a proxy."],
  ["operating_working_capital_pct", "Operating working capital / revenue", -200, 200, "Excludes cash and interest-bearing debt."],
  ["interest_rate_pct", "Annual interest rate", 0, 100, "Interest is estimated on average opening and closing debt, including new borrowing."],
  ["annual_principal_repayment", "Annual principal repayment", 0, undefined, "Capped at opening debt. New borrowing can be repaid from the following year."],
  ["annual_new_borrowing", "Annual new borrowing", 0, undefined, "Cash borrowed in each forecast year. Enter 0 if none is planned. Funding is never added automatically."],
  ["annual_owner_capital_contributions", "Annual owner capital contributions", 0, undefined, "Cash contributed as equity each year. Enter 0 if none is planned."],
  ["annual_owner_distributions", "Annual owner distributions or dividends", 0, undefined, "Cash distributions reduce cash and retained equity in this case."],
] as const;

const balanceSheetWorkingCapitalAssumptionFields = [
  ["operating_current_assets_pct", "Operating current assets / revenue", 0, 200, "Forecast gross non-cash operating current assets for the selected balance sheet."],
  ["operating_current_liabilities_pct", "Operating current liabilities / revenue", 0, 200, "Forecast gross operating current liabilities for the selected balance sheet."],
] as const;

const operatingScheduleFields = [
  ["revenue_growth_pct", "revenue growth", -100, 200],
  ["ebitda_margin_pct", "EBITDA margin", -200, 200],
  ["capex_pct", "capital expenditure / revenue", 0, 200],
] as const;

function visibleRecurringAssumptions(values: FormValues) {
  return assumptionFields.filter(([key]) =>
    (values.funding_schedule_enabled !== "true" || !["annual_new_borrowing", "annual_owner_capital_contributions"].includes(key))
    && (values.repayment_schedule_enabled !== "true" || !["annual_principal_repayment", "annual_owner_distributions"].includes(key))
    && (values.working_capital_schedule_enabled !== "true" || key !== "operating_working_capital_pct")
    && (values.operating_schedule_enabled !== "true" || !operatingScheduleFields.some(([field]) => field === key))
    && (values.depreciation_schedule_enabled !== "true" || key !== "depreciation_pct")
    && (values.tax_interest_schedule_enabled !== "true" || !["cash_tax_rate_pct", "interest_rate_pct"].includes(key)));
}

function missingScenarioInputs(values: FormValues): Array<{ key: string; label: string; id: string }> {
  const fields = [
    ...requiredBaseFields.map(([key, label]) => ({ key: String(key), label: String(label) })),
    ...visibleRecurringAssumptions(values).map(([key, label]) => ({ key: String(key), label: String(label) })),
  ];
  for (const year of [1, 2, 3]) {
    const add = (prefix: string, items: ReadonlyArray<readonly [string, string, ...unknown[]]>) => {
      for (const [key, label] of items) fields.push({ key: `${prefix}_year_${year}_${key}`, label: `Year ${year} ${label}` });
    };
    if (values.operating_schedule_enabled === "true") add("operating", operatingScheduleFields);
    if (values.tax_interest_schedule_enabled === "true") add("tax_interest", [["cash_tax_rate_pct", "cash tax rate"], ["interest_rate_pct", "interest rate"]]);
    if (values.depreciation_schedule_enabled === "true") add("depreciation", [["depreciation_pct", "depreciation and amortisation / revenue"]]);
    if (values.working_capital_schedule_enabled === "true") add("working_capital", balanceSheetWorkingCapitalAssumptionFields);
    if (values.funding_schedule_enabled === "true") add("funding", [["new_borrowing", "new borrowing"], ["owner_capital_contributions", "owner capital contributions"]]);
    if (values.repayment_schedule_enabled === "true") add("repayment", [["principal_repayment", "principal repayment"], ["owner_distributions", "owner distributions"]]);
  }
  const downsideIds: Record<string, string> = {
    revenue_growth_reduction_pp: "scenario-revenue-growth-reduction-pp",
    ebitda_margin_reduction_pp: "scenario-ebitda-margin-reduction-pp",
    interest_rate_increase_pp: "scenario-interest-rate-increase-pp",
  };
  if (values.downside_sensitivity_enabled === "true") fields.push(
    { key: "revenue_growth_reduction_pp", label: "Revenue growth reduction" },
    { key: "ebitda_margin_reduction_pp", label: "EBITDA margin reduction" },
    { key: "interest_rate_increase_pp", label: "Annual interest-rate increase" },
  );
  return fields.filter(({ key }) => numeric(values[key] ?? "") === null)
    .map((field) => ({ ...field, id: downsideIds[field.key] ?? `scenario-${field.key}` }));
}

function marginFromBaseFigures(values: FormValues) {
  const revenue = numeric(values.revenue);
  const ebitda = numeric(values.ebitda);
  if (revenue === null || revenue <= 0 || ebitda === null) return null;
  return Math.round((ebitda / revenue) * 1000) / 10;
}

function workingCapitalFromGrossAssumptions(values: FormValues) {
  const assets = numeric(values.operating_current_assets_pct ?? "");
  const liabilities = numeric(values.operating_current_liabilities_pct ?? "");
  if (assets === null || liabilities === null || assets < 0 || assets > 200 || liabilities < 0 || liabilities > 200) return null;
  return Number((assets - liabilities).toPrecision(12));
}

const incomeProjectionRows: Array<[keyof ScenarioProjection, string]> = [
  ["revenue", "Revenue"],
  ["ebitda", "EBITDA"],
  ["depreciation_amortisation", "Depreciation and amortisation"],
  ["ebit", "EBIT"],
  ["interest_expense", "Interest expense"],
  ["profit_before_tax", "Profit before tax"],
  ["estimated_cash_tax", "Estimated cash tax"],
  ["net_profit_after_tax", "Indicative net profit after tax"],
];

const cashFlowProjectionRows: Array<[keyof ScenarioProjection, string]> = [
  ["cash_flow_from_operations", "Net cash from operating activities"],
  ["cash_flow_from_investing", "Net cash from investing activities"],
  ["cash_flow_from_financing", "Net cash from financing activities"],
  ["new_borrowing", "New borrowing received"],
  ["owner_capital_contributions", "Owner capital contributions received"],
  ["net_cash_movement", "Net increase / (decrease) in cash"],
  ["change_in_operating_working_capital", "Change in operating working capital"],
  ["closing_operating_working_capital", "Closing operating working capital"],
  ["cash_flow_before_capex", "Cash flow before capital expenditure (after interest)"],
  ["capital_expenditure", "Capital expenditure"],
  ["cash_available_for_debt_service", "Cash available for debt service"],
];

const debtProjectionRows: Array<[keyof ScenarioProjection, string]> = [
  ["opening_interest_bearing_debt", "Opening interest-bearing debt"],
  ["new_borrowing", "New borrowing received"],
  ["interest", "Interest"],
  ["principal_repayment", "Principal repayment"],
  ["owner_distributions", "Owner distributions or dividends"],
  ["modelled_debt_service", "Modelled debt service"],
  ["opening_cash", "Opening cash and bank"],
  ["closing_cash", "Closing cash position"],
  ["closing_cash_shortfall", "Year-end cash shortfall"],
  ["closing_interest_bearing_debt", "Closing interest-bearing debt"],
  ["net_debt", "Net debt / (net cash)"],
];

const indicatorRows: Array<[keyof ScenarioProjection, string]> = [
  ["closing_gross_debt_to_ebitda", "Closing gross debt / EBITDA"],
  ["closing_net_debt_to_ebitda", "Closing net debt / EBITDA (negative = net cash)"],
  ["ebit_to_modelled_interest_cover", "EBIT / modelled interest"],
  ["cash_available_to_debt_service_coverage", "Cash available / modelled debt service"],
];

const sensitivityComparisonRows = [
  ["closing_cash", "Closing cash position", "amount"],
  ["closing_interest_bearing_debt", "Closing interest-bearing debt", "amount"],
  ["net_debt", "Net debt / (net cash)", "amount"],
  ["cash_available_for_debt_service", "Cash available for debt service", "amount"],
  ["cash_available_to_debt_service_coverage", "Cash available / modelled debt service", "ratio"],
] as const;

const storedProjectionAmounts: Array<keyof ScenarioProjection> = [
  "revenue", "ebitda", "ebit", "depreciation_amortisation", "interest_expense",
  "profit_before_tax", "estimated_cash_tax", "net_profit_after_tax", "change_in_operating_working_capital",
  "closing_operating_working_capital",
  "cash_flow_before_capex", "cash_flow_from_operations", "cash_flow_from_investing",
  "cash_flow_from_financing", "capital_expenditure", "cash_available_for_debt_service",
  "interest", "principal_repayment", "owner_distributions", "modelled_debt_service", "net_cash_movement",
  "opening_cash", "closing_cash", "closing_interest_bearing_debt",
];

const storedProjectionIndicators: Array<keyof ScenarioProjection> = [
  "closing_gross_debt_to_ebitda", "closing_net_debt_to_ebitda",
  "ebit_to_modelled_interest_cover", "cash_available_to_debt_service_coverage",
];

function isStoredScenarioCoreResult(value: unknown): value is ScenarioCoreResult {
  if (!value || typeof value !== "object") return false;
  const result = value as Record<string, unknown>;
  // Older results lack the negative-equity review. Restore their inputs and
  // require recalculation before presenting the results as current.
  if (result.equity_review_version !== 1
    || !(result.currency === null || typeof result.currency === "string")
    || !(result.pnl_period === null || typeof result.pnl_period === "string")
    || !(result.balance_sheet_period === null || typeof result.balance_sheet_period === "string")
    || !Array.isArray(result.projections) || result.projections.length !== 3
    || !Array.isArray(result.alerts) || !Array.isArray(result.warnings)
    || !result.warnings.every((warning) => typeof warning === "string")) return false;
  if (result.cash_reserve !== undefined) {
    if (!result.cash_reserve || typeof result.cash_reserve !== "object") return false;
    const reserve = result.cash_reserve as Record<string, unknown>;
    const finite = (number: unknown) => typeof number === "number" && Number.isFinite(number);
    if (!finite(reserve.minimum_cash_reserve) || Number(reserve.minimum_cash_reserve) < 0
      || !Array.isArray(reserve.years) || reserve.years.length !== 3
      || !reserve.years.every((item, index) => item && typeof item === "object"
        && item.year === index + 1 && finite(item.year_end_headroom) && finite(item.year_end_reserve_gap)
        && (item.lowest_month_end_headroom === null || finite(item.lowest_month_end_headroom))
        && (item.lowest_month_end_reserve_gap === null || finite(item.lowest_month_end_reserve_gap))
        && (item.first_month_below_reserve === undefined || item.first_month_below_reserve === null
          || (Number.isInteger(item.first_month_below_reserve) && item.first_month_below_reserve >= 1 && item.first_month_below_reserve <= 12))
        && (item.lowest_month === null || (Number.isInteger(item.lowest_month) && item.lowest_month >= 1 && item.lowest_month <= 12)))) return false;
  }
  const projectionsValid = result.projections.every((item) => {
    if (!item || typeof item !== "object") return false;
    const projection = item as Record<string, unknown>;
    return typeof projection.year === "number"
      && (projection.period_label === undefined
        || (typeof projection.period_label === "string" && projection.period_label.length <= 100))
      && storedProjectionAmounts.every((key) => typeof projection[key] === "number" && Number.isFinite(projection[key]))
      && (projection.net_debt === null || (typeof projection.net_debt === "number" && Number.isFinite(projection.net_debt)))
      && storedProjectionIndicators.every((key) => projection[key] === null
        || (typeof projection[key] === "number" && Number.isFinite(projection[key])));
  });
  // Older saved results could treat an unfunded cash deficit as net debt.
  // Require a fresh calculation before displaying any such result.
  const netDebtValid = projectionsValid && hasConsistentNetDebtAfterCashShortfall(result.projections);
  const alertsValid = result.alerts.every((item) => item && typeof item === "object"
    && typeof (item as Record<string, unknown>).year === "number"
    && typeof (item as Record<string, unknown>).key === "string"
    && typeof (item as Record<string, unknown>).message === "string");
  const balanceSheet = result.balance_sheet_projection;
  const balanceSheetRecord = balanceSheet && typeof balanceSheet === "object"
    ? balanceSheet as Record<string, unknown> : null;
  const balanceSheetValid = Boolean(balanceSheetRecord
    && typeof balanceSheetRecord.available === "boolean"
    && typeof balanceSheetRecord.status === "string"
    && Array.isArray(balanceSheetRecord.missing_inputs)
    && (balanceSheetRecord.opening_balance_difference === null
      || (typeof balanceSheetRecord.opening_balance_difference === "number" && Number.isFinite(balanceSheetRecord.opening_balance_difference)))
    && (balanceSheetRecord.opening_balance_tolerance === null
      || (typeof balanceSheetRecord.opening_balance_tolerance === "number" && Number.isFinite(balanceSheetRecord.opening_balance_tolerance)))
    && Array.isArray(balanceSheetRecord.projections)
    && balanceSheetRecord.projections.every((item) => item && typeof item === "object"
      && Object.values(item as Record<string, unknown>).every((field) => typeof field === "string"
        || (typeof field === "number" && Number.isFinite(field)))
      && typeof (item as Record<string, unknown>).closing_operating_current_assets === "number"
      && Number.isFinite((item as Record<string, unknown>).closing_operating_current_assets)
      && typeof (item as Record<string, unknown>).closing_operating_current_liabilities === "number"
      && Number.isFinite((item as Record<string, unknown>).closing_operating_current_liabilities)
      && (!balanceSheetRecord.available || (
        typeof (item as Record<string, unknown>).other_assets_held_constant === "number"
        && typeof (item as Record<string, unknown>).other_liabilities_held_constant === "number"
      ))));
  return projectionsValid && netDebtValid && alertsValid && balanceSheetValid;
}

function isStoredScenarioResult(value: unknown): value is ScenarioResult {
  if (!isStoredScenarioCoreResult(value)) return false;
  const result = value as ScenarioResult;
  if (result.downside_sensitivity === undefined) return true;
  const comparison = result.downside_sensitivity;
  return Boolean(comparison && typeof comparison === "object"
    && comparison.changes && typeof comparison.changes === "object"
    && Number.isFinite(comparison.changes.revenue_growth_percentage_points)
    && Number.isFinite(comparison.changes.ebitda_margin_percentage_points)
    && Number.isFinite(comparison.changes.interest_rate_percentage_points)
    && isStoredScenarioCoreResult(comparison.result));
}

function restoredScenarioValues(basis: ScenarioBasis, draft: FinancialScenarioDraft | null, basisSignature: string): FormValues {
  const values = initialValues(basis);
  if (!scenarioDraftMatchesBasis(basis, draft, basisSignature) || !draft
    || !draft.values || typeof draft.values !== "object") return values;
  for (const key of Object.keys(values)) {
    const savedValue = draft.values[key];
    if (typeof savedValue === "string" && savedValue.length <= 100) values[key] = savedValue;
  }
  // Earlier drafts stored yearly funding without an initialization flag.
  if (draft.values.funding_schedule_initialized === undefined
    && (draft.values.funding_schedule_enabled === "true" || [1, 2, 3].some((year) =>
      ["new_borrowing", "owner_capital_contributions"].some((key) =>
        (numeric(draft.values[`funding_year_${year}_${key}`] ?? "") ?? 0) !== 0)))) {
    values.funding_schedule_initialized = "true";
  }
  return values;
}

function numeric(value: string) {
  if (!value.trim()) return null;
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

function amount(value: number, currency: string) {
  if (!currency) return `${value.toLocaleString("en-NZ", { maximumFractionDigits: 0 })} (currency not identified)`;
  try {
    return new Intl.NumberFormat("en-NZ", { style: "currency", currency, maximumFractionDigits: 0 }).format(value);
  } catch {
    return `${currency} ${value.toLocaleString("en-NZ", { maximumFractionDigits: 0 })}`;
  }
}

function balanceCheckAmount(value: number, currency: string) {
  if (currency) {
    try {
      return new Intl.NumberFormat("en-NZ", {
        style: "currency", currency, minimumFractionDigits: 0, maximumFractionDigits: 2,
      }).format(value);
    } catch { /* Preserve the supplied currency label below. */ }
  }
  return `${value.toLocaleString("en-NZ", { maximumFractionDigits: 2 })} ${currency || "(currency not identified)"}`;
}

// Match the model's opening checks. These are input checks only, and do not
// establish that the source classifications or forecast are correct.
function openingInputChecks(values: FormValues) {
  const keys = ["opening_total_assets", "opening_total_liabilities", "opening_equity",
    "opening_fixed_assets", "opening_operating_current_assets", "opening_operating_current_liabilities",
    "cash", "debt", "operating_working_capital"] as const;
  const parsed = keys.map((key) => numeric(values[key] ?? ""));
  if (parsed.some((value) => value === null)) return { kind: "incomplete" as const };
  const [assets, liabilitiesInput, equity, fixed, currentAssets, currentLiabilities, cash, debt, workingCapital] = parsed as number[];
  const liabilities = Math.abs(liabilitiesInput);
  const tolerance = Math.max(1, assets * 0.005);
  const balanceDifference = assets - liabilities - equity;
  const workingCapitalDifference = currentAssets - currentLiabilities - workingCapital;
  const assetComponents = cash + currentAssets + fixed;
  const liabilityComponents = currentLiabilities + debt;
  const otherAssets = assets - cash - currentAssets - fixed;
  const otherLiabilities = liabilities - currentLiabilities - debt;
  if (![tolerance, balanceDifference, workingCapitalDifference, assetComponents, liabilityComponents, otherAssets, otherLiabilities].every(Number.isFinite)) {
    return { kind: "range" as const };
  }
  return {
    kind: "checked" as const, tolerance, balanceDifference, workingCapitalDifference, otherAssets, otherLiabilities,
    invalidSigns: assets <= 0 || fixed < 0 || currentAssets < 0 || currentLiabilities < 0 || cash < 0 || debt < 0,
    balanceMismatch: Math.abs(balanceDifference) > tolerance,
    workingCapitalMismatch: Math.abs(workingCapitalDifference) > tolerance,
    componentMismatch: Math.round((assets - cash - currentAssets - fixed) * 100) < 0
      || Math.round((liabilities - currentLiabilities - debt) * 100) < 0,
  };
}

function OpeningInputReview({ values, currency }: { values: FormValues; currency: string }) {
  const check = openingInputChecks(values);
  return <section className="field-note" aria-label="Opening balance input checks">
    <strong>Opening balance input checks</strong>
    {check.kind === "incomplete" ? <p>Complete the opening totals and working-capital components to check the balances. You can still run income and cash-flow projections without the optional totals.</p>
      : check.kind === "range" ? <p>These amounts exceed the supported calculation range. Check the source units and figures.</p>
      : <>
        <p>Assets less liabilities and equity: {balanceCheckAmount(check.balanceDifference, currency)}. Working-capital difference: {balanceCheckAmount(check.workingCapitalDifference, currency)}. Review tolerance: {balanceCheckAmount(check.tolerance, currency)}.</p>
        <p>Opening assets outside the selected categories: {balanceCheckAmount(check.otherAssets, currency)}.
          {" "}Opening liabilities outside the selected categories: {balanceCheckAmount(check.otherLiabilities, currency)}.
          {" "}The forecast holds any remaining balances constant once the categories reconcile.</p>
        {check.invalidSigns && <p>Check the signs of assets, cash, debt and gross operating balances.</p>}
        {check.balanceMismatch && <p>Assets do not match liabilities plus equity. Check the same-date source totals.</p>}
        {check.workingCapitalMismatch && <p>Operating current assets less operating current liabilities do not match opening operating working capital. Check the classifications and signs.</p>}
        {check.componentMismatch && <p>Cash, operating current assets and fixed assets must fit within total assets without overlap. Operating current liabilities and debt must fit within total liabilities without overlap.</p>}
        {!check.invalidSigns && !check.balanceMismatch && !check.workingCapitalMismatch && !check.componentMismatch &&
          <p>{Math.round(check.balanceDifference * 100) !== 0 || Math.round(check.workingCapitalDifference * 100) !== 0
            ? "Differences are within the model review tolerance. Check the source and rounding before relying on the forecast."
            : "Opening arithmetic is within tolerance. Check the source classifications before relying on the forecast."}</p>}
      </>}
    <p className="field-hint">These checks use entered figures. The full model checks forecast assumptions when you run it.</p>
  </section>;
}

function forecastPeriodLabel(projection: { year: number; period_label?: string }) {
  return projection.period_label?.trim() || `Forecast year ${projection.year}`;
}

const balanceSheetStatusCopy: Record<string, { label: string; guidance: string }> = {
  incomplete_opening_balance_sheet: {
    label: "opening balance sheet is incomplete",
    guidance: "Add total assets, liabilities, equity and net fixed assets from the same statement date, or use the income and cash-flow projections only.",
  },
  opening_balance_sheet_outside_numeric_range: {
    label: "opening figures exceed the supported numeric range",
    guidance: "Check the statement's units and scale, then review the opening totals. Income and cash-flow projections remain available.",
  },
  unbalanced_opening_balance_sheet: {
    label: "opening balance sheet needs reconciliation",
    guidance: "Assets do not equal liabilities plus equity within the review tolerance. Check the source totals, signs and rounding.",
  },
  invalid_opening_balance_sheet: {
    label: "opening balance sheet has invalid totals",
    guidance: "Total assets must be positive and net fixed assets cannot be negative. Check the source amounts and signs.",
  },
  inconsistent_opening_balance_sheet_components: {
    label: "opening components do not fit the balance-sheet totals",
    guidance: "Check that cash, operating current assets and fixed assets fit within total assets without overlap, and operating liabilities and debt fit within total liabilities without overlap.",
  },
  incomplete_opening_operating_working_capital_components: {
    label: "opening operating balances are incomplete",
    guidance: "Add operating current assets and liabilities from the same date. Net working capital alone cannot determine both gross balances.",
  },
  inconsistent_opening_operating_working_capital_components: {
    label: "opening working-capital figures do not reconcile",
    guidance: "Opening operating current assets less operating current liabilities must agree with the entered net working capital. Check classifications and signs.",
  },
  invalid_opening_operating_working_capital_components: {
    label: "opening operating balances include a negative amount",
    guidance: "Operating current assets and liabilities cannot be negative. Check the source balances and signs.",
  },
  incomplete_projected_operating_working_capital_components: {
    label: "forecast operating balances are incomplete",
    guidance: "Enter separate forecast percentages for operating current assets and liabilities to produce the selected balance sheet.",
  },
  inconsistent_projected_operating_working_capital_components: {
    label: "forecast working-capital assumptions do not reconcile",
    guidance: "Align the forecast current-asset and current-liability percentages with the net working-capital change used in cash flow.",
  },
  projected_fixed_assets_below_zero: {
    label: "forecast net fixed assets fall below zero",
    guidance: "Review the opening fixed assets, depreciation and capital expenditure assumptions.",
  },
  projected_negative_closing_cash: {
    label: "forecast closing cash falls below zero",
    guidance: "Review the entered borrowing, owner contributions and repayments. The model does not automatically fund a shortfall or add an overdraft.",
  },
  projected_balance_sheet_outside_numeric_range: {
    label: "forecast figures exceed the supported numeric range",
    guidance: "Check the statement's units and scale, then review the forecast assumptions. Income and cash-flow projections remain available.",
  },
  projected_balance_sheet_does_not_balance: {
    label: "forecast balance sheet needs reconciliation",
    guidance: "The projected accounting identity does not balance within tolerance. Review the opening balances and working-capital assumptions.",
  },
};

function balanceSheetStatusLabel(status: string) {
  return balanceSheetStatusCopy[status]?.label ?? status.replaceAll("_", " ");
}

function balanceSheetStatusGuidance(status: string) {
  return balanceSheetStatusCopy[status]?.guidance
    ?? "Review the opening balances and forecast assumptions. Income and cash-flow projections remain available.";
}

function percentagePointChange(value: number) {
  const sign = value > 0 ? "+" : value < 0 ? "−" : "";
  return `${sign}${Math.abs(value).toLocaleString("en-NZ", { maximumFractionDigits: 1 })} pp`;
}

export function FinancialScenario({
  rows,
  draft = null,
  onDraftChange,
  includeInReportAvailable = false,
  creditScopeAvailable = false,
  openRequest = 0,
}: {
  rows: FinancialRow[];
  draft?: FinancialScenarioDraft | null;
  onDraftChange?: (draft: FinancialScenarioDraft) => void;
  includeInReportAvailable?: boolean;
  creditScopeAvailable?: boolean;
  openRequest?: number;
}) {
  const sources: ScenarioSources = {};
  const basis = inferScenarioBasis(rows, sources);
  const basisSignature = scenarioBasisSignature(basis);
  const [restoreRevision, setRestoreRevision] = useState(0);
  const checkpoints = draft?.checkpoints;
  const updateDraft = useCallback((next: FinancialScenarioDraft) => {
    onDraftChange?.({ ...next, checkpoints: next.checkpoints ?? checkpoints ?? [] });
  }, [onDraftChange, checkpoints]);
  function restoreCheckpoint(next: FinancialScenarioDraft) {
    updateDraft(next);
    setRestoreRevision((revision) => revision + 1);
  }
  return <FinancialScenarioForm
    key={`${basisSignature}:${restoreRevision}`}
    basis={basis}
    sources={sources}
    basisSignature={basisSignature}
    pbtBridgeReviewRequired={rows.some((row) => row.statement === "pnl"
      && ["pbt", "profit_before_tax", "net_profit_before_tax"].includes(row.row_key.toLowerCase())
      && requiresPbtBridgeReview(rows, row.period))}
    draft={draft}
    onDraftChange={updateDraft}
    onRestoreCheckpoint={restoreCheckpoint}
    includeInReportAvailable={includeInReportAvailable}
    creditScopeAvailable={creditScopeAvailable}
    openRequest={openRequest}
  />;
}

function ScenarioFieldSource({ rows, value, initial, currency, percentage = false }: {
  rows?: FinancialRow[];
  value: string;
  initial: string;
  currency: string;
  percentage?: boolean;
}) {
  if (!rows?.length) return null;
  const matches = numeric(value ?? "") === numeric(initial ?? "");
  const initialNumber = numeric(initial ?? "");
  const initialLabel = initialNumber === null ? "unavailable" : percentage
    ? `${initialNumber.toLocaleString("en-NZ", { maximumFractionDigits: 6 })}%`
    : balanceCheckAmount(initialNumber, currency);
  return <div className="field-hint scenario-field-source">
    <p>{matches ? "Matches source prefill" : "Differs from source prefill"} · Initial value {initialLabel}</p>
    <details>
      <summary>View source {rows.length === 1 ? "line" : `lines (${rows.length})`}</summary>
      <ul>{rows.map((row, index) => {
        const label = `${row.raw_label || row.row_label || row.row_key.replaceAll("_", " ")} · ${balanceCheckAmount(row.value, row.currency || "")}`;
        const page = Number.isInteger(row.source_page) && (row.source_page ?? 0) > 0 ? row.source_page : undefined;
        const href = `/api/backend/wizard/document/${row.document_id}/source${page ? `#page=${page}` : ""}`;
        return <li key={`${row.document_id}-${row.row_key}-${page ?? "file"}-${index}`}>
          {Number.isInteger(row.document_id) && row.document_id > 0
            ? <a href={href} target="_blank" rel="noreferrer">{label}</a> : <span>{label}</span>}
          {` · ${row.source_filename || "Source file"}${page ? ` · page ${page}` : ""}`}
        </li>;
      })}</ul>
    </details>
  </div>;
}

function ScenarioCheckpoints({ draft, basisSignature, canSave, onChange, onRestore }: {
  draft: FinancialScenarioDraft | null;
  basisSignature: string;
  canSave: boolean;
  onChange: (draft: FinancialScenarioDraft) => void;
  onRestore: (draft: FinancialScenarioDraft) => void;
}) {
  const checkpoints = draft?.checkpoints ?? [];
  const [name, setName] = useState("");
  const [confirmName, setConfirmName] = useState<string | null>(null);
  const [comparisons, setComparisons] = useState<CheckpointComparison[] | null>(null);
  const [assumptionYear, setAssumptionYear] = useState(1);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const requestRevision = useRef(0);
  const currentDraft = useRef(draft);
  useEffect(() => { currentDraft.current = draft; }, [draft]);
  useEffect(() => () => { requestRevision.current += 1; }, []);

  const compatible = checkpoints.filter((item) => item.basis_signature === basisSignature);
  const comparisonDrivers = comparisons?.map((item) => checkpointDrivers(item.payload, assumptionYear));
  function replaceCheckpoints(items: ScenarioCheckpoint[]) {
    if (!draft) return;
    requestRevision.current += 1;
    setComparisons(null);
    setConfirmName(null);
    setMessage("");
    onChange({ ...draft, checkpoints: items });
  }
  function save() {
    const label = name.trim();
    if (!draft?.calculation_payload || !canSave) return;
    if (!label || label.length > 60 || checkpoints.some((item) => item.name.toLowerCase() === label.toLowerCase())) {
      setMessage("Enter a unique checkpoint name of up to 60 characters.");
      return;
    }
    replaceCheckpoints([...checkpoints, {
      name: label, basis_signature: basisSignature, values: { ...draft.values },
      calculation_payload: draft.calculation_payload,
    }]);
    setName("");
    setMessage("Checkpoint added. Your application will save automatically.");
  }
  async function compare() {
    const revision = ++requestRevision.current;
    setBusy(true);
    setMessage("");
    setComparisons(null);
    try {
      const results = await Promise.all(compatible.map(async (item) => {
        const result = await postJson<ScenarioResult>("/wizard/financial-scenario", item.calculation_payload);
        if (!isStoredScenarioResult(result)) throw new Error("A checkpoint could not be recalculated.");
        return { name: item.name, payload: item.calculation_payload, result };
      }));
      if (revision === requestRevision.current) setComparisons(results);
    } catch {
      if (revision === requestRevision.current) setMessage("The checkpoints could not be recalculated. Please try again.");
    } finally {
      if (revision === requestRevision.current) setBusy(false);
    }
  }
  async function restore(item: ScenarioCheckpoint) {
    if (!draft || item.basis_signature !== basisSignature) return;
    if (confirmName !== item.name) {
      setConfirmName(item.name);
      setMessage("Restoring replaces the current inputs and removes any report appendix selection.");
      return;
    }
    const previous = draft;
    const revision = ++requestRevision.current;
    setBusy(true);
    setMessage("");
    try {
      const result = await postJson<ScenarioResult>("/wizard/financial-scenario", item.calculation_payload);
      if (revision !== requestRevision.current) return;
      if (currentDraft.current !== previous) {
        setMessage("The active scenario changed. Review it and try restoring again.");
        setConfirmName(null);
        return;
      }
      if (!isStoredScenarioResult(result)) throw new Error("Invalid result");
      onRestore({
        version: 4, basis_signature: item.basis_signature, values: { ...item.values },
        result, calculation_payload: item.calculation_payload,
        monthly_timing_schedule: readMonthlySchedule(item.calculation_payload.monthly_cash_timing_schedule),
        include_in_report: false, checkpoints,
      });
    } catch {
      if (revision === requestRevision.current) setMessage("The checkpoint could not be restored. Please try again.");
    } finally {
      if (revision === requestRevision.current) setBusy(false);
    }
  }
  function downloadComparison() {
    if (!comparisons) return;
    const blob = new Blob([checkpointComparisonCsv(comparisons)], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "accountiq-scenario-comparison.csv";
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return <section className="field-note" aria-label="Scenario checkpoints">
    <h5>Save and compare scenarios</h5>
    <p>Save up to three named cases from calculated results. Checkpoints stay in this application and are never added to a report automatically.</p>
    <label>Checkpoint name
      <input value={name} maxLength={60} onChange={(event) => setName(event.target.value)}
        placeholder="For example, expansion plan" />
    </label>
    <button className="button button-secondary" type="button"
      disabled={!canSave || !draft?.calculation_payload || checkpoints.length >= 3 || busy || !name.trim()}
      onClick={save}>Save current checkpoint</button>
    {!canSave && <p className="field-hint">Run the scenario and save any monthly timing changes first.</p>}
    {checkpoints.length > 0 && <ul>
      {checkpoints.map((item) => <li key={item.name}>
        <strong>{item.name}</strong>{" "}
        {item.basis_signature !== basisSignature
          ? <span>Different statement basis · restore unavailable</span>
          : <button type="button" className="button button-secondary" disabled={busy}
              onClick={() => void restore(item)}>{confirmName === item.name ? "Confirm restore" : "Restore checkpoint"}</button>}
        {" "}<button type="button" className="button button-secondary" disabled={busy}
          aria-label={`Remove checkpoint ${item.name}`}
          onClick={() => replaceCheckpoints(checkpoints.filter((entry) => entry.name !== item.name))}>Remove</button>
      </li>)}
    </ul>}
    {compatible.length > 1 && <button type="button" className="button button-secondary" disabled={busy}
      onClick={() => void compare()}>Compare saved checkpoints</button>}
    {message && <p role="status">{message}</p>}
    {comparisons && <div className="report-table-wrap financial-table-scroll" role="region"
      aria-label="Saved scenario comparison" tabIndex={0}>
      <table><caption>Recalculated annual base cases. Amounts use the model currency.</caption>
        <thead><tr><th scope="col">Case</th><th scope="col">Year</th><th scope="col">Revenue</th>
          <th scope="col">Closing cash</th><th scope="col">Closing debt</th><th scope="col">Balance sheet</th></tr></thead>
        <tbody>{comparisons.flatMap(({ name: label, result }) => result.projections.map((year) =>
          <tr key={`${label}-${year.year}`}><th scope="row">{label}</th><td>{year.year}</td>
            <td>{amount(year.revenue, result.currency ?? "")}</td>
            <td>{amount(year.closing_cash, result.currency ?? "")}</td>
            <td>{amount(year.closing_interest_bearing_debt, result.currency ?? "")}</td>
            <td>{result.balance_sheet_projection.projections.find((row) => row.year === year.year)?.status.replaceAll("_", " ") ?? "Unavailable"}</td>
          </tr>))}</tbody>
      </table>
    </div>}
    {comparisons && <>
      <details className="optional-research-details">
        <summary>Compare the assumptions behind these results</summary>
        <p>Choose a forecast year to inspect the starting figures and annual inputs used for each base case. Amounts use each case’s model currency.</p>
        <label>Assumption forecast year
          <select value={assumptionYear} onChange={(event) => setAssumptionYear(Number(event.target.value))}>
            {[1, 2, 3].map((year) => <option key={year} value={year}>Year {year}</option>)}
          </select>
        </label>
        <div className="report-table-wrap financial-table-scroll" role="region" aria-label="Checkpoint assumptions" tabIndex={0}>
          <table><caption>Starting figures and forecast assumptions by saved case.</caption>
            <thead><tr><th scope="col">Input</th>{comparisons.map((item) =>
              <th scope="col" key={item.name}>{item.name}</th>)}</tr></thead>
            <tbody>{comparisonDrivers?.[0]?.map((driver, index) =>
              <tr key={driver.key}><th scope="row">{driver.label}{driver.unit === "percent" ? " (%)" : ""}</th>
                {comparisons.map((item, caseIndex) => {
                  const value = comparisonDrivers[caseIndex][index].value;
                  return <td key={item.name}>{value === null ? "Not set" : driver.unit === "percent"
                    ? `${value.toLocaleString("en-NZ", { maximumFractionDigits: 4 })}%`
                    : balanceCheckAmount(value, item.result.currency ?? "")}</td>;
                })}
              </tr>)}</tbody>
          </table>
        </div>
      </details>
      <button type="button" className="button button-secondary" onClick={downloadComparison}>Download comparison CSV</button>
      <p className="field-hint">The download includes all three years, inputs and recalculated base-case results. Check the currency and limitations before sharing it.</p>
    </>}
  </section>;
}

function FinancialScenarioForm({
  basis,
  sources,
  basisSignature,
  pbtBridgeReviewRequired,
  draft,
  onDraftChange,
  onRestoreCheckpoint,
  includeInReportAvailable,
  creditScopeAvailable,
  openRequest,
}: {
  basis: ScenarioBasis;
  sources: ScenarioSources;
  basisSignature: string;
  pbtBridgeReviewRequired: boolean;
  draft: FinancialScenarioDraft | null;
  onDraftChange?: (draft: FinancialScenarioDraft) => void;
  onRestoreCheckpoint: (draft: FinancialScenarioDraft) => void;
  includeInReportAvailable: boolean;
  creditScopeAvailable: boolean;
  openRequest: number;
}) {
  const draftMatchesBasis = scenarioDraftMatchesBasis(basis, draft, basisSignature);
  // Reopen a saved model on return so its assumptions and any source-change
  // warning are immediately visible. New applications remain collapsed.
  const [expanded, setExpanded] = useState(() => Boolean(draft));
  const summaryRef = useRef<HTMLElement>(null);
  const handledOpenRequest = useRef(openRequest);
  useEffect(() => {
    if (handledOpenRequest.current === openRequest) return;
    handledOpenRequest.current = openRequest;
    setExpanded(true);
    summaryRef.current?.focus({ preventScroll: true });
    summaryRef.current?.scrollIntoView({ block: "start" });
  }, [openRequest]);
  const [values, setValues] = useState<FormValues>(() => restoredScenarioValues(basis, draft, basisSignature));
  const sourceValues = initialValues(basis);
  const [result, setResult] = useState<ScenarioResult | null>(
    () => draft && draftMatchesBasis && isStoredScenarioResult(draft.result) ? draft.result : null,
  );
  const [timingSchedule, setTimingSchedule] = useState<MonthlyTimingSchedule | null>(
    () => draftMatchesBasis ? readMonthlySchedule(
      draft?.monthly_timing_schedule ?? draft?.calculation_payload?.monthly_cash_timing_schedule,
    ) : null,
  );
  // Keep edits while the annual assumptions are being changed and recalculated.
  const [timingWeights, setTimingWeights] = useState<TimingWeights[]>(() =>
    (draftMatchesBasis ? readTimingEdits(draft?.monthly_timing_edits) : null)
      ?? (timingSchedule ?? defaultMonthlySchedule()).map(scheduleToWeights));
  const [financingSchedule, setFinancingSchedule] = useState<FinancingTimingSchedule | null>(() =>
    draftMatchesBasis ? readFinancingSchedule(draft?.calculation_payload?.monthly_financing_timing_schedule) : null);
  const [financingWeights, setFinancingWeights] = useState<FinancingTimingWeights[] | null>(() => {
    if (!draftMatchesBasis) return null;
    if (draft?.monthly_financing_enabled === false) return null;
    return readFinancingEdits(draft?.monthly_financing_edits)
      ?? (financingSchedule ? financingSchedule.map(financingScheduleToWeights) : null);
  });
  const currentTiming = timingWeights.map(weightsToSchedule);
  const savedTiming = (timingSchedule ?? defaultMonthlySchedule()).map((year) => weightsToSchedule(scheduleToWeights(year)));
  const currentFinancing = financingWeights?.map(financingWeightsToSchedule) ?? null;
  const financingDirty = JSON.stringify(currentFinancing) !== JSON.stringify(financingSchedule)
    || Boolean(currentFinancing?.some((entry) => entry === null));
  const timingDirty = JSON.stringify(currentTiming) !== JSON.stringify(savedTiming) || financingDirty;
  function changeFinancingWeights(weights: FinancingTimingWeights[] | null) {
    setFinancingWeights(weights);
    if (draft) onDraftChange?.({ ...draft, monthly_financing_edits: weights, monthly_financing_enabled: weights !== null });
  }
  function changeTimingWeights(weights: TimingWeights[]) {
    setTimingWeights(weights);
    if (draft) onDraftChange?.({ ...draft, monthly_timing_edits: weights });
  }

  function discardTimingEdits() {
    setTimingWeights((timingSchedule ?? defaultMonthlySchedule()).map(scheduleToWeights));
    setFinancingWeights(financingSchedule ? financingSchedule.map(financingScheduleToWeights) : null);
    if (draft) onDraftChange?.({ ...draft, monthly_timing_edits: null, monthly_financing_edits: null, monthly_financing_enabled: Boolean(financingSchedule) });
  }
  const savedResultNeedsRefresh = Boolean(draft && draftMatchesBasis && draft.result && !result);
  const includeInReport = Boolean(
    draftMatchesBasis && result && draft?.include_in_report && draft.calculation_payload,
  );
  const creditScope = draft?.credit_scope ?? defaultCreditScope;

  function updateCreditScope(scope: CreditScenarioScope) {
    if (draft && includeInReport) onDraftChange?.({ ...draft, credit_scope: scope });
  }
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [calculationNotice, setCalculationNotice] = useState("");
  const [appendixRemoved, setAppendixRemoved] = useState(false);
  const calculationRevision = useRef(0);
  const [downloading, setDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState("");
  const currentBaseMargin = marginFromBaseFigures(values);
  const grossWorkingCapitalPct = workingCapitalFromGrossAssumptions(values);
  const netWorkingCapitalPct = numeric(values.operating_working_capital_pct ?? "");
  const missingInputs = missingScenarioInputs(values);

  useEffect(() => () => {
    // A response from a previous statement set must never update this draft.
    calculationRevision.current += 1;
  }, []);

  useEffect(() => {
    if (!draft?.include_in_report) return;
    if (draftMatchesBasis && result && draft.calculation_payload) return;
    onDraftChange?.({
      version: 4,
      basis_signature: basisSignature,
      values: { ...values },
      result: null,
      calculation_payload: null,
      include_in_report: false,
    });
  }, [basisSignature, draft?.include_in_report, draft?.calculation_payload, draftMatchesBasis, onDraftChange, result, values]);

  function updateValues(nextValues: FormValues) {
    if (includeInReport) setAppendixRemoved(true);
    calculationRevision.current += 1;
    setBusy(false);
    if (busy) {
      setCalculationNotice("Inputs changed while the scenario was calculating. Run it again to see results for the updated inputs.");
    }
    setValues(nextValues);
    setResult(null);
    setDownloadError("");
    onDraftChange?.({
      version: 4,
      basis_signature: basisSignature,
      values: nextValues,
      result: null,
      calculation_payload: null,
      monthly_timing_schedule: timingSchedule,
      monthly_timing_edits: timingDirty ? timingWeights : null,
      monthly_financing_edits: financingWeights,
      monthly_financing_enabled: financingWeights !== null,
      include_in_report: false,
    });
  }

  function setValue(key: string, value: string) {
    updateValues({ ...values, [key]: value });
  }

  async function saveMonthlyTiming(schedule: MonthlyTimingSchedule | null, financing: FinancingTimingSchedule | null) {
    if (!draft?.calculation_payload || !result || !onDraftChange) throw new Error("Run and save the annual scenario first.");
    const revision = calculationRevision.current;
    const { monthly_cash_timing_schedule: _previous, monthly_financing_timing_schedule: _previousFinancing, ...annualPayload } = draft.calculation_payload;
    void _previous;
    void _previousFinancing;
    const payload = { ...annualPayload, ...(schedule ? { monthly_cash_timing_schedule: schedule } : {}),
      ...(schedule && financing ? { monthly_financing_timing_schedule: financing } : {}) };
    const response = await postJson<ScenarioResult>("/wizard/financial-scenario", payload);
    if (revision !== calculationRevision.current) throw new Error("The annual assumptions changed. Run the scenario again.");
    if (includeInReport) setAppendixRemoved(true);
    setTimingSchedule(schedule);
    setFinancingSchedule(schedule ? financing : null);
    setFinancingWeights(schedule && financing ? financing.map(financingScheduleToWeights) : null);
    setTimingWeights((schedule ?? defaultMonthlySchedule()).map(scheduleToWeights));
    setResult(response);
    onDraftChange({ ...draft, result: response, calculation_payload: payload, monthly_timing_schedule: schedule,
      monthly_timing_edits: null, monthly_financing_edits: null, monthly_financing_enabled: Boolean(schedule && financing),
      include_in_report: false, include_reverse_stress: false });
  }

  async function downloadWorkbook() {
    if (!draft?.calculation_payload || !result) return;
    setDownloading(true);
    setDownloadError("");
    try {
      const file = await postDownload("/wizard/financial-scenario/workbook", draft.calculation_payload);
      const url = URL.createObjectURL(file);
      const link = document.createElement("a");
      link.href = url;
      link.download = "accountiq-financial-scenario.xlsx";
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (cause) {
      setDownloadError(cause instanceof Error ? cause.message : "The spreadsheet could not be downloaded. Try again.");
    } finally {
      setDownloading(false);
    }
  }

  function toggleTaxInterestSchedule(enabled: boolean) {
    const next: FormValues = { ...values, tax_interest_schedule_enabled: String(enabled) };
    if (enabled && values.tax_interest_schedule_initialized !== "true") {
      for (const year of [1, 2, 3]) {
        for (const key of ["cash_tax_rate_pct", "interest_rate_pct"]) next[`tax_interest_year_${year}_${key}`] = values[key];
      }
      next.tax_interest_schedule_initialized = "true";
    }
    updateValues(next);
  }

  function toggleDepreciationSchedule(enabled: boolean) {
    const next: FormValues = { ...values, depreciation_schedule_enabled: String(enabled) };
    if (enabled && values.depreciation_schedule_initialized !== "true") {
      for (const year of [1, 2, 3]) next[`depreciation_year_${year}_depreciation_pct`] = values.depreciation_pct;
      next.depreciation_schedule_initialized = "true";
    }
    updateValues(next);
  }

  function toggleOperatingSchedule(enabled: boolean) {
    const next: FormValues = { ...values, operating_schedule_enabled: String(enabled) };
    if (enabled && values.operating_schedule_initialized !== "true") {
      for (const year of [1, 2, 3]) {
        for (const [key] of operatingScheduleFields) next[`operating_year_${year}_${key}`] = values[key];
      }
      next.operating_schedule_initialized = "true";
    }
    updateValues(next);
  }

  function toggleRepaymentSchedule(enabled: boolean) {
    const next: FormValues = { ...values, repayment_schedule_enabled: String(enabled) };
    if (enabled && values.repayment_schedule_initialized !== "true") {
      for (const year of [1, 2, 3]) {
        next[`repayment_year_${year}_principal_repayment`] = values.annual_principal_repayment;
        next[`repayment_year_${year}_owner_distributions`] = values.annual_owner_distributions;
      }
      next.repayment_schedule_initialized = "true";
    }
    updateValues(next);
  }

  function toggleFundingSchedule(enabled: boolean) {
    const next: FormValues = { ...values, funding_schedule_enabled: String(enabled) };
    if (enabled && values.funding_schedule_initialized !== "true") {
      for (const year of [1, 2, 3]) {
        next[`funding_year_${year}_new_borrowing`] = values.annual_new_borrowing;
        next[`funding_year_${year}_owner_capital_contributions`] = values.annual_owner_capital_contributions;
      }
      next.funding_schedule_initialized = "true";
    }
    updateValues(next);
  }

  function toggleWorkingCapitalSchedule(enabled: boolean) {
    const next: FormValues = { ...values, working_capital_schedule_enabled: String(enabled) };
    if (enabled && values.working_capital_schedule_initialized !== "true") {
      for (const year of [1, 2, 3]) {
        for (const [key] of balanceSheetWorkingCapitalAssumptionFields) {
          next[`working_capital_year_${year}_${key}`] = values[key];
        }
      }
      next.working_capital_schedule_initialized = "true";
    }
    updateValues(next);
  }

  async function calculate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (includeInReport) setAppendixRemoved(true);
    const revision = ++calculationRevision.current;
    setBusy(true);
    setError("");
    setCalculationNotice("");
    setResult(null);
    const parsedBase = Object.fromEntries(requiredBaseFields.map(([key]) => [key, numeric(values[key])])) as Record<string, number | null>;
    const parsedBalanceSheetBase = Object.fromEntries(balanceSheetBaseFields.map(([key]) => [key, numeric(values[key])])) as Record<string, number | null>;
    const parsedAssumptions = Object.fromEntries(
      [...assumptionFields, ...balanceSheetWorkingCapitalAssumptionFields]
        .map(([key]) => [key, numeric(values[key])]),
    ) as Record<string, number | null>;
    const workingCapitalScheduleEnabled = values.working_capital_schedule_enabled === "true";
    const workingCapitalSchedule = [1, 2, 3].map((year) => Object.fromEntries(
      balanceSheetWorkingCapitalAssumptionFields.map(([key]) => [key, numeric(values[`working_capital_year_${year}_${key}`])]),
    ));
    if (workingCapitalScheduleEnabled) {
      delete parsedAssumptions.operating_working_capital_pct;
      for (const [key] of balanceSheetWorkingCapitalAssumptionFields) delete parsedAssumptions[key];
    }
    const operatingScheduleEnabled = values.operating_schedule_enabled === "true";
    const operatingSchedule = [1, 2, 3].map((year) => Object.fromEntries(
      operatingScheduleFields.map(([key]) => [key, numeric(values[`operating_year_${year}_${key}`])]),
    ));
    if (operatingScheduleEnabled) {
      for (const [key] of operatingScheduleFields) delete parsedAssumptions[key];
    }
    const depreciationScheduleEnabled = values.depreciation_schedule_enabled === "true";
    const depreciationSchedule = [1, 2, 3].map((year) => ({
      depreciation_pct: numeric(values[`depreciation_year_${year}_depreciation_pct`]),
    }));
    if (depreciationScheduleEnabled) delete parsedAssumptions.depreciation_pct;
    const taxInterestScheduleEnabled = values.tax_interest_schedule_enabled === "true";
    const taxInterestSchedule = [1, 2, 3].map((year) => ({
      cash_tax_rate_pct: numeric(values[`tax_interest_year_${year}_cash_tax_rate_pct`]),
      interest_rate_pct: numeric(values[`tax_interest_year_${year}_interest_rate_pct`]),
    }));
    if (taxInterestScheduleEnabled) {
      delete parsedAssumptions.cash_tax_rate_pct;
      delete parsedAssumptions.interest_rate_pct;
    }
    const fundingScheduleEnabled = values.funding_schedule_enabled === "true";
    const fundingSchedule = [1, 2, 3].map((year) => ({
      new_borrowing: numeric(values[`funding_year_${year}_new_borrowing`]),
      owner_capital_contributions: numeric(values[`funding_year_${year}_owner_capital_contributions`]),
    }));
    if (fundingScheduleEnabled) {
      parsedAssumptions.annual_new_borrowing = 0;
      parsedAssumptions.annual_owner_capital_contributions = 0;
    }
    const repaymentScheduleEnabled = values.repayment_schedule_enabled === "true";
    const repaymentSchedule = [1, 2, 3].map((year) => ({
      principal_repayment: numeric(values[`repayment_year_${year}_principal_repayment`]),
      owner_distributions: numeric(values[`repayment_year_${year}_owner_distributions`]),
    }));
    if (repaymentScheduleEnabled) {
      parsedAssumptions.annual_principal_repayment = 0;
      parsedAssumptions.annual_owner_distributions = 0;
    }
    const downsideSensitivityEnabled = values.downside_sensitivity_enabled === "true";
    const parsedDownsideSensitivity = {
      revenue_growth_reduction_pp: numeric(values.revenue_growth_reduction_pp),
      ebitda_margin_reduction_pp: numeric(values.ebitda_margin_reduction_pp),
      interest_rate_increase_pp: numeric(values.interest_rate_increase_pp),
    };
    const minimumCashReserve = numeric(values.minimum_cash_reserve);
    if (values.minimum_cash_reserve.trim() && (minimumCashReserve === null || minimumCashReserve < 0)) {
      setBusy(false);
      setError("Enter a non-negative minimum cash reserve, or leave it blank.");
      return;
    }
    if (Object.values(parsedBase).some((value) => value === null)
      || assumptionFields.some(([key]) => parsedAssumptions[key] === null)) {
      setBusy(false);
      setError("Complete every starting figure and scenario assumption. Enter zero only where zero is verified or intended.");
      return;
    }
    if (workingCapitalScheduleEnabled && workingCapitalSchedule.some((year) =>
      Object.values(year).some((value) => value === null || value < 0 || value > 200))) {
      setBusy(false);
      setError("Enter operating current assets and liabilities as percentages of revenue from 0 to 200 for all three forecast years.");
      return;
    }
    if (operatingScheduleEnabled && operatingSchedule.some((year) => Object.values(year).some((value) => value === null))) {
      setBusy(false);
      setError("Enter revenue growth, EBITDA margin and capital expenditure for all three forecast years.");
      return;
    }
    if (taxInterestScheduleEnabled && taxInterestSchedule.some((year) =>
      Object.values(year).some((value) => value === null || value < 0 || value > 100))) {
      setBusy(false);
      setError("Enter tax and interest rates from 0 to 100% for all three forecast years.");
      return;
    }
    if (depreciationScheduleEnabled && depreciationSchedule.some(({ depreciation_pct }) =>
      depreciation_pct === null || depreciation_pct < 0 || depreciation_pct > 200)) {
      setBusy(false);
      setError("Enter depreciation and amortisation from 0 to 200% of revenue for all three forecast years.");
      return;
    }
    if (downsideSensitivityEnabled
      && Object.values(parsedDownsideSensitivity).some((value) => value === null)) {
      setBusy(false);
      setError("Enter each downside change in percentage points, or turn off the downside sensitivity.");
      return;
    }
    if (fundingScheduleEnabled && fundingSchedule.some((year) => Object.values(year).some((value) => value === null || value < 0))) {
      setBusy(false);
      setError("Enter non-negative borrowing and owner contributions for all three forecast years.");
      return;
    }
    if (repaymentScheduleEnabled && repaymentSchedule.some((year) => Object.values(year).some((value) => value === null || value < 0))) {
      setBusy(false);
      setError("Enter non-negative principal repayments and owner distributions for all three forecast years.");
      return;
    }
    try {
      const calculationPayload = {
        base: {
          ...parsedBase,
          total_assets: parsedBalanceSheetBase.opening_total_assets,
          total_liabilities: parsedBalanceSheetBase.opening_total_liabilities,
          equity: parsedBalanceSheetBase.opening_equity,
          fixed_assets: parsedBalanceSheetBase.opening_fixed_assets,
          operating_current_assets: parsedBalanceSheetBase.opening_operating_current_assets,
          operating_current_liabilities: parsedBalanceSheetBase.opening_operating_current_liabilities,
          currency: basis.currency || null,
          pnl_period: values.pnl_period.trim() || null,
          balance_sheet_period: values.balance_sheet_period.trim() || null,
          ...(basis.customerFundsPresent ? { customer_funds_present: true } : {}),
        },
        assumptions: parsedAssumptions,
        ...(minimumCashReserve !== null ? { minimum_cash_reserve: minimumCashReserve } : {}),
        ...(operatingScheduleEnabled ? { operating_schedule: operatingSchedule } : {}),
        ...(taxInterestScheduleEnabled ? { tax_interest_schedule: taxInterestSchedule } : {}),
        ...(depreciationScheduleEnabled ? { depreciation_schedule: depreciationSchedule } : {}),
        ...(timingSchedule ? { monthly_cash_timing_schedule: timingSchedule } : {}),
        ...(timingSchedule && financingSchedule ? { monthly_financing_timing_schedule: financingSchedule } : {}),
        ...(fundingScheduleEnabled ? { funding_schedule: fundingSchedule } : {}),
        ...(repaymentScheduleEnabled ? { repayment_schedule: repaymentSchedule } : {}),
        ...(workingCapitalScheduleEnabled ? { working_capital_schedule: workingCapitalSchedule } : {}),
        ...(downsideSensitivityEnabled
          ? { downside_sensitivity: parsedDownsideSensitivity }
          : {}),
      };
      const response = await postJson<ScenarioResult>("/wizard/financial-scenario", calculationPayload);
      if (revision !== calculationRevision.current) return;
      setResult(response);
      onDraftChange?.({
        version: 4,
        basis_signature: basisSignature,
        values: { ...values },
        result: response,
        calculation_payload: calculationPayload,
        monthly_timing_schedule: timingSchedule,
        monthly_timing_edits: timingDirty ? timingWeights : null,
        monthly_financing_edits: financingWeights,
        monthly_financing_enabled: financingWeights !== null,
        include_in_report: false,
      });
    } catch (cause) {
      if (revision === calculationRevision.current) {
        setError(cause instanceof Error ? cause.message : "The scenario could not be calculated.");
      }
    } finally {
      if (revision === calculationRevision.current) setBusy(false);
    }
  }

  return <section className="financial-scenario" aria-label="Financial scenario model">
    <details className="optional-research-details" open={expanded}
      onToggle={(event) => { if (event.target === event.currentTarget) setExpanded(event.currentTarget.open); }}>
      <summary ref={summaryRef}>Optional: model 3 years of income, cash flow and balance sheet</summary>
      <h4>Build a 3-year financial scenario</h4>
      <p className="field-hint"><a href="/guide#terms" target="_blank" rel="noreferrer">Financial terms (opens in a new tab)</a></p>
      <p>AccountIQ saves these inputs and the latest calculated case with this application. The scenario remains separate from report conclusions unless you explicitly attach it as an appendix. AccountIQ prefills annual revenue and reported or derived EBITDA only when period, currency and uploaded source file match. It prefills opening balance-sheet figures only when their reporting date and currency match. Review every starting amount before running the model.</p>
      {appendixRemoved && !includeInReport ? <p className="alert alert-warning" role="status">The previous scenario was removed from the report appendix when you updated or recalculated it. Run the scenario if needed, then select the appendix option again to include the updated results.</p> : null}
      {draft && !draftMatchesBasis ? <p className="alert alert-warning" role="status">Your saved scenario used a different set of statements. Its figures were not applied; review these starting amounts before running a new case.</p> : null}
      {draftMatchesBasis && result ? <p className="field-hint" role="status">Your saved scenario and calculated results have been restored.</p> : null}
      {savedResultNeedsRefresh ? <p className="alert alert-warning" role="status">Your saved inputs were restored, but the previous result is incomplete for this version of the model. Run the scenario again to refresh the results.</p> : null}
      {basis.ambiguousPnl ? <p className="alert alert-warning">Different revenue or EBITDA values were found for the latest matching annual period. Resolve the source figures in statement review before using the scenario.</p> : null}
      {pbtBridgeReviewRequired && basis.ebitdaMethod !== "reported" && basis.ebitdaMethod !== "derived_ebit" ? <p className="alert alert-warning" role="status">A PBT-based EBITDA bridge needs review because the statement includes a separate fair-value or financing item. Check its classification and enter verified EBITDA before using the scenario.</p> : null}
      {basis.pnlSourceMismatch ? <p className="alert alert-warning" role="status">Annual revenue and EBITDA were found for the same period and currency in different uploaded files ({basis.pnlSource.replace(/^Source files: /, "")}). Both amounts were left blank. Confirm the reporting basis and enter verified starting figures before using the scenario.</p> : null}
      {basis.depreciationSourceMismatch ? <p className="alert alert-warning" role="status">Depreciation was found in another uploaded file and was not used. Check the reporting basis and enter a verified depreciation and amortisation percentage for the matched P&amp;L.</p> : null}
      {basis.ambiguousBalanceSheetFields.length ? <p className="alert alert-warning" role="status">More than one same-date source row matched: {basis.ambiguousBalanceSheetFields.join(", ")}. Those amounts were left blank. Resolve the source rows in statement review before using the scenario.</p> : null}
      {basis.balanceSheetSourceMismatch ? <p className="alert alert-warning" role="status">Opening balances came from different files. They were left blank because the reporting scope may differ. Select a complete balance sheet in statement review or enter verified opening balances.</p> : null}
      {basis.customerFundsPresent ? <p className="alert alert-warning" role="status">The statements identify customer funds. Operating working capital was left blank. Confirm operating balances separately, excluding customer funds, before entering the scenario inputs. Cash and bank uses the separately reported cash line.</p> : null}
      {basis.cashReviewRequired ? <p className="alert alert-warning" role="status">The reported cash balance is negative or conflicting. Cash and debt were left blank. Check the bank reconciliation and enter available cash and total debt, including any overdraft once.</p> : null}
      {basis.balanceSheetPeriod && basis.missingBalanceSheetFields.length ? <p className="alert alert-warning" role="status">Some same-date opening balance-sheet figures were not prefilled: {basis.missingBalanceSheetFields.join(", ")}. Check the statement notes and classification, then enter verified amounts. If the statement groups balances under broader captions, such as trade and other receivables or payables, review the notes before assigning them.</p> : null}
      {basis.pnlPeriod ? <p className="field-hint">Matched annual P&amp;L period: <strong>{basis.pnlPeriod}</strong>{basis.pnlSource ? ` · ${basis.pnlSource}` : ""}.</p> : !basis.ambiguousPnl && !basis.pnlSourceMismatch ? <p className="alert alert-warning">No matched annual revenue and reported EBITDA or a complete same-file earnings bridge were found. Check the source before entering starting figures.</p> : null}
      {basis.balanceSheetPeriod ? <p className="field-hint">{basis.balanceSheetSourceMismatch ? "Matched balance-sheet date" : "Prefilled opening balance-sheet date"}: <strong>{basis.balanceSheetPeriod}</strong>{basis.balanceSheetSource ? ` · source files: ${basis.balanceSheetSource}` : ""}.</p> : <p className="field-hint">Opening balance-sheet figures were not prefilled because a same-date balance sheet was not available. Enter verified amounts or leave the model unrun.</p>}
      <p className="field-hint">Source currency: <strong>{basis.currency || "not identified"}</strong>. AccountIQ does not convert scenario amounts. Resolve an unidentified currency in statement review before using a currency-labelled result.</p>
      {basis.debtMaturityUnspecified ? <p className="alert alert-warning">The balance-sheet line reports debt without a current/non-current split. Check the borrowings notes and debt schedule before entering interest and principal repayment assumptions; this model does not infer maturities.</p> : null}
      <form onSubmit={calculate}>
      <section className="field-note scenario-input-guide" aria-label="Scenario input guide">
        <strong>Before you run the model</strong>
        <p role="status">{missingInputs.length
          ? `${missingInputs.length} required ${missingInputs.length === 1 ? "entry needs" : "entries need"} a value.`
          : "All required fields have entries. Review the amounts and assumptions before running."}</p>
        {missingInputs.length ? <>
          <p className="field-hint">Jump to a missing entry. Use zero only when it is verified or intentionally assumed.</p>
          <ul>{missingInputs.slice(0, 3).map(({ id, label }) => <li key={id}><a href={`#${id}`}>{label}</a></li>)}</ul>
          {missingInputs.length > 3 ? <details>
            <summary>Show {missingInputs.length - 3} more missing {missingInputs.length === 4 ? "entry" : "entries"}</summary>
            <ul>{missingInputs.slice(3).map(({ id, label }) => <li key={id}><a href={`#${id}`}>{label}</a></li>)}</ul>
          </details> : null}
        </> : null}
        <p className="field-hint">The selected balance sheet also needs all six opening components and matching forecast working-capital assumptions. Income and cash-flow projections can run without the optional totals.</p>
      </section>
      <fieldset className="scenario-fieldset">
        <legend>Starting figures</legend>
        <div className="form-grid">
          {requiredBaseFields.map(([key, label]) => <div key={key}><label htmlFor={`scenario-${key}`}>
            {label}
            <input
              id={`scenario-${key}`}
              name={key}
              type="number"
              step="any"
              min={key === "revenue" || key === "cash" || key === "debt" ? 0 : undefined}
              required
              value={values[key]}
              onChange={(event) => setValue(key, event.target.value)}
            />
            {key === "operating_working_capital" ? (
              <span className="field-hint">Use receivables + inventory + other operating current assets, less trade creditors and other operating current liabilities. Exclude cash and interest-bearing debt; check other current balances for tax, financing or non-operating items before using a prefilled amount.</span>
            ) : null}
            {key === "ebitda" && basis.ebitdaMethod === "derived_ebit" ? (
              <span className="field-hint">Derived from EBIT plus depreciation and amortisation reported in the same annual statement. Check both source lines before using this starting amount.</span>
            ) : null}
            {key === "ebitda" && basis.ebitdaMethod === "derived_pbt" ? (
              <span className="field-hint">Derived from PBT plus depreciation and finance costs, less interest income reported in the same annual statement. Check these source lines before using this starting amount.</span>
            ) : null}
            {key === "ebitda" && basis.ebitdaMethod === "reported" ? (
              <span className="field-hint">Prefilled from the EBITDA line in the matched annual statement. Check it against the source before using this amount.</span>
            ) : null}
          </label><ScenarioFieldSource rows={sources[key]} value={values[key]} initial={sourceValues[key]} currency={basis.currency} /></div>)}
          <label htmlFor="scenario-pnl-period">P&amp;L source period
            <input id="scenario-pnl-period" name="pnl_period" value={values.pnl_period} onChange={(event) => setValue("pnl_period", event.target.value)} />
            <span className="field-hint">Use a full financial year. A recognized interim period cannot be used for annual projections.</span>
          </label>
          <label htmlFor="scenario-bs-period">Opening balance-sheet date
            <input id="scenario-bs-period" name="balance_sheet_period" value={values.balance_sheet_period} onChange={(event) => setValue("balance_sheet_period", event.target.value)} />
            <span className="field-hint">Use the balance-sheet date at the end of the same financial year. A different recognized date is blocked.</span>
          </label>
        </div>
      </fieldset>
      <fieldset className="scenario-fieldset">
        <legend>Optional opening balance-sheet totals and working-capital components</legend>
        <p className="field-hint">Enter all six values from the same date to enable the selected balance-sheet roll-forward. The gross operating current-asset and current-liability amounts must reconcile to opening net operating working capital. AccountIQ checks that total assets equal liabilities plus equity. Leave these blank to run income and cash-flow projections only.</p>
        <div className="form-grid">
          {balanceSheetBaseFields.map(([key, label]) => <div key={key}><label htmlFor={`scenario-${key}`}>
            {label}
            <input id={`scenario-${key}`} name={key} type="number" step="any" value={values[key]}
              min={key === "opening_operating_current_assets" || key === "opening_operating_current_liabilities" ? 0 : undefined}
              onChange={(event) => setValue(key, event.target.value)} />
            {key === "opening_fixed_assets" ? <span className="field-hint">The selected balance-sheet forecast adds capital expenditure and deducts all modelled depreciation and amortisation from this balance. Check the opening asset mix if the accounts include right-of-use assets or intangible assets.</span> : null}
            {key === "opening_operating_current_assets" ? <span className="field-hint">Use receivables, inventory and other operating current assets; exclude cash and check that other balances are operating items.</span> : null}
            {key === "opening_operating_current_liabilities" ? <span className="field-hint">Use trade creditors and other operating current liabilities; exclude interest-bearing debt and check tax or non-operating balances.</span> : null}
          </label><ScenarioFieldSource rows={sources[key]} value={values[key]} initial={sourceValues[key]} currency={basis.currency} /></div>)}
        </div>
        <OpeningInputReview values={values} currency={basis.currency} />
      </fieldset>
      <fieldset className="scenario-fieldset">
        <legend>Scenario assumptions</legend>
        <label htmlFor="scenario-operating-schedule-enabled">
          <input id="scenario-operating-schedule-enabled" type="checkbox"
            checked={values.operating_schedule_enabled === "true"}
            onChange={(event) => toggleOperatingSchedule(event.target.checked)} />
          Enter growth, margin and capital expenditure separately for each year
        </label>
        <p className="field-hint">The yearly schedule replaces the recurring growth, margin and capital expenditure assumptions. Other schedules can be selected independently.</p>
        <label htmlFor="scenario-depreciation-schedule-enabled">
          <input id="scenario-depreciation-schedule-enabled" type="checkbox"
            checked={values.depreciation_schedule_enabled === "true"}
            onChange={(event) => toggleDepreciationSchedule(event.target.checked)} />
          Enter depreciation and amortisation separately for each year
        </label>
        <p className="field-hint">Yearly percentages of revenue replace the recurring depreciation assumption and affect earnings, tax and net fixed assets.</p>
        <label htmlFor="scenario-tax-interest-schedule-enabled">
          <input id="scenario-tax-interest-schedule-enabled" type="checkbox"
            checked={values.tax_interest_schedule_enabled === "true"}
            onChange={(event) => toggleTaxInterestSchedule(event.target.checked)} />
          Enter tax and interest rates separately for each year
        </label>
        <p className="field-hint">Yearly rates replace the recurring tax and interest rates. The downside interest increase applies to each year.</p>
        <label htmlFor="scenario-funding-schedule-enabled">
          <input id="scenario-funding-schedule-enabled" type="checkbox"
            checked={values.funding_schedule_enabled === "true"}
            onChange={(event) => toggleFundingSchedule(event.target.checked)} />
          Enter funding separately for each forecast year
        </label>
        <p className="field-hint">The three-year schedule replaces recurring funding. The first time you select it, each year starts with your recurring amounts.</p>
        <label htmlFor="scenario-repayment-schedule-enabled">
          <input id="scenario-repayment-schedule-enabled" type="checkbox"
            checked={values.repayment_schedule_enabled === "true"}
            onChange={(event) => toggleRepaymentSchedule(event.target.checked)} />
          Enter repayments and distributions separately for each forecast year
        </label>
        <p className="field-hint">The schedule replaces recurring principal repayments and owner distributions. Principal is capped at opening debt each year.</p>
        <label htmlFor="scenario-working-capital-schedule-enabled">
          <input id="scenario-working-capital-schedule-enabled" type="checkbox"
            checked={values.working_capital_schedule_enabled === "true"}
            onChange={(event) => toggleWorkingCapitalSchedule(event.target.checked)} />
          Forecast working capital from operating assets and liabilities by year
        </label>
        <p className="field-hint">When selected, net working capital is calculated from the difference between the two gross balances. Enter each as a percentage of that year’s revenue.</p>
        <div className="form-grid">
          {visibleRecurringAssumptions(values).map(([key, label, min, max, hint]) => <div key={key}>
            <label htmlFor={`scenario-${key}`}>
              {label}{key.endsWith("_pct") ? " (%)" : " (currency units)"}
              <input
                id={`scenario-${key}`}
                name={key}
                type="number"
                step="any"
                min={min}
                max={max}
                required
                value={values[key]}
                onChange={(event) => setValue(key, event.target.value)}
              />
            </label>
            {key === "ebitda_margin_pct" ? <button
              className="button button-secondary"
              type="button"
              disabled={currentBaseMargin === null}
              onClick={() => {
                if (currentBaseMargin !== null) setValue("ebitda_margin_pct", String(currentBaseMargin));
              }}
            >Copy margin from current base figures</button> : null}
            <span className="field-hint">{key === "ebitda_margin_pct"
              ? "Applied to each forecast year. Copy again after editing base revenue or EBITDA; then adjust it for this case."
              : hint}</span>
            <ScenarioFieldSource rows={sources[key]} value={values[key]} initial={sourceValues[key]} currency={basis.currency} percentage={key.endsWith("_pct")} />
          </div>)}
          {values.working_capital_schedule_enabled !== "true" ? balanceSheetWorkingCapitalAssumptionFields.map(([key, label, min, max, hint]) => <div key={key}><label htmlFor={`scenario-${key}`}>
            {label} (%)
            <input id={`scenario-${key}`} name={key} type="number" step="any" min={min} max={max}
              value={values[key]} onChange={(event) => setValue(key, event.target.value)} />
            <span className="field-hint">Optional for cash-flow projections; required for the selected balance-sheet projection. {hint}</span>
          </label><ScenarioFieldSource rows={sources[key]} value={values[key]} initial={sourceValues[key]} currency={basis.currency} percentage /></div>) : null}
        </div>
        {values.working_capital_schedule_enabled !== "true" ? <div className="field-note" aria-label="Forecast working-capital check">
          <p>For a selected balance sheet, operating current assets less operating current liabilities must agree with the net working-capital assumption.</p>
          {grossWorkingCapitalPct !== null ? <p>Gross assumptions imply {grossWorkingCapitalPct.toLocaleString("en-NZ", { maximumFractionDigits: 6 })}% of revenue in net operating working capital.
            {netWorkingCapitalPct !== null && Math.abs(netWorkingCapitalPct - grossWorkingCapitalPct) > 0.000001 ? " The entered net percentage differs. Cash flow uses the net percentage. Align the assumptions to include the selected balance sheet." : ""}</p>
            : <p>Enter both gross percentages to calculate their net amount.</p>}
          <button className="button button-secondary" type="button" disabled={grossWorkingCapitalPct === null}
            onClick={() => { if (grossWorkingCapitalPct !== null) setValue("operating_working_capital_pct", String(grossWorkingCapitalPct)); }}>
            Use net percentage from gross assumptions
          </button>
        </div> : null}
        {values.depreciation_schedule_enabled === "true" ? <div className="form-grid">
          {[1, 2, 3].map((year) => {
            const field = `depreciation_year_${year}_depreciation_pct`;
            return <label key={field} htmlFor={`scenario-${field}`}>
              Forecast year {year} depreciation and amortisation / revenue (%)
              <input id={`scenario-${field}`} type="number" min="0" max="200" step="any" required
                value={values[field]} onChange={(event) => setValue(field, event.target.value)} />
            </label>;
          })}
        </div> : null}
        {values.tax_interest_schedule_enabled === "true" ? <div className="form-grid">
          {[1, 2, 3].flatMap((year) => ([["cash_tax_rate_pct", "cash tax rate"], ["interest_rate_pct", "interest rate"]] as const).map(([key, label]) => {
            const field = `tax_interest_year_${year}_${key}`;
            return <label key={field} htmlFor={`scenario-${field}`}>
              Forecast year {year} {label} (%)
              <input id={`scenario-${field}`} type="number" min="0" max="100" step="any" required
                value={values[field]} onChange={(event) => setValue(field, event.target.value)} />
            </label>;
          }))}
        </div> : null}
        {values.working_capital_schedule_enabled === "true" ? <div className="form-grid">
          {[1, 2, 3].flatMap((year) => balanceSheetWorkingCapitalAssumptionFields.map(([key, label, min, max]) => {
            const field = `working_capital_year_${year}_${key}`;
            return <label key={field} htmlFor={`scenario-${field}`}>
              Forecast year {year} {label.toLowerCase()} (%)
              <input id={`scenario-${field}`} type="number" min={min} max={max} step="any" required
                value={values[field]} onChange={(event) => setValue(field, event.target.value)} />
            </label>;
          }))}
        </div> : null}
        {values.operating_schedule_enabled === "true" ? <div className="form-grid">
          {[1, 2, 3].flatMap((year) => operatingScheduleFields.map(([key, label, min, max]) => {
            const field = `operating_year_${year}_${key}`;
            return <label key={field} htmlFor={`scenario-${field}`}>
              Forecast year {year} {label} (%)
              <input id={`scenario-${field}`} type="number" min={min} max={max} step="any" required
                value={values[field]} onChange={(event) => setValue(field, event.target.value)} />
            </label>;
          }))}
        </div> : null}
        {values.funding_schedule_enabled === "true" ? <div className="form-grid">
          {[1, 2, 3].flatMap((year) => ([
            ["new_borrowing", "new borrowing"],
            ["owner_capital_contributions", "owner capital contributions"],
          ] as const).map(([key, label]) => {
            const field = `funding_year_${year}_${key}`;
            return <label key={field} htmlFor={`scenario-${field}`}>
              Forecast year {year} {label} (currency units)
              <input id={`scenario-${field}`} type="number" min="0" step="any" required
                value={values[field]} onChange={(event) => setValue(field, event.target.value)} />
            </label>;
          }))}
          <p className="field-hint">Enter 0 in years with no planned funding. Repayments are capped at opening debt.</p>
        </div> : null}
        {values.repayment_schedule_enabled === "true" ? <div className="form-grid">
          {[1, 2, 3].flatMap((year) => ([
            ["principal_repayment", "principal repayment"],
            ["owner_distributions", "owner distributions or dividends"],
          ] as const).map(([key, label]) => {
            const field = `repayment_year_${year}_${key}`;
            return <label key={field} htmlFor={`scenario-${field}`}>
              Forecast year {year} {label} (currency units)
              <input id={`scenario-${field}`} type="number" min="0" step="any" required
                value={values[field]} onChange={(event) => setValue(field, event.target.value)} />
            </label>;
          }))}
          <p className="field-hint">Enter 0 in years with no planned payment. New borrowing can be repaid from the following year.</p>
        </div> : null}
      </fieldset>
      <fieldset className="scenario-fieldset">
        <legend>Optional operating cash reserve</legend>
        <label htmlFor="scenario-minimum-cash-reserve">Minimum cash to keep on hand{basis.currency ? ` (${basis.currency})` : ""}
          <input id="scenario-minimum-cash-reserve" type="number" min="0" step="any" value={values.minimum_cash_reserve}
            onChange={(event) => setValue("minimum_cash_reserve", event.target.value)} />
          <span className="field-hint">The model rounds your cash buffer to the nearest cent and shows headroom at year end and, when monthly timing is entered, at the lowest month end. This does not add funding.</span>
        </label>
      </fieldset>
      <fieldset className="scenario-fieldset">
        <legend>Optional downside sensitivity</legend>
        <label htmlFor="scenario-downside-sensitivity-enabled">
          <input
            id="scenario-downside-sensitivity-enabled"
            name="downside_sensitivity_enabled"
            type="checkbox"
            checked={values.downside_sensitivity_enabled === "true"}
            onChange={(event) => setValue("downside_sensitivity_enabled", event.target.checked ? "true" : "false")}
          />
          Compare a downside sensitivity
        </label>
        {values.downside_sensitivity_enabled === "true" ? <>
          <p className="field-hint">Enter the changes to apply to the current case. These are your stress assumptions, not source figures or an AccountIQ forecast. All other assumptions stay at their current values.</p>
          <div className="form-grid">
            <label htmlFor="scenario-revenue-growth-reduction-pp">Revenue growth reduction (percentage points)
              <input id="scenario-revenue-growth-reduction-pp" name="revenue_growth_reduction_pp" type="number" step="0.1" min="0" max="300" required
                value={values.revenue_growth_reduction_pp} onChange={(event) => setValue("revenue_growth_reduction_pp", event.target.value)} />
              <span className="field-hint">Subtract this amount from annual revenue growth in every forecast year.</span>
            </label>
            <label htmlFor="scenario-ebitda-margin-reduction-pp">EBITDA margin reduction (percentage points)
              <input id="scenario-ebitda-margin-reduction-pp" name="ebitda_margin_reduction_pp" type="number" step="0.1" min="0" max="400" required
                value={values.ebitda_margin_reduction_pp} onChange={(event) => setValue("ebitda_margin_reduction_pp", event.target.value)} />
              <span className="field-hint">Subtract this amount from the EBITDA margin in every forecast year.</span>
            </label>
            <label htmlFor="scenario-interest-rate-increase-pp">Annual interest-rate increase (percentage points)
              <input id="scenario-interest-rate-increase-pp" name="interest_rate_increase_pp" type="number" step="0.1" min="0" max="100" required
                value={values.interest_rate_increase_pp} onChange={(event) => setValue("interest_rate_increase_pp", event.target.value)} />
              <span className="field-hint">Add this amount to the annual rate on average debt.</span>
            </label>
          </div>
        </> : null}
      </fieldset>
      <p className="field-hint">Base assumptions start with flat revenue growth and the matched year’s EBITDA margin. Depreciation and working-capital ratios start from source figures only when available. Tax, capex, interest rate and principal repayment require your input; new borrowing, owner contributions and distributions default to zero. Assumptions repeat annually unless you select their separate schedules. Amounts use whole currency units.</p>
      {error ? <p className="alert alert-error" role="alert">{error}</p> : null}
      {calculationNotice ? <p className="alert alert-warning" role="status">{calculationNotice}</p> : null}
      {timingDirty && !result && <p className="alert alert-warning" role="status">Monthly allocation edits are kept on this page. Run the annual scenario again, then save monthly timing to include them in downloads and reports.</p>}
      <button className="button button-secondary" type="submit" disabled={busy}>{busy ? "Calculating…" : "Run financial scenario"}</button>
      </form>
      {result ? <div className="scenario-results" aria-label="Cash-flow scenario results">
      <ScenarioReading currency={result.currency ?? ""} cases={[
        { label: "Base case", projections: result.projections, alerts: result.alerts, balanceSheet: result.balance_sheet_projection },
        ...(result.downside_sensitivity ? [{ label: "Downside sensitivity", projections: result.downside_sensitivity.result.projections,
          alerts: result.downside_sensitivity.result.alerts, balanceSheet: result.downside_sensitivity.result.balance_sheet_projection }] : []),
      ]} />
      {timingDirty && <p className="alert alert-warning" role="status">Monthly allocations have unsaved changes. Open monthly cash timing to save or discard them before downloading or updating the report appendix. Any existing appendix uses the last saved allocations.</p>}
      <MonthlyCashTiming currency={result.currency ?? ""} savedSchedule={timingSchedule} savedFinancing={financingSchedule}
        financingWeights={financingWeights} onFinancingWeightsChange={changeFinancingWeights}
        weights={timingWeights} onWeightsChange={changeTimingWeights} dirty={timingDirty} onSave={saveMonthlyTiming}
        onDiscard={discardTimingEdits} cases={[
        { label: "Base case", projections: result.projections },
        ...(result.downside_sensitivity ? [{ label: "Downside sensitivity", projections: result.downside_sensitivity.result.projections }] : []),
      ]} />
      {result.cash_reserve && draft?.calculation_payload && (timingDirty
        ? <p className="field-hint">Save or discard monthly timing edits before running the reserve reverse stress test.</p>
        : <ScenarioReverseStress key={JSON.stringify(draft.calculation_payload)} payload={draft.calculation_payload} periods={result.projections} />)}
      {draft?.calculation_payload ? <>
        <button className="button button-secondary" type="button" disabled={downloading || timingDirty} onClick={downloadWorkbook}>
          {downloading ? "Preparing spreadsheet…" : "Download editable Excel model"}
        </button>
        <p className="field-hint">The workbook includes linked formulas, assumptions and the balance-sheet check{result.cash_reserve ? ", plus reserve and reverse-stress sheets" : ""}. Changes in Excel do not update this application.</p>
        {downloadError ? <p className="alert alert-error" role="alert">{downloadError}</p> : null}
      </> : null}
      <p>Scenario basis: {result.pnl_period || "P&L period entered by user"}; opening balance sheet: {result.balance_sheet_period || "date entered by user"}. This case uses the assumptions above. Enable the downside sensitivity to compare explicit stress changes.</p>
      {includeInReportAvailable && draft?.calculation_payload ? <label className="scenario-report-option">
        <input
          type="checkbox"
          disabled={timingDirty}
          checked={includeInReport}
          onChange={(event) => {
            if (event.currentTarget.checked) setAppendixRemoved(false);
            onDraftChange?.({
              ...draft,
              version: 4,
              basis_signature: basisSignature,
              values: { ...values },
              result,
              calculation_payload: draft.calculation_payload,
              include_in_report: event.currentTarget.checked,
              include_reverse_stress: event.currentTarget.checked ? draft.include_reverse_stress : false,
              credit_scope: draft.credit_scope,
            });
          }}
        />
        Include this recalculated scenario as an appendix in the selected report
        <span className="field-hint">For a credit paper, this also adds cash-flow coverage of the modelled debt. Check whether your scenario includes the requested facility and all existing debts.</span>
      </label> : null}
      {includeInReport && result.cash_reserve && draft ? <label className="scenario-report-option">
        <input type="checkbox" disabled={timingDirty} checked={Boolean(draft.include_reverse_stress)}
          onChange={(event) => onDraftChange?.({ ...draft, include_reverse_stress: event.currentTarget.checked })} />
        Include cash reserve reverse stress in the report
        <span className="field-hint">AccountIQ recalculates the base-case margin threshold using the saved timing and reserve. The report explains the test basis and limitations.</span>
      </label> : null}
      {creditScopeAvailable && includeInReport ? <fieldset className="scenario-fieldset">
        <legend>Credit paper debt scope</legend>
        <p className="field-hint">Tell the reviewer which debts your scenario includes. These answers are recorded in the paper and are not independently verified.</p>
        <div className="form-grid">
          <label>Requested facility in this scenario
            <select value={creditScope.requested_facility} onChange={(event) => updateCreditScope({
              ...creditScope, requested_facility: event.target.value as CreditScenarioScope["requested_facility"],
            })}>
              <option value="unsure">Not confirmed</option><option value="included">Included</option><option value="excluded">Excluded</option>
            </select>
          </label>
          <label>Existing debt in this scenario
            <select value={creditScope.existing_debt} onChange={(event) => updateCreditScope({
              ...creditScope, existing_debt: event.target.value as CreditScenarioScope["existing_debt"],
            })}>
              <option value="unsure">Not confirmed</option><option value="all">All included</option>
              <option value="partial">Some included</option><option value="none">None included</option>
            </select>
          </label>
          <label>Debt scope supporting reference (optional)
            <input value={creditScope.reference} maxLength={240} placeholder="e.g. lender schedule, 30 June"
              onChange={(event) => updateCreditScope({ ...creditScope, reference: event.target.value })} />
          </label>
        </div>
      </fieldset> : null}
      {result.downside_sensitivity ? <>
        <h5>Downside sensitivity comparison</h5>
        <p className="field-hint">Applied changes: revenue growth {percentagePointChange(result.downside_sensitivity.changes.revenue_growth_percentage_points)}, EBITDA margin {percentagePointChange(result.downside_sensitivity.changes.ebitda_margin_percentage_points)}, and interest rate {percentagePointChange(result.downside_sensitivity.changes.interest_rate_percentage_points)}. All other assumptions remain at the current case values.</p>
        <div className="report-table-wrap" role="region" aria-label="Base and downside sensitivity comparison" tabIndex={0}>
          <table aria-label="Base and downside sensitivity comparison">
            <caption>Selected cash and debt measures by forecast year{result.currency ? ` in ${result.currency}` : "; currency not identified"}.</caption>
            <thead><tr>
              <th scope="col">Measure</th>
              {result.projections.map((projection) => <th scope="col" key={`base-${projection.year}`}>Base · {forecastPeriodLabel(projection)}</th>)}
              {result.downside_sensitivity.result.projections.map((projection) => <th scope="col" key={`downside-${projection.year}`}>Downside · {forecastPeriodLabel(projection)}</th>)}
            </tr></thead>
            <tbody>{sensitivityComparisonRows.map(([key, label, format]) => <tr key={key}>
              <th scope="row">{label}</th>
              {result.projections.map((projection) => {
                const value = projection[key];
                const display = format === "ratio"
                  ? value === null ? "N/M" : `${value.toFixed(2)}x`
                  : value === null || value === undefined ? "Not available" : amount(Number(value), result.currency ?? "");
                return <td key={`base-${projection.year}`}>{display}</td>;
              })}
              {result.downside_sensitivity?.result.projections.map((projection) => {
                const value = projection[key];
                const display = format === "ratio"
                  ? value === null ? "N/M" : `${value.toFixed(2)}x`
                  : value === null || value === undefined ? "Not available" : amount(Number(value), result.currency ?? "");
                return <td key={`downside-${projection.year}`}>{display}</td>;
              })}
            </tr>)}</tbody>
          </table>
        </div>
        <p className="field-hint">Selected balance-sheet roll-forward: base case {result.balance_sheet_projection.available ? "available" : `unavailable (${balanceSheetStatusLabel(result.balance_sheet_projection.status)})`}; downside case {result.downside_sensitivity.result.balance_sheet_projection.available ? "available" : `unavailable (${balanceSheetStatusLabel(result.downside_sensitivity.result.balance_sheet_projection.status)})`}.</p>
        {result.downside_sensitivity.result.alerts.length ? <ul className="alert alert-warning" aria-label="Downside sensitivity alerts" role="status">
          {result.downside_sensitivity.result.alerts.map((alert) => <li key={`${alert.year}-${alert.key}`}>{alert.message}</li>)}
        </ul> : <p className="field-hint" aria-label="Downside sensitivity alerts" role="status">No modelled funding or debt-service shortfall is flagged under the entered downside changes.</p>}
      </> : null}
      {result.cash_reserve && <section aria-label="Operating cash reserve assessment">
        <h5>Operating cash reserve</h5>
        <p>Minimum cash target {balanceCheckAmount(result.cash_reserve.minimum_cash_reserve, result.currency ?? "")}. Negative headroom means cash is below the target. The model does not add funding.</p>
        {([["Base", result], ...(result.downside_sensitivity ? [["Downside", result.downside_sensitivity.result] as const] : [])] as const).map(([label, scenario]) =>
          scenario.cash_reserve && <div className="report-table-wrap" role="region" aria-label={`${label} cash reserve`} tabIndex={0} key={label}><table>
            <caption>{label} cash reserve headroom</caption>
            <thead><tr><th scope="col">Forecast</th><th scope="col">Year-end headroom</th><th scope="col">Year-end gap</th><th scope="col">Lowest month-end headroom</th><th scope="col">First month below target</th></tr></thead>
            <tbody>{scenario.cash_reserve.years.map((year) => {
              const period = scenario.projections.find((projection) => projection.year === year.year);
              const monthLabel = (month: number | null) => {
                const name = month === null ? undefined : period?.cash_timing_month_labels?.[month - 1];
                return `Month ${month}${name ? ` · ${name}` : ""}`;
              };
              return <tr key={year.year}><th scope="row">{period ? forecastPeriodLabel(period) : `Year ${year.year}`}</th>
              <td>{balanceCheckAmount(year.year_end_headroom, result.currency ?? "")}</td><td>{balanceCheckAmount(year.year_end_reserve_gap, result.currency ?? "")}</td>
              <td>{year.lowest_month_end_headroom === null ? "Monthly timing unavailable" : `${balanceCheckAmount(year.lowest_month_end_headroom, result.currency ?? "")} (${monthLabel(year.lowest_month)})`}</td>
              <td>{year.lowest_month_end_headroom === null ? "Monthly timing unavailable"
                : year.first_month_below_reserve === undefined ? "Refresh scenario"
                  : year.first_month_below_reserve === null ? "None" : monthLabel(year.first_month_below_reserve)}</td>
            </tr>; })}</tbody>
          </table></div>)}
      </section>}
      <h5>Indicative income statement</h5>
      <div className="report-table-wrap" role="region" aria-label="Indicative income statement" tabIndex={0}><table>
        <caption>Three-year indicative income projections{result.currency ? ` in ${result.currency}` : "; currency not identified"}.</caption>
        <thead><tr><th scope="col">Model output</th>{result.projections.map((projection) => <th scope="col" key={projection.year}>{forecastPeriodLabel(projection)}</th>)}</tr></thead>
        <tbody>{incomeProjectionRows.map(([key, label]) => <tr key={key}>
          <th scope="row">{label}</th>{result.projections.map((projection) => <td key={projection.year}>{amount(Number(projection[key]), result.currency ?? "")}</td>)}
        </tr>)}</tbody>
      </table></div>
      <h5>Cash-flow projections</h5>
      <div className="report-table-wrap" role="region" aria-label="Cash-flow projections" tabIndex={0}><table>
        <caption>Three-year indicative cash-flow projections{result.currency ? ` in ${result.currency}` : "; currency not identified"}.</caption>
        <thead><tr><th scope="col">Model output</th>{result.projections.map((projection) => <th scope="col" key={projection.year}>{forecastPeriodLabel(projection)}</th>)}</tr></thead>
        <tbody>{[...cashFlowProjectionRows, ...(Array.isArray(draft?.calculation_payload?.working_capital_schedule) ? [
          ["closing_operating_current_assets", "Closing operating current assets"],
          ["closing_operating_current_liabilities", "Closing operating current liabilities"],
        ] as Array<[keyof ScenarioProjection, string]> : [])].map(([key, label]) => <tr key={key}>
          <th scope="row">{label}</th>
          {result.projections.map((projection) => {
            const value = projection[key];
            return <td key={projection.year}>{value === undefined && (key === "new_borrowing" || key === "owner_capital_contributions")
              ? amount(0, result.currency ?? "") : amount(Number(value), result.currency ?? "")}</td>;
          })}
        </tr>)}</tbody>
      </table></div>
      <h5>Cash and debt roll-forward</h5>
      <div className="report-table-wrap" role="region" aria-label="Cash and debt roll-forward" tabIndex={0}><table>
        <caption>Closing balances carry into the next projected year{result.currency ? ` in ${result.currency}` : "; currency not identified"}.</caption>
        <thead><tr><th scope="col">Model output</th>{result.projections.map((projection) => <th scope="col" key={projection.year}>{forecastPeriodLabel(projection)}</th>)}</tr></thead>
        <tbody>{debtProjectionRows.map(([key, label]) => <tr key={key}>
          <th scope="row">{label}</th>
          {result.projections.map((projection, projectionIndex) => {
            const value = key === "opening_interest_bearing_debt" && projection[key] === undefined
              ? projectionIndex === 0
                ? numeric(values.debt)
                : result.projections[projectionIndex - 1].closing_interest_bearing_debt
              : projection[key];
            return <td key={projection.year}>{value === undefined && key === "new_borrowing" ? amount(0, result.currency ?? "") : value === null || value === undefined
              ? "Not available"
              : amount(Number(value), result.currency ?? "")}</td>;
          })}
        </tr>)}</tbody>
      </table></div>
      <h5>Selected balance-sheet roll-forward</h5>
      {result.balance_sheet_projection.available ? <>
        <p className="field-hint">Net operating working capital is current operating assets less current operating liabilities; it is not an extra asset line. The gross current-asset and current-liability movements below are included separately in total assets and liabilities. Other asset and liability balances are held constant in this selected roll-forward.</p>
        <div className="report-table-wrap" role="region" aria-label="Selected balance-sheet roll-forward" tabIndex={0}><table>
        <caption>Indicative selected balances{result.currency ? ` in ${result.currency}` : "; currency not identified"}.</caption>
        <thead><tr><th scope="col">Model output</th>{result.balance_sheet_projection.projections.map((projection) => <th scope="col" key={projection.year}>{forecastPeriodLabel(projection)}</th>)}</tr></thead>
        <tbody>{([
          ["closing_cash", "Cash and bank"],
          ["closing_operating_current_assets", "Operating current assets, excluding cash"],
          ["closing_operating_current_liabilities", "Operating current liabilities"],
          ["closing_operating_working_capital", "Net operating working capital"],
          ["closing_fixed_assets", "Net fixed assets"],
          ...(result.balance_sheet_projection.projections.every((row) => typeof row.other_assets_held_constant === "number")
            ? [["other_assets_held_constant", "Other assets held constant"]] as Array<[keyof BalanceSheetProjection, string]> : []),
          ["total_assets", "Indicative total assets"],
          ["gross_interest_bearing_debt", "Interest-bearing debt"],
          ...(result.balance_sheet_projection.projections.every((row) => typeof row.other_liabilities_held_constant === "number")
            ? [["other_liabilities_held_constant", "Other liabilities held constant"]] as Array<[keyof BalanceSheetProjection, string]> : []),
          ["total_liabilities", "Indicative total liabilities"],
          ["opening_equity", "Opening equity"],
          ["net_profit_after_tax", "Net profit after tax"],
          ["owner_capital_contributions", "Owner capital contributions"],
          ["owner_distributions", "Owner distributions or dividends"],
          ["closing_equity", "Closing equity"],
          ["total_liabilities_and_equity", "Total liabilities and equity"],
          ["balance_check", "Assets less liabilities and equity"],
          ["balance_tolerance", "Balance-check tolerance"],
          ["status", "Balance-check status"],
        ] as Array<[keyof BalanceSheetProjection, string]>).map(([key, label]) => <tr key={key}>
          <th scope="row">{label}</th>{result.balance_sheet_projection.projections.map((projection) => <td key={projection.year}>{key === "status"
            ? projection.status.replaceAll("_", " ")
            : key === "owner_capital_contributions" && projection[key] === undefined
              ? amount(0, result.currency ?? "")
            : typeof projection[key] === "number"
              ? (key === "balance_check" || key === "balance_tolerance" || key === "other_assets_held_constant" || key === "other_liabilities_held_constant"
                ? balanceCheckAmount(projection[key], result.currency ?? "")
                : amount(projection[key], result.currency ?? ""))
              : "Not available"}</td>)}
        </tr>)}</tbody>
        </table></div>
      </> : <p className="alert alert-warning" role="status">The selected balance-sheet projection is unavailable: {balanceSheetStatusGuidance(result.balance_sheet_projection.status)}</p>}
      <h5>Coverage and leverage indicators</h5>
      <p>These forecast ratios are model indicators, not lender covenants or approval thresholds. Cash available / modelled debt service uses the interest and principal assumptions entered above; it may exclude other facilities, fees, lease payments or lender-specific EBITDA adjustments. Check the full debt schedule and lender definitions before using it in a lending discussion. Leverage is shown as N/M when EBITDA is zero or negative; interest cover is N/M when no interest is modelled.</p>
      <div className="report-table-wrap" role="region" aria-label="Coverage and leverage indicators" tabIndex={0}><table>
        <caption>Indicative coverage and closing debt ratios for the entered case.</caption>
        <thead><tr><th scope="col">Indicator</th>{result.projections.map((projection) => <th scope="col" key={projection.year}>{forecastPeriodLabel(projection)}</th>)}</tr></thead>
        <tbody>{indicatorRows.map(([key, label]) => <tr key={key}>
          <th scope="row">{label}</th>
          {result.projections.map((projection) => {
            const value = projection[key];
            return <td key={projection.year}>{value === null ? "N/M" : `${Number(value).toFixed(2)}x`}</td>;
          })}
        </tr>)}</tbody>
      </table></div>
      <h5>Scenario alerts</h5>
      {result.alerts.length ? <ul className="alert alert-warning" aria-label="Scenario alerts" role="status">
        {result.alerts.map((alert) => <li key={`${alert.year}-${alert.key}`}>{alert.message}</li>)}
      </ul> : <p className="field-hint" aria-label="Scenario alerts" role="status">No modelled funding or debt-service shortfall is flagged under the entered assumptions. This screening result does not confirm ability to pay actual obligations.</p>}
      <ul className="alert alert-warning" aria-label="Scenario limitations">{result.warnings.map((warning) => <li key={warning}>{warning}</li>)}</ul>
      </div> : null}
      <ScenarioCheckpoints draft={draft} basisSignature={basisSignature}
        canSave={Boolean(result && draft?.calculation_payload && draftMatchesBasis && !timingDirty)}
        onChange={(next) => onDraftChange?.(next)} onRestore={onRestoreCheckpoint} />
    </details>
  </section>;
}
