/** Real-file browser acceptance; never installs route mocks or seeds reports.
 * Start isolated FastAPI + production Next servers in evidence mode first.
 * Usage: node scripts/verify_accounts_browser.mjs --spec PRIVATE.json
 *   --url http://localhost:3007 --output PRIVATE_DIR [--runtime WEB_DIR]
 * The runtime directory must contain the project's installed Playwright version.
 */
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { randomBytes } from "node:crypto";
import fs from "node:fs/promises";
import path from "node:path";
import { parseArgs } from "node:util";

const { values } = parseArgs({ options: {
  spec: { type: "string" }, url: { type: "string" }, output: { type: "string" }, runtime: { type: "string" },
  resume: { type: "boolean", default: false },
} });
assert(values.spec && values.url && values.output, "Provide --spec, --url and --output");
assert(["localhost", "127.0.0.1"].includes(new URL(values.url).hostname), "Use an isolated local application");
const output = path.resolve(values.output);
await fs.mkdir(output, { recursive: true });
const spec = JSON.parse(await fs.readFile(values.spec, "utf8"));
const require = createRequire(path.join(path.resolve(values.runtime || "web"), "package.json"));
const { chromium, expect } = require("@playwright/test");
const browser = await chromium.launch({ headless: true });
const context = await browser.newContext({ baseURL: values.url, acceptDownloads: true, viewport: { width: 1440, height: 1000 },
  ...(values.resume ? { storageState: path.join(output, "private-session.json") } : {}) });
const page = await context.newPage();
page.setDefaultTimeout(30_000);
const errors = [];
page.on("pageerror", error => errors.push(error.message));
const result = { status: "running", mode: "evidence", mocked_routes: false, cases: [] };
const save = (name, data) => fs.writeFile(path.join(output, name), JSON.stringify(data, null, 2));

try {
  // One multi-year case exercises both customer journeys; API acceptance covers
  // every original case and checks the source-to-figure and website tie-outs.
  const client = spec.cases[0];
  const email = `browser-${randomBytes(8).toString("hex")}@example.invalid`;
  const password = randomBytes(24).toString("base64url");
  if (!values.resume) {
  await page.goto("/login");
  await page.getByRole("button", { name: /^create account$/i }).click();
  await page.getByLabel(/email address/i).fill(email);
  await page.getByLabel(/^password$/i).fill(password);
  await page.getByLabel(/confirm password/i).fill(password);
  await page.getByRole("button", { name: /^create account$/i }).click();
  await expect(page).toHaveURL(/\/wizard$/);
  await context.storageState({ path: path.join(output, "private-session.json") });
  }

  let repeated = false;
  for (const [reportType, answers] of Object.entries(client.intake_answers)) {
    await page.goto("/wizard");
    let upload;
    if (values.resume || repeated) {
      upload = JSON.parse(await fs.readFile(path.join(output, "upload.json"), "utf8"));
      const reuse = page.getByRole("button", { name: "Prepare another report from these accounts", exact: true });
      await expect(page.getByRole("status").filter({ hasText: "Saved to your account." })).toBeVisible();
      if (await reuse.isVisible()) await reuse.click();
      else {
        // A failed check may have left the saved draft partway through intake.
        const correct = page.getByRole("button", { name: "Review details using these accounts", exact: true });
        if (await correct.isVisible()) await correct.click();
        for (let attempt = 0; attempt < 8 && await page.getByRole("button", { name: /^Back(?: to research setup)?$/i }).isVisible(); attempt++) {
          await page.getByRole("button", { name: /^Back(?: to research setup)?$/i }).click();
        }
      }
    } else {
    await page.getByLabel(/business name/i).fill(client.business_name);
    await page.setInputFiles('input[type="file"]', client.files);
    const uploaded = page.waitForResponse(response => response.url().endsWith("/wizard/upload") && response.request().method() === "POST");
    await page.getByRole("button", { name: /continue/i }).click();
    const uploadResponse = await uploaded;
    assert.equal(uploadResponse.status(), 201);
    upload = await uploadResponse.json();
    await save("upload.json", upload);
    }
    assert.equal(upload.demo_mode, false);
    const reviewSummary = page.locator("summary").filter({ hasText: /^Review account classifications$/ });
    await expect(reviewSummary).toBeVisible({ timeout: 900_000 });
    if (client.expected_summary) {
      const snapshot = page.getByRole("region", { name: "Your financial picture" });
      for (const amount of client.expected_summary) await expect(snapshot).toContainText(amount);
      await page.screenshot({ path: path.join(output, `${reportType}-financial-review.png`), fullPage: true });
      await page.setViewportSize({ width: 390, height: 844 });
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth), false, "Financial review must fit a phone screen");
      await page.screenshot({ path: path.join(output, `${reportType}-financial-mobile.png`), fullPage: true });
      await page.setViewportSize({ width: 1440, height: 1000 });
    }
    await reviewSummary.click();
    await page.getByLabel(/Show already classified lines too/i).check();
    let confirmed = 0;
    for (const documentId of upload.document_ids) {
      const response = await page.request.get(`/api/backend/wizard/document/${documentId}/line-items`);
      assert.equal(response.status(), 200);
      const review = await response.json();
      const source = await page.request.get(`/api/backend/wizard/document/${documentId}/source`);
      assert.equal(source.status(), 200);
      assert.equal(source.headers()["content-type"], "application/pdf");
      const section = page.locator("details section").filter({ has: page.getByRole("heading", { name: review.filename, exact: true }) });
      for (const line of review.line_items) {
        const mapping = client.classifications.find(mapping => ["raw_label", "statement", "section"].every(key => line[key] === mapping[key]));
        if (!mapping) continue;
        if (repeated) {
          assert.equal(line.canonical_key, mapping.canonical_key);
          assert.equal(line.mapping_status, "confirmed");
        } else {
          await section.locator(`tr[data-line-index="${line.line_index}"] select`).selectOption(mapping.canonical_key);
        }
        confirmed++;
      }
      if (!repeated && await section.getByRole("button", { name: /Confirm classifications/ }).isEnabled()) {
        const saved = page.waitForResponse(response => response.url().endsWith(`/document/${documentId}/mappings`) && response.request().method() === "POST");
        await section.getByRole("button", { name: /Confirm classifications/ }).click();
        assert.equal((await saved).status(), 200);
        await expect(section.getByRole("button", { name: /Confirm classifications/ })).toBeDisabled();
      }
    }
    assert(confirmed > 0, "Original case must exercise confirmed classifications");
    await reviewSummary.click();
    let finalReview = null;
    for (let reviewRound = 0; reviewRound < 10; reviewRound += 1) {
      const sourceChoices = page.locator('select[id^="financial-conflict-"]');
      for (let index = 0; index < await sourceChoices.count(); index++) {
        const select = sourceChoices.nth(index);
        const conflictId = (await select.getAttribute("id")).replace(/^financial-conflict-/, "");
        const row = select.locator("xpath=ancestor::tr");
        const period = (await row.locator("td").nth(1).innerText()).trim();
        const filename = client.preferred_sources?.[conflictId] ?? client.preferred_sources?.[period];
        assert(filename, `Missing explicit source choice for ${conflictId}`);
        const option = select.locator("option").filter({ hasText: filename });
        assert.equal(await option.count(), 1, `Expected one source matching ${filename} for ${conflictId}`);
        await select.selectOption(await option.getAttribute("value"));
      }
      const confirmSources = page.getByRole("button", { name: /Continue with selected figures/ });
      if (!await confirmSources.isVisible()) break;
      const reviewed = page.waitForResponse(response => response.url().endsWith("/wizard/financial-review") && response.request().method() === "POST");
      await confirmSources.click();
      const response = await reviewed;
      assert.equal(response.status(), 200, await response.text());
      finalReview = await response.json();
      if (!finalReview.unresolved_conflict_ids.length && !finalReview.invalid_override_ids.length) break;
      assert(reviewRound < 9, `Financial-source review did not converge: ${finalReview.unresolved_conflict_ids}`);
    }
    assert(!finalReview || (!finalReview.unresolved_conflict_ids.length && !finalReview.invalid_override_ids.length),
      `Financial-source review remains unresolved: ${finalReview?.unresolved_conflict_ids}`);
    await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible({ timeout: 15_000 });
    await page.getByRole("button", { name: reportType === "valuation_advisory" ? /Valuation Advisory/i : /Bank Credit Paper/i }).click();
    await page.getByRole("button", { name: /^Continue/ }).click();

    if (reportType === "valuation_advisory") {
      if (!await page.getByLabel(/^purpose/i).isVisible()) await page.getByRole("button", { name: /^Back(?: to research setup)?$/i }).click();
      await page.getByLabel(/^purpose/i).selectOption(answers.valuation_purpose);
      await page.getByLabel(/owner or a key person/i).selectOption(answers.owner_dependency);
      await page.getByLabel(/largest customer/i).selectOption(answers.customer_concentration);
      await page.getByLabel(/predictable is revenue/i).selectOption(answers.revenue_quality);
      await page.getByLabel(/revenue outlook/i).selectOption(answers.revenue_outlook);
      await page.locator("#company-website").fill(answers.company_website);
      const reviewedIndustry = client.reviewed_valuation_industry;
      if (client.verify_beta_selection || reviewedIndustry) {
        const industry = page.getByRole("combobox", { name: /Reviewed valuation industry/i });
        await expect(industry).toBeEnabled();
        await expect(industry.locator("option")).toHaveCount(95);
        await industry.selectOption(reviewedIndustry || "Business & Consumer Services");
        await expect(page.getByRole("status").filter({ hasText: "Saved to your account." })).toBeVisible();
        await page.reload();
        await expect(industry).toHaveValue(reviewedIndustry || "Business & Consumer Services");
        // The generic beta-selector case verifies persistence but clears the
        // optional choice to exercise automatic classification. A case-specific
        // reviewed_valuation_industry remains selected for that report.
        if (!reviewedIndustry) await industry.selectOption("");
      }
      await page.getByText(/Optional: add private valuation context/i).click();
      await page.getByLabel(/accounts or public research will not show/i).fill(answers.private_context);
      await expect(page.getByRole("status").filter({ hasText: "Saved to your account." })).toBeVisible();
      await page.reload();
      await expect(page.getByLabel(/^purpose/i)).toHaveValue(answers.valuation_purpose);
      await expect(page.locator("#company-website")).toHaveValue(answers.company_website);
      await page.getByRole("button", { name: /Review earnings adjustments/i }).click();
    } else {
      if (!await page.getByLabel(/business website/i).isVisible()) await page.getByRole("button", { name: /^Back(?: to research setup)?$/i }).click();
      await page.getByLabel(/business website/i).fill(answers.company_website);
      await page.getByRole("button", { name: /Continue to lending questions/i }).click();
      await page.getByLabel(/what is the debt for/i).fill(answers.loan_purpose);
      await page.getByLabel(/facility amount requested/i).fill(String(answers.amount_requested));
      await page.getByLabel(/term of debt/i).fill(String(answers.proposed_term_years));
      await page.getByLabel(/conservative funding cost/i).fill(String(answers.conservative_funding_cost_pct));
      await page.getByLabel(/repayment profile/i).selectOption(answers.repayment_profile);
      await page.getByLabel(/can the debt be secured/i).selectOption(answers.security_package);
      await page.getByLabel(/lvr \/ advance rate/i).fill(String(answers.lvr_percent));
      await page.getByLabel(/security notes/i).fill(answers.private_credit_context);
    }
    await page.getByRole("button", { name: /Continue to (valuation|credit) questions/i }).click();
    const interview = page.locator(".adaptive-interview");
    await expect(interview.getByRole("navigation")).toBeVisible({ timeout: 90_000 });
    // Real-account acceptance must not invent private management evidence.
    // A separate labelled fixture case exercises complete budget/debt answers.
    for (let group = 0; group < 8; group += 1) {
      if (await page.getByRole("heading", { name: "Review what the report can support" }).isVisible()) break;
      const unknowns = interview.locator('.interview-unknown input[type="checkbox"]');
      await expect(unknowns.first()).toBeVisible();
      for (let index = 0; index < await unknowns.count(); index += 1) await unknowns.nth(index).check();
      const title = await interview.locator("h1").textContent();
      await interview.getByRole("button", { name: /^Continue$/i }).click();
      await expect(interview.locator("h1")).not.toHaveText(title);
    }
    await expect(page.getByRole("heading", { name: "Review what the report can support" })).toBeVisible();
    const generated = page.waitForResponse(response => response.url().endsWith("/wizard/report/generate") && response.request().method() === "POST");
    await page.getByRole("button", { name: "Prepare preliminary draft with gaps" }).click();
    const generatedResponse = await generated;
    assert.equal(generatedResponse.status(), 201, await generatedResponse.text());
    const job = await generatedResponse.json();
    const reportLink = page.getByRole("link", { name: /Open report/i });
    let status;
    await expect.poll(async () => {
      status = await (await page.request.get(`/api/backend/wizard/report/${job.report_id}/status`)).json();
      return status.status;
    }, { timeout: 180_000, intervals: [1000, 2000, 3000] }).toMatch(/^(done|failed)$/);
    assert.equal(status.status, "done", status.error_message || "Report did not complete");
    await expect(reportLink).toBeVisible();
    assert.equal(status.demo_mode, false);
    assert.equal(status.generation_mode, "evidence");
    assert.equal(status.information_review?.status, "needs_information");
    await page.screenshot({ path: path.join(output, `${reportType}-ready.png`), fullPage: true });
    const downloadEvent = page.waitForEvent("download");
    await page.getByRole("link", { name: /Download PDF/i }).click();
    const download = await downloadEvent;
    const pdfPath = path.join(output, `${reportType}.pdf`);
    await download.saveAs(pdfPath);
    assert((await fs.readFile(pdfPath)).subarray(0, 4).equals(Buffer.from("%PDF")));
    const reportPage = await context.newPage();
    await reportPage.goto(await reportLink.getAttribute("href"));
    await expect(reportPage.locator("body")).toContainText(client.business_name);
    await expect(reportPage.locator("body")).toContainText("published website information");
    for (const text of client.expected_background ?? []) await expect(reportPage.locator("body")).toContainText(text);
    for (const text of client.expected_report_text?.[reportType] ?? []) await expect(reportPage.locator("body")).toContainText(text);
    for (const text of client.forbidden_report_text?.[reportType] ?? []) await expect(reportPage.locator("body")).not.toContainText(text);
    await fs.writeFile(path.join(output, `${reportType}.html`), await reportPage.content());
    await reportPage.screenshot({ path: path.join(output, `${reportType}-view.png`) });
    await reportPage.close();
    await page.getByRole("link", { name: "My reports", exact: true }).click();
    const historyLink = page.locator(`a[href="/reports/${job.report_id}"]`);
    await expect(historyLink).toContainText(client.business_name);
    await historyLink.click();
    await expect(page.getByRole("link", { name: "Download PDF", exact: true })).toBeVisible();
    result.cases.push({ report_type: reportType, report_id: job.report_id, source_files: client.files.length,
      confirmed_lines: confirmed, saved_accounts_reused: repeated || values.resume,
      confirmed_mappings_retained: repeated, history_verified: true,
      draft_refresh_verified: reportType === "valuation_advisory", pdf_bytes: (await fs.stat(pdfPath)).size });
    await save("browser-verification.json", result);
    console.log(`Verified original-file browser journey: ${reportType}`);
    repeated = true;
  }
  assert.deepEqual(errors, []);
  result.status = "passed";
} catch (error) {
  result.status = "failed";
  result.error = String(error);
  await page.screenshot({ path: path.join(output, "failure.png"), fullPage: true }).catch(() => {});
  throw error;
} finally {
  result.page_errors = errors;
  await save("browser-verification.json", result);
  await browser.close();
}
