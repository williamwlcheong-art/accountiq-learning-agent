export const cashFlowKeys = [
  "cash_flow_from_operations",
  "cash_flow_from_investing",
  "cash_flow_from_financing",
] as const;

export type CashFlowKey = typeof cashFlowKeys[number];
export const financingKeys = ["new_borrowing", "owner_capital_contributions", "interest", "principal_repayment", "owner_distributions"] as const;
export type FinancingKey = typeof financingKeys[number];
export type FinancingTimingSchedule = Array<Record<FinancingKey, number[]>>;
export type FinancingTimingWeights = Array<Record<FinancingKey, string>>;
export type TimingWeights = Record<CashFlowKey, string>[];
export type AnnualCashFlow = Record<CashFlowKey, number> & {
  opening_cash: number;
  closing_cash: number;
} & Partial<Record<FinancingKey, number>>;

export function defaultTimingWeights(): TimingWeights {
  return Array.from({ length: 12 }, (_, index) => ({
    cash_flow_from_operations: index === 11 ? "8.37" : "8.33",
    cash_flow_from_investing: index === 11 ? "8.37" : "8.33",
    cash_flow_from_financing: index === 11 ? "8.37" : "8.33",
  }));
}

// Fictional public presets allocate net activities without changing annual cash.
export function sampleTimingWeights(timing: "even" | "early"): TimingWeights {
  const weights = defaultTimingWeights();
  if (timing === "early") {
    weights.forEach((month, index) => {
      month.cash_flow_from_operations = index < 3 ? "0" : index === 11 ? "11.12" : "11.11";
      month.cash_flow_from_investing = index === 0 ? "100" : "0";
    });
  }
  return weights;
}

function basisPoints(value: string): number | null {
  if (!/^\d{1,3}(?:\.\d{1,2})?$/.test(value.trim())) return null;
  const [whole, fraction = ""] = value.trim().split(".");
  const points = Number(whole) * 100 + Number(fraction.padEnd(2, "0"));
  return points <= 10000 ? points : null;
}

function cents(value: number): bigint | null {
  if (!Number.isFinite(value)) return null;
  // Match Decimal(str(value)) and ROUND_HALF_UP in the server model.
  // Multiplying a binary float by 100 can move a half-cent across the tie.
  const [mantissa, exponentText = "0"] = Math.abs(value).toString().split("e");
  const [whole, fraction = ""] = mantissa.split(".");
  const digits = BigInt(whole + fraction);
  const power = Number(exponentText) - fraction.length + 2;
  const numerator = power >= 0 ? digits * BigInt(10) ** BigInt(power) : digits;
  const denominator = power >= 0 ? BigInt(1) : BigInt(10) ** BigInt(-power);
  if (numerator > BigInt(Number.MAX_SAFE_INTEGER) * denominator) return null;
  const rounded = (numerator * BigInt(2) + denominator) / (denominator * BigInt(2));
  return value < 0 ? -rounded : rounded;
}

function allocate(total: bigint, points: number[]): bigint[] {
  const sign = total < BigInt(0) ? BigInt(-1) : BigInt(1);
  const magnitude = total * sign;
  let previous = BigInt(0);
  let cumulative = 0;
  return points.map((point) => {
    cumulative += point;
    const rounded = ((magnitude * BigInt(cumulative) + BigInt(5000)) / BigInt(10000)) * sign;
    const amount = rounded - previous;
    previous = rounded;
    return amount;
  });
}

export function calculateMonthlyCash(annual: AnnualCashFlow, weights: TimingWeights, financing?: FinancingTimingSchedule[number] | null) {
  if (weights.length !== 12) return { error: "Enter allocations for all 12 months." } as const;
  const points = Object.fromEntries(cashFlowKeys.map((key) => [
    key, weights.map((row) => basisPoints(row[key])),
  ])) as Record<CashFlowKey, (number | null)[]>;
  if (cashFlowKeys.some((key) => points[key].some((point) => point === null))) {
    return { error: "Enter percentages from 0 to 100, with up to two decimal places." } as const;
  }
  const validPoints = points as Record<CashFlowKey, number[]>;
  if (cashFlowKeys.some((key) => validPoints[key].reduce((sum, point) => sum + point, 0) !== 10000)) {
    return { error: "Each activity’s monthly percentages must total 100%." } as const;
  }
  const opening = cents(annual.opening_cash);
  const closing = cents(annual.closing_cash);
  const flows = cashFlowKeys.map((key) => cents(annual[key]));
  const rangeError = { error: "Monthly timing is unavailable for these amounts because they exceed the supported numeric range." } as const;
  if (opening === null || closing === null || flows.some((flow) => flow === null)) return rangeError;
  const amounts = flows as bigint[];
  let adjustment = closing - amounts.reduce((sum, amount) => sum + amount, opening);
  if (adjustment < BigInt(-2) || adjustment > BigInt(2)) {
    return { error: "Monthly timing is unavailable because the annual cash movements do not reconcile to closing cash." } as const;
  }
  const allocations = amounts.map((amount, index) => allocate(amount, validPoints[cashFlowKeys[index]]));
  let financingAllocations: bigint[][] | null = null;
  if (financing) {
    const componentAmounts = financingKeys.map((key) => annual[key] == null ? null : cents(annual[key]!));
    if (componentAmounts.some((amount) => amount === null || amount < BigInt(0)) ||
      financingKeys.some((key) => !Array.isArray(financing[key]) || financing[key].length !== 12 ||
        financing[key].some((point) => !Number.isInteger(point) || point < 0 || point > 10000) ||
        financing[key].reduce((sum, point) => sum + point, 0) !== 10000)) return rangeError;
    financingAllocations = componentAmounts.map((amount, index) => allocate(
      amount! * BigInt(index < 2 ? 1 : -1), financing[financingKeys[index]],
    ));
    const difference = amounts[2] - financingAllocations.flat().reduce((sum, amount) => sum + amount, BigInt(0));
    if (difference < BigInt(-3) || difference > BigInt(3)) return rangeError;
    adjustment += difference;
  }
  const maximum = BigInt(Number.MAX_SAFE_INTEGER);
  const safe = (value: bigint) => value >= -maximum && value <= maximum;
  let balance = opening;
  const months = [];
  for (let index = 0; index < 12; index++) {
    const [operations, investing, netFinancing] = allocations.map((values) => values[index]);
    const financing = financingAllocations ? financingAllocations.reduce((sum, values) => sum + values[index], BigInt(0)) : netFinancing;
    const rounding = index === 11 ? adjustment : BigInt(0);
    const start = balance;
    balance += operations + investing + financing + rounding;
    if (![start, balance, operations, investing, financing, rounding].every(safe)) return rangeError;
    months.push({
      month: index + 1, opening: Number(start) / 100,
      operations: Number(operations) / 100, investing: Number(investing) / 100,
      financing: Number(financing) / 100, rounding: Number(rounding) / 100,
      ...(financingAllocations ? { financingComponents: Object.fromEntries(financingKeys.map((key, component) =>
        [key, Number(financingAllocations![component][index]) / 100])) as Record<FinancingKey, number> } : {}),
      closing: Number(balance) / 100,
    });
  }
  return { months, roundingAdjustment: Number(adjustment) / 100 } as const;
}

type TimingYear = AnnualCashFlow & { year: number; period_label?: string; cash_timing_month_labels?: string[] | null };

/** Summarise the same month-end calculations shown in the detailed editor. */
export function summarizeMonthlyCash(projections: TimingYear[], weights: TimingWeights[], financing?: FinancingTimingSchedule | null) {
  if (!projections.length || projections.length !== weights.length) return null;
  const years = projections.map((projection, index) => {
    const result = calculateMonthlyCash(projection, weights[index], financing?.[index]);
    if (!("months" in result) || !result.months?.length) return null;
    const months = result.months;
    const lowest = months.reduce((a, b) => b.closing < a.closing ? b : a);
    const first = months.find((month) => month.closing < 0);
    const label = (month: number) => ({
      year: projection.year, period: projection.period_label || `Forecast year ${projection.year}`,
      month, monthLabel: projection.cash_timing_month_labels?.[month - 1] || null,
    });
    return { lowest: { ...label(lowest.month), cash: lowest.closing }, first: first ? label(first.month) : null };
  });
  if (years.some((year) => year === null)) return null;
  const valid = years.filter((year): year is NonNullable<typeof year> => year !== null);
  const lowest = valid.reduce((a, b) => b.lowest.cash < a.lowest.cash ? b : a).lowest;
  const first = valid.find((year) => year.first)?.first ?? null;
  return { lowest, first, cashNeeded: Math.max(0, -lowest.cash) };
}

export type MonthlyTimingSchedule = Array<Record<"operations" | "investing" | "financing", number[]>>;
const timingKeys = ["operations", "investing", "financing"] as const;

// Editing drafts can be incomplete. Accept bounded text only and validate the
// allocations separately before using them in a calculation.
export function readTimingEdits(value: unknown): TimingWeights[] | null {
  if (!Array.isArray(value) || value.length !== 3) return null;
  for (const year of value) {
    if (!Array.isArray(year) || year.length !== 12) return null;
    for (const row of year) {
      if (!row || typeof row !== "object" || Object.keys(row).length !== cashFlowKeys.length
        || !cashFlowKeys.every((key) => typeof row[key] === "string" && row[key].length <= 32)) return null;
    }
  }
  return value as TimingWeights[];
}

export function defaultMonthlySchedule(): MonthlyTimingSchedule {
  return Array.from({ length: 3 }, () => Object.fromEntries(timingKeys.map((key) => [
    key, Array.from({ length: 12 }, (_, index) => index === 11 ? 837 : 833),
  ])) as MonthlyTimingSchedule[number]);
}

export function scheduleToWeights(schedule: MonthlyTimingSchedule[number]): TimingWeights {
  return Array.from({ length: 12 }, (_, index) => ({
    cash_flow_from_operations: String(schedule.operations[index] / 100),
    cash_flow_from_investing: String(schedule.investing[index] / 100),
    cash_flow_from_financing: String(schedule.financing[index] / 100),
  }));
}

export function weightsToSchedule(weights: TimingWeights): MonthlyTimingSchedule[number] | null {
  if (weights.length !== 12) return null;
  const values = cashFlowKeys.map((key) => weights.map((row) => basisPoints(row[key])));
  if (values.some((points) => points.some((point) => point === null) || points.reduce<number>((sum, point) => sum + (point ?? 0), 0) !== 10000)) return null;
  return Object.fromEntries(timingKeys.map((key, index) => [key, values[index]])) as MonthlyTimingSchedule[number];
}

export function readMonthlySchedule(value: unknown): MonthlyTimingSchedule | null {
  if (!Array.isArray(value) || value.length !== 3) return null;
  for (const entry of value) {
    if (!entry || typeof entry !== "object" || Object.keys(entry).length !== 3) return null;
    for (const key of timingKeys) {
      const points: unknown = entry[key];
      if (!Array.isArray(points) || points.length !== 12
        || !points.every((point) => Number.isInteger(point) && point >= 0 && point <= 10000)
        || points.reduce((sum: number, point: number) => sum + point, 0) !== 10000) return null;
    }
  }
  return value as MonthlyTimingSchedule;
}

export function readFinancingSchedule(value: unknown): FinancingTimingSchedule | null {
  if (!Array.isArray(value) || value.length !== 3) return null;
  for (const entry of value) {
    if (!entry || typeof entry !== "object" || Object.keys(entry).length !== financingKeys.length) return null;
    for (const key of financingKeys) {
      const points: unknown = entry[key];
      if (!Array.isArray(points) || points.length !== 12
        || !points.every((point) => Number.isInteger(point) && point >= 0 && point <= 10000)
        || points.reduce((sum: number, point: number) => sum + point, 0) !== 10000) return null;
    }
  }
  return value as FinancingTimingSchedule;
}

export function financingScheduleToWeights(schedule: FinancingTimingSchedule[number]): FinancingTimingWeights {
  return Array.from({ length: 12 }, (_, index) =>
    Object.fromEntries(financingKeys.map((key) => [key, String(schedule[key][index] / 100)])) as Record<FinancingKey, string>);
}

export function financingWeightsToSchedule(weights: FinancingTimingWeights): FinancingTimingSchedule[number] | null {
  if (weights.length !== 12) return null;
  const values = financingKeys.map((key) => weights.map((row) => basisPoints(row[key])));
  if (values.some((points) => points.some((point) => point === null) || points.reduce<number>((sum, point) => sum + (point ?? 0), 0) !== 10000)) return null;
  return Object.fromEntries(financingKeys.map((key, index) => [key, values[index]])) as FinancingTimingSchedule[number];
}

export function defaultFinancingSchedule(): FinancingTimingSchedule {
  return Array.from({ length: 3 }, () => Object.fromEntries(financingKeys.map((key) => [
    key, Array.from({ length: 12 }, (_, index) => index === 11 ? 837 : 833),
  ])) as FinancingTimingSchedule[number]);
}

export function readFinancingEdits(value: unknown): FinancingTimingWeights[] | null {
  if (!Array.isArray(value) || value.length !== 3) return null;
  for (const year of value) {
    if (!Array.isArray(year) || year.length !== 12) return null;
    for (const row of year) {
      if (!row || typeof row !== "object" || Object.keys(row).length !== financingKeys.length
        || !financingKeys.every((key) => typeof row[key] === "string" && row[key].length <= 32)) return null;
    }
  }
  return value as FinancingTimingWeights[];
}
