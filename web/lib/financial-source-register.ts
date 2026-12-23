import type { FinancialRow } from "@/components/wizard/financial-snapshot";

function csvText(value: string | number | null | undefined): string {
  if (value == null) return "";
  if (typeof value === "number") return Number.isFinite(value) ? String(value) : "";
  // Spreadsheet applications may interpret untrusted text as a formula.
  const safe = /^[\s\u0000-\u001f]*[=+\-@]/.test(value) || /^[\t\r\n]/.test(value)
    ? `'${value}` : value;
  return `"${safe.replaceAll('"', '""')}"`;
}

export function buildFinancialSourceRegister(rows: FinancialRow[]): string {
  const headings = ["Statement", "Category", "Source label", "Period", "Source period label",
    "Value in whole currency units", "Currency", "Source filename", "Source page"];
  const records = rows.map((row) => [row.statement, row.row_key, row.raw_label ?? row.row_label,
    row.period, row.period_label, row.value, row.currency, row.source_filename, row.source_page]);
  return "\uFEFF" + [headings, ...records].map((record) => record.map(csvText).join(",")).join("\r\n") + "\r\n";
}

type ReconciliationPeriods = Array<{
  period: string;
  period_label?: string;
  checks: Array<{ name: string; status: string; difference: number; tolerance?: number }>;
}>;

/** Export the checked results as supplied by the analysis, retaining unknown units. */
export function buildReconciliationRegister(
  rows: FinancialRow[],
  statements: Array<{ statement: "pnl" | "bs" | "cf"; periods: ReconciliationPeriods }>,
): string {
  const headings = ["Statement", "Period", "Source period label", "Check", "Result",
    "Difference in whole currency units", "Review tolerance in whole currency units", "Currency"];
  const records = statements.flatMap(({ statement, periods }) => periods.flatMap((period) => {
    // Checks can span statements, such as the cash-flow closing cash check.
    // Leave the unit blank if any source for the period has an unknown or different currency.
    const currencies = new Set(rows.filter((row) => row.period === period.period)
      .map((row) => row.currency?.trim().toUpperCase() || null));
    const currency = currencies.size === 1 ? [...currencies][0] : null;
    return period.checks.map((check) => [statement, period.period, period.period_label, check.name,
      check.status, check.difference, check.tolerance, currency]);
  }));
  return "\uFEFF" + [headings, ...records].map((record) => record.map(csvText).join(",")).join("\r\n") + "\r\n";
}
