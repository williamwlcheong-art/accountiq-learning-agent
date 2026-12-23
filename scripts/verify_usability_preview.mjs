/** Smoke-test a running loopback usability sandbox with fictional statements. */
import assert from "node:assert/strict";
import { randomBytes } from "node:crypto";
import { createRequire } from "node:module";
import { readFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const require = createRequire(path.join(root, "web/package.json"));
const { chromium, expect } = require("@playwright/test");
const axe = require("axe-core");
const url = new URL(process.argv[2] || "http://127.0.0.1:3000");
assert.equal(url.protocol, "http:");
assert.equal(url.hostname, "127.0.0.1", "Use the loopback usability sandbox only.");
assert.ok(!(process.argv.includes("--report") && process.argv.includes("--credit")), "Choose one report type per run.");
assert.ok(!(process.argv.includes("--compare") && process.argv.includes("--credit")), "Compare valuation reports only.");
const browser = await chromium.launch({ headless: true });
const context = await browser.newContext({ baseURL: url.origin, acceptDownloads: true });
await context.route("**/*", (route) => new URL(route.request().url()).origin === url.origin
  ? route.continue() : route.abort());
const page = await context.newPage();
page.setDefaultTimeout(90_000);
const accessibilityIssues = [];
async function auditAccessibility(label, target = page) {
  if (!process.argv.includes("--audit")) return;
  await target.addScriptTag({ content: axe.source });
  const violations = await target.evaluate(async () => {
    const results = await window.axe.run(document, { runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"] } });
    return results.violations.map(({ id, nodes }) => ({ id, targets: nodes.map(({ target }) => target) }));
  });
  if (violations.length) accessibilityIssues.push({ screen: label, violations });
}
async function completeInterview() {
  const interview = page.locator(".adaptive-interview");
  await expect(interview).toBeVisible();
  for (let group = 0; group < 8; group += 1) {
    const reviewHeading = page.getByRole("heading", { name: "Review what the report can support" });
    const next = interview.getByRole("button", { name: /^continue$/i });
    await expect(reviewHeading.or(next).first()).toBeVisible({ timeout: 60_000 });
    if (await reviewHeading.isVisible()) break;
    const unknowns = interview.locator('.interview-unknown input[type="checkbox"]');
    for (let i = 0; i < await unknowns.count(); i += 1) await unknowns.nth(i).check();
    const heading = await interview.locator("h1").textContent();
    await next.click();
    await expect(interview.locator("h1")).not.toHaveText(heading ?? "");
  }
  await page.getByRole("button", { name: "Prepare preliminary draft with gaps" }).click();
}
async function prepareValuation() {
  await page.getByRole("button", { name: /valuation advisory/i }).click();
  await page.getByLabel(/Include this recalculated scenario as an appendix/).check();
  await page.getByRole("button", { name: /^continue/i }).click();
  await page.getByLabel(/^purpose/i).selectOption("understand_value");
  await page.getByLabel(/owner or a key person/i).selectOption("shared");
  await page.getByLabel(/largest customer/i).selectOption("10_to_25");
  await page.getByLabel(/predictable is revenue/i).selectOption("mixed");
  await page.getByLabel(/revenue outlook/i).selectOption("not_sure");
  await page.getByRole("button", { name: /review earnings adjustments/i }).click();
  await page.getByRole("button", { name: /continue to valuation questions/i }).click();
  await completeInterview();
  const link = page.getByRole("link", { name: /open report/i });
  await expect(link).toBeVisible({ timeout: 180_000 });
  const reportUrl = new URL(await link.getAttribute("href"), url.origin);
  assert.equal(reportUrl.origin, url.origin);
  return reportUrl;
}
try {
  await page.goto("/");
  if (process.argv.includes("--contact") || process.argv.includes("--contact-only")) {
    const expected = process.env.ACCOUNTIQ_USABILITY_TEST_ENQUIRY_EMAIL?.trim();
    assert.ok(expected, "Set the local test enquiry address before checking drafts.");
    async function checkDraft(link) {
      await expect(link).toBeVisible();
      const href = await link.getAttribute("href");
      assert.ok(href?.startsWith("mailto:"), "Expected an unsent email draft link.");
      const draft = new URL(href);
      assert.ok(decodeURIComponent(draft.pathname) === expected, "Draft recipient does not match the local test address.");
      assert.match(draft.searchParams.get("body") ?? "", /will not attach financial statements/i);
    }
    await checkDraft(page.getByRole("link", { name: "Preview the unsent enquiry draft" }));
    await page.goto("/pilot");
    await checkDraft(page.getByRole("link", { name: "Ask about a private pilot" }));
    await page.goto("/");
    console.log("Local enquiry draft links verified without sending email.");
  }
  if (!process.argv.includes("--contact-only")) {
  await auditAccessibility("homepage");
  const link = page.getByRole("link", { name: "Download fictional statement sample (PDF)", exact: true });
  await expect(link).toBeVisible();
  const [download] = await Promise.all([page.waitForEvent("download"), link.click()]);
  const file = await readFile(await download.path());
  await page.goto("/login");
  await page.getByRole("button", { name: "Create account", exact: true }).click();
  await page.getByLabel(/email address/i).fill(`preview-${randomBytes(8).toString("hex")}@example.invalid`);
  const password = randomBytes(24).toString("hex");
  await page.getByLabel(/^password$/i).fill(password);
  await page.getByLabel(/confirm password/i).fill(password);
  await page.getByRole("button", { name: "Create account", exact: true }).click();
  await expect(page).toHaveURL(/\/(wizard|workspace)$/);
  if (new URL(page.url()).pathname === "/workspace") await page.goto("/wizard");
  await expect(page.getByRole("status").filter({ hasText: "Local test workspace" }))
    .toContainText("Use fictional statements and business details only.");
  await page.getByText("What happens after I continue?", { exact: true }).click();
  await expect(page.getByText(/review the extracted figures against the originals/i)).toBeVisible();
  await page.getByText("What happens after I continue?", { exact: true }).click();
  await page.getByLabel(/business name/i).fill("Fictional Workshop Limited");
  await page.locator("input[type=file]").setInputFiles({ name: download.suggestedFilename(), mimeType: "application/pdf", buffer: file });
  await page.getByRole("button", { name: /continue/i }).click();
  const review = page.locator(".extraction-review");
  await review.waitFor({ state: "visible", timeout: 240_000 });
  await expect(review.getByText("Reporting scale needs confirmation")).toBeVisible();
  await review.getByLabel("Scale shown on the statement").selectOption("whole");
  await review.getByRole("button", { name: "I checked this statement; confirm its scale" }).click();
  await expect(review.getByRole("status").filter({ hasText: "Scale confirmation saved" })).toBeVisible();
  const picture = page.getByRole("region", { name: "Your financial picture" });
  await expect(picture).toBeVisible();
  await expect(picture.getByRole("group", { name: "Reported financial statement figures" })).toContainText("1,440,000");
  const movements = picture.getByRole("region", { name: "Year-on-year movements" });
  await expect(movements).toBeVisible();
  await expect(picture.getByText(/prior cutoff is unconfirmed/i)).toBeVisible();
  await expect(movements.getByRole("row", { name: "Cash and bank" })).toContainText("15,000.00");
  await auditAccessibility("financial review");
  await page.getByRole("button", { name: "Open financial scenario model" }).click();
  const scenario = page.getByLabel("Financial scenario model");
  await expect(scenario.getByLabel("Base annual revenue")).toHaveValue("1440000");
  await expect(scenario.getByLabel("Base annual EBITDA")).toHaveValue("210000");
  const inputs = {
    operating_working_capital: "120000", opening_operating_current_assets: "260000",
    opening_operating_current_liabilities: "140000", revenue_growth_pct: "5", cash_tax_rate_pct: "28",
    capex_pct: "3", interest_rate_pct: "8.5", annual_principal_repayment: "20000",
    operating_working_capital_pct: String(120000 / 1440000 * 100),
    operating_current_assets_pct: String(260000 / 1440000 * 100),
    operating_current_liabilities_pct: String(140000 / 1440000 * 100),
  };
  for (const [name, value] of Object.entries(inputs)) await scenario.locator(`input[name="${name}"]`).fill(value);
  await scenario.getByLabel("Compare a downside sensitivity").check();
  await scenario.getByLabel("Revenue growth reduction (percentage points)").fill("5");
  await scenario.getByLabel("EBITDA margin reduction (percentage points)").fill("2");
  await scenario.getByLabel("Annual interest-rate increase (percentage points)").fill("2");
  await scenario.getByRole("button", { name: "Run financial scenario" }).click();
  const results = scenario.getByLabel("Cash-flow scenario results");
  await expect(results.getByRole("row", { name: /closing cash position/i }).first()).toContainText("171,204");
  const comparison = results.getByRole("table", { name: "Base and downside sensitivity comparison" });
  await expect(comparison.getByRole("row", { name: /closing cash/i }).locator("td").nth(3)).toContainText("148,636");
  await results.getByText("Explore monthly cash timing", { exact: true }).click();
  const funding = results.getByRole("region", { name: "Three-year funding overview" });
  await expect(funding.getByRole("row", { name: /Base case/ })).toBeVisible();
  await expect(funding.getByRole("row", { name: /Downside sensitivity/ })).toBeVisible();
  await auditAccessibility("forecast results");
  const [workbook] = await Promise.all([
    page.waitForEvent("download"), results.getByRole("button", { name: "Download editable Excel model" }).click(),
  ]);
  assert.equal((await readFile(await workbook.path())).subarray(0, 4).toString("hex"), "504b0304");
  await expect.poll(async () => {
    const response = await page.request.get("/api/backend/wizard/draft");
    const draft = await response.json();
    return Boolean(draft.draft_revision > 0 && draft.financial_scenario?.result?.downside_sensitivity && draft.financial_scenario?.calculation_payload);
  }).toBe(true);
  await page.goto("/workspace");
  await page.getByRole("link", { name: "Resume saved application" }).click();
  const resumed = page.getByLabel("Financial scenario model");
  await expect(resumed.getByText("Your saved scenario and calculated results have been restored.")).toBeVisible();
  await expect(resumed.getByLabel("Revenue growth reduction (percentage points)")).toHaveValue("5");
  await expect(resumed.getByRole("table", { name: "Base and downside sensitivity comparison" })
    .getByRole("row", { name: /closing cash/i }).locator("td").nth(3)).toContainText("148,636");
  await auditAccessibility("resumed workspace");
  if (process.argv.includes("--report") || process.argv.includes("--compare")) {
    const reportUrl = await prepareValuation();
    const report = await page.request.get(reportUrl.href);
    assert.equal(report.status(), 200);
    const html = await report.text();
    assert.match(html, /Management Financial Scenario \(Illustrative\)/i);
    assert.match(html, /148,636/);
    assert.match(html, /Fictional Workshop Limited/);
    assert.match(reportUrl.pathname, /\/view$/);
    const pdfUrl = new URL(reportUrl);
    pdfUrl.pathname = pdfUrl.pathname.replace(/\/view$/, "/pdf");
    const pdf = await page.request.get(pdfUrl.href, { timeout: 180_000 });
    assert.equal(pdf.status(), 200);
    assert.equal((await pdf.body()).subarray(0, 5).toString(), "%PDF-");
    if (process.argv.includes("--audit")) {
      const reportPage = await context.newPage();
      await reportPage.goto(reportUrl.href);
      await auditAccessibility("valuation report", reportPage);
      await reportPage.close();
    }
    if (process.argv.includes("--compare")) {
      await page.getByRole("button", { name: "Prepare another report from these accounts" }).click();
      const secondUrl = await prepareValuation();
      const reportId = (link) => {
        const match = link.pathname.match(/\/report\/(\d+)\/view$/);
        assert.ok(match, "Expected an authenticated report URL.");
        return match[1];
      };
      const first = reportId(reportUrl), second = reportId(secondUrl);
      assert.notEqual(first, second);
      await page.goto("/account");
      const history = page.getByRole("region", { name: "My reports" });
      await history.getByLabel(`Select report #${first} for comparison`).check();
      await history.getByLabel(`Select report #${second} for comparison`).check();
      const responsePromise = page.waitForResponse((response) => response.url().includes("/wizard/report-comparison?"));
      await history.getByRole("button", { name: "Compare selected reports" }).click();
      const comparisonResponse = await responsePromise;
      assert.equal(comparisonResponse.status(), 200);
      const comparison = await comparisonResponse.json();
      assert.equal(comparison.reports.length, 2);
      assert.ok(comparison.equity_change_nzd, "Expected an explicitly NZD-based comparison.");
      for (const [scenario, change] of Object.entries(comparison.equity_change_nzd)) {
        const amounts = comparison.reports.map((report) => {
          const cell = report.rows[scenario].at(-1);
          assert.match(cell, /^\$-?[\d,]+$/, "Expected a published whole-dollar equity value.");
          return Number(cell.slice(1).replaceAll(",", ""));
        });
        assert.equal(change, amounts[1] - amounts[0], `Incorrect equity change for ${scenario}.`);
      }
      assert.equal(Object.keys(comparison.equity_change_nzd).length, 6);
      const table = history.getByRole("table");
      await expect(table).toContainText("DCF - midpoint");
      await expect(table).toContainText("Indicated equity value");
      await expect(table.getByRole("columnheader", { name: "Equity change · NZD" })).toBeVisible();
    }
  }
  if (process.argv.includes("--credit")) {
    await page.getByRole("button", { name: /bank credit paper/i }).click();
    await page.getByLabel(/Include this recalculated scenario as an appendix/).check();
    const scope = page.getByRole("group", { name: "Credit paper debt scope" });
    await expect(scope).toBeVisible();
    await scope.getByLabel("Requested facility in this scenario").selectOption("excluded");
    await scope.getByLabel("Existing debt in this scenario").selectOption("all");
    await scope.getByLabel("Debt scope supporting reference (optional)").fill("Fictional lender schedule");
    await page.getByRole("button", { name: /^continue/i }).click();
    await page.getByRole("button", { name: /continue to lending questions/i }).click();
    await page.getByLabel(/what is the debt for/i).fill("Fictional equipment and working capital");
    await page.getByLabel(/facility amount requested/i).fill("250000");
    await page.getByLabel(/term of debt/i).fill("5");
    await page.getByLabel(/conservative funding cost/i).fill("8.5");
    await page.getByLabel(/repayment profile/i).selectOption("interest_only_then_amortising");
    await page.getByLabel(/interest-only period \(whole years\)/i).fill("2");
    await page.getByLabel(/can the debt be secured/i).selectOption("fleet_and_property");
    await page.getByLabel(/lvr \/ advance rate/i).fill("60");
    await page.getByLabel(/estimated security value/i).fill("450000");
    await page.getByLabel(/security notes/i).fill("Fictional security, subject to verification.");
    await page.getByRole("button", { name: /continue to credit questions/i }).click();
    await completeInterview();
    const link = page.getByRole("link", { name: /open report/i });
    await expect(link).toBeVisible({ timeout: 180_000 });
    const reportUrl = new URL(await link.getAttribute("href"), url.origin);
    assert.equal(reportUrl.origin, url.origin);
    const report = await page.request.get(reportUrl.href);
    assert.equal(report.status(), 200);
    const html = await report.text();
    assert.match(html, /Management Financial Scenario \(Illustrative\)/i);
    assert.match(html, /Fictional lender schedule/);
    assert.match(html, /Debt scope is user-reported and has not been independently verified/i);
    assert.match(html, /148,636/);
    assert.match(html, /Fictional Workshop Limited/);
    assert.match(reportUrl.pathname, /\/view$/);
    const pdfUrl = new URL(reportUrl);
    pdfUrl.pathname = pdfUrl.pathname.replace(/\/view$/, "/pdf");
    const pdf = await page.request.get(pdfUrl.href, { timeout: 180_000 });
    assert.equal(pdf.status(), 200);
    assert.equal((await pdf.body()).subarray(0, 5).toString(), "%PDF-");
  }
  await page.setViewportSize({ width: 390, height: 844 });
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth), false);
  await auditAccessibility("mobile final screen");
  if (accessibilityIssues.length) throw new Error(`Accessibility violations: ${JSON.stringify(accessibilityIssues)}`);
  console.log(`Preview smoke passed: OCR, forecasts, Excel export, saved recovery and mobile layout${process.argv.includes("--compare") ? ", plus two-report comparison" : process.argv.includes("--report") ? ", plus valuation appendix" : process.argv.includes("--credit") ? ", plus credit appendix" : ""}.`);
  }
} catch (error) {
  if (process.env.ACCOUNTIQ_PREVIEW_FAILURE_SCREENSHOT) {
    await page.screenshot({ path: process.env.ACCOUNTIQ_PREVIEW_FAILURE_SCREENSHOT, fullPage: true }).catch(() => undefined);
  }
  throw error;
} finally {
  await browser.close();
}
