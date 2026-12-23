type CashProjection = {
  year: number;
  period_label?: string;
  opening_cash?: number;
  closing_cash: number;
  cash_flow_from_operations: number;
  cash_flow_from_investing: number;
  cash_flow_from_financing: number;
};

type CashDifference = {
  year: number;
  label: string;
  opening: number;
  operations: number;
  investing: number;
  financing: number;
  rounding: number;
  closing: number;
};

// Compare displayed currency amounts in cents. Do not present an unexplained
// difference as a cash-flow driver when the source roll-forwards do not tie.
export function compareScenarioCash(base: CashProjection[], downside: CashProjection[]): CashDifference[] | null {
  if (!base.length || base.length !== downside.length) return null;
  const cents = (value: number | undefined) => {
    if (typeof value !== "number" || !Number.isFinite(value)) return null;
    const result = Math.round(value * 100);
    return Number.isSafeInteger(result) && Math.abs(result) <= 500_000_000_000_000 ? result : null;
  };
  const amounts = (row: CashProjection) => {
    const values = [row.opening_cash, row.cash_flow_from_operations, row.cash_flow_from_investing,
      row.cash_flow_from_financing, row.closing_cash].map(cents);
    if (values.some((value) => value === null)) return null;
    const [opening, operations, investing, financing, closing] = values as number[];
    const rounding = closing - opening - operations - investing - financing;
    if (!Number.isSafeInteger(rounding) || Math.abs(rounding) > 3) return null;
    return { opening, operations, investing, financing, closing };
  };
  const seen = new Set<number>();
  const differences: CashDifference[] = [];
  for (const row of base) {
    const matches = downside.filter((item) => item.year === row.year);
    if (seen.has(row.year) || matches.length !== 1 || (row.period_label ?? "") !== (matches[0].period_label ?? "")) return null;
    seen.add(row.year);
    const left = amounts(row);
    const right = amounts(matches[0]);
    if (!left || !right) return null;
    const delta = (key: keyof typeof left) => right[key] - left[key];
    const rounding = delta("closing") - delta("opening") - delta("operations") - delta("investing") - delta("financing");
    if (![...Object.keys(left).map((key) => delta(key as keyof typeof left)), rounding].every(Number.isSafeInteger)) return null;
    differences.push({ year: row.year, label: row.period_label?.trim() || `Forecast year ${row.year}`,
      opening: delta("opening") / 100, operations: delta("operations") / 100,
      investing: delta("investing") / 100, financing: delta("financing") / 100,
      rounding: rounding / 100, closing: delta("closing") / 100 });
  }
  return differences;
}
