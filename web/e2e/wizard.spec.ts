import { expect, test, type Page } from "@playwright/test";
import axe from "axe-core";
import fs from "node:fs";
import path from "node:path";

import { register, regularEmail, completeAdditionalQuestionsAsUnknown, expectNoHorizontalOverflow } from "./helpers";
import { hasConsistentNetDebtAfterCashShortfall } from "../lib/scenario-cash-integrity";

test("legacy Excel files show conversion guidance before upload", async ({ page }) => {
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Legacy Workbook Example");
  await page.setInputFiles("input[type='file']", {
    name: "accounts.xls", mimeType: "application/vnd.ms-excel", buffer: Buffer.from("fictional legacy workbook"),
  });
  await expect(page.getByRole("alert").filter({ hasText: "accounts.xls" })).toContainText("save this legacy workbook as .xlsx");
});

test("out-of-range statement amounts link to the source and block report preparation", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.rows = [];
    body.status = "needs_review";
    body.numeric_review = {
      ready: false, message: "An extracted financial amount exceeds the model's reliable whole-unit range.",
      sources: [{ document_id: 100, filename: "annual-accounts.pdf", source_page: 3,
        statement: "pnl", row_key: "revenue", period: "FY2025" }],
    };
    await route.fulfill({ response, body: JSON.stringify(body) });
  });
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Numeric Review Example Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  const alert = page.getByRole("alert").filter({ hasText: "Check an extracted amount" });
  await expect(alert).toBeVisible();
  await expect(alert.getByRole("link", { name: "annual-accounts.pdf, page 3" }))
    .toHaveAttribute("href", "/api/backend/wizard/document/100/source#page=3");
  await expect(page.getByRole("button", { name: /valuation advisory/i })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Open financial scenario model" })).toHaveCount(0);
});

test("missing Excel formula results pause report preparation with correction guidance", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.status = "needs_review";
    body.excel_formula_issues = [{
      document_id: 100,
      filename: "accounts.xlsx",
      count: 2,
      cells: [{ sheet: "Profit and loss", cell: "B5", reason: "no saved result" },
        { sheet: "Balance sheet", cell: "C9", reason: "workbook uses manual calculation" }],
    }];
    await route.fulfill({ response, body: JSON.stringify(body) });
  });
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Formula Review Test Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: "Check the Excel formula results" })).toBeVisible();
  await expect(page.getByRole("alert").filter({ hasText: "Workbooks requiring review" }))
    .toContainText("Profit and loss · B5 · no saved result");
  await expect(page.getByRole("alert").filter({ hasText: "Workbooks requiring review" }))
    .toContainText("Balance sheet · C9 · workbook uses manual calculation");
  await expect(page.getByRole("button", { name: "Upload a corrected workbook to continue" })).toBeDisabled();
  await expect(page.getByRole("button", { name: "Upload different statements" })).toBeEnabled();
  await expect(page.getByRole("heading", { name: "Choose your report" })).toHaveCount(0);
  await page.getByRole("button", { name: "Upload different statements" }).click();
  await expect(page.getByLabel(/business name/i)).toHaveValue("Formula Review Test Ltd");
});

test("historical cash flow explains a separate exchange-rate source", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.cash_flow = {
      ready: false, issues: [], warnings: ["Confirm the separate exchange-rate source."],
      periods: [{ period: "FY2025", period_label: "Year ended 31 March 2025",
        classifications: [{ key: "effect_of_exchange_rate_changes", label: "Exchange-rate effect", value: 1000, currency: "NZD" }],
        missing_categories: [], checks: [], separate_exchange_source: true,
        operating_cash_conversion: null, operating_cash_conversion_status: "not_available" }],
    };
    await route.fulfill({ response, body: JSON.stringify(body) });
  });
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Exchange Review Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByText(/the exchange-rate effect comes from a separate file/))
    .toContainText("Confirm it covers the same cash-flow statement and reporting entity");
  await expect(page.getByRole("group", { name: "Cash-flow reconciliation checks" })).toHaveCount(0);
});

test("saved scenarios reject net debt derived from an unfunded cash deficit", () => {
  const before = { closing_cash: 10, net_debt: 90, closing_net_debt_to_ebitda: 1 };
  const deficit = { closing_cash: -20, net_debt: null, closing_net_debt_to_ebitda: null };
  const later = { closing_cash: 30, net_debt: null, closing_net_debt_to_ebitda: null };
  expect(hasConsistentNetDebtAfterCashShortfall([before, deficit, later])).toBe(true);
  expect(hasConsistentNetDebtAfterCashShortfall([before, { ...deficit, net_debt: 120 }, later])).toBe(false);
  expect(hasConsistentNetDebtAfterCashShortfall([before, deficit, { ...later, net_debt: 70 }])).toBe(false);
});

async function reachValuationReview(
  page: Page,
  businessName: string,
  beforeIntake?: () => Promise<void>,
  reviewTimeout = 15_000,
) {
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill(businessName);
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible({
    timeout: reviewTimeout,
  });
  await page.getByRole("button", { name: /valuation advisory/i }).click();
  await beforeIntake?.();
  await page.getByRole("button", { name: /continue/i }).click();
  await page.getByLabel(/^purpose/i).selectOption("understand_value");
  await page.getByLabel(/owner or a key person/i).selectOption("shared");
  await page.getByLabel(/largest customer/i).selectOption("10_to_25");
  await page.getByLabel(/predictable is revenue/i).selectOption("mixed");
  await page.getByLabel(/revenue outlook/i).selectOption("not_sure");
  await page.getByRole("button", { name: /review earnings adjustments/i }).click();
  await expect(page.getByRole("heading", { name: /your five valuation answers/i })).toBeVisible();
}

test("saved profile adjustments require explicit review before entering a valuation", async ({ page }) => {
  await page.route("**/api/backend/wizard/company/*/business-profile", (route) => route.fulfill({
    json: { version: 2, adjustment_notes: [
      { label: "Relocation", amount: 12000, currency: "NZD", period: "FY2025", rationale: "Invoice checked" },
      { label: "Unusable note", amount: 0, currency: "NZD", period: "FY2025", rationale: "No amount" },
      { label: "Foreign cost", amount: 900, currency: "USD", period: "FY2025", rationale: "Invoice checked" },
    ] },
  }));
  await reachValuationReview(page, "Profile Review Ltd");
  await page.getByRole("button", { name: "Review saved profile notes" }).click();
  const note = page.getByRole("group", { name: "Relocation" });
  await expect(note).toContainText("NZD 12,000");
  await expect(note).toContainText("FY2025");
  await expect(note.getByRole("button", { name: "Add to valuation draft" })).toBeDisabled();
  await expect(page.getByRole("group", { name: "Unusable note" }).getByRole("button")).toBeDisabled();
  const foreign = page.getByRole("group", { name: "Foreign cost" });
  await expect(foreign).toContainText(/convert and verify the amount in NZD/i);
  await expect(foreign.getByRole("button", { name: "Add to valuation draft" })).toBeDisabled();
  await note.getByRole("checkbox").check();
  await note.getByRole("button", { name: "Add to valuation draft" }).click();
  const row = page.locator(".normalisation-row").filter({ hasText: "Rationale" });
  await expect(row.getByLabel(/^label$/i)).toHaveValue("Relocation");
  await expect(row.getByLabel(/rationale/i)).toHaveValue("FY2025 · NZD. Invoice checked");
  await expect(note.getByRole("button", { name: "Added to draft" })).toBeDisabled();
  await row.getByRole("button", { name: "Remove" }).click();
  await expect(note.getByRole("button", { name: "Add to valuation draft" })).toBeEnabled();
  await note.getByRole("button", { name: "Add to valuation draft" }).click();
  const submissions: Array<Record<string, unknown>> = [];
  await page.route("**/api/backend/wizard/report/{checkout,generate}", async (route) => {
    submissions.push(route.request().postDataJSON());
    await route.fulfill({ status: 422, json: { detail: "Synthetic intake captured for verification." } });
  });
  await page.getByRole("button", { name: /continue to valuation questions/i }).click();
  await completeAdditionalQuestionsAsUnknown(page);
  await expect.poll(() => submissions.length).toBe(1);
  expect(submissions[0].intake_answers).toMatchObject({
    normalisations: [{ label: "Relocation", amount: 12000, rationale: "FY2025 · NZD. Invoice checked" }],
  });
});

for (const report of ["valuation", "credit"] as const) {
  test(`reviewed business profile context is retained in the ${report} draft`, async ({ page }) => {
    await page.route("**/api/backend/wizard/company/*/business-profile", (route) => route.fulfill({
      json: { version: 3, sector: "Engineering", description: "Workshop business",
        products_services: "Machined parts", market_position: "Regional customers", management_overview: "Two managers" },
    }));
    await register(page, regularEmail());
    await page.getByLabel(/business name/i).fill("Profile Context Ltd");
    await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
    await page.getByRole("button", { name: /continue/i }).click();
    await page.getByRole("button", { name: report === "valuation" ? /valuation advisory/i : /bank credit paper/i }).click();
    await page.getByRole("button", { name: /continue/i }).click();
    await page.getByText(report === "valuation" ? "Optional: strengthen the report evidence"
      : "Optional: add location, ownership or other public links", { exact: true }).click();
    const context = page.getByLabel(/Reviewed business context/);
    await context.fill("Existing reviewer note.");
    await page.getByRole("button", { name: "Review saved business profile" }).click();
    await expect(page.getByRole("button", { name: "Copy selected details" })).toBeDisabled();
    await page.getByRole("checkbox", { name: /Products and services/ }).check();
    await page.getByRole("checkbox", { name: /Management team/ }).check();
    await page.getByRole("button", { name: "Copy selected details" }).click();
    await expect(context).toHaveValue(/Existing reviewer note\.[\s\S]*version 3\):[\s\S]*Machined parts[\s\S]*Two managers/);
    await page.setViewportSize({ width: 320, height: 720 });
    await expectNoHorizontalOverflow(page);
    await page.setViewportSize({ width: 1280, height: 900 });
    if (report === "valuation") {
      await page.getByLabel(/^purpose/i).selectOption("understand_value");
      await page.getByLabel(/owner or a key person/i).selectOption("shared");
      await page.getByLabel(/largest customer/i).selectOption("10_to_25");
      await page.getByLabel(/predictable is revenue/i).selectOption("mixed");
      await page.getByLabel(/revenue outlook/i).selectOption("not_sure");
      await page.getByRole("button", { name: /review earnings adjustments/i }).click();
    } else {
      await page.getByRole("button", { name: /continue to lending questions/i }).click();
    }
    await page.getByRole("button", { name: report === "valuation" ? /^back$/i : /back to research setup/i }).click();
    await page.getByText(report === "valuation" ? "Optional: strengthen the report evidence"
      : "Optional: add location, ownership or other public links", { exact: true }).click();
    await expect(page.getByLabel(/Reviewed business context/)).toHaveValue(/Machined parts[\s\S]*Two managers/);
  });
}

test("valuation industry fit can be checked before generating a report", async ({ page }) => {
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Industry Fit Test Ltd");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await page.getByRole("button", { name: /valuation advisory/i }).click();
  await page.getByRole("button", { name: /continue/i }).click();
  await page.getByText("Optional: strengthen the report evidence", { exact: true }).click();
  await expect(page.getByLabel("Preferred valuation date")).toHaveAccessibleDescription(
    "For a historical valuation, use statements dated on or before this date.",
  );
  const industry = page.getByRole("combobox", { name: /Valuation industry for review/ });
  await industry.selectOption("Business & Consumer Services");
  await page.getByLabel("Operations and services").fill("We install rural fencing.");
  await page.getByRole("button", { name: "Check valuation industry fit" }).click();
  await expect(page.getByRole("status").filter({ hasText: "Review needed." })).toBeVisible();
  await industry.selectOption("Engineering/Construction");
  await expect(page.getByRole("status").filter({ hasText: "Review needed." })).toHaveCount(0);
  await page.getByRole("button", { name: "Check valuation industry fit" }).click();
  const preview = page.getByRole("status").filter({ hasText: "Engineering/Construction · source date" });
  await expect(preview).toBeVisible();
  await expect(preview).toContainText(/Total unlevered beta \d+\.\d{4}/);
  await expect(preview).toContainText(/Australia, NZ and Canada/);
  await expect(preview).toContainText(/firms in the beta workbook, cell F\d+/);
  await expect(preview).toContainText(/undiversified investor/);
  await page.getByLabel("Operations and services").fill("We provide vehicle towing.");
  await expect(preview).toHaveCount(0);
});

test("wizard account navigation meets text contrast requirements", async ({ page }) => {
  await register(page, regularEmail());

  for (const width of [1365, 390]) {
    await page.setViewportSize({ width, height: 844 });
    for (const name of ["Businesses & clients", "My reports"]) {
      const link = page.getByRole("link", { name, exact: true });
      await expect(link).toBeVisible();
      const colors = await link.evaluate((element) => ({
        foreground: getComputedStyle(element).color,
        background: getComputedStyle(element.closest(".top-nav")!).backgroundColor,
      }));
      const relativeLuminance = (color: string) => {
        const channels = color.match(/[\d.]+/g)?.slice(0, 3).map(Number);
        if (!channels || channels.length !== 3) throw new Error(`Unexpected CSS color: ${color}`);
        const linear = channels.map((channel) => {
          const value = channel / 255;
          return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
        });
        return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2];
      };
      const foreground = relativeLuminance(colors.foreground);
      const background = relativeLuminance(colors.background);
      const contrast = (Math.max(foreground, background) + 0.05) / (Math.min(foreground, background) + 0.05);
      expect(contrast, `${name} contrast at ${width}px`).toBeGreaterThanOrEqual(4.5);
    }
  }
});

test("unsaved application warns before leaving or signing out and can retry", async ({ page }) => {
  await register(page, regularEmail());
  await page.route("**/api/backend/wizard/draft*", async (route) => {
    if (route.request().method() === "PUT") return route.fulfill({ status: 503 });
    return route.continue();
  });
  await page.getByLabel(/business name/i).fill("Unsaved Example Limited");
  await expect(page.getByRole("status")).toContainText("Your latest changes could not be saved");
  for (const name of ["My reports", "Sign out"]) {
    const dialogPromise = page.waitForEvent("dialog");
    const click = name === "My reports" ? page.getByRole("link", { name }).click() : page.getByRole("button", { name }).click();
    const dialog = await dialogPromise;
    expect(dialog.message()).toContain("have not been saved");
    await dialog.dismiss();
    await click;
    await expect(page).toHaveURL(/\/wizard/);
    await expect(page.getByLabel(/business name/i)).toHaveValue("Unsaved Example Limited");
  }
  await page.unroute("**/api/backend/wizard/draft*");
  await page.getByRole("button", { name: "Retry saving" }).click();
  await expect(page.getByRole("status")).toContainText("Answers saved");
  await page.getByRole("link", { name: "My reports" }).click();
  await expect(page).toHaveURL(/\/account/);
});

test("a stale browser tab cannot overwrite a newer saved application", async ({ page, context }) => {
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Harbour Limited");
  await expect(page.getByRole("status")).toContainText("Answers saved");
  const other = await context.newPage();
  let openingWrites = 0;
  other.on("request", (request) => {
    if (request.url().includes("/wizard/draft") && request.method() === "PUT") openingWrites += 1;
  });
  await other.goto("/wizard?business_name=Harbour%20Limited");
  await expect(other.getByLabel(/business name/i)).toHaveValue("Harbour Limited");
  await other.waitForTimeout(800);
  expect(openingWrites).toBe(0);
  const savedFirst = page.waitForResponse((response) => response.url().includes("/wizard/draft")
    && response.request().method() === "PUT" && response.request().postDataJSON()?.business_name === "Harbour Limited ");
  await page.getByLabel(/business name/i).fill("Harbour Limited ");
  expect((await savedFirst).ok()).toBe(true);
  await expect(page.getByRole("status")).toContainText("Answers saved");
  await other.getByLabel(/business name/i).fill("Harbour  Limited");
  await expect(other.getByRole("alert").filter({ hasText: "Another session saved this application" })).toBeVisible();
  const saved = await page.request.get("/api/backend/wizard/draft?business_name=Harbour%20Limited");
  expect((await saved.json()).business_name).toBe("Harbour Limited ");
  const dialog = other.waitForEvent("dialog");
  const reload = other.getByRole("button", { name: "Load saved version" }).click();
  await (await dialog).accept();
  await reload;
  await expect(other.getByLabel(/business name/i)).toHaveValue("Harbour Limited ");
  await other.close();
});

test("a lost save response is recovered before newer edits are saved", async ({ page }) => {
  await register(page, regularEmail());
  await expect(page.getByRole("status")).toContainText("Answers saved");
  const writes: Array<{ write_id: string; expected_revision: number; business_name: string }> = [];
  await page.route("**/api/backend/wizard/draft*", async (route) => {
    if (route.request().method() !== "PUT") return route.continue();
    writes.push(route.request().postDataJSON());
    if (writes.length === 1) {
      const response = await route.fetch();
      expect(response.ok()).toBe(true);
      return route.abort("failed");
    }
    return route.continue();
  });
  await page.getByLabel(/business name/i).fill("Harbour Limited");
  await expect(page.getByRole("status")).toContainText("Your latest changes could not be saved");
  await page.getByLabel(/business name/i).fill("Harbour Limited ");
  await expect(page.getByRole("status")).toContainText("Answers saved");
  expect(writes).toHaveLength(3);
  expect(writes[1]).toEqual(writes[0]);
  expect(writes[2].write_id).not.toBe(writes[0].write_id);
  expect(writes[2].expected_revision).toBeGreaterThan(writes[0].expected_revision);
  const saved = await page.request.get("/api/backend/wizard/draft?business_name=Harbour%20Limited");
  expect((await saved.json()).business_name).toBe("Harbour Limited ");
});

test("a stalled draft save retries the committed write before saving newer edits", async ({ page }) => {
  await page.clock.install();
  await register(page, regularEmail());
  await expect(page.getByRole("status")).toContainText("Answers saved");
  const writes: Array<{ write_id: string; expected_revision: number; business_name: string }> = [];
  let committed!: () => void;
  const commit = new Promise<void>((resolve) => { committed = resolve; });
  await page.route("**/api/backend/wizard/draft*", async (route) => {
    if (route.request().method() !== "PUT") return route.continue();
    writes.push(route.request().postDataJSON());
    if (writes.length === 1) {
      const response = await route.fetch();
      expect(response.ok()).toBe(true);
      committed();
      return;
    }
    return route.continue();
  });
  await page.getByLabel(/business name/i).fill("Stalled Save Limited");
  await page.clock.fastForward(600);
  await commit;
  await page.clock.fastForward(16_000);
  await expect(page.getByRole("status")).toContainText("Your latest changes could not be saved");
  await page.getByLabel(/business name/i).fill("Stalled Save Limited ");
  await page.clock.fastForward(600);
  await expect(page.getByRole("status")).toContainText("Answers saved");
  expect(writes).toHaveLength(3);
  expect(writes[1]).toEqual(writes[0]);
  expect(writes[2].expected_revision).toBeGreaterThan(writes[0].expected_revision);
  const saved = await page.request.get("/api/backend/wizard/draft?business_name=Stalled%20Save%20Limited");
  expect((await saved.json()).business_name).toBe("Stalled Save Limited ");
});

test("history navigation saves the latest wizard draft", async ({ page }) => {
  await register(page, regularEmail());
  await expect(page.getByRole("status")).toContainText("Answers saved");
  await page.getByRole("link", { name: "My reports" }).click();
  await page.getByRole("link", { name: "Prepare a report" }).click();
  const saved = page.waitForResponse((response) => response.url().includes("/wizard/draft")
    && response.request().method() === "PUT" && response.request().postData()?.includes("History Example Limited") === true);
  await page.getByLabel(/business name/i).fill("History Example Limited");
  await page.goBack();
  expect((await saved).ok()).toBe(true);
  const response = await page.request.get("/api/backend/wizard/draft?business_name=History%20Example%20Limited");
  expect((await response.json()).business_name).toBe("History Example Limited");
});

test("wizard navigation waits for the latest draft save", async ({ page }) => {
  await register(page, regularEmail());
  await expect(page.getByRole("status")).toContainText("Answers saved");
  let releaseSave: () => void = () => {};
  const saveGate = new Promise<void>((resolve) => { releaseSave = resolve; });
  await page.route("**/api/backend/wizard/draft*", async (route) => {
    if (route.request().method() === "PUT") await saveGate;
    await route.continue();
  });
  await page.getByLabel(/business name/i).fill("Navigation Save Limited");
  const saving = page.waitForRequest((request) => request.url().includes("/wizard/draft") && request.method() === "PUT");
  await page.getByRole("link", { name: "My reports" }).click();
  await saving;
  await expect(page).toHaveURL(/\/wizard/);
  await expect(page.getByRole("status")).toContainText("Saving your application before leaving");
  releaseSave();
  await expect(page).toHaveURL(/\/account/);
  const response = await page.request.get("/api/backend/wizard/draft?business_name=Navigation%20Save%20Limited");
  expect((await response.json()).business_name).toBe("Navigation Save Limited");
});

test("failed draft restoration never overwrites the saved application", async ({ page }) => {
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Restored Example Limited");
  await expect(page.getByRole("status")).toContainText("Answers saved");
  let writes = 0;
  await page.route("**/api/backend/wizard/draft*", async (route) => {
    if (route.request().method() === "GET") return route.fulfill({ status: 503 });
    if (route.request().method() === "PUT") writes += 1;
    return route.continue();
  });
  await page.reload();
  await expect(page.getByRole("status")).toContainText("Could not restore your application");
  await expect(page.getByLabel(/business name/i)).toBeHidden();
  await page.waitForTimeout(800);
  expect(writes).toBe(0);
  await page.unroute("**/api/backend/wizard/draft*");
  await page.reload();
  await expect(page.getByLabel(/business name/i)).toHaveValue("Restored Example Limited");
});

test("closed checkout guides signed-in owners to the private pilot proposal", async ({ page }) => {
  test.skip(process.env.ACCOUNTIQ_E2E_MODE !== "false", "Run with checkout disabled to exercise the closed-access route");
  await register(page, regularEmail());
  await expect(page.getByRole("heading", { name: "Valuation reports are available by arrangement" })).toBeVisible();
  await expect(page.getByText(/you cannot upload statements or start a report here yet/i)).toBeVisible();
  await expect(page.getByText("Click or drag financial files here")).toHaveCount(0);

  await page.getByRole("link", { name: "Review the private pilot proposal" }).click();
  await expect(page).toHaveURL(/\/pilot$/);
  await expect(page.getByRole("heading", { name: "Indicative SME Valuation and Exit-Readiness Review" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Inspect the fictional sample" })).toBeVisible();
  await expect(page.getByText(/Applications and payments are not open/i)).toBeVisible();
});

test("regular user sees report choices with agreed-access and pricing terms", async ({ page }) => {
  await page.route("**/api/backend/wizard/document/*/status", async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 500));
    await route.continue();
  });
  await register(page, regularEmail());
  await expect(page.getByText("Click or drag financial files here")).toBeVisible();
  await expect(page.getByText(/best files for valuation or credit paper/i)).toBeVisible();
  await expect(page.getByText(/up to 8 files, 25\.0 MB each, 100 MB total per upload/i)).toBeVisible();
  await expect(page.getByText(/accountiq reads the numbers first/i)).toBeVisible();
  await expect(page.getByText(/profit and loss or income statement with revenue and profit\/ebitda/i)).toBeVisible();
  await expect(page.getByText(/balance sheet with cash, borrowings and working-capital balances/i)).toBeVisible();
  await expect(page.getByText(/last 3-4 years are split across separate files/i)).toBeVisible();
  await expect(page.getByText(/use only records you are authorised to handle/i)).toBeVisible();
  const uploadSteps = page.getByText("What happens after I continue?", { exact: true });
  await uploadSteps.click();
  await expect(page.getByText(/review the extracted figures against the originals/i)).toBeVisible();
  await uploadSteps.click();
  await expect(page.getByText(/review the extracted figures against the originals/i)).toBeHidden();
  if (process.env.ACCOUNTIQ_USABILITY_SANDBOX !== "true") {
    await expect(page.getByText("Local test workspace", { exact: true })).toHaveCount(0);
  }
  await page.getByLabel(/business name/i).fill("E2E Holdings Ltd");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await expect(page.getByText(/sample\.pdf/i)).toBeVisible();
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible();
  await expect(page.getByText(/prepare a borrowing request for a lender/i)).toBeVisible();
  const valuationChoice = page.getByRole("button", { name: /valuation advisory/i });
  const creditChoice = page.getByRole("button", { name: /bank credit paper/i });
  await expect(valuationChoice).toBeEnabled();
  await expect(valuationChoice).toHaveClass(/selected/);
  await expect(valuationChoice.getByText("By arrangement", { exact: true })).toBeVisible();
  await expect(creditChoice).toBeEnabled();
  await expect(creditChoice.getByText("By arrangement", { exact: true })).toBeVisible();
  await expect(page.getByRole("note", { name: "Report access and pricing" })).toContainText("Checkout is not open");
  await expect(page.getByRole("note", { name: "Report access and pricing" })).toContainText("Human review is included only when it is part of your agreed scope");
  const accessDetails = page.getByRole("note", { name: "Report access and pricing" }).getByRole("link", { name: /Review proposed scope and pricing \(opens in a new tab\)/ });
  await expect(accessDetails).toHaveAttribute("href", "/#pricing");
  await expect(accessDetails).toHaveAttribute("target", "_blank");
  const pricingPagePromise = page.context().waitForEvent("page");
  await accessDetails.click();
  const pricingPage = await pricingPagePromise;
  await expect(pricingPage).toHaveURL(/\/#pricing$/);
  await expect(pricingPage.locator("#pricing")).toBeInViewport();
  await expect(
    page.getByRole("button", { name: /valuation advisory/i }).getByText(/core financial information is ready/i),
  ).toBeVisible();
  const financialModel = page.getByLabel("Financial analysis model");
  await expect(financialModel).toBeVisible();
  await expect(page.getByLabel("Your financial picture")).toContainText(/source values reported in thousands or millions are converted before analysis/i);
  await expect(financialModel).toContainText("Current ratio");
  await expect(financialModel).toContainText("1.42x");
  await expect(financialModel).toContainText("Net working capital");
  await expect(financialModel).toContainText("No cash-flow statement periods were extracted.");
  await expect(valuationChoice).toContainText("cash-flow model and a multiple cross-check");
  await expect(valuationChoice).not.toContainText(/industry benchmarks/i);
  await expect(page.getByText(/using DCF/i)).toHaveCount(0);
  await expect(creditChoice).toBeEnabled();
  await expect(page.getByRole("button", { name: /financial forecast/i })).toBeDisabled();
  await expect(page.getByText(/coming soon/i)).toHaveCount(3);
  await expect(page.getByText(/still on the roadmap/i)).toHaveCount(3);
  await expect(page.getByLabel(/facility type/i)).toHaveCount(0);
  await expect(page.getByLabel(/forecast horizon/i)).toHaveCount(0);
  await expect(page.getByLabel(/amount to raise/i)).toHaveCount(0);
  await expect(page.getByLabel(/sale rationale/i)).toHaveCount(0);
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByText("Five quick answers", { exact: true })).toBeVisible();
});

test("unusable extracted amounts are withheld and explained beside the source review", async ({ page }) => {
  const warning = "Revenue (FY2025): AccountIQ withheld an unusable extracted amount. Check this line against the original statement.";
  await page.route("**/api/backend/wizard/document/*/line-items", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    await route.fulfill({ response, json: { ...body, financial_value_warnings: [warning] } });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Invalid Extraction Review E2E Ltd");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible({ timeout: 15_000 });
  const extractionReview = page.locator(".extraction-review");
  await expect(extractionReview).toHaveAttribute("open", "");
  await expect(extractionReview.getByRole("alert")).toContainText("Some extracted amounts need checking");
  await expect(extractionReview.getByRole("alert")).toContainText(warning);
  await expect(extractionReview.getByRole("link", { name: "Open original statement" })).toBeVisible();
});

test("opening balance snapshots show their source date in extraction review", async ({ page }) => {
  await page.route("**/api/backend/wizard/document/*/line-items", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.currency = "NZD";
    body.unit = "thousands";
    body.review_available = true;
    body.categories = {
      bs: [{ key: "cash_and_bank", label: "Cash and bank" }],
      cf: [],
      pnl: [],
    };
    body.line_items = [{
      line_index: 0,
      statement: "bs",
      section: "current_assets",
      raw_label: "Cash and cash equivalents",
      source_page: 86,
      values: {
        "2025": 32055,
        "2024": 28825,
        "ASAT:2024-01-01": 24670,
      },
      period_labels: {
        "2025": "As at 31 December 2025",
        "2024": "As at 31 December 2024",
        "ASAT:2024-01-01": "As at 1 January 2024",
      },
      canonical_key: null,
      mapping_status: "unmapped",
      review_note: null,
    }];
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Opening Balance Date Review E2E Ltd");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible();

  const review = page.locator(".extraction-review");
  await review.locator("summary").click();
  await expect(review).toContainText("As at 1 January 2024: 24,670");
  await expect(review).not.toContainText("ASAT:2024-01-01");
});

test("gross profit arithmetic mismatch keeps reports paused and links the checked figures", async ({ page }) => {
  let uploadedDocumentId = 0;
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    uploadedDocumentId = body.document_ids[0];
    const source = (row_key: string, row_label: string, value: number, source_page: number) => ({
      document_id: uploadedDocumentId,
      source_filename: "blurred-annual-accounts.pdf",
      statement: "pnl",
      row_key,
      row_label,
      raw_label: row_label,
      period: "FY2026",
      period_label: "Year ended 31 March 2026",
      source_page,
      value,
      currency: "NZD",
    });
    body.status = "needs_review";
    body.rows = [
      ...body.rows.filter((row: { row_key: string; period: string }) =>
        !(row.period === "FY2026" && ["revenue", "cogs", "gross_profit"].includes(row.row_key)),
      ),
      source("revenue", "Revenue", 440, 1),
      source("cogs", "Cost of sales", -720_000, 1),
      source("gross_profit", "Gross profit", 720_000, 1),
    ];
    body.income_statement = {
      ready: false,
      warnings: [],
      issues: ["FY2026: the extracted revenue, cost of sales and gross profit do not reconcile."],
      periods: [{
        period: "FY2026",
        period_label: "Year ended 31 March 2026",
        checks: [{
          name: "Revenue less cost of sales = gross profit",
          status: "review",
          difference: 1_439_560,
          tolerance: 1,
          input_keys: ["revenue", "cogs", "gross_profit"],
        }],
      }],
    };
    for (const key of ["valuation_advisory", "bank_credit_paper"]) {
      body.readiness[key] = {
        ...body.readiness[key],
        ready: false,
        issues: [...body.readiness[key].issues, "Revenue, cost of sales and gross profit need to reconcile"],
      };
    }
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Arithmetic Review E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  await expect(page.getByRole("heading", { name: "Check the income statement figures" })).toBeVisible({ timeout: 15_000 });
  const check = page.getByLabel("Income statement reconciliation");
  await expect(check).toContainText("Revenue less cost of sales does not agree with reported gross profit");
  await expect(check.getByRole("row", { name: /Year ended 31 March 2026/ })).toContainText(/440/);
  await expect(check.getByRole("link", { name: /440/ })).toHaveAttribute(
    "href", `/api/backend/wizard/document/${uploadedDocumentId}/source#page=1`,
  );
  await expect(page.getByRole("button", { name: "Upload a clearer statement to continue" })).toBeDisabled();
});

test("uploaded conflicting P&L captions are withheld and can be reviewed", async ({ page }) => {
  test.skip(
    process.env.ACCOUNTIQ_E2E_REAL_INGESTION !== "true",
    "This parser-to-screen case uses isolated local extraction instead of the demo-ingestion shortcut.",
  );
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("P&L Caption Review E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/conflicting-pnl-captions.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  await expect(page.getByRole("heading", { name: "Check the extracted source lines" })).toBeVisible({
    timeout: 15_000,
  });
  const warning = page.getByRole("alert").filter({ hasText: "Conflicting figures are not included in the analysis" });
  await expect(warning).toContainText("conflicting-pnl-captions.pdf");
  await expect(warning).toContainText("Profit before tax; Net profit before tax");
  await expect(warning).toContainText("150,000");
  await expect(warning).toContainText("Net profit before tax");
  await expect(warning).toContainText("50,000");
  const continueButton = page.getByRole("button", { name: /continue with selected figures/i });
  await expect(continueButton).toBeDisabled();

  const alternateCategory = page.getByLabel(/Category for Net profit before tax in pnl on page 1/);
  await alternateCategory.selectOption("ignore");
  await page.getByRole("button", { name: "Confirm classifications for this statement" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "Conflicting figures are not included in the analysis" })).toHaveCount(0);
  await expect(page.getByText(/classifications saved/i)).toBeVisible();
  await page.getByLabel("Show already classified lines too").check();
  await expect(alternateCategory).toHaveValue("ignore");
  await expect(continueButton).toBeEnabled();
  await continueButton.click();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible();

  await page.setViewportSize({ width: 390, height: 844 });
  await expect(page.getByText("On a phone, swipe this source table sideways to see every period and category.")).toBeVisible();
  const sourceTable = page.getByRole("group", { name: "Extracted source lines by period and category" });
  const dimensions = await sourceTable.evaluate((element) => ({
    container: element.clientWidth,
    table: element.querySelector("table")?.scrollWidth ?? 0,
  }));
  expect(dimensions.table).toBeGreaterThan(dimensions.container);
  await sourceTable.focus();
  await expect(sourceTable).toBeFocused();
  await expectNoHorizontalOverflow(page);
});

test("source amount transcription can be saved and restored", async ({ page }) => {
  test.skip(process.env.ACCOUNTIQ_E2E_REAL_INGESTION !== "true", "Uses real isolated PDF ingestion.");
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Source Transcription E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/conflicting-pnl-captions.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  const review = page.locator("details.extraction-review");
  await expect(review).toBeVisible({ timeout: 15_000 });
  if (!(await review.evaluate((element) => (element as HTMLDetailsElement).open))) {
    await review.locator("summary").first().click();
  }
  await review.getByText("Correct a misread PDF amount").click();
  await review.getByLabel("Source amount to review").selectOption({ label: "Revenue · 2025 · page 1" });
  await expect(review.getByRole("link", { name: "Open page 1" })).toHaveAttribute("href", /source#page=1$/);
  const save = review.getByRole("button", { name: "Save source transcription" });
  await expect(save).toBeDisabled();
  // Exercise the reversible write with a deliberately altered synthetic amount.
  await review.getByLabel("Amount as printed on the PDF").fill("999999");
  const confirmation = review.getByLabel(/I checked this amount, period and unit/);
  await confirmation.check();
  await review.getByLabel("Amount as printed on the PDF").fill("999998");
  await expect(confirmation).not.toBeChecked();
  await expect(save).toBeDisabled();
  await confirmation.check();
  await review.getByLabel("Reason for transcription").selectOption("decimal_separator");
  await expect(confirmation).not.toBeChecked();
  await review.getByLabel("Amount as printed on the PDF").fill("1000000000000001");
  await expect(review.getByText(/Enter a finite amount within 1 quadrillion/)).toBeVisible();
  await expect(save).toBeDisabled();
  await review.getByLabel("Reason for transcription").selectOption("transcription");
  await review.getByLabel("Amount as printed on the PDF").fill("999999");
  await confirmation.check();
  await save.click();
  await expect(review.getByText(/Source amount review updated/)).toBeVisible();
  await expect(review.getByText(/1,000,000 → 999,999/)).toBeVisible();
  await review.getByRole("button", { name: "Restore extracted amount" }).click();
  await expect(review.getByRole("button", { name: "Restore extracted amount" })).toHaveCount(0);
  await expect(review.getByLabel("Source amount to review")).toBeVisible();
});

for (const failedRefresh of ["line-items", "financial-review", "write-response", "conflict"] as const) {
  test(`saved source correction recovers after ${failedRefresh} refresh fails`, async ({ page }) => {
    test.skip(process.env.ACCOUNTIQ_E2E_REAL_INGESTION !== "true", "Uses real isolated PDF ingestion.");
    let saved = false;
    let failRefresh = true;
    await page.route("**/api/backend/wizard/document/*/value-review", async (route) => {
      if (failedRefresh === "conflict") return route.fulfill({ status: 409, json: { detail: "Source changed" } });
      const response = await route.fetch();
      saved = response.ok();
      if (failedRefresh === "write-response" && saved) return route.abort("failed");
      await route.fulfill({ response });
    });
    if (failedRefresh !== "write-response") await page.route(failedRefresh === "line-items"
      ? "**/api/backend/wizard/document/*/line-items"
      : "**/api/backend/wizard/financial-review", async (route) => {
      if (saved && failRefresh) return route.fulfill({ status: 503, json: { detail: "Temporary failure" } });
      return route.continue();
    });
    await register(page, regularEmail());
    await page.getByLabel(/business name/i).fill("Source Refresh Recovery Ltd");
    await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/conflicting-pnl-captions.pdf"));
    await page.getByRole("button", { name: /continue/i }).click();
    const review = page.locator("details.extraction-review");
    await expect(review).toBeVisible({ timeout: 15_000 });
    if (!(await review.evaluate((element) => (element as HTMLDetailsElement).open))) await review.locator("summary").first().click();
    await review.getByText("Correct a misread PDF amount").click();
    await review.getByLabel("Source amount to review").selectOption({ label: "Revenue · 2025 · page 1" });
    await review.getByLabel("Amount as printed on the PDF").fill("999999");
    await review.getByLabel(/I checked this amount, period and unit/).check();
    await review.getByRole("button", { name: "Save source transcription" }).click();
    await expect(review.getByText(failedRefresh === "conflict"
      ? /The source changed before this edit could be saved/
      : failedRefresh === "write-response" ? /We could not confirm whether the change was saved/
        : /The source analysis could not be refreshed/)).toBeVisible();
    await expect(page.getByRole("heading", { name: "Choose your report" })).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Continue with selected figures →" })).toHaveCount(0);
    failRefresh = false;
    await review.getByRole("button", { name: "Retry saved review" }).click();
    if (failedRefresh === "conflict") {
      await expect(review.getByText(/Source review refreshed/)).toBeVisible();
      await expect(review.getByLabel("Source amount to review")).toHaveValue("");
    } else await expect(review.getByText(/1,000,000 → 999,999/)).toBeVisible();
    await expect(review.getByRole("button", { name: "Retry saved review" })).toHaveCount(0);
  });
}

test("degraded scanned OCR shows its mismatched figures and blocks both reports", async ({ page }) => {
  test.skip(
    process.env.ACCOUNTIQ_E2E_REAL_INGESTION !== "true",
    "This parser-to-screen case needs isolated local OCR extraction.",
  );
  test.setTimeout(300_000);

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("FICTIONAL WORKSHOP LIMITED");
  await page.setInputFiles(
    'input[type="file"]',
    path.resolve(process.cwd(), "../tests/fixtures/synthetic-nz-financial-statements-degraded-scan.pdf"),
  );
  await page.getByRole("button", { name: /continue/i }).click();

  const extractionReview = page.locator(".extraction-review");
  await extractionReview.waitFor({ state: "visible", timeout: 240_000 });
  await extractionReview.getByLabel("Scale shown on the statement").selectOption("whole");
  await extractionReview.getByRole("button", { name: "I checked this statement; confirm its scale" }).click();
  await expect(
    extractionReview.getByRole("status").filter({ hasText: "Scale confirmation saved as whole currency units" }),
  ).toBeVisible({ timeout: 30_000 });

  await expect(page.getByRole("heading", { name: "Check the income statement figures" })).toBeVisible({ timeout: 30_000 });
  const incomeStatementCheck = page.getByRole("alert", { name: "Income statement reconciliation" });
  await expect(incomeStatementCheck).toContainText("Revenue less cost of sales does not agree with reported gross profit");
  const fy2026 = page.getByRole("group", { name: "Income statement calculation check" })
    .getByRole("row", { name: /Year ended 31 March 2026/ });
  await expect(fy2026).toContainText("440");
  await expect(fy2026).toContainText("720,000");
  await expect(page.getByText(/Check the original pages and upload a clearer or corrected statement/i)).toBeVisible();
  await expect(page.getByRole("button", { name: "Upload a clearer statement to continue" })).toBeDisabled();
  await expect(page.getByRole("heading", { name: "Choose your report" })).toHaveCount(0);
});

test("scanned statements unlock source-linked financial analysis only after scale confirmation", async ({ page }, testInfo) => {
  test.skip(
    process.env.ACCOUNTIQ_E2E_REAL_INGESTION !== "true",
    "This parser-to-model case needs isolated local OCR extraction.",
  );
  test.setTimeout(300_000);
  const pageErrors: string[] = [];
  page.on("pageerror", (error) => pageErrors.push(error.message));

  let statementFile: string | { name: string; mimeType: string; buffer: Buffer } = path.resolve(
    process.cwd(),
    "../tests/fixtures/synthetic-nz-financial-statements-scan.pdf",
  );
  let downloadedStatementName = "";
  if (process.env.ACCOUNTIQ_USABILITY_SANDBOX?.trim().toLowerCase() === "true") {
    await page.goto("/");
    const fixtureLink = page.getByRole("link", { name: "Download fictional statement sample (PDF)", exact: true });
    await expect(fixtureLink).toBeVisible();
    const [download] = await Promise.all([
      page.waitForEvent("download"),
      fixtureLink.click(),
    ]);
    downloadedStatementName = download.suggestedFilename();
    const downloadedPath = testInfo.outputPath(downloadedStatementName);
    await download.saveAs(downloadedPath);
    statementFile = {
      name: downloadedStatementName,
      mimeType: "application/pdf",
      buffer: await fs.promises.readFile(downloadedPath),
    };
  }

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Fictional Workshop Limited");
  await page.setInputFiles('input[type="file"]', statementFile);
  if (downloadedStatementName) {
    await expect(page.getByText(downloadedStatementName, { exact: false })).toBeVisible();
  }
  await page.getByRole("button", { name: /continue/i }).click();

  const extractionReview = page.locator(".extraction-review");
  await extractionReview.waitFor({ state: "visible", timeout: 240_000 });
  await expect(extractionReview.getByText("Reporting scale needs confirmation")).toBeVisible();
  await expect(page.getByText("2.12x", { exact: true })).toHaveCount(0);
  await expect(page.getByRole("button", { name: /valuation advisory/i })).toHaveCount(0);

  await extractionReview.getByLabel("Scale shown on the statement").selectOption("whole");
  await extractionReview.getByRole("button", { name: "I checked this statement; confirm its scale" }).click();
  await expect(
    extractionReview.getByRole("status").filter({ hasText: "Scale confirmation saved as whole currency units" }),
  ).toBeVisible({ timeout: 30_000 });

  const financialPicture = page.getByRole("region", { name: "Your financial picture" });
  await expect(financialPicture.getByRole("link", { name: "Financial terms (opens in a new tab)" }))
    .toHaveAttribute("href", "/guide#terms");
  await expect(financialPicture).toBeVisible({ timeout: 30_000 });
  await expect(financialPicture.getByText("AccountIQ checked revenue less cost of sales against reported gross profit."))
    .toBeVisible();
  const figures = financialPicture.getByRole("group", { name: "Reported financial statement figures" });
  await expect(figures.getByRole("row", { name: /Sales \/ revenue/ })).toContainText("1,440,000");
  await expect(figures.getByRole("row", { name: /Profit after tax/ })).toContainText("113,760");

  const ratios = financialPicture.getByRole("group", { name: "Historical financial ratios" });
  await expect(ratios.getByRole("row", { name: /Current ratio/ })).toContainText("2.12x");
  const model = financialPicture.getByRole("group", { name: "Historical working capital, debt and cash flow metrics" });
  await expect(financialPicture).toContainText(/Working capital basis\. Here, net working capital is total current assets less total current liabilities\. It includes cash, current debt and any grouped current balances; it is not the operating working capital used in forecasts, valuation or NTOA\./i);
  const workingCapital = model.getByRole("row", { name: /Net working capital/ });
  await expect(workingCapital).toContainText("180,000");
  const currentYearInputs = workingCapital.locator("details").nth(1);
  await currentYearInputs.locator("summary").click();
  await expect(currentYearInputs).toContainText("Total current assets");
  await expect(currentYearInputs).toContainText("340,000");
  await expect(currentYearInputs).toContainText("Total current liabilities");
  await expect(currentYearInputs).toContainText("160,000");

  const cashFlow = financialPicture.getByRole("group", { name: "Historical cash-flow statement" });
  await expect(cashFlow.getByRole("row", { name: /Net cash from operating activities/ })).toContainText("155,000");
  const [checksDownload] = await Promise.all([
    page.waitForEvent("download"), financialPicture.getByRole("button", { name: "Download reconciliation checks (CSV)" }).click(),
  ]);
  expect(checksDownload.suggestedFilename()).toBe("accountiq-reconciliation-checks.csv");
  const checksCsv = await fs.promises.readFile((await checksDownload.path())!, "utf8");
  expect(checksCsv).toContain('"Review tolerance in whole currency units"');
  expect(checksCsv).toContain('"bs","FY2026"');
  await expect(page.getByRole("alert").filter({ hasText: "Check which business this statement belongs to" }))
    .toHaveCount(0);
  await expect(page.getByRole("status").filter({ hasText: "Check the statement business name" })).toHaveCount(0);

  await page.setViewportSize({ width: 390, height: 844 });
  await expect(page.getByText("On a phone, swipe financial tables sideways to see all periods and source details.")).toBeVisible();
  await expectNoHorizontalOverflow(page);

  // Continue from the actual OCR result into the editable model. The source
  // groups operating balances, so the fictional notes supply these inputs.
  const scenario = page.getByLabel("Financial scenario model");
  const scenarioSummary = scenario.getByText("Optional: model 3 years of income, cash flow and balance sheet");
  await page.getByRole("button", { name: "Open financial scenario model" }).click();
  await expect(scenarioSummary).toBeFocused();
  await expect(scenario.getByLabel("Base annual revenue")).toHaveValue("1440000");
  await expect(scenario.getByLabel("Base annual EBITDA")).toHaveValue("210000");
  await expect(scenario.getByLabel("Opening interest-bearing debt")).toHaveValue("140000");
  await expect(scenario.getByLabel("Opening operating working capital")).toHaveValue("");
  const inputGuide = scenario.getByRole("region", { name: "Scenario input guide" });
  await expect(inputGuide.getByRole("status")).toContainText("entries need a value");
  await page.addScriptTag({ content: axe.source });
  const guideViolations = await page.evaluate(async () => {
    const auditor = (window as unknown as { axe: typeof axe }).axe;
    const result = await auditor.run('[aria-label="Scenario input guide"]', {
      runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"] },
    });
    return result.violations.map(({ id }) => id);
  });
  expect(guideViolations).toEqual([]);
  await inputGuide.getByRole("link", { name: "Opening operating working capital" }).click();
  await expect(scenario.getByLabel("Opening operating working capital")).toBeFocused();
  const inputs: Record<string, string> = {
    operating_working_capital: "120000", opening_operating_current_assets: "260000",
    opening_operating_current_liabilities: "140000", revenue_growth_pct: "5",
    cash_tax_rate_pct: "28", capex_pct: "3", interest_rate_pct: "8.5",
    annual_principal_repayment: "20000", operating_working_capital_pct: String(120000 / 1440000 * 100),
    operating_current_assets_pct: String(260000 / 1440000 * 100),
    operating_current_liabilities_pct: String(140000 / 1440000 * 100),
  };
  for (const [name, value] of Object.entries(inputs)) await scenario.locator(`input[name="${name}"]`).fill(value);
  await expect(inputGuide.getByRole("status")).toContainText("All required fields have entries");
  const yearlyRates = scenario.getByLabel("Enter tax and interest rates separately for each year");
  await yearlyRates.check();
  await scenario.getByLabel("Forecast year 2 cash tax rate (%)").fill("");
  await expect(inputGuide.getByRole("status")).toContainText("1 required entry needs a value");
  await inputGuide.getByRole("link", { name: "Year 2 cash tax rate" }).click();
  await expect(scenario.getByLabel("Forecast year 2 cash tax rate (%)")).toBeFocused();
  await scenario.getByLabel("Forecast year 2 cash tax rate (%)").fill("28");
  await yearlyRates.uncheck();
  await scenario.getByRole("button", { name: "Run financial scenario" }).click();
  const results = scenario.getByLabel("Cash-flow scenario results");
  await expect(results).toBeVisible();
  await expect(results.getByRole("row", { name: /closing cash position/i }).first()).toContainText("171,204");
  await expect(results.getByRole("row", { name: /assets less liabilities and equity/i }).first()).toContainText("0");
  await scenario.getByLabel("Compare a downside sensitivity").check();
  await expect(inputGuide.getByRole("status")).toContainText("3 required entries need a value");
  await scenario.getByLabel("Revenue growth reduction (percentage points)").fill("5");
  await scenario.getByLabel("EBITDA margin reduction (percentage points)").fill("2");
  await scenario.getByLabel("Annual interest-rate increase (percentage points)").fill("2");
  await expect(inputGuide.getByRole("status")).toContainText("All required fields have entries");
  await scenario.getByRole("button", { name: "Run financial scenario" }).click();
  const comparison = results.getByRole("table", { name: "Base and downside sensitivity comparison" });
  await expect(comparison.getByRole("row", { name: /closing cash/i }).locator("td").nth(3)).toContainText("148,636");
  await page.setViewportSize({ width: 390, height: 844 });
  for (const name of ["Base and downside sensitivity comparison", "Indicative income statement",
    "Cash-flow projections", "Cash and debt roll-forward", "Selected balance-sheet roll-forward",
    "Coverage and leverage indicators"]) {
    const tableRegion = results.getByRole("region", { name, exact: true });
    await expect(tableRegion).toHaveAttribute("tabindex", "0");
    await tableRegion.focus();
    await expect(tableRegion).toBeFocused();
  }
  const [workbook] = await Promise.all([
    page.waitForEvent("download"), results.getByRole("button", { name: "Download editable Excel model" }).click(),
  ]);
  const workbookPath = testInfo.outputPath(workbook.suggestedFilename());
  await workbook.saveAs(workbookPath);
  expect((await fs.promises.readFile(workbookPath)).subarray(0, 4).toString("hex")).toBe("504b0304");
  await expect.poll(async () => {
    const response = await page.request.get("/api/backend/wizard/draft");
    const saved = await response.json();
    return Boolean(saved.financial_scenario?.result?.downside_sensitivity && saved.financial_scenario?.calculation_payload);
  }).toBe(true);
  await page.goto("/workspace");
  await page.getByRole("link", { name: "Resume saved application" }).click();
  const resumed = page.getByLabel("Financial scenario model");
  await expect(resumed.getByLabel("Base annual revenue")).toBeVisible();
  await expect(resumed.getByText("Your saved scenario and calculated results have been restored.")).toBeVisible();
  await expect(resumed.getByLabel("Compare a downside sensitivity")).toBeChecked();
  await expect(resumed.getByLabel("Revenue growth reduction (percentage points)")).toHaveValue("5");
  await expect(resumed.getByRole("table", { name: "Base and downside sensitivity comparison" })
    .getByRole("row", { name: /closing cash/i }).locator("td").nth(3)).toContainText("148,636");
  await expectNoHorizontalOverflow(page);
  expect(pageErrors).toEqual([]);
});

test("historical balance-sheet and cash-flow calculations expose selected source inputs", async ({ page }) => {
  let uploadedDocumentId = 0;
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const request = route.request().postDataJSON();
    uploadedDocumentId = request.source_document_ids[0];
    const source = (statement: string, row_key: string, raw_label: string, value: number, source_page: number) => ({
      document_id: uploadedDocumentId,
      source_filename: "annual-accounts.pdf",
      statement,
      row_key,
      row_label: raw_label,
      raw_label,
      period: "FY2025",
      period_label: statement === "bs" ? "As at 31 March 2025" : "Year ended 31 March 2025",
      source_page,
      value,
      currency: "NZD",
    });
    await route.fulfill({ json: {
      status: "ready",
      document_ids: [uploadedDocumentId],
      rows: [
        source("bs", "total_current_assets", "Current assets", 200_000, 3),
        source("bs", "current_assets", "Other current assets alias", 999_999, 7),
        source("bs", "total_current_liab", "Current liabilities", 100_000, 4),
        source("cf", "operating_cashflow", "Net cash from operating activities", 60_000, 5),
        source("cf", "investing_cashflow", "Net cash from investing activities", -10_000, 6),
      ],
      financial_ratio_table: { headers: ["Financial ratio", "FY2025"], rows: [["Current ratio", "2.00x"]] },
      financial_analysis_model: {
        periods: ["FY2025"],
        period_labels: { FY2025: "Year ended 31 March 2025" },
        warnings: [],
        metrics: [
          {
            key: "working_capital", label: "Net working capital", kind: "amount",
            values: { FY2025: 100_000 }, statuses: { FY2025: "available" }, currencies: { FY2025: "NZD" },
          },
          {
            key: "operating_plus_investing_cash_flow", label: "Operating + investing cash flow", kind: "amount",
            values: { FY2025: 50_000 }, statuses: { FY2025: "available" }, currencies: { FY2025: "NZD" },
          },
        ],
      },
      conflicts: [], unresolved_conflict_ids: [], unresolved_source_line_conflicts: [], invalid_override_ids: [], warnings: [],
      currency_review: { ready: true, currency: "NZD", currencies: ["NZD"], unidentified_sources: [], user_confirmed_sources: [], issues: [], message: "" },
      unit_review: { ready: true, unidentified_sources: [], conflicting_sources: [], issue: null, message: "" },
      balance_sheet: { ready: true, warnings: [], issues: [], periods: [] },
      cash_flow: { ready: true, warnings: [], issues: [], periods: [] },
    } });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Source-linked analysis E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible({ timeout: 15_000 });

  const model = page.getByLabel("Financial analysis model");
  await expect(page.getByRole("region", { name: "Your financial picture" })).toContainText(/Working capital basis\. Here, net working capital is total current assets less total current liabilities\. It includes cash, current debt and any grouped current balances; it is not the operating working capital used in forecasts, valuation or NTOA\./i);
  const workingCapitalRow = model.getByRole("row", { name: /Net working capital/ });
  const workingCapitalToggle = workingCapitalRow.locator("summary");
  await expect(workingCapitalToggle).toHaveText("Show source inputs (2)");
  await workingCapitalToggle.click();
  const workingCapitalSources = workingCapitalRow.getByRole("link");
  await expect(workingCapitalSources).toHaveCount(2);
  await expect(workingCapitalSources.nth(0)).toContainText("Current assets");
  await expect(workingCapitalSources.nth(0)).toHaveAttribute(
    "href", `/api/backend/wizard/document/${uploadedDocumentId}/source#page=3`,
  );
  await expect(workingCapitalSources.nth(1)).toContainText("Current liabilities");
  await expect(workingCapitalSources.nth(1)).toHaveAttribute(
    "href", `/api/backend/wizard/document/${uploadedDocumentId}/source#page=4`,
  );

  const operatingInvestingRow = model.getByRole("row", { name: /Operating \+ investing cash flow/ });
  await expect(operatingInvestingRow.locator("summary")).toHaveText("Show source inputs (2)");
  await operatingInvestingRow.locator("summary").click();
  const cashFlowSources = operatingInvestingRow.getByRole("link");
  await expect(cashFlowSources).toHaveCount(2);
  await expect(cashFlowSources.nth(0)).toHaveAttribute(
    "href", `/api/backend/wizard/document/${uploadedDocumentId}/source#page=5`,
  );
  await expect(cashFlowSources.nth(1)).toHaveAttribute(
    "href", `/api/backend/wizard/document/${uploadedDocumentId}/source#page=6`,
  );

  await page.setViewportSize({ width: 390, height: 844 });
  await expect(page.getByText("On a phone, swipe financial tables sideways to see all periods and source details.")).toBeVisible();
  const ratioTable = page.getByRole("group", { name: "Historical financial ratios" });
  const dimensions = await ratioTable.evaluate((element) => ({
    container: element.clientWidth,
    table: element.querySelector("table")?.scrollWidth ?? 0,
  }));
  expect(dimensions.table).toBeGreaterThan(dimensions.container);
  await ratioTable.focus();
  await expect(ratioTable).toBeFocused();
  await expectNoHorizontalOverflow(page);
});

test("derived EBITDA source links include supporting cash-flow depreciation and interest income", async ({ page }) => {
  let uploadedDocumentId = 0;
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const request = route.request().postDataJSON();
    uploadedDocumentId = request.source_document_ids[0];
    const response = await route.fetch();
    const body = await response.json();
    const source = (
      statement: string,
      row_key: string,
      raw_label: string,
      value: number,
      source_page: number,
    ) => ({
      document_id: uploadedDocumentId,
      source_filename: "annual-accounts.pdf",
      statement,
      row_key,
      row_label: raw_label,
      raw_label,
      period: "FY2025",
      period_label: statement === "cf" && row_key === "depreciation_addback"
        ? "2025"
        : statement === "bs" ? "As at 31 March 2025" : "Year ended 31 March 2025",
      source_page,
      value,
      currency: "NZD",
    });
    body.rows = [
      source("pnl", "revenue", "Revenue", 1_000_000, 1),
      source("pnl", "pbt", "Profit before tax", 100_000, 2),
      source("pnl", "interest_expense", "Interest expense", -10_000, 2),
      source("pnl", "interest_income", "Interest income", 2_000, 2),
      source("cf", "depreciation_addback", "Depreciation and amortisation", 12_000, 3),
      source("cf", "operating_cashflow", "Net cash from operating activities", 120_000, 4),
    ];
    body.financial_ratio_table = { headers: ["Financial ratio", "FY2025"], rows: [] };
    body.financial_analysis_model = {
      periods: ["FY2025"],
      period_labels: { FY2025: "Year ended 31 March 2025" },
      warnings: ["FY2025: EBITDA was derived using depreciation and amortisation from a supporting cash-flow reconciliation."],
      metrics: [{
        key: "operating_cash_flow_to_ebitda",
        label: "Operating cash flow / EBITDA",
        kind: "multiple",
        values: { FY2025: 1 },
        statuses: { FY2025: "available" },
        currencies: { FY2025: "NZD" },
      }],
    };
    body.income_statement = { ready: true, warnings: [], issues: [], periods: [] };
    body.balance_sheet = { ready: true, warnings: [], issues: [], periods: [] };
    body.cash_flow = { ready: true, warnings: [], issues: [], periods: [] };
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Supporting D&A Source Links E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible({ timeout: 15_000 });

  const model = page.getByLabel("Financial analysis model");
  const metricRow = model.getByRole("row", { name: /Operating cash flow \/ EBITDA/ });
  const sourcesToggle = metricRow.locator("summary");
  await expect(sourcesToggle).toHaveText("Show source inputs (5)");
  await sourcesToggle.click();
  const sources = metricRow.getByRole("link");
  await expect(sources).toHaveCount(5);
  await expect(sources.nth(0)).toContainText("Net cash from operating activities");
  await expect(sources.nth(1)).toContainText("Profit before tax");
  await expect(sources.nth(2)).toContainText("Interest expense");
  await expect(sources.nth(3)).toContainText("Depreciation and amortisation");
  await expect(sources.nth(3)).toHaveAttribute(
    "href", `/api/backend/wizard/document/${uploadedDocumentId}/source#page=3`,
  );
  await expect(sources.nth(4)).toContainText("Interest income");
});

test("valuation review explains combined working-capital captions from a real PDF", async ({ page }) => {
  test.skip(process.env.ACCOUNTIQ_E2E_REAL_INGESTION !== "true", "Uses isolated local PDF ingestion.");
  test.setTimeout(180_000);
  await page.setViewportSize({ width: 390, height: 844 });
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("SYNTHETIC SAMPLE - Fictional Workshop Ltd");
  await page.setInputFiles(
    "input[type='file']",
    path.resolve(process.cwd(), "../tests/fixtures/synthetic-wc-combined-caption.pdf"),
  );
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("button", { name: /valuation advisory/i })).toBeVisible({ timeout: 90_000 });
  await page.getByRole("button", { name: /valuation advisory/i }).click();
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByText(/does not establish a complete operating working-capital figure/i).first()).toBeVisible();
  await expect(page.getByText(/a supported forecast ratio is required in the valuation review/i).first()).toBeVisible();
  await expectNoHorizontalOverflow(page);
});

test("statement uploader keeps distinct files with identical metadata", async ({ page }) => {
  await register(page, regularEmail());
  const input = page.locator("input[type='file']");
  for (const content of ["%PDF-1.4 A", "%PDF-1.4 B"]) {
    await input.evaluate((element, text) => {
      const transfer = new DataTransfer();
      transfer.items.add(new File([text], "accounts.pdf", { type: "application/pdf", lastModified: 1000 }));
      (element as HTMLInputElement).files = transfer.files;
      element.dispatchEvent(new Event("change", { bubbles: true }));
    }, content);
  }
  const selection = page.locator(".selected-financial-files");
  await expect(selection).toContainText("2 financial statements selected");
  await expect(selection.getByRole("status")).toContainText("Some files share a name");
  await selection.getByRole("button", { name: "Remove file 1: accounts.pdf" }).click();
  await expect(selection).toContainText("1 financial statement selected");
  await expect(selection.getByRole("button", { name: "Remove file 1: accounts.pdf" })).toBeVisible();
});

test("statement uploader explains a file whose contents do not match its extension", async ({ page }) => {
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Fictional Format Test Ltd");
  await page.locator("input[type='file']").setInputFiles({
    name: "disguised.pdf", mimeType: "application/pdf", buffer: Buffer.from("fictional non-PDF content"),
  });
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("alert").filter({ hasText: "disguised.pdf" })).toContainText("The file contents do not match a PDF");
  await expect(page.locator(".selected-financial-files")).toContainText("disguised.pdf");
});

test("statement uploader rejects empty files without losing selected statements", async ({ page }) => {
  await register(page, regularEmail());
  const input = page.locator("input[type='file']");
  await input.setInputFiles({ name: "accounts.pdf", mimeType: "application/pdf", buffer: Buffer.from("%PDF-1.4 fictional") });
  await input.setInputFiles({ name: "empty.pdf", mimeType: "application/pdf", buffer: Buffer.alloc(0) });
  await expect(page.locator(".alert-error")).toContainText("empty.pdf is empty");
  await expect(page.locator(".selected-financial-files")).toContainText("accounts.pdf");
  await expect(page.locator(".selected-financial-files")).not.toContainText("empty.pdf");
});

test("statement uploader retains valid files from a mixed selection", async ({ page }) => {
  await register(page, regularEmail());
  await page.locator("input[type='file']").setInputFiles([
    { name: "income.pdf", mimeType: "application/pdf", buffer: Buffer.from("%PDF-1.4 fictional income") },
    { name: "empty.pdf", mimeType: "application/pdf", buffer: Buffer.alloc(0) },
    { name: "balance.xlsx", mimeType: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", buffer: Buffer.from("fictional workbook") },
  ]);
  await expect(page.locator(".alert-error")).toContainText("empty.pdf was not added");
  const selection = page.locator(".selected-financial-files");
  await expect(selection).toContainText("2 financial statements selected");
  await expect(selection).toContainText("income.pdf");
  await expect(selection).toContainText("balance.xlsx");
  await expect(selection).not.toContainText("empty.pdf");
});

test("wizard moves keyboard focus to each new step heading", async ({ page }) => {
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Keyboard Review Limited");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: "Choose your report" })).toBeFocused({ timeout: 30_000 });
  await page.getByRole("button", { name: /valuation advisory/i }).click();
  await page.getByRole("button", { name: /^continue/i }).click();
  await expect(page.getByRole("heading", { name: "Tell us about the business" })).toBeFocused();
});

test("statement uploader explains and blocks files above the per-file limit", async ({ page }) => {
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Large Statement E2E Ltd");
  await page.locator("input[type='file']").setInputFiles({
    name: "oversized.pdf",
    mimeType: "application/pdf",
    buffer: Buffer.alloc(25 * 1024 * 1024 + 1, 0x25),
  });

  await expect(page.locator(".alert-error")).toContainText("Each financial statement must be 25 MB or smaller.");
  await expect(page.locator(".selected-financial-files")).toHaveCount(0);
});

test("source review can recover from a temporary loading failure", async ({ page }) => {
  let failReview = true;
  await page.route("**/api/backend/wizard/document/*/line-items", async (route) => {
    if (failReview) return route.fulfill({ status: 503, json: { detail: "Temporary failure" } });
    return route.continue();
  });
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Source Retry Test Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  const review = page.getByText("Review extracted figures, currency and scale", { exact: true }).locator("..");
  await expect(review.getByRole("alert")).toContainText("Source lines could not be loaded");
  failReview = false;
  await review.getByRole("button", { name: "Retry source review" }).click();
  await expect(review.getByRole("link", { name: "Open original statement" })).toBeVisible();
  await expect(review.getByRole("alert").filter({ hasText: "Source lines could not be loaded" })).toHaveCount(0);
});

test("financial source register downloads selected figures safely for spreadsheet review", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    if (body.rows?.length) {
      body.rows[0].raw_label = '=HYPERLINK("https://example.invalid")';
      body.rows[0].source_filename = "+untrusted.pdf";
      body.rows[0].source_page = 3;
    }
    await route.fulfill({ response, body: JSON.stringify(body) });
  });
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Source Register Test Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download source register (CSV)" }).click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toBe("accountiq-financial-source-register.csv");
  const csv = fs.readFileSync((await download.path())!, "utf8");
  expect(csv).toContain('"Value in whole currency units"');
  expect(csv).toContain(`"'=HYPERLINK(""https://example.invalid"")"`);
  expect(csv).toContain(`"'+untrusted.pdf",3`);
});

test("source-line review explains cash-flow subtotals and offers statement categories", async ({ page }) => {
  await page.route("**/api/backend/wizard/document/*/line-items", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.currency = "USD";
    body.unit = "thousands";
    body.review_available = true;
    body.line_items = [{
      line_index: 0,
      statement: "bs",
      section: "current_liabilities",
      raw_label: "Loan payable",
      source_page: 2,
      values: { "2025": 250 },
      canonical_key: null,
      mapping_status: "unmapped",
      review_note: null,
    }, {
      line_index: 1,
      statement: "cf",
      section: "",
      raw_label: "Cash generated from operations",
      source_page: 3,
      values: { "2025": 420 },
      canonical_key: null,
      mapping_status: "unmapped",
      review_note: "This is often an intermediate subtotal before interest and tax paid. Keep it as a supporting line unless the source confirms it is the final net cash from operating activities.",
    }];
    body.categories = {
      bs: [{ key: "debt_maturity_unspecified", label: "Debt component (maturity not stated)" }],
      cf: [{ key: "operating_cashflow", label: "Cash flows from operating activities" }],
    };
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Unit Review E2E Ltd");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible();

  await expect(page.getByRole("columnheader", { name: "Amounts (USD, thousands)" })).toBeVisible();
  await expect(page.getByText(/amounts are shown in the currency and unit AccountIQ interpreted for this file: USD, thousands/i)).toBeVisible();
  await expect(page.getByText(/intermediate subtotal before interest and tax paid/i)).toBeVisible();
  await expect(page.getByRole("combobox", { name: /Category for Cash generated from operations/i }))
    .toHaveValue("");
  await expect(page.getByRole("option", { name: "Cash flows from operating activities" })).toBeAttached();
});

test("cash-flow category conflict reveals hidden source lines and supports a complete retry", async ({ page }) => {
  let mappingAttempts = 0;
  let retryPayload: unknown;
  await page.route("**/api/backend/wizard/document/*/line-items", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.currency = "NZD";
    body.unit = "whole";
    body.review_available = true;
    body.line_items = [{
      line_index: 0,
      statement: "cf",
      section: "",
      raw_label: "Cash generated from operations",
      source_page: 3,
      values: { "2025": 200000 },
      canonical_key: "operating_cashflow",
      mapping_status: "suggested",
      review_note: "This may be an intermediate subtotal.",
    }, {
      line_index: 1,
      statement: "cf",
      section: "",
      raw_label: "Net cash after interest and tax",
      source_page: 3,
      values: { "2025": 130000 },
      canonical_key: null,
      mapping_status: "unmapped",
      review_note: null,
    }];
    body.categories = {
      cf: [{ key: "operating_cashflow", label: "Cash flows from operating activities" }],
    };
    await route.fulfill({ response, body: JSON.stringify(body) });
  });
  await page.route("**/api/backend/wizard/document/*/mappings", async (route) => {
    if (route.request().method() !== "POST") return route.continue();
    mappingAttempts += 1;
    if (mappingAttempts === 1) {
      await route.fulfill({
        status: 409,
        contentType: "application/json",
        body: JSON.stringify({
          detail: "Another provider-extracted source line contributes to this category, but the source-text reader cannot reproduce it. Show and classify all source lines in this category before confirming, so a partial value does not replace the reported figure.",
        }),
      });
      return;
    }
    retryPayload = route.request().postDataJSON();
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ document_id: 1 }) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Provider Cash Flow Review E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible();

  const review = page.getByText("Review extracted figures, currency and scale", { exact: true }).locator("..");
  await expect(review.getByLabel(/Category for Net cash after interest and tax/i)).toBeVisible();
  await expect(review.getByLabel(/Category for Cash generated from operations/i)).toHaveCount(0);
  await review.getByLabel(/Category for Net cash after interest and tax/i).selectOption("operating_cashflow");
  await review.getByRole("button", { name: "Confirm classifications for this statement" }).click();

  await expect(review.getByRole("status")).toContainText("Show and classify all source lines in this category");
  await expect(review.getByLabel("Show already classified lines too")).toBeChecked();
  const subtotalCategory = review.getByLabel(/Category for Cash generated from operations/i);
  await expect(subtotalCategory).toBeVisible();
  await subtotalCategory.selectOption("ignore");
  await review.getByLabel(/Category for Net cash after interest and tax/i).selectOption("operating_cashflow");
  await review.getByRole("button", { name: "Confirm classifications for this statement" }).click();

  await expect(review.getByRole("status")).toContainText("Classifications saved.");
  expect(mappingAttempts).toBe(2);
  expect(retryPayload).toEqual({
    mappings: [
      { line_index: 0, canonical_key: "ignore" },
      { line_index: 1, canonical_key: "operating_cashflow" },
    ],
  });
});

test("conflicting extracted lines in one file are withheld and require source review", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    const documentId = body.document_ids[0];
    body.status = "needs_review";
    body.conflicts = [];
    body.unresolved_conflict_ids = [];
    body.invalid_override_ids = [];
    body.unresolved_source_line_conflicts = [{
      id: `source-lines:pnl:ebitda:FY2025:${documentId}`,
      document_id: documentId,
      filename: "sample.pdf",
      statement: "pnl",
      row_key: "ebitda",
      row_label: "EBITDA",
      period: "FY2025",
      source_lines: [
        { raw_label: "EBITDA", value: 100_000, currency: "NZD", confidence: 0.98, source_page: 2 },
        { raw_label: "Adjusted EBITDA", value: 85_000, currency: "NZD", confidence: 0.82, source_page: 4 },
      ],
    }];
    body.rows = (body.rows ?? []).filter((row: { row_key: string }) => row.row_key !== "ebitda");
    if (body.financial_analysis_model) {
      body.financial_analysis_model.metrics = body.financial_analysis_model.metrics.filter(
        (metric: { key: string }) => !metric.key.includes("ebitda"),
      );
    }
    await route.fulfill({ response, body: JSON.stringify(body) });
  });
  await page.route("**/api/backend/wizard/document/*/line-items", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.review_available = true;
    body.line_items = [
      { line_index: 0, statement: "pnl", section: "earnings", raw_label: "EBITDA", source_page: 2, values: { FY2025: 100_000 }, canonical_key: "ebitda", mapping_status: "confirmed" },
      { line_index: 1, statement: "pnl", section: "earnings", raw_label: "Adjusted EBITDA", source_page: 4, values: { FY2025: 85_000 }, canonical_key: "ebitda", mapping_status: "confirmed" },
    ];
    body.categories = { pnl: [{ key: "ebitda", label: "EBITDA" }] };
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Duplicate Source Line E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  await expect(page.getByRole("heading", { name: "Check the extracted source lines" })).toBeVisible({ timeout: 15_000 });
  await expect(page.getByRole("alert").filter({ hasText: "Conflicting figures are not included in the analysis" })).toContainText("EBITDA $100,000 (page 2)");
  await expect(page.getByRole("alert").filter({ hasText: "Conflicting figures are not included in the analysis" })).toContainText("Adjusted EBITDA $85,000 (page 4)");
  await expect(page.getByRole("alert").filter({ hasText: "Conflicting figures are not included in the analysis" })).toContainText("normalized for comparison");
  await expect(page.getByText("Conflicting extracted value · check this line against the original")).toHaveCount(2);
  await expect(page.getByRole("button", { name: /continue with selected figures/i })).toBeDisabled();
});

test("source-line review keeps unidentified currency and unit visible", async ({ page }) => {
  await page.route("**/api/backend/wizard/document/*/line-items", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.currency = null;
    body.unit = null;
    body.unit_source = "unidentified";
    body.unit_confirmation_allowed = true;
    body.review_available = true;
    body.line_items = [{
      line_index: 0,
      statement: "bs",
      section: "current_liabilities",
      raw_label: "Loan payable",
      source_page: 2,
      values: { "2025": 250 },
      canonical_key: null,
      mapping_status: "unmapped",
    }];
    body.categories = { bs: [{ key: "debt_maturity_unspecified", label: "Debt component (maturity not stated)" }] };
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Unknown Basis E2E Ltd");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible();

  await expect(page.getByRole("columnheader", { name: "Amounts (currency not identified, unit not identified)" })).toBeVisible();
  await expect(page.locator(".extraction-review p.field-hint")).toContainText("currency not identified, unit not identified");
  await expect(page.getByLabel("Scale shown on the statement")).toBeVisible();
  await expect(page.getByRole("button", { name: "I checked this statement; confirm its scale" })).toBeDisabled();
});

test("owner confirms a statement entity mismatch before report readiness is shown", async ({ page }) => {
  let confirmed = false;
  let confirmationPayload: Record<string, unknown> | null = null;
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.document_identity_review = [{
      document_id: body.document_ids[0],
      filename: "accounts.pdf",
      business_name: "Harbour Panel Repairs Limited",
      detected_entity_name: "Fictional Workshop Limited",
      source_page: 45,
      status: confirmed ? "confirmed" : "needs_confirmation",
      relationship: confirmed ? "same_business_other_name" : null,
    }];
    await route.fulfill({ response, body: JSON.stringify(body) });
  });
  await page.route("**/api/backend/wizard/document/*/identity-confirmation", async (route) => {
    confirmationPayload = route.request().postDataJSON();
    confirmed = true;
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ status: "confirmed" }),
    });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Harbour Panel Repairs Limited");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible();

  const identityAlert = page.getByRole("alert").filter({ hasText: "Fictional Workshop Limited" });
  await expect(identityAlert).toContainText("Harbour Panel Repairs Limited");
  await expect(identityAlert.getByRole("link", { name: /page 45 of accounts\.pdf/i })).toHaveAttribute(
    "href", /\/api\/backend\/wizard\/document\/\d+\/source#page=45$/,
  );
  await expect(identityAlert.getByLabel(/I reviewed the linked source page/i)).toBeVisible();
  await expect(page.getByRole("button", { name: /valuation advisory/i })).toHaveCount(0);
  await expect(page.getByRole("button", { name: /continue/i })).toBeDisabled();

  await identityAlert.getByLabel(/verified these are accounts for the same business/i).check();
  await identityAlert.getByRole("button", { name: /confirm same-business name difference/i }).click();

  await expect(page.getByRole("button", { name: /valuation advisory/i })).toBeEnabled();
  await expect(page.getByRole("button", { name: /continue/i })).toBeEnabled();
  expect(confirmationPayload).toMatchObject({
    source_entity_name: "Fictional Workshop Limited",
    relationship: "same_business_other_name",
  });
});

test("owner can confirm statement scale after checking the original page", async ({ page }) => {
  let confirmedUnit: string | null = null;
  await page.route("**/api/backend/wizard/document/*/line-items", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.currency = "NZD";
    body.unit = confirmedUnit;
    body.unit_source = confirmedUnit ? "user_confirmed" : "unidentified";
    body.unit_confirmation_allowed = !confirmedUnit;
    body.review_available = true;
    await route.fulfill({ response, body: JSON.stringify(body) });
  });
  await page.route("**/api/backend/wizard/document/*/unit-confirmation", async (route) => {
    confirmedUnit = route.request().postDataJSON().unit;
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ unit: confirmedUnit, unit_source: "user_confirmed" }),
    });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Scale Confirmation E2E Ltd");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible();
  await expect(page.getByText("Reporting scale needs confirmation")).toBeVisible();
  await page.getByLabel("Scale shown on the statement").selectOption("thousands");
  await page.getByRole("button", { name: "I checked this statement; confirm its scale" }).click();
  await expect(page.getByText(/you confirmed this file’s reporting scale/i)).toBeVisible();
  expect(confirmedUnit).toBe("thousands");
});

test("owner can confirm an unidentified source is NZD after opening the original file", async ({ page }) => {
  let confirmed = false;
  await page.route("**/api/backend/wizard/document/*/line-items", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.currency = confirmed ? "NZD" : null;
    body.currency_source = confirmed ? "user_confirmed" : "unidentified";
    body.currency_confirmation_allowed = !confirmed;
    body.unit = "whole";
    body.review_available = true;
    await route.fulfill({ response, body: JSON.stringify(body) });
  });
  await page.route("**/api/backend/wizard/document/*/currency-confirmation", async (route) => {
    confirmed = true;
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ currency: "NZD", currency_source: "user_confirmed" }),
    });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Currency Confirmation E2E Ltd");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible();
  await expect(page.getByText("Reporting currency needs confirmation")).toBeVisible();
  await page.getByRole("button", { name: "I checked this file; confirm it is in NZD" }).click();
  await expect(page.getByText(/you confirmed this file is in NZD after checking the original statement/i)).toBeVisible();
  expect(confirmed).toBe(true);
});

test("financial snapshot does not guess an unidentified model currency from another statement line", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.rows = [
      { document_id: 100, source_filename: "profit-and-loss.pdf", statement: "pnl", row_key: "revenue", period: "FY2025", source_page: 2, value: 120_000, currency: "NZD" },
      { document_id: 101, source_filename: "balance-sheet.pdf", statement: "bs", row_key: "cash_and_bank", period: "FY2025", value: 50_000, currency: null },
    ];
    body.financial_analysis_model = {
      periods: ["FY2025"],
      metrics: [{
        key: "cash",
        label: "Cash and bank",
        kind: "amount",
        values: { FY2025: 50_000 },
        statuses: { FY2025: "available" },
        currencies: { FY2025: null },
      }],
    };
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Unidentified Currency E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  const financialSnapshot = page.getByRole("region", { name: "Your financial picture" });
  await expect(financialSnapshot).toBeVisible();
  const reportedFigures = financialSnapshot.getByRole("table", {
    name: /Figures are shown in whole currency units/,
  });
  await expect(reportedFigures.getByRole("row", { name: /sales \/ revenue/i }).getByRole("link"))
    .toHaveAttribute("href", "/api/backend/wizard/document/100/source#page=2");
  await expect(reportedFigures.getByRole("row", { name: /cash and bank/i }).getByRole("link"))
    .toHaveAttribute("href", "/api/backend/wizard/document/101/source");
  const model = financialSnapshot.getByLabel("Financial analysis model");
  const cashRow = model.getByRole("row", { name: /cash and bank/i });
  await expect(cashRow).toContainText("50,000 (currency not identified)");
  await expect(cashRow).not.toContainText("NZ$");
  await expect(model).toContainText("a reported debt total or both short-term and long-term debt lines");
});

for (const basis of ["dated", "reported_year_comparative"] as const) test(`financial review explains ${basis} year-on-year cash movements`, async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.financial_analysis_model = {
      periods: ["FY2024", "FY2025"],
      period_labels: { FY2024: "As at 31 March 2024", FY2025: "As at 31 March 2025" },
      metrics: [{ key: "cash", label: "Cash and bank", kind: "amount", values: { FY2024: 100, FY2025: 125 },
        statuses: { FY2024: "available", FY2025: "available" }, currencies: { FY2024: "NZD", FY2025: "NZD" } }],
      annual_movements: { status: "available", basis, previous_label: basis === "dated" ? "As at 31 March 2024" : "FY2024", current_label: "As at 31 March 2025",
        rows: [{ key: "cash", label: "Cash and bank", currency: "NZD", previous: 100, current: 125, change: 25, change_pct: 25 }] },
    };
    await route.fulfill({ response, body: JSON.stringify(body) });
  });
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Annual Movement Example Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  const movement = page.getByRole("region", { name: "Year-on-year movements" });
  await expect(movement).toContainText(`${basis === "dated" ? "As at 31 March 2024" : "FY2024"} compared with As at 31 March 2025`);
  if (basis === "reported_year_comparative") await expect(page.getByText(/prior cutoff is unconfirmed/i)).toBeVisible();
  await expect(movement.getByRole("row", { name: /Cash and bank/ })).toContainText("25.00%");
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(movement).toBeVisible();
  await expectNoHorizontalOverflow(page);
});

test("financial analysis explains when a ratio is withheld for different source currencies", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.rows = [
      { document_id: 100, source_filename: "balance-sheet-nzd.pdf", statement: "bs", row_key: "total_current_assets", period: "FY2025", value: 200_000, currency: "NZD" },
      { document_id: 101, source_filename: "balance-sheet-usd.pdf", statement: "bs", row_key: "total_current_liab", period: "FY2025", value: 100_000, currency: "USD" },
    ];
    body.financial_analysis_model = {
      periods: ["FY2025"],
      period_labels: { FY2025: "FY2025" },
      warnings: ["FY2025: Net working capital was not calculated because the source currencies differ (NZD, USD)."],
      metrics: [{
        key: "working_capital",
        label: "Net working capital",
        kind: "amount",
        values: { FY2025: null },
        statuses: { FY2025: "currency_mismatch" },
        currencies: { FY2025: null },
      }],
    };
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Mixed Currency Analysis E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  const model = page.getByRole("region", { name: "Your financial picture" })
    .getByLabel("Financial analysis model");
  const financialPicture = page.getByRole("region", { name: "Your financial picture" });
  await expect(financialPicture).toContainText("Current ratio = total current assets ÷ total current liabilities.");
  await expect(financialPicture).toContainText("Quick ratio = (cash + trade receivables) ÷ total current liabilities; it excludes inventory and other current assets.");
  await expect(model.getByRole("row", { name: /net working capital/i })).toContainText("Currency mismatch");
  await expect(model.getByLabel("Financial analysis warnings"))
    .toContainText("source currencies differ (NZD, USD)");
  await expect(model).toContainText("source amounts cannot be combined");
});

test("financial analysis labels conflicting balance-sheet aliases for source review", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.rows = [
      { document_id: 100, source_filename: "accounts.pdf", statement: "bs", row_key: "cash_and_bank", row_label: "Cash and bank", period: "FY2025", value: 50_000.25, currency: "NZD" },
      { document_id: 100, source_filename: "accounts.pdf", statement: "bs", row_key: "cash", row_label: "Cash", period: "FY2025", value: 75_000.75, currency: "NZD" },
    ];
    body.financial_ratio_table = {
      headers: ["Ratio", "FY2025"],
      rows: [["Current ratio", "Review source lines"]],
    };
    body.financial_analysis_model = {
      periods: ["FY2025"],
      period_labels: { FY2025: "Year ended 31 March 2025" },
      warnings: ["FY2025: cash and bank was withheld because recognized source captions disagree; review the original statement lines."],
      metrics: [{
        key: "cash",
        label: "Cash and bank",
        kind: "amount",
        values: { FY2025: null },
        statuses: { FY2025: "source_conflict" },
        currencies: { FY2025: null },
      }],
    };
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Conflicting Source E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  const snapshot = page.getByRole("region", { name: "Your financial picture" });
  const model = snapshot.getByLabel("Financial analysis model");
  await expect(model.getByRole("row", { name: /cash and bank/i })).toContainText("Review source lines");
  await expect(model).toContainText("check each affected line against its original statement page");
  await expect(model.getByLabel("Financial analysis warnings"))
    .toContainText("recognized source captions disagree");
  const cashRow = model.getByRole("row", { name: /cash and bank/i });
  await cashRow.getByText("Review source inputs (2)").click();
  await expect(cashRow.getByText(/compare these lines with the original statements/i)).toBeVisible();
  await expect(cashRow.getByRole("link", { name: /cash and bank:.*50,000\.25.*NZD/i }))
    .toHaveAttribute("href", "/api/backend/wizard/document/100/source");
  await expect(cashRow.getByRole("link", { name: /cash:.*75,000\.75.*NZD/i })).toBeVisible();
  await expect(model.getByRole("table", { name: /accountiq-calculated ratios/i })
    .getByRole("row", { name: /current ratio/i })).toContainText("Review source lines");
  await expect(model).toContainText("Review source lines” means recognised captions disagree");
});

test("financial review explains a balanced statement with negative credit-balance liabilities", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.rows = [
      { document_id: 100, source_filename: "signed-accounts.pdf", statement: "bs", row_key: "total_assets", period: "FY2025", value: 120, currency: "NZD" },
      { document_id: 100, source_filename: "signed-accounts.pdf", statement: "bs", row_key: "total_liabilities", period: "FY2025", value: -60, currency: "NZD" },
      { document_id: 100, source_filename: "signed-accounts.pdf", statement: "bs", row_key: "shareholders_equity", period: "FY2025", value: 60, currency: "NZD" },
    ];
    body.balance_sheet = {
      ready: true,
      issues: [],
      warnings: [],
      periods: [{
        period: "FY2025",
        period_label: "FY2025",
        checks: [{
          name: "Assets = liabilities + equity",
          status: "balanced",
          difference: 0,
          liability_presentation: "negative_credit_balances",
        }],
      }],
    };
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Signed Liability Presentation E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  const checks = page.getByRole("region", { name: "Your financial picture" })
    .getByRole("table").filter({ hasText: "Assets = liabilities + equity" });
  const identity = checks.getByRole("row", { name: /assets = liabilities \+ equity/i });
  await expect(identity).toContainText("Balances");
  await expect(identity).toContainText("Source liabilities carry a negative sign; the identity check uses their reported magnitude.");
});

test("financial review labels an accepted balance-sheet residual and shows its tolerance", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    const documentId = body.document_ids[0];
    body.rows = [
      { document_id: documentId, source_filename: "accounts.pdf", statement: "bs", row_key: "total_assets", period: "FY2025", value: 850_000, currency: "NZD" },
      { document_id: documentId, source_filename: "accounts.pdf", statement: "bs", row_key: "total_liabilities", period: "FY2025", value: 420_000, currency: "NZD" },
      { document_id: documentId, source_filename: "accounts.pdf", statement: "bs", row_key: "shareholders_equity", period: "FY2025", value: 426_000, currency: "NZD" },
    ];
    body.balance_sheet = {
      ready: false,
      issues: [],
      warnings: ["FY2025: total assets differ from total liabilities plus equity by $4,000; this is within the 0.5% review tolerance of $4,250, but the identity is not exact."],
      periods: [{
        period: "FY2025",
        period_label: "Year ended 31 March 2025",
        checks: [{
          name: "Assets = liabilities + equity",
          status: "within_review_tolerance",
          difference: 4_000,
          tolerance: 4_250,
        }],
      }],
    };
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Balance Tolerance E2E Ltd");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible();

  const snapshot = page.getByRole("region", { name: "Your financial picture" });
  const identity = snapshot.getByRole("row", { name: /assets = liabilities \+ equity/i });
  await expect(identity).toContainText("Within 0.5% review tolerance");
  await expect(identity).toContainText("$4,000");
  await expect(identity).toContainText("$4,250");
  await expect(page.getByText("Some balance-sheet items remain unverified")).toBeVisible();
  await expect(page.getByText(/the identity is not exact/i)).toBeVisible();
});

test("financial scenario flags broad working-capital captions for owner review", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    const pnl = "Year ended 31 March 2025";
    const balanceSheet = "As at 31 March 2025";
    const bsRow = (row_key: string, value: number) => ({
      document_id: 101,
      source_filename: "broad-balances.pdf",
      statement: "bs",
      row_key,
      period: "FY2025",
      period_label: balanceSheet,
      value,
      currency: "NZD",
    });
    body.rows = [
      { document_id: 101, source_filename: "broad-balances.pdf", statement: "pnl", row_key: "revenue", period: "FY2025", period_label: pnl, value: 1_000_000, currency: "NZD" },
      { document_id: 101, source_filename: "broad-balances.pdf", statement: "pnl", row_key: "ebitda", period: "FY2025", period_label: pnl, value: 200_000, currency: "NZD" },
      bsRow("cash_and_bank", 100_000),
      bsRow("total_debt", 300_000),
      bsRow("total_assets", 1_000_000),
      bsRow("total_liabilities", -500_000),
      bsRow("shareholders_equity", 500_000),
      bsRow("fixed_assets_net", 680_000),
      bsRow("trade_and_other_receivables", 170_000),
      bsRow("trade_and_other_payables", -90_000),
    ];
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Broad Balances E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  const model = page.getByLabel("Financial scenario model");
  await model.getByText("Optional: model 3 years of income, cash flow and balance sheet").click();
  await expect(model.getByRole("link", { name: "Financial terms (opens in a new tab)" }))
    .toHaveAttribute("href", "/guide#terms");
  await expect(model).toContainText("Prefilled opening balance-sheet date: As at 31 March 2025");
  await expect(model.getByRole("status").filter({ hasText: "Some same-date opening balance-sheet figures were not prefilled" }))
    .toContainText("Operating working capital, Operating current assets excluding cash, Operating current liabilities");
  await expect(model.getByLabel("Opening operating working capital")).toHaveValue("");
  await expect(model.getByLabel("Opening operating current assets excluding cash")).toHaveValue("");
  await expect(model.getByLabel("Opening operating current liabilities")).toHaveValue("");
  await expect(model).toContainText("If the statement groups balances under broader captions, such as trade and other receivables or payables");
});

test("negative bank balances leave scenario cash and debt for review", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    const common = { document_id: 100, source_filename: "annual-accounts.pdf", period: "FY2025", currency: "NZD" };
    body.rows = [
      ...[["revenue", 1_000_000], ["ebitda", 200_000]].map(([row_key, value]) => ({
        ...common, statement: "pnl", row_key, value, period_label: "Year ended 31 March 2025",
      })),
      ...[["cash_and_bank", -25_000], ["total_debt", 100_000]].map(([row_key, value]) => ({
        ...common, statement: "bs", row_key, value, period_label: "As at 31 March 2025",
      })),
    ];
    await route.fulfill({ response, body: JSON.stringify(body) });
  });
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Overdraft Review Example Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  const model = page.getByLabel("Financial scenario model");
  await model.getByText("Optional: model 3 years of income, cash flow and balance sheet").click();
  await expect(model.getByRole("status").filter({ hasText: "The reported cash balance is negative or conflicting" })).toBeVisible();
  await expect(model.getByLabel("Opening cash and bank")).toHaveValue("");
  await expect(model.getByLabel("Opening interest-bearing debt")).toHaveValue("");
});

test("customer funds are excluded from scenario working-capital prefill", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    const common = { document_id: 100, source_filename: "annual-accounts.pdf", period: "FY2025", currency: "NZD" };
    body.rows = [
      ...[["revenue", 1_000_000], ["ebitda", 200_000]].map(([row_key, value]) => ({
        ...common, statement: "pnl", row_key, value, period_label: "Year ended 31 March 2025",
      })),
      ...[["cash_and_bank", 100_000], ["customer_funds_cash", 500_000], ["customer_funds_liabilities", 500_000],
        ["trade_debtors", 150_000], ["inventory", 50_000], ["other_current_assets", 20_000],
        ["trade_creditors", 80_000], ["other_current_liab", 40_000]].map(([row_key, value]) => ({
        ...common, statement: "bs", row_key, value, period_label: "As at 31 March 2025",
      })),
    ];
    await route.fulfill({ response, body: JSON.stringify(body) });
  });
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Customer Funds Example Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  const model = page.getByLabel("Financial scenario model");
  await model.getByText("Optional: model 3 years of income, cash flow and balance sheet").click();
  await expect(model.getByRole("status").filter({ hasText: "The statements identify customer funds" })).toBeVisible();
  await expect(model.getByLabel("Opening cash and bank")).toHaveValue("100000");
  await expect(model.getByLabel("Opening operating working capital")).toHaveValue("");
  await model.getByLabel("Opening interest-bearing debt").fill("0");
  await model.getByLabel("Opening operating working capital").fill("100000");
  await model.getByLabel("Depreciation and amortisation / revenue (%)").fill("5");
  await model.getByLabel("Annual revenue growth (%)").fill("5");
  await model.getByRole("button", { name: "Copy margin from current base figures" }).click();
  await model.getByLabel("Cash tax rate (%)").fill("28");
  await model.getByLabel("Capital expenditure / revenue (%)").fill("3");
  await model.getByLabel("Operating working capital / revenue (%)").fill("10");
  await model.getByLabel("Annual interest rate (%)").fill("0");
  await model.getByLabel("Annual principal repayment (currency units)").fill("0");
  const request = page.waitForRequest((item) => item.url().endsWith("/wizard/financial-scenario") && item.method() === "POST");
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  expect((await request).postDataJSON().base.customer_funds_present).toBe(true);
  await expect(model.getByLabel("Scenario limitations")).toContainText(/customer-funds movements are not forecast/i);
});

async function mockScenarioFinancialReview(page: Page, revised = () => false) {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    const pnl = "Year ended 31 March 2025";
    const balanceSheet = "As at 31 March 2025";
    body.rows = [
      { document_id: 100, source_filename: "annual-accounts.pdf", source_page: 3, statement: "pnl", row_key: "revenue", period: "FY2025", period_label: pnl, value: 1_000_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", source_page: 3, statement: "pnl", row_key: "ebitda", period: "FY2025", period_label: pnl, value: 200_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "pnl", row_key: "depreciation", period: "FY2025", period_label: pnl, value: -50_001, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "bs", row_key: "cash_and_bank", period: "FY2025", period_label: balanceSheet, value: 100_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "bs", row_key: "total_assets", period: "FY2025", period_label: balanceSheet, value: 1_000_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "bs", row_key: "total_liabilities", period: "FY2025", period_label: balanceSheet, value: -500_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "bs", row_key: "shareholders_equity", period: "FY2025", period_label: balanceSheet, value: 496_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "bs", row_key: "fixed_assets_net", period: "FY2025", period_label: balanceSheet, value: 680_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "bs", row_key: "total_debt", period: "FY2025", period_label: balanceSheet, value: 300_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "bs", row_key: "trade_debtors", period: "FY2025", period_label: balanceSheet, value: 150_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "bs", row_key: "inventory", period: "FY2025", period_label: balanceSheet, value: 50_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "bs", row_key: "other_current_assets", period: "FY2025", period_label: balanceSheet, value: 20_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "bs", row_key: "trade_creditors", period: "FY2025", period_label: balanceSheet, value: -80_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "bs", row_key: "other_current_liab", period: "FY2025", period_label: balanceSheet, value: -40_000, currency: "NZD" },
    ];
    if (revised()) body.rows[0].value = 1_100_000;
    await route.fulfill({ response, body: JSON.stringify(body) });
  });
}

test("cash reserve shows base and downside headroom and saves with the scenario", async ({ page }) => {
  await mockScenarioFinancialReview(page);
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Cash Reserve E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  const model = page.getByLabel("Financial scenario model");
  await model.getByText("Optional: model 3 years of income, cash flow and balance sheet").click();
  await model.getByLabel("Cash tax rate (%)").fill("28");
  await model.getByLabel("Capital expenditure / revenue (%)").fill("3");
  await model.getByLabel("Annual interest rate (%)").fill("10");
  await model.getByLabel(/Annual principal repayment/).fill("30000");
  await model.getByLabel(/Minimum cash to keep on hand/).fill("150000.005");
  await model.getByLabel("Compare a downside sensitivity").check();
  await model.getByLabel("Revenue growth reduction (percentage points)").fill("5");
  await model.getByLabel("EBITDA margin reduction (percentage points)").fill("2");
  await model.getByLabel("Annual interest-rate increase (percentage points)").fill("2");
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  await expect(model.getByRole("region", { name: "Base cash reserve" })).toBeVisible();
  await expect(model.getByRole("region", { name: "Downside cash reserve" })).toBeVisible();
  await expect(model.getByRole("region", { name: "Base cash reserve" })).toContainText("Monthly timing unavailable");
  const stress = model.getByRole("region", { name: "Cash reserve reverse stress test" });
  const stressResponse = page.waitForResponse("**/api/backend/wizard/financial-scenario/reverse-stress");
  await stress.getByRole("button", { name: "Run reverse stress test" }).click();
  const stressResult = await (await stressResponse).json();
  expect(stressResult.frequency).toBe("year_end");
  expect(stressResult.minimum_cash_reserve).toBe(150000.01);
  expect(["breach_found", "baseline_below_reserve", "no_breach_in_range"]).toContain(stressResult.status);
  await expect(stress.getByRole("status")).toContainText("year-end cash balances only");
  if (stressResult.first_breach_year !== null) {
    await expect(stress.getByRole("status")).toContainText(`First reserve breach in year ${stressResult.first_breach_year}`);
  }
  await expect.poll(async () => {
    const response = await page.request.get("/api/backend/wizard/draft", { timeout: 5000 });
    return (await response.json())?.financial_scenario?.calculation_payload?.minimum_cash_reserve;
  }, { timeout: 15000 }).toBe(150000.005);
  await page.reload();
  await expect(model.getByLabel(/Minimum cash to keep on hand/)).toHaveValue("150000.005");
  await expect(model.getByRole("region", { name: "Base cash reserve" })).toBeVisible();
  await expect(model.getByRole("region", { name: "Downside cash reserve" })).toBeVisible();
  await expect(stress.getByRole("status")).toHaveCount(0);
  await model.getByLabel(/Minimum cash to keep on hand/).fill("");
  await expect(model.getByRole("region", { name: "Base cash reserve" })).toHaveCount(0);
  await expect(stress).toHaveCount(0);
});

test("yearly funding starts from recurring amounts and preserves later edits", async ({ page }) => {
  await mockScenarioFinancialReview(page);
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Funding Schedule Example Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  const model = page.getByLabel("Financial scenario model");
  await model.getByText("Optional: model 3 years of income, cash flow and balance sheet").click();
  await model.getByLabel("Cash tax rate (%)").fill("28");
  await model.getByLabel("Capital expenditure / revenue (%)").fill("3");
  await model.getByLabel("Annual interest rate (%)").fill("10");
  await model.getByLabel(/Annual principal repayment/).fill("0");
  await model.getByLabel("Annual new borrowing (currency units)").fill("60000");
  await model.getByLabel("Annual owner capital contributions (currency units)").fill("25000");
  const schedule = model.getByLabel("Enter funding separately for each forecast year");
  await schedule.check();
  for (const year of [1, 2, 3]) {
    await expect(model.getByLabel(`Forecast year ${year} new borrowing (currency units)`)).toHaveValue("60000");
    await expect(model.getByLabel(`Forecast year ${year} owner capital contributions (currency units)`)).toHaveValue("25000");
  }
  const yearTwo = model.getByLabel("Forecast year 2 new borrowing (currency units)");
  await yearTwo.fill("10000");
  await schedule.uncheck();
  await expect(model.getByLabel("Annual new borrowing (currency units)")).toHaveValue("60000");
  await schedule.check();
  await expect(yearTwo).toHaveValue("10000");
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  const results = model.getByLabel("Cash-flow scenario results");
  const row = results.getByRole("table", { name: /Three-year indicative cash-flow projections/ })
    .getByRole("row", { name: "New borrowing received" });
  await expect(row.locator("td")).toHaveText([/\$60,000/, /\$10,000/, /\$60,000/]);
  await expect(page.getByText("Saved to your account. You can return to this application.", { exact: true })).toBeVisible();
  await page.reload();
  await expect(schedule).toBeChecked();
  await expect(yearTwo).toHaveValue("10000");
  await expect(row.locator("td")).toHaveText([/\$60,000/, /\$10,000/, /\$60,000/]);
  // Simulate a draft saved before the funding initialization flag existed.
  await page.route("**/api/backend/wizard/draft*", async (route) => {
    if (route.request().method() !== "GET") return route.continue();
    const response = await route.fetch();
    const body = await response.json();
    if (body?.financial_scenario?.values) delete body.financial_scenario.values.funding_schedule_initialized;
    await route.fulfill({ response, json: body });
  });
  await page.reload();
  await expect(yearTwo).toHaveValue("10000");
  await schedule.uncheck();
  await schedule.check();
  await expect(yearTwo).toHaveValue("10000");
});

test("named scenario checkpoints compare, persist and restore without attaching a report", async ({ page }) => {
  let revised = false;
  await mockScenarioFinancialReview(page, () => revised);
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Scenario Checkpoint Example Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  const model = page.getByLabel("Financial scenario model");
  await model.getByText("Optional: model 3 years of income, cash flow and balance sheet").click();
  await model.getByLabel("Cash tax rate (%)").fill("28");
  await model.getByLabel("Capital expenditure / revenue (%)").fill("3");
  await model.getByLabel("Annual interest rate (%)").fill("10");
  await model.getByLabel(/Annual principal repayment/).fill("30000");
  await model.getByLabel("Annual revenue growth (%)").fill("10");
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  await expect(model.getByLabel("Cash-flow scenario results")).toBeVisible();
  const checkpoints = model.getByRole("region", { name: "Scenario checkpoints" });
  await checkpoints.getByLabel("Checkpoint name").fill("Expansion");
  await checkpoints.getByRole("button", { name: "Save current checkpoint" }).click();
  await model.getByLabel("Annual revenue growth (%)").fill("2");
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  await expect(model.getByLabel("Cash-flow scenario results")).toBeVisible();
  await checkpoints.getByLabel("Checkpoint name").fill("Conservative");
  await checkpoints.getByRole("button", { name: "Save current checkpoint" }).click();
  await expect.poll(async () => {
    const response = await page.request.get("/api/backend/wizard/draft");
    return (await response.json())?.financial_scenario?.checkpoints?.map((item: { name: string }) => item.name);
  }).toEqual(["Expansion", "Conservative"]);
  await page.reload();
  await expect(checkpoints).toBeVisible();
  await checkpoints.getByRole("button", { name: "Compare saved checkpoints" }).click();
  const comparison = checkpoints.getByRole("region", { name: "Saved scenario comparison" });
  await expect(comparison.getByRole("rowheader", { name: "Expansion" })).toHaveCount(3);
  await expect(comparison.getByRole("rowheader", { name: "Conservative" })).toHaveCount(3);
  await checkpoints.getByText("Compare the assumptions behind these results").click();
  const assumptions = checkpoints.getByRole("region", { name: "Checkpoint assumptions" });
  await checkpoints.getByLabel("Assumption forecast year").selectOption("2");
  await expect(assumptions.getByRole("row", { name: "Revenue growth (%)" }).getByRole("cell"))
    .toHaveText(["10%", "2%"]);
  await expect(assumptions.getByRole("row", { name: "Cash tax rate (%)" }).getByRole("cell"))
    .toHaveText(["28%", "28%"]);
  const [download] = await Promise.all([
    page.waitForEvent("download"), checkpoints.getByRole("button", { name: "Download comparison CSV" }).click(),
  ]);
  expect(download.suggestedFilename()).toBe("accountiq-scenario-comparison.csv");
  const csv = await fs.promises.readFile((await download.path())!, "utf8");
  expect(csv).toContain('"Revenue growth (%)"');
  expect(csv).toContain('"Expansion",2,"NZD"');
  expect(csv).toContain('"Conservative",3,"NZD"');
  await page.addScriptTag({ content: axe.source });
  const violations = await page.evaluate(async () => {
    const auditor = (window as unknown as { axe: typeof axe }).axe;
    const result = await auditor.run('[aria-label="Scenario checkpoints"]', {
      runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"] },
    });
    return result.violations.map(({ id }) => id);
  });
  expect(violations).toEqual([]);
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(comparison).toHaveAttribute("tabindex", "0");
  await expectNoHorizontalOverflow(page);
  await page.setViewportSize({ width: 1280, height: 720 });
  const expansion = checkpoints.getByRole("listitem").filter({ hasText: "Expansion" });
  await expansion.getByRole("button", { name: "Restore checkpoint" }).click();
  await expect(checkpoints.getByRole("status")).toContainText("replaces the current inputs");
  await expansion.getByRole("button", { name: "Confirm restore" }).click();
  await expect(model.getByLabel("Annual revenue growth (%)")).toHaveValue("10");
  await expect(model.getByLabel("Include this recalculated scenario as an appendix in the selected report")).not.toBeChecked();
  await checkpoints.getByRole("button", { name: "Remove checkpoint Conservative" }).click();
  await expect(checkpoints.getByRole("button", { name: "Compare saved checkpoints" })).toHaveCount(0);
  await expect.poll(async () => {
    const response = await page.request.get("/api/backend/wizard/draft");
    return (await response.json())?.financial_scenario?.checkpoints?.length;
  }).toBe(1);
  revised = true;
  await page.reload();
  await expect(checkpoints.getByText("Different statement basis · restore unavailable")).toBeVisible();
  await expect(checkpoints.getByRole("button", { name: "Restore checkpoint" })).toHaveCount(0);
});

test("financial review runs an editable cash-flow and selected balance-sheet scenario", async ({ page }, testInfo) => {
  test.setTimeout(180_000);
  const legacyScenarioBasisSignature = JSON.stringify({
    revenue: 1_000_000,
    ebitda: 200_000,
    cash: 100_000,
    debt: 300_000,
    operatingWorkingCapital: 100_000,
    depreciationPct: 5.0001,
    currency: "NZD",
    pnlPeriod: "Year ended 31 March 2025",
    balanceSheetPeriod: "As at 31 March 2025",
    debtMaturityUnspecified: true,
    pnlSource: "annual-accounts.pdf",
    balanceSheetSource: "annual-accounts.pdf",
  });
  await mockScenarioFinancialReview(page);

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Scenario Model E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  const model = page.getByLabel("Financial scenario model");
  await expect(model).toBeVisible();
  await expect(model.getByLabel("Base annual revenue")).toBeHidden();
  await model.getByText("Optional: model 3 years of income, cash flow and balance sheet").click();
  await expect(model.getByLabel("Base annual revenue")).toHaveValue("1000000");
  await expect(model.getByLabel("Base annual EBITDA")).toHaveValue("200000");
  const revenueSource = model.getByLabel("Base annual revenue").locator("../..").locator(".scenario-field-source");
  await expect(revenueSource).toContainText("Matches source prefill");
  await revenueSource.getByText("View source line").click();
  await expect(revenueSource.getByRole("link", { name: /revenue/i })).toHaveAttribute("href", "/api/backend/wizard/document/100/source#page=3");
  await model.getByLabel("Base annual revenue").fill("1100000");
  await expect(revenueSource).toContainText("Differs from source prefill");
  await model.getByLabel("Base annual revenue").fill("1000000");
  await expect(revenueSource).toContainText("Matches source prefill");
  const workingCapitalSource = model.getByLabel("Opening operating working capital").locator("../..").locator(".scenario-field-source");
  await workingCapitalSource.getByText("View source lines (5)").click();
  await expect(workingCapitalSource.getByRole("link")).toHaveCount(5);
  await expect(model.getByLabel("Opening cash and bank")).toHaveValue("100000");
  await expect(model.getByLabel("Opening interest-bearing debt")).toHaveValue("300000");
  await expect(model.getByLabel("Opening operating working capital")).toHaveValue("100000");
  await expect(model.getByLabel("Opening total assets")).toHaveValue("1000000");
  await expect(model.getByLabel("Opening total liabilities")).toHaveValue("500000");
  await expect(model.getByLabel("Opening shareholders' equity / net assets")).toHaveValue("496000");
  await expect(model.getByLabel("Opening net fixed assets")).toHaveValue("680000");
  await expect(model.getByLabel("Opening operating current assets excluding cash")).toHaveValue("220000");
  await expect(model.getByLabel("Opening operating current liabilities")).toHaveValue("120000");
  const openingChecks = model.getByRole("region", { name: "Opening balance input checks" });
  await expect(openingChecks).toContainText("within the model review tolerance");
  await model.getByLabel("Opening shareholders' equity / net assets").fill("490000");
  await expect(openingChecks).toContainText("Assets do not match liabilities plus equity");
  await model.getByLabel("Opening shareholders' equity / net assets").fill("496000");
  await model.getByLabel("Opening net fixed assets").fill("680001");
  await expect(openingChecks).toContainText("without overlap");
  await model.getByLabel("Opening net fixed assets").fill("680000");
  await model.getByLabel("Opening operating current assets excluding cash").fill("210000");
  await expect(openingChecks).toContainText("do not match opening operating working capital");
  await model.getByLabel("Opening operating current assets excluding cash").fill("");
  await expect(openingChecks).toContainText("Complete the opening totals");
  await model.getByLabel("Opening operating current assets excluding cash").fill("220000");
  await expect(model).toContainText("Use receivables + inventory + other operating current assets, less trade creditors and other operating current liabilities.");
  await expect(model).toContainText("Exclude cash and interest-bearing debt");
  await model.getByLabel("Base annual revenue").fill("2000000");
  await model.getByLabel("Base annual EBITDA").fill("250000");
  await model.getByRole("button", { name: "Copy margin from current base figures" }).click();
  await expect(model.getByLabel("EBITDA margin (%)")).toHaveValue("12.5");
  await model.getByLabel("Base annual revenue").fill("1000000");
  await model.getByLabel("Base annual EBITDA").fill("200000");
  await model.getByRole("button", { name: "Copy margin from current base figures" }).click();
  await expect(model.getByLabel("EBITDA margin (%)")).toHaveValue("20");
  await expect(model).toContainText("Source currency: NZD");
  await expect(model.getByLabel(/currency code/i)).toHaveCount(0);
  await expect(model).toContainText("balance-sheet line reports debt without a current/non-current split");
  const depreciation = model.getByLabel("Depreciation and amortisation / revenue (%)");
  await expect(depreciation).toHaveValue("5.0001");
  expect(await depreciation.evaluate((input: HTMLInputElement) => input.checkValidity())).toBe(true);
  await depreciation.fill("5");
  await expect(model.getByLabel("Operating working capital / revenue (%)")).toHaveValue("10");
  await expect(model.getByLabel("Operating current assets / revenue (%)")).toHaveValue("22");
  await expect(model.getByLabel("Operating current liabilities / revenue (%)")).toHaveValue("12");
  await model.getByLabel("Annual revenue growth (%)").fill("10");
  await model.getByLabel("Cash tax rate (%)").fill("28");
  await model.getByLabel("Capital expenditure / revenue (%)").fill("3");
  await model.getByLabel("Annual interest rate (%)").fill("10");
  await model.getByLabel("Annual principal repayment (currency units)").fill("30000");
  const yearlyDepreciation = model.getByLabel("Enter depreciation and amortisation separately for each year");
  await yearlyDepreciation.check();
  for (const [year, rate] of [[1, 2], [2, 4], [3, 6]]) {
    await model.getByLabel(`Forecast year ${year} depreciation and amortisation / revenue (%)`).fill(String(rate));
  }
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  const depreciationRow = model.getByLabel("Cash-flow scenario results").getByRole("row")
    .filter({ has: page.getByRole("rowheader", { name: "Depreciation and amortisation", exact: true }) });
  await expect(depreciationRow.locator("td").first()).toContainText("$22,000");
  await yearlyDepreciation.uncheck();
  await expect(model.getByLabel("Depreciation and amortisation / revenue (%)")).toHaveValue("5");
  const yearlyRates = model.getByLabel("Enter tax and interest rates separately for each year");
  await yearlyRates.check();
  for (const [year, tax, interest] of [[1, 20, 5], [2, 25, 10], [3, 28, 15]]) {
    await model.getByLabel(`Forecast year ${year} cash tax rate (%)`).fill(String(tax));
    await model.getByLabel(`Forecast year ${year} interest rate (%)`).fill(String(interest));
  }
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  const yearlyInterest = model.getByLabel("Cash-flow scenario results").getByRole("row")
    .filter({ has: page.getByRole("rowheader", { name: "Interest expense", exact: true }) });
  await expect(yearlyInterest.locator("td").first()).toContainText("$14,250");
  await yearlyRates.uncheck();
  await expect(model.getByLabel("Annual interest rate (%)")).toHaveValue("10");
  await model.getByLabel("Compare a downside sensitivity").check();
  await model.getByLabel(/Minimum cash to keep on hand/).fill("150000");
  await model.getByLabel("Revenue growth reduction (percentage points)").fill("5");
  await model.getByLabel("EBITDA margin reduction (percentage points)").fill("2");
  await model.getByLabel("Annual interest-rate increase (percentage points)").fill("2");
  let releaseCalculation!: () => void;
  let calculationStarted!: () => void;
  const release = new Promise<void>((resolve) => { releaseCalculation = resolve; });
  const started = new Promise<void>((resolve) => { calculationStarted = resolve; });
  await page.route("**/api/backend/wizard/financial-scenario", async (route) => {
    const response = await route.fetch();
    calculationStarted();
    await release;
    await route.fulfill({ response });
  }, { times: 1 });
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  await started;
  await model.getByLabel("Annual revenue growth (%)").fill("12");
  await expect(model.getByRole("status").filter({ hasText: "Inputs changed while the scenario was calculating" })).toBeVisible();
  const results = model.getByLabel("Cash-flow scenario results");
  await expect(results).toHaveCount(0);
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  const revenue = results.getByRole("row").filter({ has: page.getByRole("rowheader", { name: "Revenue", exact: true }) });
  await expect(revenue.locator("td").first()).toContainText("$1,120,000");
  const currentAppendix = model.getByLabel("Include this recalculated scenario as an appendix in the selected report");
  await currentAppendix.check();
  const oldResponse = page.waitForResponse("**/api/backend/wizard/financial-scenario");
  releaseCalculation();
  await oldResponse;
  await page.evaluate(() => new Promise<void>((resolve) => requestAnimationFrame(() => requestAnimationFrame(() => resolve()))));
  await expect(revenue.locator("td").first()).toContainText("$1,120,000");
  await expect(currentAppendix).toBeChecked();
  await model.getByLabel("Annual revenue growth (%)").fill("10");
  await expect(results).toHaveCount(0);
  await expect(model.getByRole("button", { name: "Download editable Excel model" })).toHaveCount(0);
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  await expect(results).toBeVisible();
  await expect(results.getByRole("region", { name: "Base cash reserve" })).toBeVisible();
  await expect(results.getByRole("region", { name: "Downside cash reserve" })).toBeVisible();
  await results.getByText("Explore monthly cash timing", { exact: true }).click();
  const timing = results.getByRole("table", { name: "Illustrative monthly cash movements" });
  const overview = results.getByRole("region", { name: "Three-year funding overview" });
  await expect(overview.getByRole("row", { name: /Base case/ })).toBeVisible();
  await expect(overview.getByRole("row", { name: /Downside sensitivity/ })).toBeVisible();
  await expect(results.getByText("Cash needed to avoid a month-end shortfall")).toBeVisible();
  await expect(timing.getByRole("row")).toHaveCount(13);
  await expect(timing.getByRole("rowheader", { name: "Month 1 · April 2025" })).toBeVisible();
  await results.getByText("Edit monthly allocations", { exact: true }).click();
  await results.getByLabel("Month 1 investing allocation (%)").fill("100");
  await expect(overview.getByRole("row", { name: /Base case/ })).toContainText("Check allocations and annual cash");
  await expect(results.getByRole("status").filter({ hasText: "Each activity’s monthly percentages must total 100%" })).toBeVisible();
  await results.getByRole("button", { name: "Reset allocations" }).click();
  await expect(overview.getByRole("row", { name: /Base case/ })).not.toContainText("Unavailable");
  await expect(timing).toBeVisible();
  await results.getByLabel("Forecast year").selectOption({ index: 1 });
  await expect(timing.getByRole("rowheader", { name: "Month 1 · April 2026" })).toBeVisible();
  await expect(results.getByLabel("Month 1 investing allocation (%)")).toHaveValue("8.33");
  await expect(timing).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  const timingRegion = results.getByRole("region", { name: "Monthly cash timing results" });
  await expect(timingRegion).toBeVisible();
  const timingBounds = await timingRegion.boundingBox();
  expect(timingBounds).not.toBeNull();
  expect(timingBounds!.x + timingBounds!.width).toBeLessThanOrEqual(391);
  await timingRegion.focus();
  await expect(timingRegion).toBeFocused();
  await page.setViewportSize({ width: 1280, height: 720 });
  const balanceSheetResults = results.getByRole("table", { name: /Indicative selected balances/ });
  await expect(balanceSheetResults.getByRole("row", { name: "Other assets held constant" })).toContainText("$0");
  await expect(balanceSheetResults.getByRole("row", { name: "Other liabilities held constant" })).toContainText("$80,000");
  await expect(balanceSheetResults.getByRole("row", { name: /Balance-check status/ }))
    .toContainText("within review tolerance");
  await expect(balanceSheetResults.getByRole("row", { name: /Assets less liabilities and equity/ }))
    .toContainText("$4,000");
  await expect(balanceSheetResults.getByRole("row", { name: /Balance-check tolerance/ }))
    .toContainText("$5,401");
  await expect(results.getByLabel("Scenario limitations"))
    .toContainText("opening balance sheet differs by +4,000.00");
  await model.getByLabel("Opening shareholders' equity / net assets").fill("499999.5");
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  await expect(balanceSheetResults.getByRole("row", { name: /Balance-check status/ })).toContainText("within review tolerance");
  await expect(balanceSheetResults.getByRole("row", { name: /Assets less liabilities and equity/ })).toContainText("$0.5");
  await model.getByLabel("Opening shareholders' equity / net assets").fill("496000");
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  await expect(results).toBeVisible();
  const firstForecastYear = results.getByRole("columnheader", { name: "Year ending 31 March 2026" });
  const thirdForecastYear = results.getByRole("columnheader", { name: "Year ending 31 March 2028" });
  await expect(firstForecastYear).toHaveCount(7);
  await expect(firstForecastYear.first()).toBeVisible();
  await expect(thirdForecastYear).toHaveCount(7);
  await expect(thirdForecastYear.first()).toBeVisible();
  const workingCapitalRow = results.getByRole("row", { name: /closing operating working capital/i });
  await expect(workingCapitalRow.locator("td").nth(0)).toContainText("$110,000");
  await expect(workingCapitalRow.locator("td").nth(1)).toContainText("$121,000");
  const cashDebtTable = results.getByRole("table", { name: /Closing balances carry into the next projected year/ });
  await expect(cashDebtTable.getByRole("row", { name: /closing cash position/i })).toContainText("$180,280");
  await expect(cashDebtTable.getByRole("row", { name: /opening interest-bearing debt/i })).toContainText("$300,000");
  await expect(cashDebtTable.getByRole("row", { name: /closing interest-bearing debt/i })).toContainText("$270,000");
  const indicatorTable = results.getByRole("table", { name: /Indicative coverage and closing debt ratios for the entered case/ });
  await expect(indicatorTable.getByRole("row", { name: "Closing gross debt / EBITDA" })).toContainText("1.23x");
  await expect(indicatorTable.getByRole("row", { name: /closing net debt \/ ebitda/i })).toContainText("0.41x");
  await expect(indicatorTable.getByRole("row", { name: "EBIT / modelled interest" })).toContainText("5.79x");
  await expect(indicatorTable.getByRole("row", { name: "Cash available / modelled debt service" })).toContainText("2.37x");
  await expect(results).toContainText("uses the interest and principal assumptions entered above");
  await expect(results).toContainText("may exclude other facilities, fees, lease payments or lender-specific EBITDA adjustments");
  const comparison = results.getByRole("table", { name: "Base and downside sensitivity comparison" });
  const comparisonCash = comparison.getByRole("row", { name: /closing cash/i });
  await expect(comparisonCash.locator("td").nth(0)).toContainText("$180,280");
  await expect(comparisonCash.locator("td").nth(3)).toContainText("$159,656");
  await expect(comparison.getByRole("row", { name: "Cash available / modelled debt service" }).locator("td").nth(3)).toContainText("1.93x");
  await expect(results).toContainText("revenue growth −5 pp, EBITDA margin −2 pp, and interest rate +2 pp");
  await expect(results.getByRole("heading", { name: "Indicative income statement" })).toBeVisible();
  await expect(results).toContainText("Net operating working capital is current operating assets less current operating liabilities; it is not an extra asset line.");
  await expect(results.getByRole("row", { name: /net operating working capital/i })).toBeVisible();
  await expect(results.getByRole("row", { name: /operating current assets, excluding cash/i })).toContainText("$242,000");
  await expect(results.getByRole("row", { name: /operating current liabilities/i })).toContainText("$132,000");
  await expect(results.getByRole("row", { name: /indicative total assets/i })).toContainText("$1,080,280");
  await expect(results.getByRole("row", { name: /indicative total liabilities/i })).toContainText("$482,000");
  await expect(results.getByRole("row", { name: /net cash from operating activities/i })).toContainText("$171,780");
  await expect(results.getByRole("row", { name: /closing equity/i })).toContainText("$594,280");
  await expect(results.getByRole("row", { name: /assets less liabilities and equity/i })).toContainText("$4,000");
  await expect(results.getByLabel("Scenario alerts")).toContainText("No modelled funding or debt-service shortfall is flagged");
  await expect(results.getByLabel("Scenario limitations")).toContainText("not a complete set of prospective financial statements");
  const reading = results.getByRole("region", { name: "Forecast in plain language" });
  await expect(reading.getByRole("heading", { name: "Base case" })).toBeVisible();
  await expect(reading.getByRole("heading", { name: "Downside sensitivity" })).toBeVisible();
  await expect(reading.getByText("Difference within review tolerance — check the schedules")).toHaveCount(2);
  const cashDifference = reading.getByRole("region", { name: "Cash difference between cases" });
  await expect(cashDifference.getByRole("heading", { name: "Why closing cash differs" })).toBeVisible();
  await cashDifference.getByLabel("Cash comparison period").selectOption({ index: 2 });
  await expect(cashDifference.getByText("Opening cash difference", { exact: true })).toBeVisible();
  await expect(cashDifference.getByText("Closing cash difference", { exact: true })).toBeVisible();
  await reading.getByText("Explain the final period’s cash movement").first().click();
  await expect(reading.getByText("Net cash movement", { exact: true }).first()).toBeVisible();
  const baseReading = reading.locator(".scenario-reading-case").filter({ has: page.getByRole("heading", { name: "Base case" }) });
  await baseReading.getByText("Why profit and operating cash differ").click();
  await expect(baseReading.getByText("Add interest classified in financing")).toBeVisible();
  await expect(baseReading.getByText("Cash effect of working-capital change")).toBeVisible();

  const reportAppendixOption = model.getByLabel("Include this recalculated scenario as an appendix in the selected report");
  await expect(reportAppendixOption).toBeVisible();
  await expect(model.getByText(/For a credit paper, this also adds cash-flow coverage of the modelled debt/)).toBeVisible();
  await page.getByRole("button", { name: /bank credit paper/i }).click();
  await expect(reportAppendixOption).not.toBeChecked();
  await reportAppendixOption.check();
  const reverseStressInReport = model.getByRole("checkbox", { name: /Include cash reserve reverse stress in the report/ });
  await expect(reverseStressInReport).not.toBeChecked();
  await reverseStressInReport.check();
  await expect.poll(async () => {
    const response = await page.request.get("/api/backend/wizard/draft");
    return (await response.json())?.financial_scenario?.include_reverse_stress;
  }).toBe(true);
  await expect(reportAppendixOption).toBeChecked();
  const scope = model.getByRole("group", { name: "Credit paper debt scope" });
  await expect(scope).toBeVisible();
  await scope.getByLabel("Requested facility in this scenario").selectOption("excluded");
  await scope.getByLabel("Existing debt in this scenario").selectOption("partial");
  await scope.getByLabel("Debt scope supporting reference (optional)").fill("Lender schedule 31 March");
  await expect.poll(async () => {
    const response = await page.request.get("/api/backend/wizard/draft");
    return (await response.json())?.financial_scenario?.credit_scope;
  }).toEqual({ requested_facility: "excluded", existing_debt: "partial", reference: "Lender schedule 31 March" });
  await page.getByRole("button", { name: /valuation advisory/i }).click();
  await expect(scope).toHaveCount(0);

  await model.getByLabel("Annual new borrowing (currency units)").fill("60000");
  await model.getByLabel("Annual owner capital contributions (currency units)").fill("25000");
  await expect(reportAppendixOption).toHaveCount(0);
  const appendixWarning = model.getByRole("status").filter({ hasText: "The previous scenario was removed from the report appendix" });
  await expect(appendixWarning).toBeVisible();
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  await expect(reportAppendixOption).not.toBeChecked();
  await expect(appendixWarning).toBeVisible();
  await reportAppendixOption.check();
  await expect(appendixWarning).toHaveCount(0);
  await reportAppendixOption.uncheck();
  await expect(reverseStressInReport).toHaveCount(0);
  await expect(results.getByRole("row", { name: "New borrowing received" }).first()).toContainText("$60,000");
  await expect(results.getByRole("row", { name: "Owner capital contributions received" })).toContainText("$25,000");
  await expect(balanceSheetResults.getByRole("row", { name: "Owner capital contributions" })).toContainText("$25,000");
  await expect(cashDebtTable.getByRole("row", { name: /closing interest-bearing debt/i })).toContainText("$330,000");
  await expect(cashDebtTable.getByRole("row", { name: /closing cash position/i })).toContainText("$263,120");
  await expect(balanceSheetResults.getByRole("row", { name: /closing equity/i })).toContainText("$617,120");
  await model.getByLabel("Annual new borrowing (currency units)").fill("0");
  await model.getByLabel("Annual owner capital contributions (currency units)").fill("0");

  const fundingSchedule = model.getByLabel("Enter funding separately for each forecast year");
  await fundingSchedule.check();
  await expect(model.getByLabel("Annual new borrowing (currency units)")).toHaveCount(0);
  await model.getByLabel("Forecast year 1 new borrowing (currency units)").fill("60000");
  await model.getByLabel("Forecast year 1 owner capital contributions (currency units)").fill("25000");
  await model.getByLabel("Forecast year 3 new borrowing (currency units)").fill("10000");
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  const borrowingRow = results.getByRole("table", { name: /Three-year indicative cash-flow projections/ })
    .getByRole("row", { name: "New borrowing received" });
  await expect(borrowingRow.locator("td").nth(0)).toContainText("$60,000");
  await expect(borrowingRow.locator("td").nth(1)).toContainText("$0");
  await expect(borrowingRow.locator("td").nth(2)).toContainText("$10,000");
  await expect(cashDebtTable.getByRole("row", { name: /closing interest-bearing debt/i }).locator("td").nth(1)).toContainText("$300,000");
  await expect(balanceSheetResults.getByRole("row", { name: "Owner capital contributions" }).locator("td").nth(1)).toContainText("$0");
  const repaymentSchedule = model.getByLabel("Enter repayments and distributions separately for each forecast year");
  await repaymentSchedule.check();
  await expect(model.getByLabel("Annual principal repayment (currency units)")).toHaveCount(0);
  await model.getByLabel("Forecast year 2 principal repayment (currency units)").fill("0");
  await model.getByLabel("Forecast year 3 principal repayment (currency units)").fill("40000");
  await model.getByLabel("Forecast year 3 owner distributions or dividends (currency units)").fill("15000");
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  await expect(cashDebtTable.getByRole("row", { name: /closing interest-bearing debt/i }).locator("td").nth(1)).toContainText("$330,000");
  await expect(balanceSheetResults.getByRole("row", { name: "Owner distributions or dividends" }).locator("td").nth(2)).toContainText("$15,000");
  const operatingSchedule = model.getByLabel("Enter growth, margin and capital expenditure separately for each year");
  await operatingSchedule.check();
  await expect(model.getByLabel("Annual revenue growth (%)")).toHaveCount(0);
  await model.getByLabel("Forecast year 2 revenue growth (%)").fill("-10");
  await model.getByLabel("Forecast year 2 EBITDA margin (%)").fill("15");
  await model.getByLabel("Forecast year 3 capital expenditure / revenue (%)").fill("8");
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  const incomeTable = results.getByRole("table", { name: /Three-year indicative income projections/ });
  await expect(incomeTable.getByRole("row", { name: "Revenue" }).locator("td").nth(1)).toContainText("$990,000");
  await expect(incomeTable.getByRole("row", { name: "EBITDA" }).locator("td").nth(1)).toContainText("$148,500");
  await expect(results.getByRole("row", { name: /^Capital expenditure\b/ }).first().locator("td").nth(2)).toContainText("$87,120");
  const workingCapitalSchedule = model.getByLabel("Forecast working capital from operating assets and liabilities by year");
  await workingCapitalSchedule.check();
  await expect(model.getByLabel("Operating working capital / revenue (%)")).toHaveCount(0);
  await model.getByLabel("Forecast year 1 operating current assets / revenue (%)").fill("25");
  await model.getByLabel("Forecast year 2 operating current assets / revenue (%)").fill("18");
  await model.getByLabel("Forecast year 3 operating current liabilities / revenue (%)").fill("15");
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  await expect(results.getByRole("row", { name: "Closing operating current assets" }).locator("td").nth(0)).toContainText("$275,000");
  await expect(results.getByRole("row", { name: "Closing operating working capital" }).locator("td").nth(0)).toContainText("$143,000");
  await expect(results.getByRole("row", { name: "Closing operating working capital" }).locator("td").nth(1)).toContainText("$59,400");
  await expect(balanceSheetResults.getByRole("row", { name: "Operating current liabilities" }).locator("td").nth(2)).toContainText("$163,350");
  await results.getByText("Explore monthly cash timing", { exact: true }).click();
  await results.getByLabel("Forecast year").selectOption({ index: 1 });
  await results.getByText("Edit monthly allocations", { exact: true }).click();
  await results.getByLabel("Month 1 investing allocation (%)").fill("10");
  await results.getByLabel("Month 2 investing allocation (%)").fill("6.66");
  await results.getByLabel("Allocate financing by component").check();
  await results.getByText("Edit financing component allocations", { exact: true }).click();
  await results.getByLabel("Month 1 Principal allocation (%)").fill("10");
  await expect(results.getByRole("button", { name: "Save monthly timing" })).toBeDisabled();
  await results.getByLabel("Month 2 Principal allocation (%)").fill("6.66");
  await results.getByLabel("Allocate financing by component").uncheck();
  await results.getByLabel("Allocate financing by component").check();
  await expect(results.getByLabel("Month 1 Principal allocation (%)")).toHaveValue("10");
  await expect(results.getByLabel("Month 2 Principal allocation (%)")).toHaveValue("6.66");
  await results.getByRole("button", { name: "Save monthly timing" }).click();
  await expect(results.getByRole("status").filter({ hasText: "Monthly timing saved" })).toBeVisible();
  await expect.poll(async () => {
    const response = await page.request.get("/api/backend/wizard/draft");
    return (await response.json())?.financial_scenario?.calculation_payload?.monthly_cash_timing_schedule?.[1]?.investing?.slice(0, 2);
  }).toEqual([1000, 666]);
  let firstReserveMonth: number | null = null;
  await expect.poll(async () => {
    const response = await page.request.get("/api/backend/wizard/draft");
    const scenario = (await response.json())?.financial_scenario;
    if (!scenario?.calculation_payload?.monthly_cash_timing_schedule) return false;
    firstReserveMonth = scenario.result.cash_reserve.years[0].first_month_below_reserve;
    return true;
  }).toBe(true);
  const reserveRows = results.getByRole("region", { name: "Base cash reserve" }).getByRole("row");
  await expect(reserveRows.nth(1).getByRole("rowheader")).toHaveText("Year ending 31 March 2026");
  await expect(reserveRows.nth(1).getByRole("cell").nth(2)).toContainText(/Month \d+ · [A-Za-z]+ 202[56]/);
  const reserveMonthName = (month: number, year = 1) => new Intl.DateTimeFormat("en-NZ", {
    month: "long", year: "numeric", timeZone: "UTC",
  }).format(new Date(Date.UTC(2025 + year - 1, 3 + month - 1, 1)));
  await expect(reserveRows.nth(1).getByRole("cell").last()).toHaveText(
    firstReserveMonth === null ? "None" : `Month ${firstReserveMonth} · ${reserveMonthName(firstReserveMonth)}`,
  );
  const stress = results.getByRole("region", { name: "Cash reserve reverse stress test" });
  const stressResponse = page.waitForResponse("**/api/backend/wizard/financial-scenario/reverse-stress");
  await stress.getByRole("button", { name: "Run reverse stress test" }).click();
  const stressResult = await (await stressResponse).json();
  await expect(stress.getByRole("status")).toContainText("saved month-end cash balances");
  if (stressResult.lowest_month !== null) {
    await expect(stress.getByRole("status")).toContainText(
      `month ${stressResult.lowest_month} (${reserveMonthName(stressResult.lowest_month, stressResult.lowest_year)})`,
    );
  }
  await expect.poll(async () => {
    const response = await page.request.get("/api/backend/wizard/draft");
    return (await response.json())?.financial_scenario?.calculation_payload?.monthly_financing_timing_schedule?.[1]?.principal_repayment?.slice(0, 2);
  }).toEqual([1000, 666]);
  await reportAppendixOption.check();
  await expect.poll(async () => {
    const response = await page.request.get("/api/backend/wizard/draft");
    const scenario = (await response.json())?.financial_scenario;
    return [scenario?.include_in_report, scenario?.monthly_timing_schedule?.[1]?.investing?.[0],
      scenario?.monthly_financing_enabled];
  }).toEqual([true, 1000, true]);
  await reportAppendixOption.uncheck();
  const [workbook] = await Promise.all([
    page.waitForEvent("download"),
    results.getByRole("button", { name: "Download editable Excel model" }).click(),
  ]);
  expect(workbook.suggestedFilename()).toBe("accountiq-financial-scenario.xlsx");
  const workbookPath = testInfo.outputPath(workbook.suggestedFilename());
  await workbook.saveAs(workbookPath);
  expect((await fs.promises.readFile(workbookPath)).subarray(0, 4).toString("hex")).toBe("504b0304");
  await page.route("**/api/backend/wizard/financial-scenario/workbook", (route) => route.fulfill({
    status: 400, json: { detail: "Please recalculate the scenario before downloading." },
  }));
  await results.getByRole("button", { name: "Download editable Excel model" }).click();
  await expect(results.getByRole("alert")).toContainText("Please recalculate the scenario before downloading.");
  await page.unroute("**/api/backend/wizard/financial-scenario/workbook");
  await expect(page.getByText("Saved to your account. You can return to this application.", { exact: true })).toBeVisible();
  await page.reload();
  await expect(model.getByLabel("Base annual revenue")).toBeVisible();
  await expect(operatingSchedule).toBeChecked();
  await expect(model.getByLabel("Forecast year 2 revenue growth (%)")).toHaveValue("-10");
  await expect(model.getByLabel("Forecast year 3 capital expenditure / revenue (%)")).toHaveValue("8");
  await expect(fundingSchedule).toBeChecked();
  await expect(repaymentSchedule).toBeChecked();
  await expect(workingCapitalSchedule).toBeChecked();
  await expect(model.getByLabel("Forecast year 2 operating current assets / revenue (%)")).toHaveValue("18");
  await expect(model.getByLabel("Forecast year 3 principal repayment (currency units)")).toHaveValue("40000");
  await expect(model.getByLabel("Forecast year 3 owner distributions or dividends (currency units)")).toHaveValue("15000");
  await expect(model.getByLabel("Forecast year 3 new borrowing (currency units)")).toHaveValue("10000");
  await expect(borrowingRow.locator("td").nth(2)).toContainText("$10,000");
  await results.getByText("Explore monthly cash timing", { exact: true }).click();
  await results.getByLabel("Forecast year").selectOption({ index: 1 });
  await expect(results.getByLabel("Allocate financing by component")).toBeChecked();
  await results.getByText("Edit financing component allocations", { exact: true }).click();
  await expect(results.getByLabel("Month 1 Principal allocation (%)")).toHaveValue("10");
  await results.getByText("Edit monthly allocations", { exact: true }).click();
  await expect(results.getByLabel("Month 1 investing allocation (%)")).toHaveValue("10");
  await model.getByLabel("Forecast year 2 revenue growth (%)").fill("-9");
  await expect.poll(async () => {
    const response = await page.request.get("/api/backend/wizard/draft");
    const scenario = (await response.json())?.financial_scenario;
    return [scenario?.result, scenario?.monthly_timing_schedule?.[1]?.investing?.[0]];
  }).toEqual([null, 1000]);
  await page.reload();
  await expect(model.getByLabel("Forecast year 2 revenue growth (%)")).toHaveValue("-9");
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  await results.getByText("Explore monthly cash timing", { exact: true }).click();
  await results.getByLabel("Forecast year").selectOption({ index: 1 });
  await results.getByText("Edit monthly allocations", { exact: true }).click();
  await expect(results.getByLabel("Month 1 investing allocation (%)")).toHaveValue("10");
  await results.getByLabel("Month 1 investing allocation (%)").fill("11");
  await expect(results.getByRole("status").filter({ hasText: "Monthly allocations have unsaved changes" })).toBeVisible();
  await expect(model.getByRole("button", { name: "Download editable Excel model" })).toBeDisabled();
  await expect(reportAppendixOption).toBeDisabled();
  await expect.poll(async () => {
    const response = await page.request.get("/api/backend/wizard/draft");
    return (await response.json())?.financial_scenario?.monthly_timing_edits?.[1]?.[0]?.cash_flow_from_investing;
  }).toBe("11");
  await page.reload();
  await expect(results).toBeVisible();
  await results.getByText("Explore monthly cash timing", { exact: true }).click();
  await results.getByLabel("Forecast year").selectOption({ index: 1 });
  await results.getByText("Edit monthly allocations", { exact: true }).click();
  await expect(results.getByLabel("Month 1 investing allocation (%)")).toHaveValue("11");
  await model.getByLabel("Forecast year 2 revenue growth (%)").fill("-10");
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  await expect(results).toBeVisible();
  await results.getByText("Explore monthly cash timing", { exact: true }).click();
  await results.getByLabel("Forecast year").selectOption({ index: 1 });
  await results.getByText("Edit monthly allocations", { exact: true }).click();
  await expect(results.getByLabel("Month 1 investing allocation (%)")).toHaveValue("11");
  await results.getByRole("button", { name: "Discard allocation edits" }).click();
  await expect(results.getByLabel("Month 1 investing allocation (%)")).toHaveValue("10");
  await expect(model.getByRole("button", { name: "Download editable Excel model" })).toBeEnabled();
  await operatingSchedule.uncheck();
  await fundingSchedule.uncheck();
  await repaymentSchedule.uncheck();
  await workingCapitalSchedule.uncheck();

  await model.getByLabel("Opening cash and bank").fill("400000");
  await expect(reportAppendixOption).toHaveCount(0);
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  await expect(results).toContainText("The selected balance-sheet projection is unavailable: Check that cash, operating current assets and fixed assets fit within total assets without overlap, and operating liabilities and debt fit within total liabilities without overlap.");
  await expect(results.getByRole("heading", { name: "Indicative income statement" })).toBeVisible();
  await expect(results.getByLabel("Scenario limitations")).toContainText("opening cash, operating current assets and net fixed assets together exceed total assets");

  await model.getByLabel("Opening cash and bank").fill("100000");
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  await expect(results.getByRole("row", { name: /assets less liabilities and equity/i })).toContainText("$4,000");

  await model.getByLabel("EBITDA margin (%)").fill("5");
  await model.getByLabel("Capital expenditure / revenue (%)").fill("10");
  await model.getByLabel("Annual principal repayment (currency units)").fill("300000");
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  await expect(results.getByLabel("Scenario alerts")).toContainText("cash available for debt service is below modelled interest and principal");
  await expect(results.getByLabel("Scenario alerts")).toContainText("projected closing cash is below zero");
  await expect(results.getByLabel("Scenario alerts")).toContainText(/below zero by NZD [\d,]+\.\d{2}/);
  await expect(results.getByRole("row", { name: /Year-end cash shortfall/ })).toBeVisible();
  await expect(results.getByRole("row", { name: /Net debt \/ \(net cash\)/ }).first())
    .toContainText("Not available");
  await expect(results.getByLabel("Scenario limitations")).toContainText("Net debt and net debt / EBITDA are withheld");
  await expect(reading.getByText("Year ending 31 March 2026", { exact: true }).first()).toBeVisible();
  await expect(reading.getByText("Unavailable — review opening balances and assumptions")).toHaveCount(2);
  await expect(results).toContainText("The selected balance-sheet projection is unavailable: Review the entered borrowing, owner contributions and repayments.");
  await expect(results.getByLabel("Scenario limitations")).toContainText("does not model an overdraft or automatically add new borrowing");

  await expect(page.getByText("Saving your application…", { exact: true })).toBeVisible();
  await expect(page.getByText("Saved to your account. You can return to this application.", { exact: true })).toBeVisible();
  await page.reload();
  const restoredModel = page.getByLabel("Financial scenario model");
  await expect(restoredModel).toBeVisible();
  await expect(restoredModel.getByLabel("EBITDA margin (%)")).toBeVisible();
  await expect(restoredModel.getByText("Your saved scenario and calculated results have been restored.", { exact: true })).toBeVisible();
  await expect(restoredModel.getByLabel("EBITDA margin (%)")).toHaveValue("5");
  await expect(restoredModel.getByLabel("Capital expenditure / revenue (%)")).toHaveValue("10");
  await expect(restoredModel.getByLabel("Annual principal repayment (currency units)")).toHaveValue("300000");
  await expect(restoredModel.getByLabel("Compare a downside sensitivity")).toBeChecked();
  await expect(restoredModel.getByLabel("Revenue growth reduction (percentage points)")).toHaveValue("5");
  await expect(restoredModel.getByLabel("Scenario alerts")).toContainText("projected closing cash is below zero");
  const restoredWorkingCapitalRow = restoredModel.getByLabel("Cash-flow scenario results")
    .getByRole("row", { name: /closing operating working capital/i });
  await expect(restoredWorkingCapitalRow.locator("td").nth(0)).toContainText("$110,000");
  await expect(restoredWorkingCapitalRow.locator("td").nth(1)).toContainText("$121,000");

  await restoredModel.getByLabel("EBITDA margin (%)").fill("0");
  await restoredModel.getByLabel("Capital expenditure / revenue (%)").fill("0");
  await restoredModel.getByLabel("Annual principal repayment (currency units)").fill("0");
  await restoredModel.getByRole("button", { name: "Run financial scenario" }).click();
  const restoredResults = restoredModel.getByLabel("Cash-flow scenario results");
  await expect(restoredResults.getByRole("row", { name: "Closing gross debt / EBITDA" })).toContainText("N/M");
  await expect(restoredResults.getByRole("row", { name: /closing net debt \/ ebitda/i })).toContainText("N/M");
  await expect(page.getByText("Saving your application…", { exact: true })).toBeVisible();
  await expect(page.getByText("Saved to your account. You can return to this application.", { exact: true })).toBeVisible();

  await restoredModel.getByLabel("Annual principal repayment (currency units)").fill("50000");
  await restoredModel.getByRole("button", { name: "Run financial scenario" }).click();
  await expect(page.getByText("Saving your application…", { exact: true })).toBeVisible();
  await expect(page.getByText("Saved to your account. You can return to this application.", { exact: true })).toBeVisible();
  await restoredModel.getByLabel("Annual principal repayment (currency units)").fill("400000");
  await restoredModel.getByRole("button", { name: "Run financial scenario" }).click();
  await expect(restoredModel.getByLabel("Scenario alerts")).toContainText("requested principal repayment exceeds opening debt");
  await restoredModel.getByLabel("Annual principal repayment (currency units)").fill("50000");
  await restoredModel.getByRole("button", { name: "Run financial scenario" }).click();
  await expect(restoredModel.getByLabel("Scenario alerts")).not.toContainText("requested principal repayment exceeds opening debt");
  await expect(page.getByText("Saved to your account. You can return to this application.", { exact: true })).toBeVisible();

  await restoredModel.getByLabel("Annual owner distributions or dividends (currency units)").fill("1000000");
  await restoredModel.getByRole("button", { name: "Run financial scenario" }).click();
  await expect(restoredModel.getByLabel("Scenario alerts")).toContainText("indicative closing equity is negative");
  await expect(restoredModel.getByRole("region", { name: "Forecast in plain language" }))
    .toContainText("Review losses, distributions and capital support with an adviser");
  await restoredModel.getByLabel("Annual owner distributions or dividends (currency units)").fill("0");
  await restoredModel.getByRole("button", { name: "Run financial scenario" }).click();
  await expect(restoredModel.getByLabel("Scenario alerts")).not.toContainText("indicative closing equity is negative");

  let savedDraftMode: "missing_opening_debt" | "older_result" | "older_equity_review" | "different_basis" = "missing_opening_debt";
  await page.route("**/api/backend/wizard/draft*", async (route) => {
    if (route.request().method() !== "GET") return route.continue();
    const response = await route.fetch();
    const savedDraft = await response.json();
    if (savedDraftMode === "missing_opening_debt") {
      for (const projection of savedDraft.financial_scenario.result.projections) {
        delete projection.opening_interest_bearing_debt;
      }
    } else if (savedDraftMode === "older_equity_review") {
      delete savedDraft.financial_scenario.result.equity_review_version;
    } else if (savedDraftMode === "older_result") {
      savedDraft.financial_scenario.version = 1;
      savedDraft.financial_scenario.basis_signature = legacyScenarioBasisSignature;
      delete savedDraft.financial_scenario.result.balance_sheet_projection;
      for (const projection of savedDraft.financial_scenario.result.projections) {
        delete projection.closing_gross_debt_to_ebitda;
      }
    } else {
      savedDraft.financial_scenario.basis_signature = "different statement basis";
    }
    await route.fulfill({ response, body: JSON.stringify(savedDraft) });
  });
  await page.reload();
  const restoredWithoutOpeningDebtModel = page.getByLabel("Financial scenario model");
  await expect(restoredWithoutOpeningDebtModel.getByLabel("EBITDA margin (%)")).toBeVisible();
  await expect(restoredWithoutOpeningDebtModel.getByText("Your saved scenario and calculated results have been restored.", { exact: true })).toBeVisible();
  const restoredOpeningDebt = restoredWithoutOpeningDebtModel.getByLabel("Cash-flow scenario results")
    .getByRole("row", { name: /opening interest-bearing debt/i });
  await expect(restoredOpeningDebt.locator("td").nth(0)).toContainText("$300,000");
  await expect(restoredOpeningDebt.locator("td").nth(1)).toContainText("$250,000");
  await expect(restoredOpeningDebt.locator("td").nth(2)).toContainText("$200,000");

  savedDraftMode = "older_result";
  await page.reload();
  const olderResultModel = page.getByLabel("Financial scenario model");
  await expect(olderResultModel.getByLabel("EBITDA margin (%)")).toBeVisible();
  await expect(olderResultModel).toContainText("Your saved inputs were restored, but the previous result is incomplete for this version of the model.");
  await expect(olderResultModel.getByLabel("Cash-flow scenario results")).toHaveCount(0);
  await expect(olderResultModel.getByLabel("Annual revenue growth (%)")).toHaveValue("10");

  savedDraftMode = "older_equity_review";
  await page.reload();
  const olderEquityModel = page.getByLabel("Financial scenario model");
  await expect(olderEquityModel).toContainText("Run the scenario again to refresh the results.");
  await expect(olderEquityModel.getByLabel("Cash-flow scenario results")).toHaveCount(0);

  savedDraftMode = "different_basis";
  await page.reload();
  const changedBasisModel = page.getByLabel("Financial scenario model");
  await expect(changedBasisModel.getByLabel("EBITDA margin (%)")).toBeVisible();
  await expect(changedBasisModel).toContainText("Your saved scenario used a different set of statements.");
  await expect(changedBasisModel.getByLabel("EBITDA margin (%)")).toHaveValue("20");
  await expect(changedBasisModel.getByLabel("Capital expenditure / revenue (%)")).toHaveValue("");
  await expect(changedBasisModel.getByLabel("Cash-flow scenario results")).toHaveCount(0);
});

test("scenario withholds opening balances assembled from different files", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    const id = route.request().postDataJSON().source_document_ids[0];
    const row = (statement: string, row_key: string, value: number, other = false) => ({
      document_id: other ? id + 100 : id,
      source_filename: other ? "separate-balance.pdf" : "annual-accounts.pdf",
      statement, row_key, row_label: row_key, value, currency: "NZD", period: "FY2025",
      period_label: statement === "bs" ? "As at 31 March 2025" : "Year ended 31 March 2025",
      source_page: 3,
    });
    body.rows = [
      row("pnl", "revenue", 1_000_000), row("pnl", "ebitda", 200_000),
      row("bs", "total_assets", 1_000_000), row("bs", "total_liabilities", 500_000),
      row("bs", "shareholders_equity", 500_000), row("bs", "fixed_assets_net", 680_000),
      row("bs", "cash_and_bank", 100_000), row("bs", "total_debt", 300_000, true),
    ];
    await route.fulfill({ response, json: body });
  });
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Mixed Balance Sheet Test Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  const model = page.getByLabel("Financial scenario model");
  await model.getByText("Optional: model 3 years of income, cash flow and balance sheet").click();
  await expect(model.getByRole("status").filter({ hasText: "Opening balances came from different files" })).toBeVisible();
  await expect(model.getByLabel("Base annual revenue")).toHaveValue("1000000");
  await expect(model.getByLabel("Opening cash and bank")).toHaveValue("");
  await expect(model.getByLabel("Opening interest-bearing debt")).toHaveValue("");
  await expect(model.getByLabel("Opening total assets")).toHaveValue("");
  await expect(model.getByLabel("Opening total liabilities")).toHaveValue("");
  await expect(model.getByLabel("Opening shareholders' equity / net assets")).toHaveValue("");
  await expect(model.getByLabel("Opening net fixed assets")).toHaveValue("");
});

test("scenario can reconcile net working capital with gross forecast assumptions", async ({ page }) => {
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Working Capital Review E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  const model = page.getByLabel("Financial scenario model");
  await model.getByText("Optional: model 3 years of income, cash flow and balance sheet").click();
  await model.getByLabel("Operating working capital / revenue (%)").fill("7");
  await model.getByLabel("Operating current assets / revenue (%)").fill("25.5");
  await model.getByLabel("Operating current liabilities / revenue (%)").fill("12");
  const check = model.getByLabel("Forecast working-capital check");
  await expect(check).toContainText("13.5% of revenue");
  await expect(check).toContainText("The entered net percentage differs.");
  await expect(check).toContainText("Cash flow uses the net percentage. Align the assumptions to include the selected balance sheet.");
  await check.getByRole("button", { name: "Use net percentage from gross assumptions" }).click();
  await expect(model.getByLabel("Operating working capital / revenue (%)")).toHaveValue("13.5");
  await expect(check).not.toContainText("The entered net percentage differs.");
  await model.getByLabel("Forecast working capital from operating assets and liabilities by year").check();
  await expect(check).toHaveCount(0);
});

test("scenario withholds a balance sheet for a small gross and net working-capital mismatch", async ({ page }) => {
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Working Capital Alignment E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  const model = page.getByLabel("Financial scenario model");
  await model.getByText("Optional: model 3 years of income, cash flow and balance sheet").click();
  const inputs: Record<string, string> = {
    "Base annual revenue": "1000000", "Base annual EBITDA": "200000",
    "Opening cash and bank": "100000", "Opening interest-bearing debt": "300000",
    "Opening operating working capital": "100000", "Opening total assets": "1000000",
    "Opening total liabilities": "500000", "Opening shareholders' equity / net assets": "500000",
    "Opening net fixed assets": "680000", "Opening operating current assets excluding cash": "200000",
    "Opening operating current liabilities": "100000", "Annual revenue growth (%)": "10",
    "EBITDA margin (%)": "20", "Depreciation and amortisation / revenue (%)": "5",
    "Cash tax rate (%)": "28", "Capital expenditure / revenue (%)": "3",
    "Operating working capital / revenue (%)": "10", "Annual interest rate (%)": "10",
    "Annual principal repayment (currency units)": "30000", "Annual owner distributions or dividends (currency units)": "0",
    "Operating current assets / revenue (%)": "20.01", "Operating current liabilities / revenue (%)": "10",
  };
  for (const [label, value] of Object.entries(inputs)) await model.getByLabel(label).fill(value);
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  const results = model.getByLabel("Cash-flow scenario results");
  await expect(results.getByRole("table", { name: /Three-year indicative cash-flow projections/ })).toBeVisible();
  await expect(results.getByRole("table", { name: /Indicative selected balances/ })).toHaveCount(0);
  await expect(results.getByLabel("Scenario limitations")).toContainText("Align the gross and net assumptions");
  await model.getByRole("button", { name: "Use net percentage from gross assumptions" }).click();
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  await expect(results.getByRole("table", { name: /Indicative selected balances/ })).toBeVisible();
});

test("scenario explains when only balance-sheet calculations exceed numeric range", async ({ page }) => {
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Numeric Range Scenario E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  const model = page.getByLabel("Financial scenario model");
  await model.getByText("Optional: model 3 years of income, cash flow and balance sheet").click();
  const startingFigures: Record<string, string> = {
    "Base annual revenue": "1e308",
    "Base annual EBITDA": "1e307",
    "Opening cash and bank": "1",
    "Opening interest-bearing debt": "0",
    "Opening operating working capital": "0",
    "Opening total assets": "1e308",
    "Opening total liabilities": "1",
    "Opening shareholders' equity / net assets": "1e308",
    "Opening net fixed assets": "1",
    "Opening operating current assets excluding cash": "1",
    "Opening operating current liabilities": "1",
  };
  for (const [label, value] of Object.entries(startingFigures)) {
    await model.getByLabel(label).fill(value);
  }
  const assumptions: Record<string, string> = {
    "Annual revenue growth (%)": "0",
    "EBITDA margin (%)": "10",
    "Depreciation and amortisation / revenue (%)": "0",
    "Cash tax rate (%)": "0",
    "Capital expenditure / revenue (%)": "0",
    "Operating working capital / revenue (%)": "0",
    "Annual interest rate (%)": "0",
    "Annual principal repayment (currency units)": "0",
    "Annual owner distributions or dividends (currency units)": "0",
    "Operating current assets / revenue (%)": "200",
    "Operating current liabilities / revenue (%)": "200",
  };
  for (const [label, value] of Object.entries(assumptions)) {
    await model.getByLabel(label).fill(value);
  }
  await model.getByRole("button", { name: "Run financial scenario" }).click();

  const results = model.getByLabel("Cash-flow scenario results");
  await expect(results).toBeVisible();
  await expect(results).toContainText(
    "The selected balance-sheet projection is unavailable: Check the statement's units and scale, then review the forecast assumptions. Income and cash-flow projections remain available.",
  );
  await expect(results.getByRole("heading", { name: "Indicative income statement" })).toBeVisible();
  await expect(results.getByRole("table", { name: /Three-year indicative cash-flow projections/ })).toBeVisible();
  await expect(results.getByRole("table", { name: /Indicative selected balances/ })).toHaveCount(0);
  await expect(results.getByLabel("Scenario limitations"))
    .toContainText("projected balance-sheet values exceed the supported numeric range");
});

test("scenario derives EBITDA from a complete same-file PBT bridge", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    const pnl = "For the year ended 31 March 2025";
    body.rows = [
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "pnl", row_key: "revenue", period: "FY2025", period_label: pnl, value: 1_000_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "pnl", row_key: "pbt", period: "FY2025", period_label: pnl, value: 100_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "pnl", row_key: "depreciation", period: "FY2025", period_label: pnl, value: -50_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "pnl", row_key: "interest_expense", period: "FY2025", period_label: pnl, value: 10_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "pnl", row_key: "interest_income", period: "FY2025", period_label: pnl, value: 2_000, currency: "NZD" },
    ];
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Derived Earnings Scenario Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  const model = page.getByLabel("Financial scenario model");
  await model.getByText("Optional: model 3 years of income, cash flow and balance sheet").click();
  await expect(model.getByLabel("Base annual revenue")).toHaveValue("1000000");
  await expect(model.getByLabel("Base annual EBITDA")).toHaveValue("158000");
  const ebitdaSource = model.getByLabel("Base annual EBITDA").locator("../..").locator(".scenario-field-source");
  await ebitdaSource.getByText("View source lines (4)").click();
  await expect(ebitdaSource.getByRole("link")).toHaveCount(4);
  await expect(ebitdaSource).toContainText("interest income");
  const marginSource = model.getByLabel("EBITDA margin (%)").locator("../..").locator(".scenario-field-source");
  await expect(marginSource).toContainText("Initial value 15.8%");
  await expect(model.getByLabel("EBITDA margin (%)")).toHaveValue("15.8");
  await expect(model.getByLabel("Depreciation and amortisation / revenue (%)")).toHaveValue("5");
  await expect(model).toContainText("Derived from PBT plus depreciation and finance costs, less interest income reported in the same annual statement.");
  await model.getByLabel("Opening cash and bank").fill("0");
  await model.getByLabel("Opening interest-bearing debt").fill("0");
  await model.getByLabel("Opening operating working capital").fill("0");
  await model.getByLabel("Cash tax rate (%)").fill("0");
  await model.getByLabel("Capital expenditure / revenue (%)").fill("0");
  await model.getByLabel("Operating working capital / revenue (%)").fill("0");
  await model.getByLabel("Annual interest rate (%)").fill("0");
  await model.getByLabel("Annual principal repayment (currency units)").fill("0");
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  await expect(model.getByLabel("Cash-flow scenario results")).toContainText("158,000");
});

test("scenario derives EBITDA from same-file EBIT and depreciation when reported", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    const pnl = "Year ended 31 March 2025";
    body.rows = [
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "pnl", row_key: "revenue", period: "FY2025", period_label: pnl, value: 1_000_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "pnl", row_key: "ebit", period: "FY2025", period_label: pnl, value: 150_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "pnl", row_key: "depreciation_amortisation", period: "FY2025", period_label: pnl, value: -50_000, currency: "NZD" },
    ];
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("EBIT Earnings Scenario Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  const model = page.getByLabel("Financial scenario model");
  await model.getByText("Optional: model 3 years of income, cash flow and balance sheet").click();
  await expect(model.getByLabel("Base annual EBITDA")).toHaveValue("200000");
  await expect(model).toContainText("Derived from EBIT plus depreciation and amortisation reported in the same annual statement.");
});

for (const caution of ["fair_value_movement", "imputed_interest_income", "imputed_interest_charge", "finance_income", "other_finance_gain_loss"]) {
  test(`scenario withholds a PBT EBITDA bridge with ${caution}`, async ({ page }) => {
    await page.route("**/api/backend/wizard/financial-review", async (route) => {
      const response = await route.fetch();
      const body = await response.json();
      const common = {
        document_id: 100, source_filename: "annual-accounts.pdf", statement: "pnl",
        period: "FY2025", period_label: "Year ended 31 March 2025", currency: "NZD",
      };
      body.rows = [
        { ...common, row_key: "revenue", value: 1_000_000 },
        { ...common, row_key: "pbt", value: 100_000 },
        { ...common, row_key: "depreciation", value: -50_000 },
        { ...common, row_key: "interest_expense", value: 10_000 },
        { ...common, row_key: caution, value: 20_000 },
      ];
      await route.fulfill({ response, body: JSON.stringify(body) });
    });
    await register(page, regularEmail());
    await page.getByLabel(/business name/i).fill("Reviewed Earnings Scenario Ltd");
    await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
    await page.getByRole("button", { name: /continue/i }).click();
    const model = page.getByLabel("Financial scenario model");
    await model.getByText("Optional: model 3 years of income, cash flow and balance sheet").click();
    await expect(model.getByLabel("Base annual EBITDA")).toHaveValue("");
    await expect(model).toContainText("A PBT-based EBITDA bridge needs review");
  });
}

test("scenario does not derive EBITDA from interest income in another source file", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    const pnl = "Year ended 31 March 2025";
    body.rows = [
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "pnl", row_key: "revenue", period: "FY2025", period_label: pnl, value: 1_000_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "pnl", row_key: "pbt", period: "FY2025", period_label: pnl, value: 100_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "pnl", row_key: "depreciation", period: "FY2025", period_label: pnl, value: -50_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "pnl", row_key: "interest_expense", period: "FY2025", period_label: pnl, value: 10_000, currency: "NZD" },
      { document_id: 101, source_filename: "interest-schedule.pdf", statement: "pnl", row_key: "interest_income", period: "FY2025", period_label: pnl, value: 2_000, currency: "NZD" },
    ];
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Separated Source Earnings Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  const model = page.getByLabel("Financial scenario model");
  await model.getByText("Optional: model 3 years of income, cash flow and balance sheet").click();
  await expect(model.getByLabel("Base annual revenue")).toHaveValue("");
  await expect(model.getByLabel("Base annual EBITDA")).toHaveValue("");
  await expect(model).toContainText("No matched annual revenue and reported EBITDA or a complete same-file earnings bridge were found.");
});

test("scenario does not prefill depreciation from another source file", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    const pnl = "Year ended 31 March 2025";
    body.rows = [
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "pnl", row_key: "revenue", period: "FY2025", period_label: pnl, value: 1_000_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "pnl", row_key: "ebitda", period: "FY2025", period_label: pnl, value: 200_000, currency: "NZD" },
      { document_id: 101, source_filename: "other-accounts.pdf", statement: "pnl", row_key: "depreciation", period: "FY2025", period_label: pnl, value: -90_000, currency: "NZD" },
    ];
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Separate Depreciation Source Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  const model = page.getByLabel("Financial scenario model");
  await model.getByText("Optional: model 3 years of income, cash flow and balance sheet").click();
  await expect(model.getByLabel("Base annual EBITDA")).toHaveValue("200000");
  await expect(model.getByLabel("Depreciation and amortisation / revenue (%)")).toHaveValue("");
  await expect(model.getByRole("status").filter({ hasText: "Depreciation was found in another uploaded file" })).toBeVisible();
  await model.getByLabel("Depreciation and amortisation / revenue (%)").fill("4");
  await expect(model.getByLabel("Depreciation and amortisation / revenue (%)")).toHaveValue("4");
});

test("cash-flow scenario keeps unidentified source currency unlabelled", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    const pnl = "Year ended 31 March 2025";
    const balanceSheet = "As at 31 March 2025";
    body.rows = [
      { document_id: 100, source_filename: "unknown-currency.pdf", statement: "pnl", row_key: "revenue", period: "FY2025", period_label: pnl, value: 1_000_000, currency: null },
      { document_id: 100, source_filename: "unknown-currency.pdf", statement: "pnl", row_key: "ebitda", period: "FY2025", period_label: pnl, value: 200_000, currency: null },
      { document_id: 100, source_filename: "unknown-currency.pdf", statement: "pnl", row_key: "depreciation", period: "FY2025", period_label: pnl, value: -50_000, currency: null },
      { document_id: 100, source_filename: "unknown-currency.pdf", statement: "bs", row_key: "cash_and_bank", period: "FY2025", period_label: balanceSheet, value: 100_000, currency: null },
      { document_id: 100, source_filename: "unknown-currency.pdf", statement: "bs", row_key: "total_debt", period: "FY2025", period_label: balanceSheet, value: 300_000, currency: null },
      { document_id: 100, source_filename: "unknown-currency.pdf", statement: "bs", row_key: "trade_debtors", period: "FY2025", period_label: balanceSheet, value: 150_000, currency: null },
      { document_id: 100, source_filename: "unknown-currency.pdf", statement: "bs", row_key: "inventory", period: "FY2025", period_label: balanceSheet, value: 50_000, currency: null },
      { document_id: 100, source_filename: "unknown-currency.pdf", statement: "bs", row_key: "other_current_assets", period: "FY2025", period_label: balanceSheet, value: 20_000, currency: null },
      { document_id: 100, source_filename: "unknown-currency.pdf", statement: "bs", row_key: "trade_creditors", period: "FY2025", period_label: balanceSheet, value: -80_000, currency: null },
      { document_id: 100, source_filename: "unknown-currency.pdf", statement: "bs", row_key: "other_current_liab", period: "FY2025", period_label: balanceSheet, value: -40_000, currency: null },
    ];
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Unlabelled Scenario Currency Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  const model = page.getByLabel("Financial scenario model");
  await model.getByText("Optional: model 3 years of income, cash flow and balance sheet").click();
  await expect(model).toContainText("Source currency: not identified");
  await expect(model.getByLabel(/currency code/i)).toHaveCount(0);
  await model.getByLabel("Cash tax rate (%)").fill("28");
  await model.getByLabel("Capital expenditure / revenue (%)").fill("3");
  await model.getByLabel("Annual interest rate (%)").fill("10");
  await model.getByLabel("Annual principal repayment (currency units)").fill("30000");
  await model.getByRole("button", { name: "Run financial scenario" }).click();

  const results = model.getByLabel("Cash-flow scenario results");
  await expect(results).toBeVisible();
  await expect(results).toContainText("currency not identified");
  await expect(results).not.toContainText("NZ$");
});

test("scenario withholds duplicate and alias-conflicting balance-sheet values", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    const pnl = "Year ended 31 March 2025";
    const balanceSheet = "As at 31 March 2025";
    body.rows = [
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "pnl", row_key: "revenue", period: "FY2025", period_label: pnl, value: 1_000_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "pnl", row_key: "ebitda", period: "FY2025", period_label: pnl, value: 200_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "pnl", row_key: "depreciation", period: "FY2025", period_label: pnl, value: -50_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "bs", row_key: "cash_and_bank", period: "FY2025", period_label: balanceSheet, value: 100_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "bs", row_key: "cash_and_equivalents", period: "FY2025", period_label: balanceSheet, value: 180_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "bs", row_key: "total_debt", period: "FY2025", period_label: balanceSheet, value: 300_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "bs", row_key: "total_assets", period: "FY2025", period_label: balanceSheet, value: 1_000_000, currency: "NZD" },
      { document_id: 101, source_filename: "restated-accounts.pdf", statement: "bs", row_key: "total_assets", period: "FY2025", period_label: balanceSheet, value: 1_050_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "bs", row_key: "total_liabilities", period: "FY2025", period_label: balanceSheet, value: -500_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "bs", row_key: "shareholders_equity", period: "FY2025", period_label: balanceSheet, value: 500_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "bs", row_key: "fixed_assets_net", period: "FY2025", period_label: balanceSheet, value: 680_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "bs", row_key: "trade_debtors", period: "FY2025", period_label: balanceSheet, value: 150_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "bs", row_key: "accounts_receivable", period: "FY2025", period_label: balanceSheet, value: 190_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "bs", row_key: "inventory", period: "FY2025", period_label: balanceSheet, value: 50_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "bs", row_key: "other_current_assets", period: "FY2025", period_label: balanceSheet, value: 20_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "bs", row_key: "trade_creditors", period: "FY2025", period_label: balanceSheet, value: -80_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "bs", row_key: "other_current_liab", period: "FY2025", period_label: balanceSheet, value: -40_000, currency: "NZD" },
    ];
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Duplicate Balance Totals E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  const model = page.getByLabel("Financial scenario model");
  await model.getByText("Optional: model 3 years of income, cash flow and balance sheet").click();
  await expect(model.getByLabel("Opening total assets")).toHaveValue("");
  await expect(model.getByLabel("Opening cash and bank")).toHaveValue("");
  await expect(model.getByLabel("Opening interest-bearing debt")).toHaveValue("");
  await expect(model.getByLabel("Opening operating working capital")).toHaveValue("");
  await expect(model.getByLabel("Opening total liabilities")).toHaveValue("500000");
  await expect(model.getByLabel("Opening shareholders' equity / net assets")).toHaveValue("500000");
  await expect(model.getByLabel("Opening net fixed assets")).toHaveValue("680000");
  const ambiguousBalanceSheetNotice = model.getByRole("status")
    .filter({ hasText: "More than one same-date source row matched" });
  await expect(ambiguousBalanceSheetNotice).toContainText("Cash and bank");
  await expect(ambiguousBalanceSheetNotice).toContainText("Operating working-capital components");
  await model.getByLabel("Cash tax rate (%)").fill("28");
  await model.getByLabel("Capital expenditure / revenue (%)").fill("3");
  await model.getByLabel("Annual interest rate (%)").fill("10");
  await model.getByLabel("Annual principal repayment (currency units)").fill("30000");
  await model.getByLabel("Opening cash and bank").fill("100000");
  await model.getByLabel("Opening interest-bearing debt").fill("300000");
  await model.getByLabel("Opening operating working capital").fill("100000");
  await model.getByLabel("Operating working capital / revenue (%)").fill("10");
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  const results = model.getByLabel("Cash-flow scenario results");
  await expect(results).toBeVisible();
  await expect(results).toContainText("The selected balance-sheet projection is unavailable: Add total assets, liabilities, equity and net fixed assets from the same statement date, or use the income and cash-flow projections only.");
});

test("scenario withholds prefill when latest annual revenue and EBITDA pairs conflict", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    const pnl = "Year ended 31 March 2025";
    body.rows = [
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "pnl", row_key: "revenue", period: "FY2025", period_label: pnl, value: 1_000_000, currency: "NZD" },
      { document_id: 101, source_filename: "restated-accounts.pdf", statement: "pnl", row_key: "revenue", period: "FY2025", period_label: pnl, value: 1_100_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "pnl", row_key: "ebitda", period: "FY2025", period_label: pnl, value: 200_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "bs", row_key: "cash_and_bank", period: "FY2025", period_label: "As at 31 March 2025", value: 100_000, currency: "NZD" },
    ];
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Conflicting Annual Earnings E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  const model = page.getByLabel("Financial scenario model");
  await model.getByText("Optional: model 3 years of income, cash flow and balance sheet").click();
  await expect(model).toContainText("Different revenue or EBITDA values were found for the latest matching annual period");
  await expect(model.getByLabel("Base annual revenue")).toHaveValue("");
  await expect(model.getByLabel("Base annual EBITDA")).toHaveValue("");
});

test("scenario does not combine annual revenue and EBITDA from different files", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    const pnl = "Year ended 31 March 2025";
    body.rows = [
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "pnl", row_key: "revenue", period: "FY2025", period_label: pnl, value: 1_000_000, currency: "NZD" },
      { document_id: 101, source_filename: "earnings-adjustment.pdf", statement: "pnl", row_key: "ebitda", period: "FY2025", period_label: pnl, value: 200_000, currency: "NZD" },
    ];
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Mixed P&L Sources E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  const model = page.getByLabel("Financial scenario model");
  await model.getByText("Optional: model 3 years of income, cash flow and balance sheet").click();
  await expect(model).toContainText("Annual revenue and EBITDA were found for the same period and currency in different uploaded files");
  await expect(model).toContainText("annual-accounts.pdf, earnings-adjustment.pdf");
  await expect(model.getByLabel("Base annual revenue")).toHaveValue("");
  await expect(model.getByLabel("Base annual EBITDA")).toHaveValue("");
});

test("scenario does not prefill balance-sheet values from a different reporting date", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.rows = [
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "pnl", row_key: "revenue", period: "FY2025", period_label: "Year ended 31 March 2025", value: 1_000_000, currency: "NZD" },
      { document_id: 100, source_filename: "annual-accounts.pdf", statement: "pnl", row_key: "ebitda", period: "FY2025", period_label: "Year ended 31 March 2025", value: 200_000, currency: "NZD" },
      { document_id: 101, source_filename: "management-accounts.pdf", statement: "bs", row_key: "cash_and_bank", period: "FY2025", period_label: "As at 31 December 2024", value: 100_000, currency: "NZD" },
      { document_id: 101, source_filename: "management-accounts.pdf", statement: "bs", row_key: "total_debt", period: "FY2025", period_label: "As at 31 December 2024", value: 300_000, currency: "NZD" },
      { document_id: 101, source_filename: "management-accounts.pdf", statement: "bs", row_key: "trade_debtors", period: "FY2025", period_label: "As at 31 December 2024", value: 150_000, currency: "NZD" },
      { document_id: 101, source_filename: "management-accounts.pdf", statement: "bs", row_key: "inventory", period: "FY2025", period_label: "As at 31 December 2024", value: 50_000, currency: "NZD" },
      { document_id: 101, source_filename: "management-accounts.pdf", statement: "bs", row_key: "other_current_assets", period: "FY2025", period_label: "As at 31 December 2024", value: 20_000, currency: "NZD" },
      { document_id: 101, source_filename: "management-accounts.pdf", statement: "bs", row_key: "trade_creditors", period: "FY2025", period_label: "As at 31 December 2024", value: -80_000, currency: "NZD" },
      { document_id: 101, source_filename: "management-accounts.pdf", statement: "bs", row_key: "other_current_liab", period: "FY2025", period_label: "As at 31 December 2024", value: -40_000, currency: "NZD" },
    ];
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Different Balance Date E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  const model = page.getByLabel("Financial scenario model");
  await model.getByText("Optional: model 3 years of income, cash flow and balance sheet").click();
  await expect(model.getByLabel("Base annual revenue")).toHaveValue("1000000");
  await expect(model.getByLabel("Base annual EBITDA")).toHaveValue("200000");
  await expect(model.getByLabel("Opening cash and bank")).toHaveValue("");
  await expect(model.getByLabel("Opening interest-bearing debt")).toHaveValue("");
  await expect(model.getByLabel("Opening operating working capital")).toHaveValue("");
  await expect(model).toContainText("same-date balance sheet was not available");

  await model.getByLabel("Opening cash and bank").fill("100000");
  await model.getByLabel("Opening interest-bearing debt").fill("300000");
  await model.getByLabel("Opening operating working capital").fill("100000");
  await model.getByLabel("Opening balance-sheet date").fill("As at 31 December 2024");
  await model.getByLabel("Annual revenue growth (%)").fill("0");
  await model.getByLabel("Depreciation and amortisation / revenue (%)").fill("5");
  await model.getByLabel("Cash tax rate (%)").fill("28");
  await model.getByLabel("Capital expenditure / revenue (%)").fill("3");
  await model.getByLabel("Operating working capital / revenue (%)").fill("10");
  await model.getByLabel("Annual interest rate (%)").fill("10");
  await model.getByLabel("Annual principal repayment (currency units)").fill("30000");
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  await expect(model.getByRole("alert")).toContainText(
    "The P&L period ends on 31 March 2025, but the opening balance sheet is dated 31 December 2024.",
  );
  await expect(model.getByLabel("Cash-flow scenario results")).toHaveCount(0);

  await model.getByLabel("Opening balance-sheet date").fill("As at 31 March 2025");
  await model.getByRole("button", { name: "Run financial scenario" }).click();
  await expect(model.getByLabel("Cash-flow scenario results")).toBeVisible();
  await expect(model.getByLabel("Scenario limitations")).not.toContainText("exact P&L period-end");
});

test("valuation readiness explains when the uploaded earnings cannot support an EBITDA model", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.readiness.valuation_advisory = {
      ...body.readiness.valuation_advisory,
      ready: false,
      issues: ["EBITDA basis"],
    };
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Incomplete EBITDA E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible({ timeout: 15_000 });
  await expect(
    page.getByRole("button", { name: /valuation advisory/i }).getByText(
      /a reported EBITDA figure or enough same-period profit, finance-cost and depreciation detail/i,
    ),
  ).toBeVisible();

  const earningsGuidance = page.getByRole("note", { name: "What resolves the EBITDA gap" });
  await expect(earningsGuidance).toContainText(/line called.*profit before depreciation.*not necessarily EBITDA/i);
  await expect(earningsGuidance).toContainText(/same-year statement pages or supporting schedule/i);
  await page.getByRole("button", { name: /valuation advisory/i }).click();
  await expect(page.getByRole("button", { name: /valuation advisory/i })).toHaveAttribute("aria-pressed", "true");
  const continueButton = page.getByRole("button", { name: /continue/i });
  await expect(continueButton).toBeDisabled();
  await expect(continueButton).toHaveAccessibleDescription(/review the missing information above or upload more statements/i);
  await page.setViewportSize({ width: 320, height: 900 });
  await expect(earningsGuidance).toBeVisible();
  const horizontalOverflow = await page.evaluate(
    () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
  );
  expect(horizontalOverflow).toBe(false);
});

test("valuation readiness explains when revenue and EBITDA periods do not match", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.readiness.valuation_advisory = {
      ...body.readiness.valuation_advisory,
      ready: false,
      issues: ["same-period revenue and EBITDA"],
    };
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Period Mismatch E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible({ timeout: 15_000 });
  await expect(
    page.getByRole("button", { name: /valuation advisory/i }).getByText(
      /revenue and EBITDA from the same financial period/i,
    ),
  ).toBeVisible();
  const periodGuidance = page.getByRole("note", { name: "Match the reporting years" });
  await expect(periodGuidance).toContainText(/needs revenue and EBITDA from the same financial year/i);
  await expect(periodGuidance).toContainText(/select both figures from accounts covering the same full financial year/i);
  await page.setViewportSize({ width: 320, height: 900 });
  await expect(periodGuidance).toBeVisible();
  expect(await page.evaluate(
    () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
  )).toBe(false);
});

test("credit readiness explains mismatched annual revenue and earnings", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.readiness.bank_credit_paper = {
      ...body.readiness.bank_credit_paper,
      ready: false,
      issues: ["same-period revenue and earnings"],
    };
    await route.fulfill({ response, body: JSON.stringify(body) });
  });
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Credit Period Mismatch Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible({ timeout: 15_000 });
  await page.getByRole("button", { name: /bank credit paper/i }).click();
  const guidance = page.getByRole("note", { name: "Match revenue and earnings for the credit paper" });
  await expect(guidance).toContainText(/different financial periods/i);
  await expect(guidance).toContainText(/same full financial year/i);
  await expect(page.getByRole("button", { name: /continue/i })).toBeDisabled();
  await page.setViewportSize({ width: 320, height: 900 });
  await expect(guidance).toBeVisible();
  await expectNoHorizontalOverflow(page);
});

test("valuation readiness explains that interim-only accounts need a full-year P&L", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.readiness.valuation_advisory = {
      ...body.readiness.valuation_advisory,
      ready: false,
      issues: ["annual P&L basis"],
      warnings: [
        "Explicit interim P&L periods (Quarter ended 31 March 2025) are not annualized and are excluded from the valuation cash-flow model.",
      ],
    };
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Interim Accounts E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible({ timeout: 15_000 });

  await expect(
    page.getByRole("button", { name: /valuation advisory/i }).getByText(
      /P&L figures that cover a full financial year/i,
    ),
  ).toBeVisible();
  const annualGuidance = page.getByRole("note", { name: "Use a full-year profit and loss statement" });
  await expect(annualGuidance).toContainText(/quarterly, monthly and year-to-date profit and loss figures are not extended/i);
  await expect(annualGuidance).toContainText(/complete 12-month profit and loss statement with its start and end dates/i);
});

test("date-only P&L stays out of valuation until the owner confirms full-year coverage", async ({ page }) => {
  let confirmationReceived = false;
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const request = route.request().postDataJSON() as {
      confirmed_annual_pnl_periods?: Array<{ period: string; label: string }>;
    };
    confirmationReceived = Boolean(request.confirmed_annual_pnl_periods?.some(
      (period) => period.period === "FY2025" && period.label === "31 March 2025",
    ));
    const response = await route.fetch();
    const body = await response.json();
    body.readiness.valuation_advisory = {
      ...body.readiness.valuation_advisory,
      ready: confirmationReceived,
      issues: confirmationReceived ? [] : ["annual P&L period confirmation"],
      annual_pnl_confirmation_periods: [{ period: "FY2025", label: "31 March 2025" }],
      warnings: confirmationReceived
        ? ["Owner-confirmed full-year P&L periods (31 March 2025) use date-only source labels; coverage duration is not independently verified by the statement label."]
        : ["Date-only P&L periods (31 March 2025) are excluded from annual valuation calculations until confirmed as full-year figures."],
    };
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Date-only Earnings E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible({ timeout: 15_000 });
  await expect(page.getByText(/confirm P&L coverage/i)).toBeVisible();
  const continueButton = page.getByRole("button", { name: /continue/i }).last();
  await expect(continueButton).toBeDisabled();
  const coverageConfirmation = page.getByLabel(/31 March 2025/);
  await expect(coverageConfirmation).not.toBeChecked();
  await coverageConfirmation.check();
  await expect(coverageConfirmation).toBeChecked();
  await expect(continueButton).toBeEnabled();
  expect(confirmationReceived).toBe(true);
  await expect(page.getByText(/coverage duration is not independently verified/i)).toBeVisible();
  await expect(page.getByRole("status").filter({ hasText: "Saved to your account" })).toBeVisible();
  confirmationReceived = false;
  await page.reload();
  await expect(page.getByLabel(/31 March 2025/)).toBeChecked();
  expect(confirmationReceived).toBe(true);
});

test("mixed reporting currencies are explained and block report continuation", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.currency_review = {
      ready: false,
      currency: null,
      currencies: ["NZD", "USD"],
      issues: ["one consistent reporting currency"],
      message: "The selected statements include NZD and USD. AccountIQ does not convert currencies.",
    };
    body.readiness.valuation_advisory = {
      ...body.readiness.valuation_advisory,
      ready: false,
      issues: ["one consistent reporting currency"],
    };
    body.readiness.bank_credit_paper = {
      ...body.readiness.bank_credit_paper,
      ready: false,
      issues: ["one consistent reporting currency"],
    };
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Mixed currency E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible({ timeout: 15_000 });
  const warning = page.getByRole("alert").filter({ hasText: "Confirm one NZD reporting currency" });
  await expect(warning).toContainText("AccountIQ does not convert currencies");
  await expect(warning).toContainText("NZD, USD");
  await expect(page.getByRole("button", { name: /continue/i })).toBeDisabled();
});

test("valuation explains conflicting debt components and requires debt confirmation", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.readiness.valuation_advisory.requires_debt_confirmation = true;
    body.readiness.valuation_advisory.requires_cash_confirmation = false;
    body.readiness.valuation_advisory.debt_periods = ["FY2025"];
    body.readiness.valuation_advisory.warnings.push(
      "FY2025: reported total debt and current/non-current debt components differ by ($10,000); confirm the complete debt balance against the latest debt schedule before using the debt amount.",
    );
    body.readiness.valuation_advisory.follow_up_items.unshift({
      label: "Confirm interest-bearing debt at the valuation date",
      impact: "The equity value depends on subtracting debt from enterprise value.",
    });
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await reachValuationReview(page, "Debt confirmation E2E Ltd", async () => {
    await expect(page.getByText("Balance confirmation needed", { exact: true })).toBeVisible();
    await expect(page.getByRole("heading", { name: /confirm debt before we calculate equity value/i })).toBeVisible();
    await expect(page.getByText(/borrowing lines were found, but they do not establish a complete interest-bearing debt total/i)).toBeVisible();
    await expect(page.getByText(/reported total debt and current\/non-current debt components differ by \(\$10,000\)/i)).toBeVisible();
  });
  const debtInput = page.getByLabel(/interest-bearing debt at valuation date/i);
  const debtGroup = page.getByRole("group", { name: /confirm debt so we can calculate equity value/i });
  await expect(debtGroup).toBeVisible();
  await expect(debtGroup).toContainText("cannot establish whether they include all interest-bearing debt");
  await expect(debtInput).toHaveAttribute("required", "");
  await debtInput.fill("");
  await page.getByRole("button", { name: /continue to valuation questions/i }).click();
  await expect(page.getByText(/confirm interest-bearing debt at the valuation date, or enter 0/i)).toBeVisible();

  await debtInput.fill("130000");
  await page.getByRole("button", { name: /continue to valuation questions/i }).click();
  await expect(page.locator(".adaptive-interview")).toBeVisible();
});

test("valuation explains withheld debt after recognised debt captions conflict", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.readiness.valuation_advisory.requires_debt_confirmation = true;
    body.readiness.valuation_advisory.requires_cash_confirmation = false;
    body.readiness.valuation_advisory.debt_periods = ["FY2025"];
    body.readiness.valuation_advisory.warnings.push(
      "As at 31 March 2025: the short-term debt figure was withheld because recognised source aliases (short_term_debt, current_borrowings) disagree on values.",
      "As at 31 March 2025: complete interest-bearing debt, net debt and leverage were not calculated because recognised debt captions conflict. Confirm the full debt schedule before relying on the bridge.",
    );
    body.readiness.valuation_advisory.follow_up_items.unshift({
      label: "Confirm interest-bearing debt at the valuation date",
      impact: "The equity value depends on subtracting debt from enterprise value.",
    });
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await reachValuationReview(page, "Debt caption review E2E Ltd", async () => {
    await expect(page.getByRole("heading", { name: /confirm debt before we calculate equity value/i })).toBeVisible();
    await expect(page.getByText(/recognised source aliases.*disagree on values/i)).toBeVisible();
    await expect(page.getByText(/complete interest-bearing debt, net debt and leverage were not calculated/i)).toBeVisible();
  });
  await expect(page.getByLabel(/interest-bearing debt at valuation date/i)).toHaveAttribute("required", "");
});

test("valuation requires separate debt and cash confirmations when both are missing", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.readiness.valuation_advisory.requires_debt_confirmation = true;
    body.readiness.valuation_advisory.requires_cash_confirmation = true;
    body.readiness.valuation_advisory.debt_periods = ["FY2025"];
    body.readiness.valuation_advisory.warnings.push(
      "A complete interest-bearing debt amount was not identified. Confirm the balance at the valuation date.",
    );
    body.readiness.valuation_advisory.follow_up_items.unshift({
      label: "Confirm interest-bearing debt at the valuation date",
      impact: "The equity value depends on subtracting debt from enterprise value.",
    });
    body.readiness.valuation_advisory.follow_up_items.unshift({
      label: "Confirm cash at the valuation date",
      impact: "Cash is added when bridging enterprise value to equity value.",
    });
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await reachValuationReview(page, "Debt and cash confirmation E2E Ltd", async () => {
    await expect(page.getByRole("heading", { name: /confirm debt and cash before we calculate equity value/i })).toBeVisible();
  });
  const debtInput = page.getByLabel(/interest-bearing debt at valuation date/i);
  const cashInput = page.getByLabel(/cash at valuation date/i);
  await debtInput.fill("125000.50");
  await page.getByRole("button", { name: /continue to valuation questions/i }).click();
  await expect(page.getByRole("group", { name: /confirm cash so we can calculate equity value/i })).toBeVisible();
  await expect(page.getByText(/confirm cash at the valuation date, or enter 0/i)).toBeVisible();
  await cashInput.fill("250.25");
  await page.getByRole("button", { name: /continue to valuation questions/i }).click();
  await expect(page.locator(".adaptive-interview")).toBeVisible();
});

test("valuation prompt distinguishes an absent debt line from an incomplete debt total", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.readiness.valuation_advisory.requires_debt_confirmation = true;
    body.readiness.valuation_advisory.requires_cash_confirmation = false;
    body.readiness.valuation_advisory.debt_periods = [];
    body.readiness.valuation_advisory.warnings.push(
      "A complete interest-bearing debt amount was not identified. Confirm the balance at the valuation date.",
    );
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await reachValuationReview(page, "Missing debt line E2E Ltd", async () => {
    await expect(page.getByRole("heading", { name: /confirm debt before we calculate equity value/i })).toBeVisible();
    await expect(page.getByText(/no interest-bearing debt line was identified in the latest balance sheet/i)).toBeVisible();
  });
  await expect(page.getByRole("group", { name: /confirm debt so we can calculate equity value/i }))
    .toContainText("did not identify an interest-bearing debt line");
});

test("saved valuation answers survive refresh and an invalid addition preserves selected accounts", async ({ page }) => {
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Resumable application Ltd");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.setInputFiles('input[type="file"]', { name: "wrong.txt", mimeType: "text/plain", buffer: Buffer.from("not accounts") });
  await expect(page.getByText(/sample\.pdf/i)).toBeVisible();
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible();
  await expect(page.getByRole("heading", { name: /check your financial picture/i })).toBeVisible();
  await page.getByRole("button", { name: /continue/i }).click();
  await page.getByLabel(/^purpose/i).selectOption("succession_planning");
  await page.getByLabel(/owner or a key person/i).selectOption("unknown");
  await expect(page.getByRole("status").filter({ hasText: "Saved to your account." })).toBeVisible();
  await page.reload();
  await expect(page.getByLabel(/^purpose/i)).toHaveValue("succession_planning");
  await expect(page.getByLabel(/owner or a key person/i)).toHaveValue("unknown");
});

test("regular user can upload a multi-file financial pack before choosing a report", async ({ page }) => {
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Multi-file E2E Ltd");
  const samplePdf = fs.readFileSync(path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.setInputFiles('input[type="file"]', [
    { name: "profit-and-loss-fy25.pdf", mimeType: "application/pdf", buffer: samplePdf },
    { name: "balance-sheet-fy25.pdf", mimeType: "application/pdf", buffer: samplePdf },
  ]);

  await expect(page.getByText("2 financial statements selected")).toBeVisible();
  await expect(page.getByText("profit-and-loss-fy25.pdf")).toBeVisible();
  await expect(page.getByText("balance-sheet-fy25.pdf")).toBeVisible();
  await page.getByRole("button", { name: /continue/i }).click();

  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible({
    timeout: 15_000,
  });
  await expect(page.getByLabel("Balance sheet review")).toBeVisible();
});

test("re-uploading a saved statement explains that AccountIQ reused it", async ({ page }) => {
  await reachValuationReview(page, "Duplicate Upload E2E Ltd");
  await page.getByRole("button", { name: "Add supporting files" }).click();
  await expect(page.getByRole("heading", { name: "Upload your financial statements" })).toBeVisible();

  const samplePdf = fs.readFileSync(path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.setInputFiles("input[type='file']", {
    name: "renamed-copy.pdf",
    mimeType: "application/pdf",
    buffer: samplePdf,
  });
  await page.getByRole("button", { name: /continue/i }).click();

  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible({ timeout: 15_000 });
  const reuseNotice = page.getByRole("status").filter({ hasText: /already saved for this business/i });
  await expect(reuseNotice).toContainText("sample.pdf");
  await expect(reuseNotice).toContainText("reused its statement record");
  await expect(reuseNotice).toContainText("Review the extracted figures below before continuing");
});

test("partial cash-flow extraction is shown as incomplete instead of reconciled", async ({ page }) => {
  const quarterLabel = "Quarter ended 31 March 2025";
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.rows = [
      { document_id: 100, source_filename: "quarterly-accounts.pdf", row_key: "revenue", period: "FY2025", period_label: quarterLabel, value: 120_000, currency: "NZD" },
      { document_id: 101, source_filename: "annual-accounts.pdf", row_key: "ebitda", period: "FY2025", period_label: "Year ended 31 March 2025", value: 200_000, currency: "NZD" },
      { document_id: 100, source_filename: "quarterly-accounts.pdf", row_key: "cash_and_bank", period: "FY2025", period_label: quarterLabel, value: 50_000, currency: "NZD" },
      { document_id: 100, source_filename: "quarterly-accounts.pdf", row_key: "operating_cashflow", period: "FY2025", period_label: quarterLabel, value: 60_000, currency: "NZD" },
    ];
    body.financial_ratio_table = { headers: ["Ratio", "FY2025"], rows: [["Current ratio", "1.50x"]] };
    body.financial_analysis_model = {
      periods: ["FY2025"],
      period_labels: { FY2025: "FY2025 (mixed source periods)" },
      warnings: [
        "FY2025: reported EBITDA was retained, but its calculated PBT bridge was withheld because source reporting periods do not match (Year ended 31 March 2025, Year ended 30 June 2025).",
        "FY2025 (mixed source periods): Operating cash flow / EBITDA was not calculated because the inputs do not cover the same reporting period (Quarter ended 31 March 2025, Year ended 31 March 2025).",
      ],
      metrics: [
        { key: "cash", label: "Cash and bank", kind: "amount", values: { FY2025: 50_000 }, statuses: { FY2025: "available" }, currencies: { FY2025: "NZD" } },
        { key: "operating_cash_flow_to_ebitda", label: "Operating cash flow / EBITDA", kind: "multiple", values: { FY2025: null }, statuses: { FY2025: "period_mismatch" }, currencies: { FY2025: null } },
      ],
    };
    body.cash_flow = {
      ready: false,
      warnings: [
        "FY2025: no extracted line found for net cash from investing activities, net change in cash.",
        `FY2025: source cash-flow period '${quarterLabel}' was not compared with annual balance-sheet cash because it is not explicitly annual.`,
      ],
      issues: [],
      periods: [{
        period: "FY2025",
        period_label: quarterLabel,
        classifications: [{ key: "operating_cashflow", label: "Net cash from operating activities", value: 60_000, source_filename: "sample.pdf" }],
        missing_categories: ["investing_cashflow", "net_change_in_cash"],
        checks: [],
        operating_cash_conversion: null,
        operating_cash_conversion_status: "period_mismatch",
      }],
    };
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Partial cash-flow E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible({ timeout: 15_000 });
  const snapshot = page.getByRole("region", { name: "Your financial picture" });
  const reportedFigures = snapshot.getByRole("table", {
    name: /Figures are shown in whole currency units/,
  });
  await expect(reportedFigures.getByRole("columnheader", { name: "FY2025 (mixed source periods)" })).toBeVisible();
  const calculatedMetrics = snapshot.getByLabel("Financial analysis model").getByRole("table", { name: /calculated from extracted statements/i });
  await expect(calculatedMetrics.getByRole("columnheader", { name: "FY2025 (mixed source periods)" })).toBeVisible();
  await expect(calculatedMetrics.getByRole("row", { name: /operating cash flow \/ ebitda/i })).toContainText("Not comparable");
  await expect(snapshot.getByLabel("Financial analysis warnings")).toContainText("inputs do not cover the same reporting period");
  await expect(snapshot.getByLabel("Financial analysis warnings")).toContainText("calculated PBT bridge was withheld");
  await expect(snapshot.getByRole("table", { name: /extracted activity lines/i }).getByRole("columnheader", { name: quarterLabel })).toBeVisible();
  await expect(snapshot.getByRole("table", { name: /extracted activity lines/i }).getByRole("row", { name: /operating cash flow \/ net profit/i })).toContainText("Not comparable");
  const analysis = page.getByLabel("Cash flow analysis");
  await expect(analysis).toContainText("A complete cash-flow reconciliation could not be confirmed.");
  await expect(analysis).toContainText("FY2025: no extracted line found for net cash from investing activities, net change in cash.");
  await expect(analysis).toContainText(`source cash-flow period '${quarterLabel}' was not compared with annual balance-sheet cash because it is not explicitly annual.`);
  await expect(analysis).not.toContainText("complete and its activity lines reconcile");
});

test("balance-sheet identity failures pause report preparation and show source guidance", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.balance_sheet = {
      ready: false,
      warnings: ["FY2025: no extracted line found for accounts receivable, stock / inventory."],
      issues: ["FY2025: total assets do not reconcile to total liabilities plus equity."],
      periods: [{
        period: "FY2025",
        classifications: [],
        missing_categories: ["trade_debtors", "inventory"],
        unclassified_lines: [],
        checks: [{ name: "Assets = liabilities + equity", status: "unbalanced", difference: 25_000 }],
      }],
    };
    await route.fulfill({ response, body: JSON.stringify(body) });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Balance-sheet review E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  await expect(page.getByRole("heading", { name: "Check the balance sheet and cash flow" })).toBeVisible({ timeout: 15_000 });
  await expect(page.getByRole("button", { name: "Upload a clearer statement to continue" })).toBeDisabled();
  const review = page.locator(".upload-guidance-panel").filter({ hasText: "Balance sheet classification" });
  await expect(review).toContainText("Some balance-sheet items remain unverified.");
  await expect(review).toContainText("FY2025: no extracted line found for accounts receivable, stock / inventory.");
  await expect(review).toContainText("FY2025: total assets do not reconcile to total liabilities plus equity.");
  await expect(page.getByRole("group", { name: "Balance-sheet reconciliation checks" }))
    .toContainText("Does not balance");
  await expect(review).not.toContainText("Core balance-sheet lines are available");
});

test("cash-flow activity failures pause report preparation", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.cash_flow = {
      ready: false,
      warnings: [],
      issues: ["FY2025: cash-flow activity totals do not reconcile to the reported net cash movement."],
      periods: [{ period: "FY2025", classifications: [], missing_categories: [], operating_cash_conversion: null,
        checks: [{ name: "Cash-flow activity totals", status: "review", difference: 5000 }] }],
    };
    await route.fulfill({ response, json: body });
  });
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Cash-flow review E2E Ltd");
  await page.setInputFiles("input[type='file']", path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: "Check the balance sheet and cash flow" })).toBeVisible();
  await expect(page.getByLabel("Cash flow review")).toContainText("cash-flow activity totals do not reconcile");
  await expect(page.getByRole("button", { name: "Upload a clearer statement to continue" })).toBeDisabled();
});

test("restored financial review submits its displayed suggested source on first continue", async ({ page }) => {
  const conflictId = "pnl:revenue:FY2025";
  const submittedOverrides: Array<Record<string, number>> = [];
  await page.route("**/api/backend/wizard/draft*", async (route) => {
    if (route.request().method() === "GET") {
      await route.fulfill({ json: {
        version: 1,
        step: "financial-review",
        business_name: "Saved conflict test Ltd",
        company_id: 77,
        document_ids: [17, 18],
        report_type: null,
        report_id: null,
        intake_drafts: {},
        overrides: {},
        confirmed_annual_pnl_periods: [],
        financial_scenario: null,
      } });
      return;
    }
    await route.fulfill({ json: { saved: true } });
  });
  await page.route("**/api/backend/wizard/document/*/status", async (route) => {
    const id = Number(new URL(route.request().url()).pathname.split("/").at(-2));
    await route.fulfill({ json: { id, extraction_status: "done", message: "Ready", demo_mode: false } });
  });
  await page.route("**/api/backend/wizard/document/*/line-items", async (route) => {
    const id = Number(new URL(route.request().url()).pathname.split("/").at(-2));
    await route.fulfill({ json: {
      document_id: id,
      filename: `statement-${id}.pdf`,
      currency: "NZD",
      currency_source: "document",
      currency_confirmation_allowed: false,
      unit: "whole",
      unit_source: "document",
      unit_conflict: false,
      unit_confirmation_allowed: false,
      review_available: false,
      line_items: [],
      categories: { pnl: [], bs: [], cf: [] },
    } });
  });
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const overrides = route.request().postDataJSON().financial_reconciliation_overrides ?? {};
    submittedOverrides.push(overrides);
    const resolved = overrides[conflictId] === 17;
    await route.fulfill({ json: {
      status: resolved ? "ready" : "needs_review",
      document_ids: [17, 18],
      rows: [],
      conflicts: [{
        id: conflictId,
        statement: "pnl",
        row_key: "revenue",
        row_label: "Revenue",
        period: "FY2025",
        suggested_document_id: 17,
        selected_document_id: overrides[conflictId] ?? 17,
        resolved,
        sources: [
          { document_id: 17, filename: "signed-accounts.pdf", value: 1100000, currency: "NZD", confidence: 0.99 },
          { document_id: 18, filename: "draft-accounts.pdf", value: 1250000, currency: "NZD", confidence: 0.9 },
        ],
      }],
      unresolved_conflict_ids: resolved ? [] : [conflictId],
      unresolved_source_line_conflicts: [],
      invalid_override_ids: [],
      warnings: [],
      currency_review: { ready: true, currency: "NZD", currencies: ["NZD"], unidentified_sources: [], user_confirmed_sources: [], issues: [], message: "" },
      unit_review: { ready: true, unidentified_sources: [], conflicting_sources: [], issue: null, message: "" },
      balance_sheet: { ready: true, warnings: [], issues: [], periods: [] },
      cash_flow: { ready: true, warnings: [], issues: [], periods: [] },
    } });
  });

  await register(page, regularEmail());
  await expect(page.getByRole("heading", { name: /choose the source for overlapping figures/i })).toBeVisible();
  await expect(page.getByText(/calculated ratios below show the last checked source choices/i)).toBeVisible();
  await expect(page.getByLabel(/choose a source for revenue in fy2025/i)).toHaveValue("17");
  await page.getByRole("button", { name: /continue with selected figures/i }).click();

  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible();
  expect(submittedOverrides.at(-1)?.[conflictId]).toBe(17);
});

test("conflicting duplicate-year figures require a source choice before report selection", async ({ page }) => {
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const request = route.request().postDataJSON();
    const overrides = request.financial_reconciliation_overrides ?? {};
    const revenueResolved = overrides["pnl:revenue:FY2025"] === 2;
    const ebitdaResolved = overrides["pnl:ebitda:FY2025"] === 0;
    const conflicts = [
      {
        id: "pnl:revenue:FY2025",
        statement: "pnl",
        row_key: "revenue",
        row_label: "Revenue",
        period: "FY2025",
        suggested_document_id: 1,
        selected_document_id: overrides["pnl:revenue:FY2025"] ?? 1,
        resolved: revenueResolved,
        sources: [
          { document_id: 1, filename: "draft-fy25.pdf", value: 1250000, currency: "NZD", confidence: 0.95 },
          { document_id: 2, filename: "final-fy25.pdf", value: 1100000, currency: "NZD", confidence: 0.9 },
        ],
      },
    ];
    if (revenueResolved) {
      conflicts.push({
        id: "pnl:ebitda:FY2025",
        statement: "pnl",
        row_key: "ebitda",
        row_label: "EBITDA (reported or calculated bridge)",
        period: "FY2025",
        suggested_document_id: 1,
        selected_document_id: overrides["pnl:ebitda:FY2025"] ?? 1,
        resolved: ebitdaResolved,
        sources: [
          { document_id: 1, filename: "management-accounts.pdf", value: 1253447, currency: "NZD", confidence: 0.9 },
          { document_id: 0, filename: "Calculated EBITDA from signed accounts", value: 1283846, currency: "NZD", confidence: 0 },
        ],
      });
    }
    const unresolved = [];
    if (!revenueResolved) unresolved.push("pnl:revenue:FY2025");
    if (revenueResolved && !ebitdaResolved) unresolved.push("pnl:ebitda:FY2025");
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        status: unresolved.length ? "needs_review" : "ready",
        document_ids: [1, 2],
        rows: [
          { document_id: 1, source_filename: "draft-fy25.pdf", statement: "bs", row_key: "total_current_assets", row_label: "Current assets", raw_label: "Current assets", period: "FY2025", period_label: "As at 31 March 2025", source_page: 3, value: 200_000, currency: "NZD" },
          { document_id: 1, source_filename: "draft-fy25.pdf", statement: "bs", row_key: "total_current_liab", row_label: "Current liabilities", raw_label: "Current liabilities", period: "FY2025", period_label: "As at 31 March 2025", source_page: 4, value: 100_000, currency: "NZD" },
        ],
        financial_analysis_model: {
          periods: ["FY2025"], period_labels: { FY2025: "Year ended 31 March 2025" }, warnings: [],
          metrics: [{
            key: "working_capital", label: "Net working capital", kind: "amount",
            values: { FY2025: 100_000 }, statuses: { FY2025: "available" }, currencies: { FY2025: "NZD" },
          }],
        },
        unresolved_conflict_ids: unresolved,
        invalid_override_ids: [],
        warnings: [],
        conflicts,
        balance_sheet: { ready: true, warnings: [], issues: [], periods: [] },
        cash_flow: { ready: true, warnings: [], issues: [], periods: [] },
      }),
    });
  });
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Conflicting sources E2E Ltd");
  const samplePdf = fs.readFileSync(path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.setInputFiles('input[type="file"]', [
    { name: "draft-fy25.pdf", mimeType: "application/pdf", buffer: samplePdf },
    { name: "final-fy25.pdf", mimeType: "application/pdf", buffer: samplePdf },
  ]);
  await page.getByRole("button", { name: /continue/i }).click();

  await expect(page.getByRole("heading", { name: /choose the source for overlapping figures/i })).toBeVisible({
    timeout: 15_000,
  });
  const model = page.getByLabel("Financial analysis model");
  const workingCapital = model.getByRole("row", { name: /Net working capital/ });
  await expect(workingCapital.locator("summary")).toHaveText("Show source inputs (2)");
  const sourceSelector = page.getByLabel(/choose a source for revenue in fy2025/i);
  await expect(sourceSelector).toHaveValue("1");
  await sourceSelector.selectOption("2");
  await expect(model).toContainText("Source inputs are hidden until your changed selections are rechecked");
  await expect(workingCapital.locator("summary")).toHaveCount(0);
  await page.getByRole("button", { name: /continue with selected figures/i }).click();
  await expect(page.getByLabel(/choose a source for ebitda \(reported or calculated bridge\) in fy2025/i)).toBeVisible();
  await expect(page.getByRole("heading", { name: /choose the source for overlapping figures/i })).toBeVisible();
  await expect(model).toContainText("Expand “Show source inputs” below an available calculation");
  await expect(workingCapital.locator("summary")).toHaveText("Show source inputs (2)");
  await page.getByLabel(/choose a source for ebitda \(reported or calculated bridge\) in fy2025/i).selectOption("0");
  await expect(model).toContainText("Source inputs are hidden until your changed selections are rechecked");
  await page.getByRole("button", { name: /continue with selected figures/i }).click();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible();
});

test("regular user can complete bank credit paper intake", async ({ page }) => {
  test.setTimeout(180_000);
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Credit E2E Ltd");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible({
    timeout: 15_000,
  });
  await page.getByRole("button", { name: /bank credit paper/i }).click();
  await expect(page.getByText(/the uploaded financials can support this report/i)).toBeVisible();
  await expect(page.getByText(/debt schedule, payout letters and lender statements/i)).toBeVisible();
  await page.getByRole("button", { name: /continue/i }).click();

  await expect(page.getByRole("heading", { name: /prepare a first-pass credit paper/i })).toBeVisible();
  await expect(page.getByRole("button", { name: /add supporting files/i })).toBeVisible();
  await page.getByRole("button", { name: /add supporting files/i }).click();
  await expect(page.getByRole("heading", { name: /upload your financial statements/i })).toBeVisible();
  await expect(page.getByText(/add lender evidence before preparing the paper/i)).toBeVisible();
  await expect(page.getByText(/debt schedule, payout letters and lender statements/i)).toBeVisible();
  await expect(page.getByLabel(/business name/i)).toHaveValue("Credit E2E Ltd");
  const supportingPdf = fs.readFileSync(path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.setInputFiles('input[type="file"]', {
    name: "credit-supporting.pdf",
    mimeType: "application/pdf",
    buffer: supportingPdf,
  });
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible({
    timeout: 15_000,
  });
  await expect(page.getByRole("button", { name: /bank credit paper/i })).toHaveClass(/selected/);
  await page.getByRole("button", { name: /continue/i }).click();

  await expect(page.getByText("Client research setup", { exact: true })).toBeVisible();
  await expect(page.getByRole("heading", { name: /accountiq will research the client before drafting/i })).toBeVisible();
  await expect(page.getByText(/collect public company context from the website and links you approve/i)).toBeVisible();
  await page.getByLabel(/business website/i).fill("credit-e2e.example.co.nz");
  const optionalCreditResearch = page.getByText(/optional: add location, ownership or other public links/i);
  await expect(optionalCreditResearch).toBeVisible();
  await optionalCreditResearch.click();
  await page.getByLabel(/main location/i).fill("Auckland");
  await page.getByLabel(/borrower \/ ownership structure/i).fill("Operating company borrower with owner support");
  await page.getByLabel(/helpful public links/i).fill("https://credit-e2e.example.co.nz/about");
  await page.getByRole("button", { name: /continue to lending questions/i }).click();

  await expect(page.getByText("Facility and security questions", { exact: true })).toBeVisible();
  await expect(page.getByRole("heading", { name: /tell us about the borrowing you have in mind/i })).toBeVisible();
  await expect(page.getByText(/client research hints retained/i)).toBeVisible();
  await expect(page.getByText("https://credit-e2e.example.co.nz", { exact: true })).toBeVisible();
  await expect(page.getByText(/optional: add transaction structure, sources & uses or bridge details/i)).toBeVisible();
  const creditControls = page.locator("details.credit-controls-details");
  await expect(creditControls).not.toHaveAttribute("open");
  await creditControls.locator("summary").click();
  await expect(creditControls.getByText("Covenant package", { exact: true })).toBeVisible();
  await expect(creditControls.getByText(/this draft uses EBITDA ÷ proposed cash interest/i)).toBeVisible();
  await creditControls.locator("summary").click();
  const transactionDetails = page.locator("details.advanced-valuation-details").filter({
    hasText: /optional: add transaction structure, sources & uses or bridge details/i,
  });
  await transactionDetails.locator("summary").click();
  await expect(transactionDetails.getByLabel("Transaction / group structure")).toBeVisible();
  await transactionDetails.getByLabel("Purchase consideration payable ($)").fill("300000");
  await transactionDetails.getByLabel("Equity contribution ($)").fill("85000");
  await transactionDetails.getByLabel("Refinance amount ($)").fill("20000");
  await transactionDetails.getByLabel("Transaction costs / fees ($)").fill("10000");
  await transactionDetails.getByLabel("Working-capital buffer ($)").fill("5000");
  await transactionDetails.getByLabel("Additional bridge amount ($)").fill("0");
  await page.getByLabel(/what is the debt for/i).fill("Refinance existing debt and fund fleet expansion.");
  await page.getByLabel(/facility amount requested/i).fill("250000");
  await expect(page.getByText(/Use quarters of a year for shorter facilities/)).toBeVisible();
  await page.getByLabel(/term of debt/i).fill("5");
  await page.getByLabel(/conservative funding cost/i).fill("8.5");
  await page.getByLabel(/repayment profile/i).selectOption("interest_only_then_amortising");
  const interestOnlyPeriod = page.getByLabel(/interest-only period \(whole years\)/i);
  await expect(interestOnlyPeriod).toBeVisible();
  await interestOnlyPeriod.fill("5");
  await page.getByLabel(/can the debt be secured/i).selectOption("fleet_and_property");
  await page.getByLabel(/lvr \/ advance rate/i).fill("60");
  await page.getByLabel(/estimated security value/i).fill("450000");
  await page.getByLabel(/security notes/i).fill("Fleet list and property valuation to be confirmed before credit committee.");
  await page.getByRole("button", { name: /continue to credit questions/i }).click();
  await expect(page.getByText(/interest-only period must be shorter than the facility term/i)).toBeVisible();
  await interestOnlyPeriod.fill("2");
  await expect(page.locator("#credit-minimum-interest-cover")).toBeVisible();
  await page.getByRole("button", { name: /continue to credit questions/i }).click();
  await completeAdditionalQuestionsAsUnknown(page);

  await expect(page.getByRole("link", { name: /open report/i })).toBeVisible({ timeout: 90_000 });
  await expect(page.getByRole("heading", { name: /your bank credit paper is ready/i })).toBeVisible();
  await expect(page.getByRole("heading", { name: /screening paper with a clear route to committee/i })).toBeVisible();
  await expect(page.getByText(/coverage, security and debt capacity/i)).toBeVisible();
  await expect(page.getByText(/use this as a screening paper/i)).toBeVisible();
  await expect(page.getByText(/current management accounts, the debt schedule and payout letters/i)).toBeVisible();
  const openCreditReport = page.getByRole("link", { name: /open report/i });
  const creditReportPagePromise = page.context().waitForEvent("page");
  await openCreditReport.click();
  const creditReportPage = await creditReportPagePromise;
  await creditReportPage.waitForLoadState("domcontentloaded");
  const fundingSection = creditReportPage.locator(".section-sources-and-uses");
  await expect(fundingSection).toContainText("Purchase consideration payable");
  await expect(fundingSection).toContainText("Sources less uses");
  await expect(fundingSection).toContainText("Balanced");
  const coverageSection = creditReportPage.locator(".section-coverage-and-sensitivity");
  await expect(coverageSection).toContainText("Year 1 interest-only period");
  await expect(coverageSection).toContainText("First amortising year - base case");
  await expect(coverageSection).toContainText("Repayment and deleveraging profile");
  const repaymentSchedule = coverageSection.locator("table").filter({
    hasText: "Repayment and deleveraging profile",
  });
  await expect(repaymentSchedule).toContainText("$83,333");
  await expect(repaymentSchedule).toContainText("Year 3");
  await page.getByRole("button", { name: /add supporting files/i }).click();
  await expect(page.getByRole("heading", { name: /upload your financial statements/i })).toBeVisible();
  await expect(page.getByText(/add lender evidence before preparing the paper/i)).toBeVisible();
});

test("evidence-mode credit intake accepts an explicit no-public-link choice", async ({ page }) => {
  await page.route("**/api/backend/wizard/upload", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        company_id: 901,
        document_id: 902,
        document_ids: [902],
        filenames: ["evidence-mode.pdf"],
        status: "done",
        demo_mode: false,
      }),
    });
  });
  await page.route("**/api/backend/wizard/document/*/status", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        id: 902,
        extraction_status: "done",
        message: "Your financial statements are ready.",
        demo_mode: false,
      }),
    });
  });
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        status: "ready",
        generation_mode: "evidence",
        document_ids: [902],
        conflicts: [],
        unresolved_conflict_ids: [],
        invalid_override_ids: [],
        warnings: [],
        balance_sheet: { ready: true, warnings: [], issues: [], periods: [] },
        cash_flow: { ready: true, warnings: [], issues: [], periods: [] },
        readiness: {
          valuation_advisory: { ready: true, issues: [], warnings: [], follow_up_items: [] },
          bank_credit_paper: { ready: true, issues: [], warnings: [], follow_up_items: [] },
        },
      }),
    });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Evidence Credit E2E Ltd");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible();
  await page.getByRole("button", { name: /bank credit paper/i }).click();
  await page.getByRole("button", { name: /continue/i }).click();

  await expect(page.getByText("Public-source scope", { exact: true })).toBeVisible();
  await expect(page.getByLabel(/business website or public link/i)).not.toHaveAttribute("required", "");
  await expect(page.getByText(/without a link, the report will say that company background was not independently verified/i)).toBeVisible();
  await page.getByRole("button", { name: /continue to lending questions/i }).click();
  await expect(page.getByRole("alert").filter({ hasText: /add a public business link, or confirm that none is available/i })).toBeVisible();
  await expect(page.getByText("Client research setup", { exact: true })).toBeVisible();
  await page.getByLabel(/i don.t have a public website or other business link to share/i).check();
  await page.getByRole("button", { name: /continue to lending questions/i }).click();
  await expect(page.getByRole("heading", { name: "Tell us about the borrowing you have in mind" })).toBeVisible();
});

test("evidence-mode valuation intake accepts an explicit no-public-link choice", async ({ page }) => {
  await page.route("**/api/backend/wizard/upload", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ company_id: 911, document_id: 912, document_ids: [912], filenames: ["evidence-mode.pdf"], status: "done", demo_mode: false }),
    });
  });
  await page.route("**/api/backend/wizard/document/*/status", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ id: 912, extraction_status: "done", message: "Your financial statements are ready.", demo_mode: false }),
    });
  });
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        status: "ready", generation_mode: "evidence", document_ids: [912], conflicts: [],
        unresolved_conflict_ids: [], invalid_override_ids: [], warnings: [],
        balance_sheet: { ready: true, warnings: [], issues: [], periods: [] },
        cash_flow: { ready: true, warnings: [], issues: [], periods: [] },
        readiness: {
          valuation_advisory: { ready: true, issues: [], warnings: [], follow_up_items: [] },
          bank_credit_paper: { ready: true, issues: [], warnings: [], follow_up_items: [] },
        },
      }),
    });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Evidence Valuation E2E Ltd");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible();
  await page.getByRole("button", { name: /valuation advisory/i }).click();
  await page.getByRole("button", { name: /continue/i }).click();

  await page.getByLabel(/^purpose/i).selectOption("understand_value");
  await page.getByLabel(/owner or a key person/i).selectOption("shared");
  await page.getByLabel(/largest customer/i).selectOption("10_to_25");
  await page.getByLabel(/predictable is revenue/i).selectOption("mixed");
  await page.getByLabel(/revenue outlook/i).selectOption("not_sure");
  await page.getByRole("button", { name: /review earnings adjustments/i }).click();
  await expect(page.getByRole("alert").filter({ hasText: /add a public business link, or confirm that none is available/i })).toBeVisible();
  await page.getByLabel(/i don.t have a public website or other business link to share/i).check();
  await page.getByRole("button", { name: /review earnings adjustments/i }).click();
  await expect(page.getByRole("heading", { name: "Review the earnings adjustments" })).toBeVisible();
});

test("failed financial extraction explains what to upload before valuation questions", async ({ page }) => {
  await page.route("**/api/backend/wizard/document/*/status", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        id: 123,
        extraction_status: "failed",
        message: "We could not read the uploaded financial statements reliably.",
        demo_mode: false,
      }),
    });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Extraction Help Ltd");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  await expect(page.getByRole("heading", { name: /reading your financial statements/i })).toBeVisible();
  await expect(page.getByText(/no report questions yet/i)).toBeVisible();
  await expect(page.getByText(/usable financial history first/i)).toBeVisible();
  await expect(page.getByText(/profit and loss or income statement/i)).toBeVisible();
  await expect(page.getByText(/balance sheet showing cash, borrowings and working-capital items/i)).toBeVisible();
  await expect(page.getByText(/last 3-4 financial years/i)).toBeVisible();
  await expect(page.getByText("Five quick answers", { exact: true })).toHaveCount(0);

  await page.getByRole("button", { name: /upload clearer statements/i }).click();
  await expect(page.getByRole("heading", { name: /upload your financial statements/i })).toBeVisible();
  await expect(page.getByLabel(/business name/i)).toHaveValue("Extraction Help Ltd");
  await expect(page.getByText(/unreadable statement was excluded/)).toBeVisible();
});

for (const action of ["continue", "replace"] as const) {
  test(`mixed statement batch can ${action} after one file fails`, async ({ page }) => {
    await page.route("**/api/backend/wizard/document/*/status", async (route) => {
      const response = await route.fetch();
      const body = await response.json();
      if (body.filename === "conflicting-pnl-captions.pdf") {
        body.extraction_status = "failed";
        body.message = "This statement could not be read.";
      }
      await route.fulfill({ response, body: JSON.stringify(body) });
    });
    await register(page, regularEmail());
    await page.getByLabel(/business name/i).fill("Batch Recovery Ltd");
    await page.locator('input[type="file"]').setInputFiles([
      path.join(process.cwd(), "e2e/fixtures/sample.pdf"),
      path.join(process.cwd(), "e2e/fixtures/conflicting-pnl-captions.pdf"),
    ]);
    const initialUpload = page.waitForResponse((response) =>
      response.url().includes("/api/backend/wizard/upload") && response.request().method() === "POST");
    await page.getByRole("button", { name: /continue/i }).click();
    const initialResult = await (await initialUpload).json();
    const results = page.getByLabel("Statement reading results");
    await expect(results).toContainText("sample.pdf · Ready");
    await expect(results).toContainText("conflicting-pnl-captions.pdf · Needs a clearer copy");
    if (action === "continue") {
      const reviewRequest = page.waitForRequest((request) =>
        request.url().includes("/api/backend/wizard/financial-review") && request.method() === "POST");
      await page.getByRole("button", { name: "Continue with ready statements" }).click();
      const body = (await reviewRequest).postDataJSON();
      expect(body.source_document_ids).toHaveLength(1);
      await expect(page.getByText(/unreadable statement was excluded/)).toBeVisible();
    } else {
      await page.getByRole("button", { name: "Upload clearer statements" }).click();
      await expect(page.getByLabel(/business name/i)).toHaveValue("Batch Recovery Ltd");
      await expect(page.getByLabel(/business name/i)).toHaveAttribute("readonly", "");
      await expect(page.locator(".selected-financial-files")).toHaveCount(0);
      await page.locator('input[type="file"]').setInputFiles({
        name: "corrected.pdf", mimeType: "application/pdf",
        buffer: Buffer.concat([fs.readFileSync(path.join(process.cwd(), "e2e/fixtures/conflicting-pnl-captions.pdf")), Buffer.from("\n% corrected copy\n")]),
      });
      const replacementUpload = page.waitForResponse((response) =>
        response.url().includes("/api/backend/wizard/upload") && response.request().method() === "POST");
      const reviewRequest = page.waitForRequest((request) =>
        request.url().includes("/api/backend/wizard/financial-review") && request.method() === "POST");
      await page.getByRole("button", { name: /continue/i }).click();
      const replacementResult = await (await replacementUpload).json();
      expect(replacementResult.company_id).toBe(initialResult.company_id);
      const review = (await reviewRequest).postDataJSON();
      expect(review.source_document_ids).toHaveLength(2);
      expect(review.source_document_ids).not.toContain(initialResult.document_ids[1]);
    }
  });
}

test("slow extraction status requests do not overlap", async ({ page }) => {
  let attempts = 0;
  let releaseStatus!: () => void;
  const statusGate = new Promise<void>((resolve) => { releaseStatus = resolve; });
  await page.route("**/api/backend/wizard/document/*/status", async (route) => {
    attempts += 1;
    await statusGate;
    await route.continue();
  });
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Slow Status E2E Ltd");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect.poll(() => attempts).toBe(1);
  // Keep the first response pending beyond the polling interval.
  await page.waitForTimeout(2400);
  expect(attempts).toBe(1);
  releaseStatus();
  await expect(page.getByRole("heading", { name: /choose your report|check your financial picture/i }).first())
    .toBeVisible({ timeout: 30_000 });
});

test("a stalled extraction status request is retried", async ({ page }) => {
  test.setTimeout(75_000);
  await page.addInitScript(() => {
    const originalFetch = window.fetch.bind(window);
    let firstStatus = true;
    window.fetch = (input, init) => {
      const url = typeof input === "string" ? input : input instanceof URL ? input.href : input.url;
      if (firstStatus && /\/wizard\/document\/\d+\/status/.test(url)) {
        firstStatus = false;
        return new Promise<Response>(() => {});
      }
      return originalFetch(input, init);
    };
  });
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Stalled Status E2E Ltd");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible({ timeout: 55_000 });
});

test("a temporary extraction-status error clears when polling recovers", async ({ page }) => {
  let statusAttempts = 0;
  let releaseProcessing!: () => void;
  let releaseDone!: () => void;
  const processingAllowed = new Promise<void>((resolve) => { releaseProcessing = resolve; });
  const completionAllowed = new Promise<void>((resolve) => { releaseDone = resolve; });
  await page.route("**/api/backend/wizard/document/*/status", async (route) => {
    statusAttempts += 1;
    if (statusAttempts === 1) {
      await route.fulfill({ status: 503, json: { detail: "temporary test outage" } });
      return;
    }
    if (statusAttempts === 2) {
      await processingAllowed;
      const id = Number(new URL(route.request().url()).pathname.split("/").at(-2));
      await route.fulfill({ json: { id, extraction_status: "processing", message: "Still reading the accounts.", demo_mode: true } });
      return;
    }
    await completionAllowed;
    const id = Number(new URL(route.request().url()).pathname.split("/").at(-2));
    await route.fulfill({ json: { id, extraction_status: "done", message: "Your financial statements are ready.", demo_mode: true } });
  });
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    await route.fulfill({ json: {
      status: "ready", generation_mode: "evidence", conflicts: [],
      unresolved_conflict_ids: [], invalid_override_ids: [], warnings: [],
      balance_sheet: { ready: true, warnings: [], issues: [], periods: [] },
      cash_flow: { ready: true, warnings: [], issues: [], periods: [] },
      readiness: {
        valuation_advisory: { ready: true, issues: [], warnings: [], follow_up_items: [] },
        bank_credit_paper: { ready: true, issues: [], warnings: [], follow_up_items: [] },
      },
    } });
  });

  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Status Retry E2E Ltd");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  const transientError = page.getByRole("alert").filter({ hasText: "AccountIQ could not complete this request" });
  await expect(transientError).toBeVisible();
  releaseProcessing();
  await expect(page.getByRole("heading", { name: "Reading your financial statements" })).toBeVisible();
  await expect(page.getByText("Status: processing")).toBeVisible();
  await expect(transientError).toHaveCount(0);
  releaseDone();
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible({ timeout: 30_000 });
});

test("regular user can complete valuation-specific intake", async ({ page, context }) => {
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Valuation E2E Ltd");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await page.getByText("Valuation Advisory").click();
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /valuation can be prepared from this upload/i })).toBeVisible();
  await expect(page.getByRole("button", { name: /add supporting files/i })).toBeVisible();
  await expect(page.getByText(/we will simulate the desk work/i)).toBeHidden();
  await expect(page.getByRole("heading", { name: /start with five private answers/i })).toBeVisible();
  await expect(page.getByText(/after these five answers and a quick earnings check, accountiq asks tailored follow-ups/i)).toBeVisible();
  await expect(page.getByText(/discount rate, growth and forecasts/i)).toBeVisible();
  await expect(page.getByText(/private facts only you know/i)).toBeVisible();
  await expect(page.getByText(/0 of 5 required answers complete/i)).toBeVisible();
  await expect(page.getByText(/optional research clues stay optional/i)).toBeVisible();
  await expect(page.getByRole("heading", { name: /not sure is an acceptable answer/i })).toBeHidden();
  await page.getByText(/what to do if you are not sure/i).click();
  await expect(page.getByRole("heading", { name: /not sure is an acceptable answer/i })).toBeVisible();
  await expect(page.getByText(/use uploaded financial history or flag the item as a diligence point/i)).toBeVisible();
  await expect(page.getByText(/purpose is the only answer that needs your closest reason/i)).toBeVisible();
  await page.getByText(/how accountiq prepares the report/i).click();
  await expect(page.getByText(/sample business research, sample market evidence and simulated valuation assumptions/i)).toBeVisible();
  await expect(page.getByText(/source trail demonstrated/i)).toBeVisible();
  await expect(page.getByText(/sample public evidence and labelled demo urls appear in the finished pack/i)).toBeVisible();
  await expect(page.getByText(/optional: strengthen the report evidence/i)).toBeVisible();
  await expect(page.getByLabel("Forecast / pipeline support")).toHaveCount(1);
  await expect(page.getByText(/valuation inputs/i)).toHaveCount(0);
  await page.getByText(/why these starting answers matter/i).click();
  await expect(page.getByText(/five starting answers, each used in the report/i)).toBeVisible();
  await expect(page.getByText(/next, accountiq asks a short, tailored follow-up interview/i)).toBeVisible();
  await expect(
    page.getByLabel(/five starting answers, each/i).getByText(/owner or key-person dependency/i),
  ).toBeVisible();
  await expect(page.getByText(/operate without the owner/i)).toHaveCount(0);
  await expect(page.getByText(/used to set the report scope/i)).toBeVisible();
  await expect(page.getByText(/continuity, handover and transition risk/i)).toBeVisible();
  await expect(page.getByText(/buyer diligence focus/i)).toHaveCount(0);
  await expect(page.getByText(/buyer confidence/i)).toHaveCount(0);
  await expect(page.getByText(/used to assess concentration risk/i)).toBeVisible();
  await expect(page.getByText(/used to explain cash-flow reliability/i)).toBeVisible();
  await expect(page.getByText(/treat it as a diligence point rather than making you guess/i)).toBeVisible();
  await expect(page.getByText(/uncertainty as a diligence note rather than making you guess/i)).toBeVisible();
  await expect(page.getByText(/instead of forcing a precise answer/i)).toBeVisible();
  await expect(page.getByText(/optional: help us find the right business online/i)).toBeVisible();
  await expect(page.getByLabel(/main location/i)).toBeHidden();
  await expect(page.getByLabel(/helpful public links/i)).toBeHidden();
  await expect(page.getByText(/optional: add private valuation context/i)).toBeVisible();
  await expect(page.getByLabel(/accounts or public research will not show/i)).toBeHidden();
  await expect(
    page.getByRole("heading", { name: /review earnings, then fill any information gaps/i }),
  ).toBeVisible();
  await expect(
    page.getByText(/next, review any one-off earnings adjustments/i),
  ).toBeVisible();
  await expect(page.getByText(/accountiq calculates the model and records its sources and assumptions/i)).toBeVisible();
  await expect(page.getByText(/research, model and report pack/i)).toBeVisible();
  await expect(page.getByText(/business risk assessment/i)).toHaveCount(0);
  await expect(page.getByLabel(/terminal growth rate/i)).toHaveCount(0);
  await page.getByLabel(/^purpose/i).selectOption("understand_value");
  await page.getByLabel(/owner or a key person/i).selectOption("shared");
  await page.getByLabel(/largest customer/i).selectOption("10_to_25");
  await page.getByLabel(/predictable is revenue/i).selectOption("mixed");
  await page.getByLabel(/revenue outlook/i).selectOption("not_sure");
  await expect(page.getByText(/5 of 5 required answers complete/i)).toBeVisible();
  await expect(page.getByText(/derive a conservative assumption from uploaded revenue history/i)).toBeVisible();
  await page.getByText(/optional: help us find the right business online/i).click();
  await expect(page.getByText(/distinguish businesses with similar names/i)).toBeVisible();
  await expect(page.getByText(/we use them as clues, corroborate material public facts/i)).toBeVisible();
  await expect(page.getByText(/supplied links are treated as clues, not standalone proof/i)).toBeVisible();
  await page.getByLabel(/main location/i).fill("  Auckland,   New Zealand  ");
  await page.getByLabel(/helpful public links/i).fill("https://www.linkedin.com/company/valuation-e2e\nnot a useful link");
  await page.getByRole("button", { name: /review earnings adjustments/i }).click();
  await expect(page.getByText(/helpful public link 2 must be a valid website or public url/i)).toBeVisible();
  await expect(page.getByText("Five quick answers", { exact: true })).toBeVisible();
  await page.getByLabel(/helpful public links/i).fill("http://127.0.0.1/internal-source");
  await page.getByRole("button", { name: /review earnings adjustments/i }).click();
  await expect(page.getByText(/helpful public link 1 must be a public website or public url/i)).toBeVisible();
  await expect(page.getByText("Five quick answers", { exact: true })).toBeVisible();
  await page.getByLabel(/helpful public links/i).fill("fc-public.example.co.nz");
  await page.getByRole("button", { name: /review earnings adjustments/i }).click();
  await expect(page.getByRole("heading", { name: /your five valuation answers/i })).toBeVisible();
  await page.getByRole("button", { name: /change answers/i }).click();
  await page.getByText(/optional: help us find the right business online/i).click();
  await page.getByLabel(/helpful public links/i).fill("linkedin.com/company/valuation-e2e");
  await page.getByText(/optional: add private valuation context/i).click();
  await page.getByLabel(/accounts or public research will not show/i).fill("  A key contract\n\nrenews next year.  ");
  await page.getByRole("button", { name: /^back$/i }).click();
  await expect(page.getByText("Valuation Advisory")).toBeVisible();
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByLabel(/owner or a key person/i)).toHaveValue("shared");
  await expect(page.getByLabel(/revenue outlook/i)).toHaveValue("not_sure");
  await page.getByText(/optional: add private valuation context/i).click();
  await expect(page.getByLabel(/accounts or public research will not show/i)).toHaveValue("A key contract\n\nrenews next year.");
  await page.getByText(/optional: help us find the right business online/i).click();
  await expect(page.getByLabel(/main location/i)).toHaveValue("Auckland, New Zealand");
  await expect(page.getByLabel(/helpful public links/i)).toHaveValue("linkedin.com/company/valuation-e2e");
  await page.getByRole("button", { name: /review earnings adjustments/i }).click();
  await expect(page.getByText(/private facts complete/i)).toBeVisible();
  await expect(page.getByText(/review the earnings adjustments/i)).toBeVisible();
  await expect(page.getByText(/candidate earnings adjustments already listed for this business/i)).toBeVisible();
  await expect(page.getByText(/found in the financial statements/i)).toHaveCount(0);
  await expect(page.getByRole("heading", { name: /your five valuation answers/i })).toBeVisible();
  await expect(page.getByText(/captured from step 1/i)).toBeVisible();
  await expect(page.getByText(/mostly - responsibility is shared/i)).toBeVisible();
  await expect(page.getByText(/10% to 25%/i)).toBeVisible();
  await expect(page.getByText(/not sure - use my financial history/i)).toBeVisible();
  await expect(page.getByText(/research and private context to use/i)).toBeVisible();
  await expect(page.getByText(/optional clues captured/i)).toBeVisible();
  await expect(page.getByText(/auckland, new zealand/i)).toBeVisible();
  await expect(page.getByText(/linkedin\.com\/company\/valuation-e2e/i)).toBeVisible();
  await expect(page.getByText(/a key contract renews next year/i)).toBeVisible();
  await expect(page.getByRole("heading", { name: /a draft with assumptions to review/i })).toBeHidden();
  await page.getByText(/what is included when you prepare the report/i).click();
  await expect(page.getByText(/a draft with assumptions to review/i)).toBeVisible();
  await expect(page.getByText(/calculation trail/i)).toBeVisible();
  await expect(page.getByText(/research trail/i)).toBeVisible();
  await expect(page.getByText(/source urls retained for review/i)).toBeVisible();
  await expect(page.getByText(/dcf, multiples cross-check, sensitivity analysis and risk factors/i)).toBeVisible();
  await expect(page.getByText(/browser report plus downloadable pdf/i)).toBeVisible();
  await expect(page.getByText(/this is a review, not a finance test/i)).toBeHidden();
  await page.getByText(/how to review an earnings adjustment/i).click();
  await expect(page.getByText(/this is a review, not a finance test/i)).toBeVisible();
  await expect(page.getByText(/remove it, leave it blank or do nothing if you are unsure/i)).toBeVisible();
  await expect(page.getByText(/do not forecast here/i)).toBeVisible();
  await expect(page.getByText(/your private answers are saved/i)).toBeVisible();
  await page.getByRole("button", { name: /change answers/i }).click();
  await expect(page.getByLabel(/owner or a key person/i)).toHaveValue("shared");
  await expect(page.getByLabel(/revenue outlook/i)).toHaveValue("not_sure");
  await page.getByRole("button", { name: /review earnings adjustments/i }).click();
  await expect(page.getByRole("heading", { name: /your five valuation answers/i })).toBeVisible();
  await expect(page.getByText(/research and private context to use/i)).toBeVisible();
  await page.getByText(/how to review an earnings adjustment/i).click();
  await expect(page.getByText(/usually worth adjusting/i)).toBeVisible();
  await expect(page.getByText(/usually leave alone/i)).toBeVisible();
  await expect(page.getByText(/treat any pre-filled items as candidates/i)).toBeVisible();
  await expect(page.getByText(/include a non-zero amount and a short rationale/i)).toBeVisible();
  await expect(page.getByText(/apply to this upload/i)).toBeVisible();
  await expect(page.getByLabel(/owner or a key person/i)).toHaveCount(0);
  await expect(page.getByLabel(/annual replacement manager cost/i)).toBeHidden();
  await expect(page.getByLabel(/interest-bearing debt at valuation date/i)).toBeHidden();
  await expect(page.getByLabel(/specific supported annual revenue growth/i)).toBeHidden();
  await page.getByRole("button", { name: /add an adjustment/i }).click();
  const addedAdjustment = page.locator(".normalisation-row").last();
  await addedAdjustment.getByLabel(/^label$/i).fill("One-off relocation costs");
  await addedAdjustment.getByLabel(/amount/i).fill("12000");
  await addedAdjustment.getByLabel(/rationale/i).fill("Non-recurring relocation setup cost.");
  await page.getByText(/optional: adjust figures we should use/i).click();
  await page.getByLabel(/annual replacement manager cost/i).fill("83450.5");
  await page.getByLabel(/annual owner remuneration being replaced/i).fill("61200.25");
  await page.getByLabel(/interest-bearing debt at valuation date/i).fill("2000");
  await page.getByLabel(/surplus or non-operating assets/i).fill("500");
  await page.getByLabel(/specific supported annual revenue growth/i).fill("6.5");
  await page.getByRole("button", { name: /^back$/i }).click();
  await expect(page.getByLabel(/owner or a key person/i)).toHaveValue("shared");
  await expect(page.getByLabel(/revenue outlook/i)).toHaveValue("not_sure");
  await page.getByText(/optional: help us find the right business online/i).click();
  await expect(page.getByLabel(/main location/i)).toHaveValue("Auckland, New Zealand");
  await expect(page.getByLabel(/helpful public links/i)).toHaveValue("https://linkedin.com/company/valuation-e2e");
  await page.getByRole("button", { name: /review earnings adjustments/i }).click();
  const restoredAdjustment = page.locator(".normalisation-row").last();
  await expect(restoredAdjustment.getByLabel(/^label$/i)).toHaveValue("One-off relocation costs");
  await expect(restoredAdjustment.getByLabel(/amount/i)).toHaveValue("12000");
  await expect(restoredAdjustment.getByLabel(/rationale/i)).toHaveValue("Non-recurring relocation setup cost.");
  await page.getByText(/optional: adjust figures we should use/i).click();
  await expect(page.getByLabel(/annual replacement manager cost/i)).toHaveValue("83450.5");
  await expect(page.getByLabel(/annual owner remuneration being replaced/i)).toHaveValue("61200.25");
  await expect(page.getByLabel(/interest-bearing debt at valuation date/i)).toHaveValue("2000");
  await expect(page.getByLabel(/surplus or non-operating assets/i)).toHaveValue("500");
  await expect(page.getByLabel(/specific supported annual revenue growth/i)).toHaveValue("6.5");
  await page.getByLabel(/interest-bearing debt at valuation date/i).fill("-1");
  await page.getByRole("button", { name: /continue to valuation questions/i }).click();
  await expect(page.getByText(/interest-bearing debt at valuation date must be zero or greater/i)).toBeVisible();
  await page.getByLabel(/interest-bearing debt at valuation date/i).fill("2000");
  await page.getByRole("button", { name: /continue to valuation questions/i }).click();
  await completeAdditionalQuestionsAsUnknown(page);
  const openReportLink = page.getByRole("link", { name: /open report/i });
  await expect(openReportLink).toBeVisible({ timeout: 15_000 });
  await expect(page.getByRole("heading", { name: /your valuation report is ready/i })).toBeVisible();
  await expect(page.getByText(/demo report/i)).toBeVisible();
  await expect(
    page.getByText(/has prepared your labelled demo valuation pack from the uploaded financials, your answers and tailored follow-ups, earnings review, simulated public research, valuation model and report-letter front matter/i),
  ).toBeVisible();
  await expect(page.getByText(/review it online, download the pdf and use the basis\/source sections/i)).toBeVisible();
  await expect(page.getByText(/when it is ready/i)).toHaveCount(0);
  await expect(page.getByText(/upload and private inputs captured/i)).toBeVisible();
  await expect(page.getByText(/simulated research and market evidence/i)).toBeVisible();
  await expect(page.getByText(/retaining labelled demo source urls for review/i)).toBeVisible();
  await expect(page.getByText(/valuation calculations and quality checks/i)).toBeVisible();
  await expect(page.getByText(/assumption\/source trail/i)).toBeVisible();
  await expect(page.getByText(/report and pdf delivery/i)).toBeVisible();
  await expect(page.getByText(/professional cover, contents, report letter, prepared-by identity, basis of preparation/i)).toBeVisible();
  await expect(page.getByText(/pdf formatting and pdf download/i)).toBeVisible();
  await expect(page.getByText(/your answers are saved for review/i)).toBeVisible();
  await expect(page.getByText(/your answers, tailored follow-ups and earnings review are saved/i)).toBeVisible();
  await expect(page.getByText(/accountiq calculates the model and identifies assumptions that need confirmation/i)).toBeVisible();
  await expect(page.getByText(/report shows the calculation trail, assumptions and labelled demo source urls/i)).toBeVisible();
  await expect(page.getByText(/report pack ready/i)).toBeVisible();
  await expect(page.getByRole("heading", { name: /a valuation draft with calculations and sources/i })).toBeVisible();
  await expect(page.getByText(/has turned the upload, your answers, tailored follow-ups and earnings review into the core pages a professional valuation reader expects/i)).toBeVisible();
  await expect(page.getByText(/cover, contents, report letter, prepared-by identity, basis of preparation and reliance limits/i)).toBeVisible();
  await expect(page.getByText(/dcf, wacc, multiples cross-check, equity bridge and sensitivity/i)).toBeVisible();
  await expect(page.getByText(/management input trail, labelled demo source urls, sample comparable evidence and pdf delivery/i)).toBeVisible();
  await expect(page.getByText(/review online first/i)).toBeVisible();
  await expect(page.getByText(/check the valuation snapshot, report letter, basis of preparation and source trail/i)).toBeVisible();
  await expect(page.getByText(/review assumptions before sharing/i)).toBeVisible();
  await expect(page.getByText(/confirm the industry selection, earnings adjustments and forecast assumptions/i)).toBeVisible();
  const reportPagePromise = context.waitForEvent("page");
  await openReportLink.click();
  const reportPage = await reportPagePromise;
  await reportPage.waitForLoadState("domcontentloaded");
  await expect(reportPage.getByText(/valuation snapshot/i)).toBeVisible();
  await expect(reportPage.getByRole("heading", { name: /basis of preparation/i })).toBeVisible();
  const basisSection = reportPage.locator("#basis-of-preparation");
  await expect(
    basisSection.getByRole("row", {
      name: /valuation purpose understand what the business may be worth/i,
    }),
  ).toBeVisible();
  await expect(basisSection.getByRole("cell", { name: "Valuation date", exact: true })).toBeVisible();
  await expect(reportPage.getByText(/derived technical assumptions/i)).toBeVisible();
  await expect(reportPage.getByRole("heading", { name: /valuation approach and assumptions/i })).toBeVisible();
  await expect(reportPage.getByText(/assumption \/ input/i)).toBeVisible();
  await expect(reportPage.getByRole("cell", { name: "Management-confirmed private input" }).first()).toBeVisible();
  await expect(reportPage.getByRole("heading", { name: /mid-case forecast cash-flow schedule/i })).toBeVisible();
  await expect(reportPage.getByRole("row", { name: /Owner remuneration replaced.*61,200\.25/ })).toBeVisible();
  await expect(reportPage.getByRole("row", { name: /Replacement manager cost.*83,450\.50/ })).toBeVisible();
  await expect(reportPage.getByRole("heading", { name: /specific risk factors/i })).toBeVisible();
  await expect(reportPage.getByRole("cell", { name: "Customer concentration", exact: true })).toBeVisible();
  await expect(reportPage.getByRole("link", { name: /rbnz\.govt\.nz/i }).first()).toBeVisible();
  await expect(reportPage.getByRole("link", { name: /download pdf/i })).toBeVisible();
  await expect(reportPage.getByText(/pdf download ready/i)).toBeVisible();
  await expect(reportPage.getByText(/professional pdf export is ready/i)).toHaveCount(0);
  const pdfLink = page.getByRole("link", { name: /download pdf/i });
  await expect(pdfLink).toBeVisible();
  const downloadPromise = page.waitForEvent("download");
  await pdfLink.click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toMatch(/AIQ-VAL-\d{6}-demo-indicative-valuation\.pdf$/);
  expect(await download.failure()).toBeNull();
});

test("source-backed valuation ready state uses completion language", async ({ page }) => {
  const reportId = 987655;

  await reachValuationReview(page, "Live Ready Copy Ltd");

  await page.route("**/api/backend/wizard/report/checkout", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ report_id: reportId, status: "queued", checkout_url: null }),
    });
  });
  await page.route(`**/api/backend/wizard/report/${reportId}/status`, async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        id: reportId,
        report_type: "valuation_advisory",
        status: "done",
        error_message: null,
        created_at: "2026-07-04T00:00:00Z",
        completed_at: "2026-07-04T00:01:00Z",
        demo_mode: false,
      }),
    });
  });

  await page.getByRole("button", { name: /continue to valuation questions/i }).click();
  await completeAdditionalQuestionsAsUnknown(page);
  await expect(page.getByRole("heading", { name: /your valuation report is ready/i })).toBeVisible();
  await expect(page.getByText(/has prepared your source-backed valuation pack from the uploaded financials, your answers and tailored follow-ups, earnings review, market research, valuation model and report-letter front matter/i)).toBeVisible();
  await expect(page.getByText(/review it online, download the pdf and use the basis\/source sections/i)).toBeVisible();
  await expect(page.getByText(/when it is ready/i)).toHaveCount(0);
  await expect(page.getByText(/report pack ready/i)).toBeVisible();
  await expect(page.getByText(/report shows the calculation trail, assumptions and retained source urls/i)).toBeVisible();
  await expect(page.getByText(/management input trail, public source urls, comparable evidence and pdf delivery/i)).toBeVisible();
  await expect(page.getByRole("link", { name: /open report/i })).toBeVisible();
  await expect(page.getByRole("link", { name: /download pdf/i })).toBeVisible();
  await expect(page.getByText(/review online first/i)).toBeVisible();
  await expect(page.getByText(/check the valuation snapshot, report letter, basis of preparation and source trail/i)).toBeVisible();
  await expect(page.getByText(/review assumptions before sharing/i)).toBeVisible();
  await expect(page.getByText(/confirm the industry selection, earnings adjustments and forecast assumptions/i)).toBeVisible();
});

test("paid valuation stays hidden from the customer until operator review releases it", async ({ page }) => {
  const reportId = 987657;
  await reachValuationReview(page, "Paid Review Gate Ltd");

  await page.route("**/api/backend/wizard/report/checkout", async (route) => {
    await route.fulfill({
      status: 201,
      contentType: "application/json",
      body: JSON.stringify({ report_id: reportId, status: "queued", checkout_url: null }),
    });
  });
  await page.route(`**/api/backend/wizard/report/${reportId}/status`, async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        id: reportId,
        report_type: "valuation_advisory",
        status: "done",
        delivery_status: "awaiting_review",
        manual_delivery: true,
        purchase_status: "paid",
        error_message: null,
        created_at: "2026-11-07T00:00:00Z",
        completed_at: "2026-11-07T00:01:00Z",
        demo_mode: false,
        generation_mode: "evidence",
      }),
    });
  });

  await page.getByRole("button", { name: /continue to valuation questions/i }).click();
  await completeAdditionalQuestionsAsUnknown(page);
  await expect(page.getByRole("heading", { name: /payment received — report under professional review/i })).toBeVisible();
  await expect(page.getByText(/not available to download yet/i)).toBeVisible();
  await expect(page.getByRole("link", { name: /open operator review/i })).toHaveCount(0);
  await expect(page.getByRole("link", { name: /download pdf/i })).toHaveCount(0);
});

test("valuation generation failure reassures the user their answers are saved for retry", async ({ page }) => {
  const reportId = 987654;
  let retryRequests = 0;
  let afterRetry = false;

  await reachValuationReview(page, "Valuation Retry Ltd");

  await page.route("**/api/backend/wizard/report/checkout", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ report_id: reportId, status: "queued", checkout_url: null }),
    });
  });
  await page.route(`**/api/backend/wizard/report/${reportId}/status`, async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        id: reportId,
        report_type: "valuation_advisory",
        status: afterRetry ? "generating" : "failed",
        error_message: "temporary generation failure",
        created_at: "2026-07-04T00:00:00Z",
        completed_at: null,
        demo_mode: false,
      }),
    });
  });
  await page.route(`**/api/backend/wizard/report/${reportId}/retry`, async (route) => {
    retryRequests += 1;
    afterRetry = true;
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        id: reportId,
        report_type: "valuation_advisory",
        status: "queued",
        error_message: null,
        created_at: "2026-07-04T00:00:00Z",
        completed_at: null,
        demo_mode: false,
      }),
    });
  });

  await page.getByRole("button", { name: /continue to valuation questions/i }).click();
  await completeAdditionalQuestionsAsUnknown(page);
  await expect(page.getByRole("heading", { name: /we paused this valuation report/i })).toBeVisible();
  await expect(page.getByText(/we kept this unfinished report out of delivery/i)).toBeVisible();
  await expect(page.getByText(/your financial upload, answers, tailored follow-ups and earnings review are saved/i)).toBeVisible();
  await expect(page.getByText(/you can review and correct your details using the same accounts/i)).toBeVisible();
  await expect(page.getByRole("alert").filter({ hasText: "temporary generation failure" })).toBeVisible();

  await page.getByRole("button", { name: /retry preparation/i }).click();
  await expect.poll(() => retryRequests).toBe(1);
  await expect(page.getByText(/source-backed valuation pack/i)).toBeVisible();
  await expect(
    page.locator(".valuation-prep-step", { hasText: /research and market evidence/i }),
  ).toHaveClass(/valuation-prep-step-complete/);
  await expect(
    page.locator(".valuation-prep-step", { hasText: /valuation calculations and quality checks/i }),
  ).toHaveClass(/valuation-prep-step-current/);
  await expect(page.getByText(/report-letter front matter and pdf formatting/i)).toBeVisible();
  await expect(page.getByText(/pdf formatting and pdf download/i)).toBeVisible();
  await expect(page.getByRole("heading", { name: /a valuation draft with calculations and sources/i })).toBeVisible();
  await expect(page.getByText(/dcf, wacc, multiples cross-check, equity bridge and sensitivity/i)).toBeVisible();
});

test("a stalled report-status request times out and resumes automatically", async ({ page }) => {
  test.setTimeout(70_000);
  await page.clock.install();
  const reportId = 987656;
  let statusRequests = 0;
  let releaseStatus!: () => void;
  const statusGate = new Promise<void>((resolve) => { releaseStatus = resolve; });
  await reachValuationReview(page, "Stalled Status Test Ltd");
  await page.route("**/api/backend/wizard/draft*", async (route) => {
    if (route.request().method() === "PUT") await route.fulfill({ json: { saved: true } });
    else await route.continue();
  });
  await page.route("**/api/backend/wizard/report/checkout", (route) =>
    route.fulfill({ json: { report_id: reportId, status: "queued", checkout_url: null } }));
  await page.route(`**/api/backend/wizard/report/${reportId}/status`, async (route) => {
    statusRequests += 1;
    // Leave the first request pending until the application aborts it.
    if (statusRequests === 1) return;
    await statusGate;
    await route.fulfill({ json: {
      id: reportId, report_type: "valuation_advisory", status: "generating",
      error_message: null, created_at: "2026-11-14T00:00:00Z", completed_at: null,
      demo_mode: false, generation_mode: "evidence",
    } });
  });
  await page.getByRole("button", { name: /continue to valuation questions/i }).click();
  await completeAdditionalQuestionsAsUnknown(page);
  await expect.poll(() => statusRequests).toBeGreaterThanOrEqual(1);
  await page.clock.fastForward(21_000);
  try {
    await expect(page.getByRole("alert").filter({ hasText: "We couldn't update the report status" }))
      .toBeVisible({ timeout: 30_000 });
  } finally {
    releaseStatus();
  }
  await page.clock.fastForward(4_000);
  await expect(page.getByRole("heading", { name: "Preparing your valuation report" })).toBeVisible({ timeout: 10_000 });
  await expect(page.getByText("Status: Building report")).toBeVisible();
  expect(statusRequests).toBeGreaterThanOrEqual(2);
});

test("released report status shows published headline figures", async ({ page }) => {
  const reportId = 987654;
  await reachValuationReview(page, "Headline Figures Example Ltd");
  await page.route("**/api/backend/wizard/draft*", async (route) => {
    if (route.request().method() === "PUT") await route.fulfill({ json: { saved: true } });
    else await route.continue();
  });
  await page.route("**/api/backend/wizard/report/checkout", async (route) => {
    await route.fulfill({ json: { report_id: reportId, status: "queued", checkout_url: null } });
  });
  await page.route(`**/api/backend/wizard/report/${reportId}/status`, async (route) => {
    await route.fulfill({ json: {
      id: reportId, report_type: "valuation_advisory", status: "done", delivery_status: "released",
      created_at: "2026-11-14T00:00:00Z", completed_at: "2026-11-14T00:01:00Z",
      report_glance: {
        currency: "NZD",
        headers: ["Indicative valuation", "High valuation", "Midpoint", "Low valuation"],
        rows: [["Indicative equity value after marketability discount", "$110", "$90", "$70"]],
      },
    } });
  });
  await page.getByRole("button", { name: /continue to valuation questions/i }).click();
  await completeAdditionalQuestionsAsUnknown(page);
  const glance = page.getByRole("region", { name: "Published headline figures" });
  await expect(glance).toBeVisible({ timeout: 30000 });
  await expect(glance.getByText("$90", { exact: true })).toBeVisible();
  await expect(glance.getByText("Midpoint")).toBeVisible();
  await expect(glance.getByText("Monetary amounts are in New Zealand dollars (NZD).")).toBeVisible();
  await expect(glance).toContainText("full basis, assumptions and limitations");
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(glance.getByText("$90", { exact: true })).toBeVisible();
  await expectNoHorizontalOverflow(page);
});

test("temporary report-status outages are explained and can be checked again", async ({ page }) => {
  const reportId = 987655;
  let statusRequests = 0;
  let allowStatusResponse = false;
  let reportFinished = false;
  let accessRevoked = false;

  await reachValuationReview(page, "Status Recovery E2E Ltd");
  await page.route("**/api/backend/wizard/draft*", async (route) => {
    if (route.request().method() === "PUT") {
      await route.fulfill({ json: { saved: true } });
      return;
    }
    await route.continue();
  });
  await page.route("**/api/backend/wizard/report/checkout", async (route) => {
    await route.fulfill({ json: { report_id: reportId, status: "queued", checkout_url: null } });
  });
  await page.route(`**/api/backend/wizard/report/${reportId}/status`, async (route) => {
    statusRequests += 1;
    if (accessRevoked) {
      await route.fulfill({ status: 404, json: { detail: "Report not found" } });
      return;
    }
    if (!allowStatusResponse) {
      await route.fulfill({ status: 503, json: { detail: "temporary service issue" } });
      return;
    }
    await route.fulfill({ json: {
      id: reportId,
      report_type: "valuation_advisory",
      status: reportFinished ? "done" : "generating",
      error_message: null,
      created_at: "2026-11-14T00:00:00Z",
      completed_at: null,
      demo_mode: false,
      generation_mode: "evidence",
    } });
  });

  await page.getByRole("button", { name: /continue to valuation questions/i }).click();
  await completeAdditionalQuestionsAsUnknown(page);

  await expect(page.getByRole("heading", { name: "Report status temporarily unavailable" })).toBeVisible();
  const statusWarning = page.getByRole("alert").filter({ hasText: "We couldn't update the report status" });
  await expect(statusWarning).toContainText("Your application is saved");
  await expect(page.getByText("Status: Unavailable")).toBeVisible();

  allowStatusResponse = true;
  await statusWarning.getByRole("button", { name: "Check status again" }).click();
  await expect(page.getByRole("heading", { name: "Preparing your valuation report" })).toBeVisible();
  await expect(page.getByText("Status: Building report")).toBeVisible();
  await expect.poll(() => statusRequests).toBeGreaterThanOrEqual(2);
  await expect(page.getByRole("alert").filter({ hasText: "We couldn't update the report status" })).toHaveCount(0);
  await page.getByRole("button", { name: "Check status now" }).click();
  await expect.poll(() => statusRequests).toBeGreaterThanOrEqual(3);
  accessRevoked = true;
  await page.getByRole("button", { name: "Check status now" }).click();
  await expect(page.getByRole("heading", { name: "Report unavailable" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Back to my reports" })).toBeVisible();
  const stoppedAt = statusRequests;
  await page.evaluate(() => window.dispatchEvent(new Event("focus")));
  await page.waitForTimeout(3500);
  expect(statusRequests).toBe(stoppedAt);
  accessRevoked = false;
  reportFinished = true;
  await page.getByRole("button", { name: "Check access again" }).click();
  await expect(page.getByRole("link", { name: "Open report" })).toBeVisible();
});

test("an unresolved valuation industry can be corrected without uploading accounts or re-entering answers", async ({ page }) => {
  await reachValuationReview(page, "Industry Review Ltd");
  const submissions: Array<Record<string, unknown>> = [];
  await page.route("**/api/backend/wizard/report/checkout", async (route) => {
    submissions.push(route.request().postDataJSON());
    await route.fulfill({ json: { report_id: 987656, status: "queued", checkout_url: null } });
  });
  await page.route("**/api/backend/wizard/report/987656/status", async (route) => {
    await route.fulfill({ json: {
      id: 987656, report_type: "valuation_advisory", status: "failed", demo_mode: false,
      error_message: "Private-company beta needs a confirmed Damodaran industry. Review the industry selection.",
    } });
  });
  await page.getByRole("button", { name: /continue to valuation questions/i }).click();
  await completeAdditionalQuestionsAsUnknown(page);
  await expect(page.getByRole("alert").filter({ hasText: "confirmed Damodaran industry" })).toBeVisible();
  await page.getByRole("button", { name: /review details using these accounts/i }).click();
  await expect(page.getByLabel(/^purpose/i)).toHaveValue("understand_value");
  await expect(page.getByLabel(/owner or a key person/i)).toHaveValue("shared");
  await expect(page.getByLabel(/largest customer/i)).toHaveValue("10_to_25");
  await expect(page.getByLabel(/predictable is revenue/i)).toHaveValue("mixed");
  await expect(page.getByLabel(/revenue outlook/i)).toHaveValue("not_sure");
  await page.getByText("Optional: strengthen the report evidence", { exact: true }).click();
  await page.getByLabel(/valuation industry for review/i).selectOption("Business & Consumer Services");
  await page.getByLabel(/why does this industry fit/i).fill("The business provides repair services.");
  await expect(page.getByRole("status").filter({ hasText: "Saved to your account." })).toBeVisible();
  await page.reload();
  await expect(page.getByLabel(/^purpose/i)).toHaveValue("understand_value");
  await page.getByText("Optional: strengthen the report evidence", { exact: true }).click();
  await expect(page.getByLabel(/valuation industry for review/i)).toHaveValue("Business & Consumer Services");
  await expect(page.getByLabel(/why does this industry fit/i)).toHaveValue("The business provides repair services.");
  await page.getByLabel(/valuation industry for review/i).selectOption("Auto Parts");
  await expect(page.getByLabel(/why does this industry fit/i)).toHaveValue("");
  await page.getByLabel(/valuation industry for review/i).selectOption("Business & Consumer Services");
  await page.getByLabel(/why does this industry fit/i).fill("The business provides repair services.");
  await page.getByRole("button", { name: /review earnings adjustments/i }).click();
  await page.getByRole("button", { name: /continue to valuation questions/i }).click();
  await completeAdditionalQuestionsAsUnknown(page);
  await expect.poll(() => submissions.length).toBe(2);
  expect(submissions[1].company_id).toEqual(submissions[0].company_id);
  expect(submissions[1].source_document_ids).toEqual(submissions[0].source_document_ids);
  expect(submissions[1].intake_answers).toMatchObject({
    damodaran_industry: "Business & Consumer Services", damodaran_industry_rationale: "The business provides repair services.",
  });
});

test("adviser financing assumptions are validated and sent with valuation intake", async ({ page }) => {
  await reachValuationReview(page, "Financing Review Ltd");
  await page.getByText("Optional: adviser financing assumptions").click();
  await page.getByLabel("Financing basis").selectOption("market_value_financed");
  await page.getByRole("button", { name: /continue to valuation questions/i }).click();
  await expect(page.getByText(/enter a positive target debt\/equity percentage/i)).toBeVisible();
  await page.getByLabel(/target market-value debt \/ equity/i).fill("40");
  await page.getByLabel("Pre-tax cost of debt (%)").fill("8");
  await page.getByLabel("Forecast and financing tax rate (%)").fill("25");
  await page.getByLabel("Financing source date").fill("2026-11-01");
  await page.getByLabel("Source and basis").fill("Synthetic market-value assessment and lender quote.");
  await page.getByLabel(/I checked the target market values/i).check();
  await page.getByLabel("Financing basis").selectOption("all_equity");
  await page.getByLabel("Financing basis").selectOption("market_value_financed");
  await expect(page.getByLabel(/target market-value debt \/ equity/i)).toHaveValue("40");
  await expect(page.getByLabel(/I checked the target market values/i)).toBeChecked();
  const submissions: Array<Record<string, unknown>> = [];
  await page.route("**/api/backend/wizard/report/{checkout,generate}", async (route) => {
    submissions.push(route.request().postDataJSON());
    await route.fulfill({ status: 422, json: { detail: "Synthetic intake captured for verification." } });
  });
  await page.getByRole("button", { name: /continue to valuation questions/i }).click();
  await completeAdditionalQuestionsAsUnknown(page);
  await expect.poll(() => submissions.length).toBe(1);
  expect(submissions[0].intake_answers).toMatchObject({
    valuation_financing: {
      basis: "market_value_financed", target_de_pct: 40, cost_of_debt_pct: 8, tax_pct: 25,
      source: "Synthetic market-value assessment and lender quote.", as_of: "2026-11-01", confirmed: true,
    },
  });
});

test("adviser working capital is validated and sent as a forecast assumption", async ({ page }) => {
  test.slow();
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.readiness.valuation_advisory.working_capital_review_required = true;
    await route.fulfill({ response, json: body });
  });
  await reachValuationReview(page, "Working Capital Review Ltd", undefined, 60_000);
  await expect(page.getByText("Review the working-capital assumption")).toBeVisible();
  await expect(page.getByText(/Enter 0% only if the evidence supports it/)).toBeVisible();
  await expect(page.getByLabel("Working-capital basis")).toHaveValue("adviser_estimate");
  await expect(page.getByRole("option", { name: "Statement-based ratio" })).toHaveJSProperty("disabled", true);
  await page.getByRole("button", { name: /continue to valuation questions/i }).click();
  await expect(page.getByText(/enter forecast operating working capital between/i)).toBeVisible();
  await page.getByLabel("Operating working capital / revenue (%)").fill("-5.25");
  await page.getByLabel("Working-capital source date").fill("2026-11-01");
  await page.getByLabel("Working-capital source and basis").fill("Fictional operating balance budget reviewed.");
  await page.getByLabel(/I checked that the forecast ratio excludes/i).check();
  await expect(page.getByLabel("Operating working capital / revenue (%)")).toHaveValue("-5.25");
  await expect(page.getByLabel(/I checked that the forecast ratio excludes/i)).toBeChecked();
  const submissions: Array<Record<string, unknown>> = [];
  await page.route("**/api/backend/wizard/report/{checkout,generate}", async (route) => {
    submissions.push(route.request().postDataJSON());
    await route.fulfill({ status: 422, json: { detail: "Synthetic intake captured for verification." } });
  });
  await page.getByRole("button", { name: /continue to valuation questions/i }).click();
  await completeAdditionalQuestionsAsUnknown(page);
  await expect.poll(() => submissions.length).toBe(1);
  expect(submissions[0].intake_answers).toMatchObject({
    valuation_working_capital: {
      ratio_pct: -5.25, source: "Fictional operating balance budget reviewed.", as_of: "2026-11-01", confirmed: true,
    },
  });
});
