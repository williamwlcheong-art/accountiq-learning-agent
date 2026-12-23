import { expect, test } from "@playwright/test";
import { compareScenarioCash } from "../lib/scenario-cash-comparison";

const base = [
  { year: 1, period_label: "Year 1", opening_cash: 100, cash_flow_from_operations: 50,
    cash_flow_from_investing: -20, cash_flow_from_financing: -10, closing_cash: 120 },
  { year: 2, period_label: "Year 2", opening_cash: 120, cash_flow_from_operations: 50,
    cash_flow_from_investing: -20, cash_flow_from_financing: -10, closing_cash: 140 },
];
const downside = [
  { ...base[0], cash_flow_from_operations: 30, closing_cash: 100 },
  { ...base[1], opening_cash: 100, cash_flow_from_operations: 35, cash_flow_from_financing: -5, closing_cash: 110 },
];

test("cash comparison carries prior-year differences and reconciles each activity", () => {
  const rows = compareScenarioCash(base, downside)!;
  expect(rows[0]).toMatchObject({ opening: 0, operations: -20, investing: 0, financing: 0, closing: -20 });
  expect(rows[1]).toMatchObject({ opening: -20, operations: -15, investing: 0, financing: 5, closing: -30, rounding: 0 });
  for (const row of rows) expect(row.opening + row.operations + row.investing + row.financing + row.rounding).toBe(row.closing);
});

test("cash comparison withholds mismatched, incomplete or unreconciled projections", () => {
  expect(compareScenarioCash(base, downside.slice(1))).toBeNull();
  expect(compareScenarioCash(base, [downside[0], { ...downside[1], period_label: "Other year" }])).toBeNull();
  expect(compareScenarioCash(base, [downside[0], { ...downside[1], closing_cash: 111 }])).toBeNull();
  expect(compareScenarioCash(base, [downside[0], { ...downside[1], opening_cash: NaN }])).toBeNull();
  expect(compareScenarioCash(base, [downside[0], { ...downside[1], opening_cash: 1e20 }])).toBeNull();
  const rounded = compareScenarioCash(base, [downside[0], { ...downside[1], closing_cash: 110.02 }]);
  expect(rounded?.[1].rounding).toBe(0.02);
});
