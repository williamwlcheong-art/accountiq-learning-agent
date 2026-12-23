import { expect, test } from "@playwright/test";
import { buildReconciliationRegister } from "../lib/financial-source-register";
import type { FinancialRow } from "../components/wizard/financial-snapshot";

const row: FinancialRow = {
  document_id: 1, source_filename: "fictional.pdf", statement: "bs", row_key: "total_assets",
  period: "FY2026", value: 1000, currency: "NZD",
};
const statements = [{ statement: "bs" as const, periods: [{
  period: "FY2026", period_label: "=untrusted",
  checks: [{ name: "Assets less liabilities and equity", status: "within_review_tolerance", difference: -3, tolerance: 5 }],
}] }];

test("reconciliation register retains signed differences and guards spreadsheet text", () => {
  const csv = buildReconciliationRegister([row], statements);
  expect(csv).toContain('"Review tolerance in whole currency units"');
  expect(csv).toContain('"\'=untrusted"');
  expect(csv).toContain('"within_review_tolerance",-3,5,"NZD"');
});

test("reconciliation register leaves currency blank when sources disagree or are unknown", () => {
  for (const currency of ["USD", null]) {
    const csv = buildReconciliationRegister([row, { ...row, statement: "cf", currency }], statements);
    expect(csv).toContain('"within_review_tolerance",-3,5,');
    expect(csv).not.toContain('"NZD"');
  }
});
