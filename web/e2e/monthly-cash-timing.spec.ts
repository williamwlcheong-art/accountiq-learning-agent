import { expect, test } from "@playwright/test";
import {
  calculateMonthlyCash, cashFlowKeys, defaultFinancingSchedule, defaultMonthlySchedule, defaultTimingWeights,
  readTimingEdits, scheduleToWeights, summarizeMonthlyCash, type AnnualCashFlow,
} from "../lib/monthly-cash-timing";

test("separate financing timing reveals offsetting borrowing and repayment", () => {
  const projection: AnnualCashFlow = {
    opening_cash: 10, closing_cash: 10, cash_flow_from_operations: 0,
    cash_flow_from_investing: 0, cash_flow_from_financing: 0,
    new_borrowing: 100, owner_capital_contributions: 0, interest: 0,
    principal_repayment: 100, owner_distributions: 0,
  };
  const financing = defaultFinancingSchedule()[0];
  financing.new_borrowing = [...Array<number>(11).fill(0), 10000];
  financing.principal_repayment = [10000, ...Array<number>(11).fill(0)];
  const result = calculateMonthlyCash(projection, defaultTimingWeights(), financing);
  if (!("months" in result) || !result.months) throw new Error("Expected monthly results");
  expect(result.months[0]).toMatchObject({ closing: -90, financingComponents: { principal_repayment: -100 } });
  expect(result.months[11]).toMatchObject({ closing: 10, financingComponents: { new_borrowing: 100 } });
});

const annual: AnnualCashFlow = {
  opening_cash: 100, cash_flow_from_operations: 120,
  cash_flow_from_investing: -180, cash_flow_from_financing: 80, closing_cash: 120,
};

test("funding overview identifies the first and worst shortfalls across years", () => {
  const weights = Array.from({ length: 3 }, defaultTimingWeights);
  weights[0].forEach((row, index) => { row.cash_flow_from_investing = index === 0 ? "100" : "0"; });
  weights[1].forEach((row, index) => { row.cash_flow_from_investing = index === 0 ? "100" : "0"; });
  const projections = [
    { ...annual, year: 1, period_label: "Year one" },
    { opening_cash: 120, cash_flow_from_operations: 120, cash_flow_from_investing: -240,
      cash_flow_from_financing: 0, closing_cash: 0, year: 2, period_label: "Year two", cash_timing_month_labels: ["April"] },
    { opening_cash: 0, cash_flow_from_operations: 120, cash_flow_from_investing: 0,
      cash_flow_from_financing: 0, closing_cash: 120, year: 3 },
  ];
  const summary = summarizeMonthlyCash(projections, weights);
  expect(summary?.first).toMatchObject({ year: 1, month: 1, period: "Year one" });
  expect(summary?.lowest).toMatchObject({ year: 2, month: 1, monthLabel: "April", cash: -110 });
  expect(summary?.cashNeeded).toBe(110);
  weights[2][0].cash_flow_from_operations = "";
  expect(summarizeMonthlyCash(projections, weights)).toBeNull();
  expect(summarizeMonthlyCash(projections, weights.slice(0, 2))).toBeNull();
});

test("monthly editing drafts preserve incomplete entries and reject malformed shapes", () => {
  const edits = defaultMonthlySchedule().map(scheduleToWeights);
  edits[1][0].cash_flow_from_investing = "";
  expect(readTimingEdits(edits)).toEqual(edits);
  expect(readTimingEdits(edits.slice(0, 2))).toBeNull();
  expect(readTimingEdits([{ }, ...edits.slice(1)])).toBeNull();
  edits[0][0].cash_flow_from_operations = "x".repeat(33);
  expect(readTimingEdits(edits)).toBeNull();
});

test("monthly timing reconciles signed activities and closing cash to cents", () => {
  const result = calculateMonthlyCash(annual, defaultTimingWeights());
  expect("months" in result).toBeTruthy();
  if (!("months" in result) || !result.months) throw new Error("Expected monthly results");
  expect(result.months).toHaveLength(12);
  expect(result.months[0].opening).toBe(100);
  expect(result.months[11].closing).toBe(120);
  for (const [field, total] of [["operations", 120], ["investing", -180], ["financing", 80]] as const) {
    expect(result.months.reduce((sum, month) => sum + Math.round(month[field] * 100), 0)).toBe(total * 100);
  }
});

test("front-loaded investment reveals a shortfall despite positive year-end cash", () => {
  const weights = defaultTimingWeights();
  for (let i = 0; i < 12; i++) weights[i].cash_flow_from_investing = i === 0 ? "100" : "0";
  const result = calculateMonthlyCash(annual, weights);
  if (!("months" in result) || !result.months) throw new Error("Expected monthly results");
  expect(result.months[0].closing).toBeLessThan(0);
  expect(result.months[1].investing).toBe(0);
  expect(result.months[11].closing).toBe(120);
});

test("monthly timing rejects invalid allocations and unreconciled or unsafe amounts", () => {
  for (const value of ["", "-1", "100.01", "1.001", "NaN", "1e2"]) {
    const weights = defaultTimingWeights();
    weights[0].cash_flow_from_operations = value;
    expect(calculateMonthlyCash(annual, weights)).toHaveProperty("error");
  }
  const weights = defaultTimingWeights();
  weights[0].cash_flow_from_operations = "9";
  expect(calculateMonthlyCash(annual, weights)).toHaveProperty("error", expect.stringContaining("100%"));
  expect(calculateMonthlyCash({ ...annual, closing_cash: 125 }, defaultTimingWeights())).toHaveProperty("error", expect.stringContaining("reconcile"));
  expect(calculateMonthlyCash({ ...annual, opening_cash: Number.MAX_VALUE }, defaultTimingWeights())).toHaveProperty("error", expect.stringContaining("numeric range"));
});

test("monthly allocation preserves pennies and explicitly identifies annual rounding", () => {
  const weights = defaultTimingWeights();
  for (const key of cashFlowKeys) {
    for (let i = 0; i < 12; i++) weights[i][key] = i === 5 ? "100" : "0";
  }
  const result = calculateMonthlyCash({
    opening_cash: 1, cash_flow_from_operations: 0.01, cash_flow_from_investing: -0.02,
    cash_flow_from_financing: 0.03, closing_cash: 1.03,
  }, weights);
  if (!("months" in result) || !result.months) throw new Error("Expected monthly results");
  expect(result.months[5]).toMatchObject({ operations: 0.01, investing: -0.02, financing: 0.03 });
  expect(result.roundingAdjustment).toBe(0.01);
  expect(result.months[11]).toMatchObject({ rounding: 0.01, closing: 1.03 });
});

test("monthly preview rounds positive and negative half cents like the server", () => {
  const weights = defaultTimingWeights();
  for (const key of cashFlowKeys) {
    for (let i = 0; i < 12; i++) weights[i][key] = i === 0 ? "100" : "0";
  }
  const result = calculateMonthlyCash({
    opening_cash: -1.005, closing_cash: -1.005,
    cash_flow_from_operations: 1.005, cash_flow_from_investing: -1.005,
    cash_flow_from_financing: 0,
  }, weights);
  if (!("months" in result) || !result.months) throw new Error("Expected monthly results");
  expect(result.months[0]).toMatchObject({
    opening: -1.01, operations: 1.01, investing: -1.01, closing: -1.01,
  });
});
