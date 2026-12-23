import { expect, test } from "@playwright/test";
import path from "node:path";
import { selectFinancialReviewSources } from "../lib/financial-source-selection";
import type { FinancialRow } from "../components/wizard/financial-snapshot";
import { register, regularEmail } from "./helpers";

test("cash conversion explains when profit and cash flow come from different files", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.cash_flow = {
      ready: true, warnings: [], issues: [],
      periods: [{
        period: "FY2025", period_label: "Year ended 31 March 2025",
        classifications: [], checks: [], operating_cash_conversion: null,
        operating_cash_conversion_status: "source_mismatch",
      }],
    };
    await route.fulfill({ response, json: body });
  });
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Cash Source Review Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible({ timeout: 15_000 });
  const cashFlow = page.getByRole("group", { name: "Historical cash-flow statement" });
  await expect(cashFlow.getByRole("row", { name: /Operating cash flow \/ net profit/ }))
    .toContainText("Different source files");
  await expect(page.getByText("Confirm that operating cash flow and net profit cover the same reporting entity and scope before comparing them."))
    .toBeVisible();
});

test("source previews match statement, line and period and do not inherit a different file's page", () => {
  const rows: FinancialRow[] = [
    { document_id: 1, source_filename: "draft.pdf", statement: "pnl", row_key: "depreciation",
      raw_label: "P&L depreciation", period: "FY2025", period_label: "Year ended 31 March 2025",
      source_page: 3, value: 100, currency: "NZD" },
    { document_id: 1, source_filename: "draft.pdf", statement: "cf", row_key: "depreciation",
      raw_label: "Cash-flow addback", period: "FY2025", source_page: 5, value: 110, currency: "NZD" },
    { document_id: 1, source_filename: "draft.pdf", statement: "pnl", row_key: "depreciation",
      period: "FY2024", source_page: 4, value: 90, currency: "NZD" },
  ];
  const conflicts = [
    { id: "cf:depreciation:FY2025", statement: "cf", row_key: "depreciation", row_label: "Cash-flow depreciation",
      period: "FY2025", sources: [
        { document_id: 1, filename: "draft.pdf", value: 110, currency: "NZD" },
        { document_id: 2, filename: "final.pdf", value: 120, currency: "NZD" },
      ] },
    { id: "pnl:depreciation:FY2025", statement: "pnl", row_key: "depreciation", row_label: "P&L depreciation",
      period: "FY2025", sources: [
        { document_id: 1, filename: "draft.pdf", value: 100, currency: "NZD" },
        { document_id: 2, filename: "final.pdf", value: 105, currency: "NZD", source_page: 8 },
      ] },
  ];
  const selected = selectFinancialReviewSources(rows, conflicts, {
    "cf:depreciation:FY2025": 2, "pnl:depreciation:FY2025": 1,
  });
  expect(selected[0]).toEqual(rows[0]);
  expect(selected[1]).toMatchObject({ statement: "cf", document_id: 2, value: 120, source_filename: "final.pdf" });
  expect(selected[1].source_page).toBeUndefined();
  expect(selected[1].raw_label).toBeUndefined();
  expect(selected[2]).toEqual(rows[2]);
  expect(selectFinancialReviewSources(rows, conflicts, { "pnl:depreciation:FY2025": 2 })[0])
    .toMatchObject({ document_id: 2, value: 105, source_page: 8 });
  expect(selectFinancialReviewSources(rows, conflicts, { "cf:depreciation:FY2025": 999 })).toEqual(rows);
});

test("review displays the selected income statement source when another statement has the same key", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    const sources = [
      { document_id: 1, filename: "draft.pdf", value: 1200000, currency: "NZD", confidence: 1, source_page: 3 },
      { document_id: 2, filename: "final.pdf", value: 1100000, currency: "NZD", confidence: 1, source_page: 7 },
    ];
    body.rows = [
      { document_id: 1, source_filename: "draft.pdf", statement: "pnl", row_key: "revenue", row_label: "Revenue",
        period: "FY2025", source_page: 3, value: 1200000, currency: "NZD" },
    ];
    body.conflicts = ["cf", "pnl"].map((statement) => ({
      id: `${statement}:revenue:FY2025`, statement, row_key: "revenue", row_label: "Revenue", period: "FY2025",
      suggested_document_id: 1, selected_document_id: 1, resolved: false, sources,
    }));
    body.unresolved_conflict_ids = body.conflicts.map((conflict: { id: string }) => conflict.id);
    await route.fulfill({ response, json: body });
  });
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Source Selection Workshop");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /choose the source for overlapping figures/i })).toBeVisible();
  await expect(page.getByRole("button", { name: "Open financial scenario", exact: true })).toBeDisabled();
  await expect(page.getByText("Resolve and recheck the statement sources before running a financial scenario.", { exact: false })).toBeVisible();
  const pnlSource = page.locator('[id="financial-conflict-pnl:revenue:FY2025"]');
  await pnlSource.selectOption("2");
  const figures = page.getByRole("group", { name: "Reported financial statement figures" });
  const revenue = figures.getByRole("row", { name: /Sales \/ revenue/ });
  await expect(revenue).toContainText("$1,100,000");
  await expect(revenue.getByRole("link")).toHaveAttribute("href", /\/document\/2\/source#page=7$/);
});
