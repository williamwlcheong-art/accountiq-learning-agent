import { test, expect } from "@playwright/test";
import axe from "axe-core";
import path from "node:path";
import { register, regularEmail, expectNoHorizontalOverflow } from "./helpers";

declare global {
  interface Window {
    axe: typeof axe;
  }
}

test("required valuation evidence returns the owner to the missing reference", async ({ page }) => {
  test.setTimeout(90000);
  // The standard E2E statement includes depreciation. Simulate the review
  // response for a statement that requires a supported replacement estimate.
  await page.route("**/wizard/intake-review", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    const request = route.request().postDataJSON();
    if (request.intake_answers?.interview?.answers?.capex_support?.state === "unknown") {
      body.blocking_gaps = [{
        key: "supported_maintenance_capex", question_key: "capex_support",
        label: "A supported maintenance-capex estimate is required before the DCF can be calculated",
        action: "Provide the replacement-spending reference.", impact: "The DCF needs a supported estimate.",
      }];
    }
    await route.fulfill({ response, json: body });
  });
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Evidence Guidance Test Limited");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await page.getByRole("button", { name: /continue/i }).click();
  await page.getByLabel(/^purpose/i).selectOption("understand_value");
  await page.getByLabel(/owner or a key person/i).selectOption("shared");
  await page.getByLabel(/largest customer/i).selectOption("10_to_25");
  await page.getByLabel(/predictable is revenue/i).selectOption("mixed");
  await page.getByLabel(/revenue outlook/i).selectOption("not_sure");
  await page.getByRole("button", { name: /review earnings adjustments/i }).click();
  await page.getByRole("button", { name: /continue to valuation questions/i }).click();
  const interview = page.locator(".adaptive-interview");
  for (let group = 0; group < 4; group += 1) {
    const amount = interview.locator("#interview-maintenance_capex");
    if (await amount.count()) await amount.fill("0");
    await interview.getByRole("button", { name: /mark unanswered as unknown and continue/i }).click();
  }
  await interview.getByRole("button", { name: "Complete required model inputs" }).click();
  const referenceUnknown = interview.locator("#interview-capex_support-unknown");
  await expect(referenceUnknown).toBeFocused();
  await expect(referenceUnknown).toBeChecked();
  await referenceUnknown.uncheck();
  await interview.locator("#interview-capex_support").fill("Fictional asset replacement plan confirms zero annual spending.");
  await expect(interview.getByText(/Required for this valuation/)).toBeVisible();
});

test("valuation follow-ups preserve a supported capex estimate in the calculated report", async ({ page, context }) => {
  test.setTimeout(90000);
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Adaptive Valuation Test Limited");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await page.getByRole("button", { name: /continue/i }).click();
  await page.getByLabel(/^purpose/i).selectOption("understand_value");
  await page.getByLabel(/owner or a key person/i).selectOption("shared");
  await page.getByLabel(/largest customer/i).selectOption("10_to_25");
  await page.getByLabel(/predictable is revenue/i).selectOption("mixed");
  await page.getByLabel(/revenue outlook/i).selectOption("not_sure");
  await page.getByRole("button", { name: /review earnings adjustments/i }).click();
  await page.getByRole("button", { name: /continue to valuation questions/i }).click();
  const interview = page.locator(".adaptive-interview");
  await expect(interview.getByRole("navigation")).toBeVisible();
  await expect(interview.getByText(/Be specific about what the business does, not only a broad label/)).toBeVisible();
  for (let group = 0; group < 4; group += 1) {
    const questions = interview.locator(".interview-question");
    for (let i = 0; i < await questions.count(); i += 1) {
      const q = questions.nth(i);
      const title = await q.locator("legend").first().textContent();
      if (title?.includes("replacement spending keeps the business operating")) await q.getByRole("spinbutton").fill("98765");
      else if (title === "What supports the equipment-spending estimate?") await q.getByRole("textbox").fill("Synthetic acceptance estimate: $98,765 annual replacement spending based on a test asset register. No real client representation.");
      else if (title === "At what date should the business be valued?") await q.locator('input[type="date"]').fill("2026-10-03");
    }
    const title = await interview.locator("h1").textContent();
    await interview.getByRole("button", { name: /mark unanswered as unknown and continue/i }).click();
    await expect(interview.locator("h1")).not.toHaveText(title ?? "");
    if (group === 0) {
      await expect(interview.getByRole("status")).toContainText(/2 of \d+ relevant questions have a response; 2 marked unknown/);
    }
  }
  await interview.getByRole("button", { name: /Review answer: What do customers pay this business for/ }).click();
  const activityUnknown = interview.locator("#interview-business_activity-unknown");
  await expect(activityUnknown).toBeFocused();
  await activityUnknown.uncheck();
  await interview.locator("#interview-business_activity").fill("Fictional workshop customers pay for equipment repairs.");
  await interview.getByRole("button", { name: "Return to review" }).click();
  await expect(interview.getByRole("button", { name: /Review answer: What do customers pay this business for/ })).toHaveCount(0);
  await page.getByRole("button", { name: "Prepare preliminary draft with gaps" }).click();
  await expect(page.getByRole("link", { name: "Open report" })).toBeVisible({ timeout: 30000 });
  await expect(page.getByLabel("Report information review")).toContainText("information outstanding");
  const reviewChecklist = page.getByLabel("Report information review");
  await reviewChecklist.getByText("Review actions and why they matter").click();
  await expect(reviewChecklist.getByText("Next action", { exact: true }).first()).toBeVisible();
  await expect(reviewChecklist.getByText("Why it matters", { exact: true }).first()).toBeVisible();
  const opened = context.waitForEvent("page");
  await page.getByRole("link", { name: "Open report" }).click();
  const report = await opened;
  await expect(report.locator("#valuation_assumptions").getByRole("row", { name: /maintenance capital expenditure \$98,765 management-supplied replacement-spending estimate/i })).toBeVisible();
  await expect(report.getByRole("row", { name: /valuation date 3 october 2026/i })).toBeVisible();
  await expect(report.locator("#dcf_analysis")).toContainText("98,765");
  const reportHref = await page.getByRole("link", { name: "Open report" }).getAttribute("href");
  const reportId = reportHref?.match(/\/report\/(\d+)\/view/)?.[1];
  expect(reportId).toBeTruthy();
  await page.goto(`/reports/${reportId}`);
  const savedReview = page.getByLabel("Report information review");
  await expect(savedReview.getByRole("link", { name: "your workspace" })).toHaveAttribute("href", "/workspace");
  await savedReview.getByText("Review actions and why they matter").click();
  await expect(savedReview.getByText("Next action", { exact: true }).first()).toBeVisible();
});

test("credit interview branches, saves and carries the full debt and cash budget into the report", async ({ page, context }) => {
  test.setTimeout(120000);
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Adaptive Credit Test Limited");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await page.getByRole("button", { name: /bank credit paper/i }).click();
  await page.getByRole("button", { name: /continue/i }).click();
  await page.getByRole("button", { name: /continue to lending questions/i }).click();
  await page.getByLabel(/what is the debt for/i).fill("Test scenario: refinance and equipment purchase; no real borrowing instruction.");
  await page.getByLabel(/facility amount requested/i).fill("300000");
  await page.getByLabel(/term of debt/i).fill("5");
  await page.getByLabel(/conservative funding cost/i).fill("10");
  await page.getByLabel(/repayment profile/i).selectOption("principal_and_interest");
  await page.getByLabel(/can the debt be secured/i).selectOption("general_security");
  await page.getByLabel(/lvr \/ advance rate/i).fill("60");

  type Question = { key: string; label: string; kind: string; group: string; fields?: { key: string; label: string }[] };
  let latest: { questions: Question[]; groups: { key: string }[] };
  page.on("response", async (response) => {
    if (response.url().endsWith("/wizard/intake-review") && response.status() === 200) latest = await response.json();
  });
  await page.getByRole("button", { name: /continue to credit questions/i }).click();
  const interview = page.locator(".adaptive-interview");
  await expect(interview.getByRole("navigation")).toBeVisible();
  const values: Record<string, string> = {
    entity_scope: "Single operating company, Adaptive Credit Test Limited, with two equal individual shareholders. Synthetic acceptance case.",
    business_activity: "Commercial equipment maintenance in Auckland, with recurring service agreements and repair work. Synthetic acceptance case.",
    trading_direction: "worse", current_trading_evidence: "Test management accounts for July–September 2026 show revenue of $900,000 against $1,000,000 for the same quarter last year; operating profit is $110,000.",
    trading_change: "A customer deferred a maintenance shutdown by three months. Management expects the work in December, but it is not yet signed.",
    owner_dependency: "critical", owner_continuity: "The operations manager covers scheduling. Specialist sales need three months of handover; the owner's $120,000 salary already sits in operating costs.",
    customer_concentration: "over_25", customer_contracts: "Customer A provides 30% of revenue, with a twelve-month agreement expiring in June 2027 and 90 days notice. Replacement work is uncommitted.",
    premises_basis: "leased", premises_terms: "Annual rent $60,000; lease expires June 2029 with one three-year renewal. Landlord consent is required on assignment. Test lease reference only.",
    material_risks: "yes", risk_response: "One technician vacancy could restrict capacity. The operations manager is recruiting; the budget includes replacement salary. No hire is agreed yet.",
    funding_plan: "Test funds flow: $150,000 equipment, $120,000 refinance, $10,000 fees and $20,000 initial buffer, funded by a proposed $300,000 facility. No commitment is claimed.",
    security_evidence: "General security over the operating company. Equipment ownership and lender priority require review; no independent appraisal is represented in this test.",
    repayment_downside: "Management would defer discretionary expansion. No third-party cash support is committed; any residual shortfall requires a revised facility.",
    debt_position: "schedule", debt_reconciliation: "Test debt statements at 1 October 2026 show $370,000 total borrowings. The $120,000 payout is funded in the transaction; remaining loans are retained.",
    cash_budget_basis: "available", budget_start: "2026-10-01", budget_ebitda: "310000", cash_tax: "50000", cash_capex: "60000", cash_working_capital: "25000", cash_distributions: "15000", new_interest: "30000", new_principal: "60000",
    budget_source: "Synthetic accountant budget for 1 October 2026 to 30 September 2027 and test lender schedules. Ordinary rent is in EBITDA; no lease debt is included. Refinance is assumed at the period start.",
  };
  const funding: Record<string, string> = { purchase: "150000", refinance: "120000", fees: "10000", working_capital: "20000", equity: "0", other_funding: "0" };
  const debts = [
    { name: "Retained loan", treatment: "retain", balance: "200000", interest: "16000", principal: "40000" },
    { name: "Equipment finance", treatment: "retain", balance: "50000", interest: "4000", principal: "10000" },
    { name: "Refinance payout", treatment: "refinance", balance: "120000", interest: "0", principal: "0" },
  ];
  for (let index = 0; index < 6; index += 1) {
    const group = latest!.groups[index].key;
    for (const q of latest!.questions.filter((q) => q.group === group && q.kind === "choice")) {
      const response = page.waitForResponse((r) => r.url().endsWith("/wizard/intake-review") && r.status() === 200);
      await page.getByLabel(q.label, { exact: true }).selectOption(values[q.key]);
      latest = await (await response).json();
    }
    for (const q of latest!.questions.filter((q) => q.group === group && q.kind !== "choice")) {
      if (q.kind === "funding") {
        for (const field of q.fields!) await page.getByLabel(field.label, { exact: true }).fill(funding[field.key]);
      } else if (q.kind === "debts") {
        for (let i = 0; i < debts.length; i += 1) {
          await page.getByRole("button", { name: "Add existing debt" }).click();
          const row = page.getByRole("group", { name: `Existing debt ${i + 1}`, exact: true });
          await row.getByLabel("Lender / facility").fill(debts[i].name);
          await row.getByLabel("What happens to this debt?").selectOption(debts[i].treatment);
          await row.getByLabel("Current balance / payout ($)").fill(debts[i].balance);
          if (debts[i].treatment === "retain") {
            await row.getByLabel("Interest / fees over next 12 months ($)").fill(debts[i].interest);
            await row.getByLabel("Principal over next 12 months ($)").fill(debts[i].principal);
          }
        }
      } else await page.getByLabel(q.label, { exact: true }).fill(values[q.key]);
    }
    if (index === 2) {
      await expect(page.getByRole("status").filter({ hasText: "Saved to your account." })).toBeVisible();
      await page.reload();
      await expect(page.getByLabel("What protects the main customer or referral relationships?", { exact: true })).toHaveValue(values.customer_contracts);
      await page.setViewportSize({ width: 390, height: 844 });
      await expectNoHorizontalOverflow(page);
      await page.setViewportSize({ width: 1280, height: 900 });
    }
    await interview.getByRole("button", { name: /^continue$/i }).click();
    await expect(interview.locator("h1")).not.toHaveText(["Confirm the business", "Explain recent trading", "People, customers and commitments", "Support the report conclusion", "Existing debts", "Cash available for repayments"][index]);
  }
  await expect(page.getByRole("heading", { name: "Management answers captured" })).toBeVisible();
  await page.getByRole("button", { name: "Prepare report for review" }).click();
  await expect(page.getByRole("link", { name: "Open report" })).toBeVisible({ timeout: 30000 });
  await expect(page.getByLabel("Report information review")).toContainText("adviser review required");
  const opened = context.waitForEvent("page");
  await page.getByRole("link", { name: "Open report" }).click();
  const report = await opened;
  await expect(report.getByRole("row", { name: "All-debt cash DSCR 1.00x", exact: true })).toBeVisible();
  await expect(report.getByText(/no cash cushion after the listed repayments at whole-dollar reporting precision/i).first()).toBeVisible();
  await expect(report.getByRole("row", { name: "Total uses $300,000 Total sources $300,000", exact: true })).toBeVisible();
  await expect(report.getByText(/management reports weaker trading/i)).toBeVisible();
  await expect(report.getByText(/customer a provides 30%/i).first()).toBeVisible();
  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("link", { name: "Download PDF", exact: true }).click();
  expect(await (await downloadPromise).failure()).toBeNull();

  await report.addScriptTag({ content: axe.source });
  for (const viewport of [{ width: 1365, height: 900 }, { width: 390, height: 844 }]) {
    await report.setViewportSize(viewport);
    if (viewport.width === 390) await expectNoHorizontalOverflow(report);
    const violations = await report.evaluate(async () => {
      const audit = await window.axe.run(document, {
        runOnly: {
          type: "tag",
          values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"],
        },
      });
      return audit.violations.map((violation) => ({
        id: violation.id,
        impact: violation.impact,
        targets: violation.nodes.flatMap((node) => node.target),
      }));
    });
    expect(violations, `Credit report accessibility violations at ${viewport.width}px`).toEqual([]);
  }
});
