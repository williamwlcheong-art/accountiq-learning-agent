import { expect, test } from "@playwright/test";
import { checkpointComparisonCsv, checkpointDrivers } from "../lib/scenario-checkpoint-comparison";

test("checkpoint drivers use each year's scheduled inputs and preserve missing values", () => {
  const payload = {
    base: { revenue: 1000, cash: 100 },
    assumptions: {},
    operating_schedule: [1, 2, 3].map((n) => ({ revenue_growth_pct: n, ebitda_margin_pct: 20 + n, capex_pct: 3 })),
    depreciation_schedule: [1, 2, 3].map((n) => ({ depreciation_pct: n + 4 })),
    tax_interest_schedule: [1, 2, 3].map((n) => ({ cash_tax_rate_pct: 28, interest_rate_pct: n + 5 })),
    working_capital_schedule: [1, 2, 3].map((n) => ({ operating_current_assets_pct: 20 + n, operating_current_liabilities_pct: 10 })),
    funding_schedule: [1, 2, 3].map((n) => ({ new_borrowing: n * 100, owner_capital_contributions: n * 10 })),
    repayment_schedule: [1, 2, 3].map((n) => ({ principal_repayment: n * 20, owner_distributions: n * 5 })),
    minimum_cash_reserve: 0,
  };
  const drivers = Object.fromEntries(checkpointDrivers(payload, 2).map((driver) => [driver.key, driver.value]));
  expect(drivers).toMatchObject({
    base_revenue: 1000, opening_cash: 100, growth: 2, margin: 22, depreciation: 6, tax: 28,
    interest: 7, working_capital: 12, operating_assets: 22, operating_liabilities: 10,
    borrowing: 200, contributions: 20, repayment: 40, distribution: 10, reserve: 0,
    opening_assets: null,
  });
  const recurring = Object.fromEntries(checkpointDrivers({
    assumptions: { revenue_growth_pct: 5, operating_working_capital_pct: 8, annual_principal_repayment: 30 },
  }, 3).map((driver) => [driver.key, driver.value]));
  expect(recurring).toMatchObject({ growth: 5, working_capital: 8, repayment: 30, borrowing: 0, reserve: null });
});

test("checkpoint CSV quotes text and neutralises spreadsheet formulas", () => {
  const csv = checkpointComparisonCsv([{
    name: '=HYPERLINK("example")',
    payload: { base: { pnl_period: "Year ended 2025" }, assumptions: { revenue_growth_pct: -5 } },
    result: {
      currency: "NZD",
      projections: [{ year: 1, revenue: 100, closing_cash: -20, closing_interest_bearing_debt: 50 }],
      balance_sheet_projection: { projections: [{ year: 1, status: "ready" }] },
    },
  }]);
  expect(csv).toContain('"' + "'=HYPERLINK(\"\"example\"\")" + '"');
  expect(csv).toContain(",-5,");
  expect(csv).toContain(",-20,50,\"ready\"");
  expect(csv.split("\r\n")).toHaveLength(3);
});
