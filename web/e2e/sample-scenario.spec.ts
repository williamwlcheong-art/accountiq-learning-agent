import { expect, test } from "@playwright/test";

test("fictional reserve stress follows applied sample assumptions", async ({ page }) => {
  await page.goto("/sample-guide");
  await page.getByRole("button", { name: "Load the fictional model" }).click();
  const stress = page.getByRole("region", { name: "Fictional cash reserve stress test" });
  await stress.getByRole("button", { name: "Test fictional cash reserve" }).click();
  await expect(stress.getByRole("status")).toContainText("reserve");
  const explorer = page.locator(".sample-scenario-explorer");
  await explorer.getByLabel("Revenue growth").selectOption("slower");
  await explorer.getByRole("button", { name: "Update fictional scenario" }).click();
  await expect(stress.getByRole("status")).toHaveCount(0);
  await stress.getByRole("button", { name: "Test fictional cash reserve" }).click();
  await expect(stress.getByRole("status")).toContainText("reserve");
});
import axe from "axe-core";
import { readFile } from "node:fs/promises";

import { expectNoHorizontalOverflow } from "./helpers";

declare global {
  interface Window {
    axe: typeof axe;
  }
}

test("fictional workbook downloads the applied assumptions only", async ({ page }) => {
  await page.goto("/sample-guide");
  await page.getByRole("button", { name: "Load the fictional model" }).click();
  const download = page.getByRole("button", { name: "Download fictional Excel model" });
  await expect(download).toBeEnabled();
  const explorer = page.getByRole("group", { name: "Explore fictional assumptions" });
  await explorer.getByLabel("Revenue growth").selectOption("faster");
  await expect(download).toBeDisabled();
  await explorer.getByRole("button", { name: "Update fictional scenario" }).click();
  await expect(download).toBeEnabled();
  const request = page.waitForRequest((item) => item.url().endsWith("/public/sample-scenario/workbook"));
  const [file] = await Promise.all([page.waitForEvent("download"), download.click()]);
  expect((await request).postDataJSON()).toEqual({ growth: "faster", margin: "current", investment: "standard", timing: "even" });
  expect(file.suggestedFilename()).toBe("accountiq-fictional-scenario.xlsx");
  const content = await readFile((await file.path())!);
  expect(content.subarray(0, 2).toString()).toBe("PK");
});

test("fictional workbook download can be retried after an outage", async ({ page }) => {
  await page.route("**/api/backend/public/sample-scenario/workbook", (route) => route.fulfill({ status: 503 }));
  await page.goto("/sample-guide");
  await page.getByRole("button", { name: "Load the fictional model" }).click();
  const download = page.getByRole("button", { name: "Download fictional Excel model" });
  await download.click();
  const alert = page.getByRole("alert").filter({ hasText: "The fictional workbook could not be downloaded" });
  await expect(alert).toBeVisible();
  await expect(download).toBeEnabled();
  await page.unroute("**/api/backend/public/sample-scenario/workbook");
  const [file] = await Promise.all([page.waitForEvent("download"), download.click()]);
  expect(file.suggestedFilename()).toBe("accountiq-fictional-scenario.xlsx");
  await expect(alert).toHaveCount(0);
});

test("sample model shows a helpful retry message when the service is unavailable", async ({ page }) => {
  await page.route("**/api/backend/public/sample-scenario", (route) =>
    route.fulfill({
      status: 500,
      contentType: "application/json",
      body: JSON.stringify({ detail: "Internal Server Error" }),
    }),
  );

  await page.goto("/sample-guide");
  await page.getByRole("button", { name: "Load the fictional model" }).click();

  const model = page.getByRole("region", { name: /Try a three-year cash-flow and balance-sheet scenario/ });
  const alert = model.getByRole("alert");
  await expect(alert).toContainText("The interactive model is temporarily unavailable.");
  await expect(alert).toContainText("The fictional sample reports above remain available.");
  await expect(alert).not.toContainText("Internal Server Error");
  await expect(alert.getByRole("button", { name: "Try again" })).toBeVisible();
});

test("visitors can explore and reset fictional assumptions without an account", async ({ page }) => {
  await page.goto("/sample-guide");
  await page.getByRole("button", { name: "Load the fictional model" }).click();
  const explorer = page.getByRole("group", { name: "Explore fictional assumptions" });
  await expect(explorer).toBeVisible();
  await explorer.getByLabel("Revenue growth").selectOption("faster");
  await explorer.getByLabel("EBITDA margin").selectOption("higher");
  await explorer.getByLabel("Capital expenditure").selectOption("higher");
  await expect(page.getByRole("status")).toContainText("Update to apply your selections");
  const request = page.waitForRequest((item) => item.url().endsWith("/public/sample-scenario/explore") && item.method() === "POST");
  await explorer.getByRole("button", { name: "Update fictional scenario" }).click();
  expect((await request).postDataJSON()).toEqual({ growth: "faster", margin: "higher", investment: "higher" });
  const cashFlow = page.getByRole("region", { name: /Base case · cash-flow summary/ });
  const income = page.getByRole("region", { name: /Base case · indicative income statement/ });
  await expect(income.getByRole("row", { name: /Indicative net profit after tax/ })).toBeVisible();
  await expect(income.getByRole("row", { name: /Interest expense/ })).toContainText("NZ$11,050");
  await expect(cashFlow.getByRole("row", { name: /Year ending 31 March 2027/ })).toContainText("NZ$1,612,800");
  await expect(cashFlow.getByRole("row", { name: /Year ending 31 March 2027/ })).toContainText("NZ$129,024");
  await page.getByRole("button", { name: "Downside sensitivity" }).click();
  await expect(page.getByRole("region", { name: /Downside sensitivity · cash-flow summary/ })
    .getByRole("row", { name: /Year ending 31 March 2027/ })).toContainText("NZ$1,540,800");
  await explorer.getByRole("button", { name: "Reset to published example" }).click();
  await expect(explorer.getByLabel("Revenue growth")).toHaveValue("steady");
  await expect(cashFlow.getByRole("row", { name: /Year ending 31 March 2027/ })).toContainText("NZ$1,512,000");
  await page.setViewportSize({ width: 390, height: 844 });
  await expectNoHorizontalOverflow(page);
});

test("failed fictional updates preserve the last calculated results", async ({ page }) => {
  await page.route("**/api/backend/public/sample-scenario/explore", (route) => route.fulfill({ status: 503 }));
  await page.goto("/sample-guide");
  await page.getByRole("button", { name: "Load the fictional model" }).click();
  const explorer = page.getByRole("group", { name: "Explore fictional assumptions" });
  await explorer.getByLabel("Revenue growth").selectOption("slower");
  await explorer.getByRole("button", { name: "Update fictional scenario" }).click();
  const error = page.getByRole("alert").filter({ hasText: "Your previous results are still shown" });
  await expect(error).toBeVisible();
  await expect(page.getByRole("region", { name: /Base case · cash-flow summary/ })
    .getByRole("row", { name: /Year ending 31 March 2027/ })).toContainText("NZ$1,512,000");
  await explorer.getByRole("button", { name: "Reset to published example" }).click();
  await expect(error).toHaveCount(0);
});

test("fictional monthly timing reveals shortfalls without changing annual cash", async ({ page }) => {
  await page.goto("/sample-guide");
  await page.getByRole("button", { name: "Load the fictional model" }).click();
  const explorer = page.getByRole("group", { name: "Explore fictional assumptions" });
  await explorer.getByLabel("Capital expenditure").selectOption("higher");
  await explorer.getByRole("button", { name: "Update fictional scenario" }).click();
  await expect(page.getByText(/Applied base assumptions.*Capital expenditure 8%/)).toBeVisible();
  const timing = page.getByRole("region", { name: "Explore monthly cash timing" });
  await expect(timing).toBeVisible();
  const overview = timing.getByRole("region", { name: "Three-year funding overview" });
  await expect(overview.getByRole("row", { name: /Base case/ })).toBeVisible();
  await expect(overview.getByRole("row", { name: /Downside sensitivity/ })).toBeVisible();
  const yearEnd = timing.locator("div").filter({ has: page.getByText("Year-end cash", { exact: true }) }).last();
  const annualCash = await yearEnd.textContent();
  await timing.getByLabel("Cash timing assumption").selectOption("early");
  await expect(overview.getByRole("row", { name: /Base case/ })).not.toContainText("None in this allocation");
  await expect(timing.getByText(/unfunded month-end shortfall/i)).toBeVisible();
  await expect(timing.getByText("Cash needed to avoid a month-end shortfall")).toBeVisible();
  await expect(yearEnd).toHaveText(annualCash ?? "");
  await timing.getByText("View monthly cash movements").click();
  const table = timing.getByRole("region", { name: "Fictional monthly cash movements" });
  await expect(table.getByRole("row")).toHaveCount(13);
  await timing.getByLabel("Forecast year").selectOption("1");
  await expect(table.getByRole("row")).toHaveCount(13);
  const workbookRequest = page.waitForRequest((request) => request.url().endsWith("/public/sample-scenario/workbook") && request.method() === "POST");
  const [workbook] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("button", { name: "Download fictional Excel model" }).click(),
  ]);
  expect((await workbookRequest).postDataJSON()).toEqual({
    growth: "steady", margin: "current", investment: "higher", timing: "early",
  });
  expect(workbook.suggestedFilename()).toBe("accountiq-fictional-scenario.xlsx");
  await page.setViewportSize({ width: 390, height: 844 });
  await expectNoHorizontalOverflow(page);
});

test("fictional funding shortfalls explain why the balance sheet is withheld", async ({ page }) => {
  await page.goto("/sample-guide");
  await page.getByRole("button", { name: "Load the fictional model" }).click();
  const explorer = page.getByRole("group", { name: "Explore fictional assumptions" });
  await explorer.getByLabel("Revenue growth").selectOption("faster");
  await explorer.getByLabel("EBITDA margin").selectOption("lower");
  await explorer.getByLabel("Capital expenditure").selectOption("higher");
  const responsePromise = page.waitForResponse((response) => response.url().endsWith("/public/sample-scenario/explore") && response.request().method() === "POST");
  await explorer.getByRole("button", { name: "Update fictional scenario" }).click();
  const response = await (await responsePromise).json() as {
    scenarios: { downside: { cash_flow: Array<{ year: number; period_label: string; closing_cash: number; net_debt: number | null }> } };
  };
  await expect(page.getByText(/Growth 12%/)).toBeVisible();
  await page.getByRole("button", { name: "Downside sensitivity" }).click();
  await expect(page.getByText(/Selected balance-sheet projections are unavailable for this case/)).toBeVisible();
  await expect(page.getByText(/model projects a cash shortfall/)).toBeVisible();
  const reading = page.getByRole("region", { name: "Forecast in plain language" });
  const finalPeriods = reading.getByText("Final forecast period", { exact: true }).locator("..").locator("dd");
  await expect(finalPeriods).toHaveText("Year ending 31 March 2029");
  await expect(reading.getByText("Unavailable — review opening balances and assumptions")).toBeVisible();
  await expect(reading.getByText(/Review when cash runs short and whether funding is available/)).toBeVisible();
  await expect(reading.getByText(/Check the opening balance sheet, working-capital assumptions and funding/)).toBeVisible();
  const cashRows = response.scenarios.downside.cash_flow;
  const peak = cashRows.reduce((lowest, row) => row.closing_cash < lowest.closing_cash ? row : lowest);
  expect(peak.closing_cash).toBeLessThan(0);
  const trend = reading.getByRole("region", { name: "Year-end cash trend" });
  const peakAmount = "(NZ$" + Math.abs(peak.closing_cash).toLocaleString("en-NZ", { maximumFractionDigits: 2 }) + ")";
  await expect(trend.getByText(peakAmount, { exact: true }).first()).toBeVisible();
  await expect(trend.locator(".cash-trend-negative").first()).toBeVisible();
  await expect(reading.getByText("Largest year-end cash shortfall")).toBeVisible();
  await expect(reading.getByText(`NZ$${Math.abs(peak.closing_cash).toLocaleString("en-NZ", { maximumFractionDigits: 2 })} · ${peak.period_label}`, { exact: true })).toBeVisible();
  const debtSchedule = page.getByRole("region", { name: /Downside sensitivity · debt and cash roll-forward/ });
  const netDebtRow = debtSchedule.getByRole("row", { name: "Net debt / (net cash)" });
  for (const [index, row] of cashRows.entries()) {
    if (row.net_debt === null) await expect(netDebtRow.getByRole("cell").nth(index)).toHaveText("Not calculated");
  }
  await expect(debtSchedule.getByRole("row", { name: "Closing cash position before additional funding" })).toBeVisible();
  await expect(page.getByRole("region", { name: /Downside sensitivity · cash-flow summary/ })).toBeVisible();
  await expect(page.getByRole("region", { name: /Downside sensitivity · selected balance-sheet roll-forward/ })).toHaveCount(0);
});

test("forecast summary distinguishes absent debt-service coverage from a passed check", async ({ page }) => {
  await page.route("**/api/backend/public/sample-scenario", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    for (const scenario of Object.values(body.scenarios) as Array<{
      cash_flow: Array<{ modelled_debt_service: number; cash_available_to_debt_service_coverage: number | null }>;
      alerts: Array<{ key: string }>;
    }>) {
      for (const row of scenario.cash_flow) {
        row.modelled_debt_service = 0;
        row.cash_available_to_debt_service_coverage = null;
      }
      scenario.alerts = scenario.alerts.filter((alert) => alert.key !== "debt_service_shortfall");
    }
    await route.fulfill({ response, json: body });
  });
  await page.goto("/sample-guide");
  await page.getByRole("button", { name: "Load the fictional model" }).click();
  const reading = page.getByRole("region", { name: "Forecast in plain language" });
  await expect(reading.getByText("No debt service modelled — coverage unavailable")).toBeVisible();
  await expect(reading.getByText(/A zero payment assumption does not establish/)).toBeVisible();
  await expect(reading.getByText(/Confirm interest and principal payments against the debt schedule/)).toBeVisible();
  await expect(reading.getByText("No shortfall flagged", { exact: true })).toHaveCount(1);
});

test("forecast summary explains debt review actions for flagged payments", async ({ page }) => {
  await page.route("**/api/backend/public/sample-scenario", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.scenarios.base.alerts.push(
      { year: 1, key: "debt_service_shortfall", message: "Illustrative debt-service shortfall" },
      { year: 2, key: "principal_repayment_capped", message: "Illustrative capped repayment" },
    );
    await route.fulfill({ response, json: body });
  });
  await page.goto("/sample-guide");
  await page.getByRole("button", { name: "Load the fictional model" }).click();
  const reading = page.getByRole("region", { name: "Forecast in plain language" });
  await expect(reading.getByText(/Compare cash available for debt service with the interest and principal due/)).toBeVisible();
  await expect(reading.getByText(/The model capped a principal repayment at opening debt/)).toBeVisible();
});

test("forecast summary identifies partial and unavailable debt-service coverage", async ({ page }) => {
  let mode: "partial" | "unavailable" = "partial";
  await page.route("**/api/backend/public/sample-scenario", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    for (const scenario of Object.values(body.scenarios) as Array<{
      cash_flow: Array<{ modelled_debt_service: number; cash_available_to_debt_service_coverage: number | null }>;
      alerts: Array<{ key: string }>;
    }>) {
      scenario.cash_flow.forEach((row, index) => {
        row.modelled_debt_service = mode === "partial" && index === 0 ? 0 : 100;
        row.cash_available_to_debt_service_coverage = mode === "partial" && index > 0 ? 2 : null;
      });
      scenario.alerts = scenario.alerts.filter((alert) => alert.key !== "debt_service_shortfall");
    }
    await route.fulfill({ response, json: body });
  });
  await page.goto("/sample-guide");
  await page.getByRole("button", { name: "Load the fictional model" }).click();
  const reading = page.getByRole("region", { name: "Forecast in plain language" });
  await expect(reading.getByText("No shortfall flagged in periods with modelled payments")).toBeVisible();
  mode = "unavailable";
  await page.reload();
  await page.getByRole("button", { name: "Load the fictional model" }).click();
  await expect(reading.getByText("Coverage unavailable — check modelled payments")).toBeVisible();
});

test("sample guide compares fictional cash-flow and balance-sheet scenarios", async ({ page }) => {
  await page.goto("/sample-guide");
  await expect(page.getByRole("heading", { name: "Try a three-year cash-flow and balance-sheet scenario" })).toBeVisible();
  await expect(page.getByText("No account or upload required")).toBeVisible();
  await expect(page.getByText(/predefined downside sensitivity/)).toBeVisible();

  await page.getByRole("button", { name: "Load the fictional model" }).click();
  const cashFlow = page.getByRole("region", { name: /Base case · cash-flow summary/ });
  const debtSchedule = page.getByRole("region", { name: /Base case · debt and cash roll-forward/ });
  const balanceSheet = page.getByRole("region", { name: /Base case · selected balance-sheet roll-forward/ });
  const reading = page.getByRole("region", { name: "Forecast in plain language" });
  await expect(reading.getByRole("heading", { name: "Base case" })).toBeVisible();
  const trend = reading.getByRole("region", { name: "Year-end cash trend" });
  await expect(trend.getByText("NZ$375,455.9", { exact: true })).toBeVisible();
  await expect(reading.locator(".scenario-reading-case").getByText("NZ$375,456", { exact: true })).toBeVisible();
  await expect(reading.locator(".scenario-reading-case").getByText("NZ$80,000", { exact: true })).toBeVisible();
  await expect(reading.getByText("No shortfall flagged", { exact: true })).toHaveCount(2);
  await expect(reading.getByText("Balanced within the model")).toBeVisible();
  const baseReading = reading.locator(".scenario-reading-case").filter({ has: page.getByRole("heading", { name: "Base case" }) });
  await baseReading.getByText("Explain the final period’s cash movement").click();
  await expect(baseReading.getByText("Operating activities", { exact: true })).toBeVisible();
  await expect(baseReading.getByText("Investing activities", { exact: true })).toBeVisible();
  await expect(baseReading.getByText("Financing activities", { exact: true })).toBeVisible();
  await expect(baseReading.getByText("Net cash movement", { exact: true })).toBeVisible();
  await baseReading.getByText("Why profit and operating cash differ").click();
  const source = await (await page.request.get("/api/backend/public/sample-scenario")).json() as {
    scenarios: { base: { income_statement: Array<{ net_profit_after_tax: number; depreciation_amortisation: number; interest_expense: number }>;
      cash_flow: Array<{ change_in_operating_working_capital: number; cash_flow_from_operations: number;
        cash_flow_from_investing: number; cash_flow_from_financing: number; opening_cash: number; closing_cash: number }> };
      downside: { cash_flow: Array<{ change_in_operating_working_capital: number; cash_flow_from_operations: number;
        cash_flow_from_investing: number; cash_flow_from_financing: number; opening_cash: number; closing_cash: number }> } };
  };
  const income = source.scenarios.base.income_statement.at(-1)!;
  const operating = source.scenarios.base.cash_flow.at(-1)!;
  const bridge = baseReading.locator("details").filter({ hasText: "Why profit and operating cash differ" });
  const expectedMoney = (value: number) => {
    const amount = `NZ$${Math.abs(value).toLocaleString("en-NZ", { maximumFractionDigits: 2 })}`;
    return value < 0 ? `(${amount})` : amount;
  };
  const cashDifference = reading.getByRole("region", { name: "Cash difference between cases" });
  await expect(cashDifference.getByRole("heading", { name: "Why closing cash differs" })).toBeVisible();
  await cashDifference.getByLabel("Cash comparison period").selectOption({ index: 2 });
  const baseLast = source.scenarios.base.cash_flow.at(-1)!;
  const downsideLast = source.scenarios.downside.cash_flow.at(-1)!;
  const differenceRows = cashDifference.locator("dl > div");
  await expect(differenceRows.filter({ hasText: "Closing cash difference" }).locator("dd"))
    .toHaveText(expectedMoney(Math.round((downsideLast.closing_cash - baseLast.closing_cash) * 100) / 100));
  expect(Math.abs((downsideLast.opening_cash - baseLast.opening_cash)
    + (downsideLast.cash_flow_from_operations - baseLast.cash_flow_from_operations)
    + (downsideLast.cash_flow_from_investing - baseLast.cash_flow_from_investing)
    + (downsideLast.cash_flow_from_financing - baseLast.cash_flow_from_financing)
    - (downsideLast.closing_cash - baseLast.closing_cash))).toBeLessThanOrEqual(0.06);
  await expect(bridge.getByText("Indicative profit after tax", { exact: true })).toBeVisible();
  await expect(bridge.getByText(expectedMoney(income.net_profit_after_tax), { exact: true })).toBeVisible();
  await expect(bridge.getByText(expectedMoney(-operating.change_in_operating_working_capital), { exact: true })).toBeVisible();
  await expect(bridge.getByText(expectedMoney(operating.cash_flow_from_operations), { exact: true })).toBeVisible();
  expect(Math.abs(income.net_profit_after_tax + income.depreciation_amortisation + income.interest_expense
    - operating.change_in_operating_working_capital - operating.cash_flow_from_operations)).toBeLessThan(0.03);
  const period = bridge.getByLabel("Profit and cash period");
  const firstPeriod = await period.locator("option").first().getAttribute("value");
  await period.selectOption(firstPeriod!);
  const firstIncome = source.scenarios.base.income_statement[0];
  const firstCash = source.scenarios.base.cash_flow[0];
  await expect(bridge.getByText(expectedMoney(firstIncome.net_profit_after_tax), { exact: true })).toBeVisible();
  await expect(bridge.getByText(expectedMoney(firstCash.cash_flow_from_operations), { exact: true })).toBeVisible();
  await period.selectOption({ index: 2 });
  await expect(bridge.getByText(expectedMoney(income.net_profit_after_tax), { exact: true })).toBeVisible();
  await expect(cashFlow).toBeVisible();
  await expect(cashFlow.getByRole("row", { name: /Year ending 31 March 2027/ })).toContainText("NZ$1,512,000");
  await expect(cashFlow.getByRole("row", { name: /Year ending 31 March 2027/ })).toContainText("NZ$91,204");
  await expect(debtSchedule).toBeVisible();
  await expect(debtSchedule.getByRole("row", { name: "Opening interest-bearing debt" })).toContainText("NZ$140,000");
  await expect(debtSchedule.getByRole("row", { name: /^Modelled interest\b/ })).toContainText("NZ$11,050");
  await expect(debtSchedule.getByRole("row", { name: "Scheduled principal repayment" })).toContainText("NZ$20,000");
  await expect(debtSchedule.getByRole("row", { name: "Closing interest-bearing debt" })).toContainText("NZ$120,000");
  await expect(debtSchedule.getByRole("row", { name: "Closing gross debt / EBITDA" })).toContainText("0.54x");
  await expect(debtSchedule.getByRole("row", { name: /Closing net debt \/ EBITDA/ })).toContainText("-0.23x");
  await expect(debtSchedule.getByRole("row", { name: "EBIT / modelled interest" })).toContainText("16.15x");
  await expect(debtSchedule.getByRole("row", { name: "Cash available / modelled debt service" })).toContainText("3.94x");
  await expect(page.getByText(/may omit other facilities, fees, lease payments, refinancing, or lender-specific adjustments/)).toBeVisible();
  await expect(balanceSheet.getByRole("row", { name: /Year ending 31 March 2027/ })).toContainText("NZ$807,564");
  await expect(balanceSheet.getByRole("row", { name: /Year ending 31 March 2027/ })).toContainText("Balanced · NZ$0");
  await expect(page.getByText(/not a probability-weighted forecast/)).toBeVisible();
  await expect(page.getByText(/Scroll or swipe horizontally to see every column/)).toBeVisible();
  await expect(cashFlow).toHaveAttribute("aria-describedby", "sample-scenario-scroll-hint");

  await page.getByRole("button", { name: "Downside sensitivity" }).click();
  const downside = page.getByRole("region", { name: /Downside sensitivity · cash-flow summary/ });
  await expect(reading.getByRole("heading", { name: "Downside sensitivity" })).toBeVisible();
  await expect(reading.locator(".scenario-reading-case").getByText("NZ$290,444", { exact: true })).toBeVisible();
  const downsideDebt = page.getByRole("region", { name: /Downside sensitivity · debt and cash roll-forward/ });
  const downsideBalanceSheet = page.getByRole("region", { name: /Downside sensitivity · selected balance-sheet roll-forward/ });
  await expect(page.getByText("Showing: Downside sensitivity.")).toBeVisible();
  await expect(page.getByText(/Revenue growth is reduced by 5 percentage points/)).toBeVisible();
  await expect(downside.getByRole("row", { name: /Year ending 31 March 2027/ })).toContainText("NZ$148,636");
  await expect(downsideDebt.getByRole("row", { name: /^Modelled interest\b/ })).toContainText("NZ$13,650");
  await expect(downsideDebt.getByRole("row", { name: "Closing interest-bearing debt" })).toContainText("NZ$120,000");
  await expect(downsideDebt.getByRole("row", { name: /Closing net debt \/ EBITDA/ })).toContainText("-0.16x");
  await expect(downsideDebt.getByRole("row", { name: "EBIT / modelled interest" })).toContainText("10.34x");
  await expect(downsideDebt.getByRole("row", { name: "Cash available / modelled debt service" })).toContainText("3.04x");
  await expect(downsideBalanceSheet.getByRole("row", { name: /Year ending 31 March 2027/ })).toContainText("NZ$771,836");
  await expect(downsideBalanceSheet.getByRole("row", { name: /Year ending 31 March 2027/ })).toContainText("Balanced · NZ$0");

  await page.getByRole("button", { name: "Base case" }).click();
  await expect(page.getByText("Showing: Base case.")).toBeVisible();
  await expect(page.getByRole("region", { name: /Base case · cash-flow summary/ })).toBeVisible();

  await page.setViewportSize({ width: 390, height: 844 });
  await expectNoHorizontalOverflow(page);
  await expect(cashFlow).toHaveAttribute("tabindex", "0");
  const scrollBefore = await cashFlow.evaluate((element) => element.scrollLeft);
  await cashFlow.focus();
  await page.keyboard.press("ArrowRight");
  await expect.poll(() => cashFlow.evaluate((element) => element.scrollLeft)).toBeGreaterThan(scrollBefore);
  await page.addScriptTag({ content: axe.source });
  const violations = await page.evaluate(async () => {
    const result = await window.axe.run(document, {
      runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"] },
    });
    return result.violations.map((violation) => ({ id: violation.id, impact: violation.impact }));
  });
  expect(violations).toEqual([]);
});
