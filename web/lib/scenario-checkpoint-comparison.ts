type InputRecord = Record<string, unknown>;

export type CheckpointDriver = {
  key: string;
  label: string;
  unit: "percent" | "amount";
  value: number | null;
};

export type CheckpointComparison = {
  name: string;
  payload: InputRecord;
  result: {
    currency: string | null;
    projections: Array<{ year: number; revenue: number; closing_cash: number; closing_interest_bearing_debt: number }>;
    balance_sheet_projection: { projections: Array<{ year: number; status: string }> };
  };
};

function record(value: unknown): InputRecord {
  return value && typeof value === "object" && !Array.isArray(value) ? value as InputRecord : {};
}

function number(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

/** Read the same recurring or annual inputs used by the model. */
export function checkpointDrivers(payload: InputRecord, year: number): CheckpointDriver[] {
  const base = record(payload.base);
  const assumptions = record(payload.assumptions);
  function annual(schedule: string): InputRecord {
    const entries = payload[schedule];
    return Array.isArray(entries) ? record(entries[year - 1]) : assumptions;
  }
  const operating = annual("operating_schedule");
  const depreciation = annual("depreciation_schedule");
  const rates = annual("tax_interest_schedule");
  const workingCapital = annual("working_capital_schedule");
  const funding = annual("funding_schedule");
  const repayments = annual("repayment_schedule");
  const grossSchedule = Array.isArray(payload.working_capital_schedule);
  const assets = number(workingCapital.operating_current_assets_pct);
  const liabilities = number(workingCapital.operating_current_liabilities_pct);
  const driver = (key: string, label: string, unit: CheckpointDriver["unit"], value: unknown): CheckpointDriver =>
    ({ key, label, unit, value: number(value) });
  return [
    driver("base_revenue", "Starting revenue", "amount", base.revenue),
    driver("base_ebitda", "Starting EBITDA", "amount", base.ebitda),
    driver("opening_cash", "Opening cash", "amount", base.cash),
    driver("opening_debt", "Opening interest-bearing debt", "amount", base.debt),
    driver("opening_wc", "Opening operating working capital", "amount", base.operating_working_capital),
    driver("opening_assets", "Opening total assets", "amount", base.total_assets),
    driver("opening_liabilities", "Opening total liabilities", "amount", base.total_liabilities),
    driver("opening_equity", "Opening equity", "amount", base.equity),
    driver("opening_fixed", "Opening net fixed assets", "amount", base.fixed_assets),
    driver("opening_oca", "Opening operating current assets", "amount", base.operating_current_assets),
    driver("opening_ocl", "Opening operating current liabilities", "amount", base.operating_current_liabilities),
    driver("growth", "Revenue growth", "percent", operating.revenue_growth_pct),
    driver("margin", "EBITDA margin", "percent", operating.ebitda_margin_pct),
    driver("capex", "Capital expenditure / revenue", "percent", operating.capex_pct),
    driver("depreciation", "Depreciation and amortisation / revenue", "percent", depreciation.depreciation_pct),
    driver("tax", "Cash tax rate", "percent", rates.cash_tax_rate_pct),
    driver("interest", "Interest rate", "percent", rates.interest_rate_pct),
    driver("working_capital", "Operating working capital / revenue", "percent",
      grossSchedule ? assets !== null && liabilities !== null ? assets - liabilities : null
        : workingCapital.operating_working_capital_pct),
    driver("operating_assets", "Operating current assets / revenue", "percent", assets),
    driver("operating_liabilities", "Operating current liabilities / revenue", "percent", liabilities),
    driver("borrowing", "New borrowing", "amount",
      Array.isArray(payload.funding_schedule) ? funding.new_borrowing : assumptions.annual_new_borrowing ?? 0),
    driver("contributions", "Owner capital contributions", "amount",
      Array.isArray(payload.funding_schedule) ? funding.owner_capital_contributions : assumptions.annual_owner_capital_contributions ?? 0),
    driver("repayment", "Requested principal repayment", "amount",
      Array.isArray(payload.repayment_schedule) ? repayments.principal_repayment : assumptions.annual_principal_repayment ?? 0),
    driver("distribution", "Owner distributions", "amount",
      Array.isArray(payload.repayment_schedule) ? repayments.owner_distributions : assumptions.annual_owner_distributions ?? 0),
    driver("reserve", "Minimum cash reserve", "amount", payload.minimum_cash_reserve),
  ];
}

/** Produce an Excel-friendly handoff from server-recalculated base cases. */
export function checkpointComparisonCsv(cases: CheckpointComparison[]): string {
  function cell(value: string | number | null): string {
    if (value === null) return "";
    if (typeof value === "number") return Number.isFinite(value) ? String(value) : "";
    // Spreadsheet applications may interpret text beginning with these
    // characters as a formula, even inside a quoted CSV field.
    const safe = /^[\s]*[=+\-@\t\r]/.test(value) ? `'${value}` : value;
    return `"${safe.replaceAll('"', '""')}"`;
  }
  const headers = [
    "Checkpoint", "Forecast year", "Currency", "P&L source period", "Opening balance-sheet date",
    ...checkpointDrivers({}, 1).map((driver) => `${driver.label} (${driver.unit === "percent" ? "%" : "currency units"})`),
    "Projected revenue", "Closing cash", "Closing interest-bearing debt", "Balance-sheet status",
  ];
  const rows = cases.flatMap(({ name, payload, result }) => result.projections.map((year) => {
    const base = record(payload.base);
    return [
      name, year.year, result.currency, typeof base.pnl_period === "string" ? base.pnl_period : null,
      typeof base.balance_sheet_period === "string" ? base.balance_sheet_period : null,
      ...checkpointDrivers(payload, year.year).map((driver) => driver.value),
      year.revenue, year.closing_cash, year.closing_interest_bearing_debt,
      result.balance_sheet_projection.projections.find((row) => row.year === year.year)?.status ?? null,
    ];
  }));
  return "\uFEFF" + [headers, ...rows].map((row) => row.map(cell).join(",")).join("\r\n") + "\r\n";
}
