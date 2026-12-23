import { expect, test } from "@playwright/test";
import axe from "axe-core";
import path from "node:path";

import { register, regularEmail, completeAdditionalQuestionsAsUnknown } from "./helpers";

test("a second valuation starts with reviewable questions and compares real reports", async ({ page }) => {
  test.setTimeout(180_000);
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Comparison Workshop Limited");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();

  async function finishValuation() {
    await page.getByRole("button", { name: /valuation advisory/i }).click();
    await page.getByRole("button", { name: /^continue/i }).click();
    await expect(page.getByLabel(/^purpose/i)).toBeVisible();
    await page.getByLabel(/^purpose/i).selectOption("understand_value");
    await page.getByLabel(/owner or a key person/i).selectOption("shared");
    await page.getByLabel(/largest customer/i).selectOption("10_to_25");
    await page.getByLabel(/predictable is revenue/i).selectOption("mixed");
    await page.getByLabel(/revenue outlook/i).selectOption("not_sure");
    await page.getByRole("button", { name: /review earnings adjustments/i }).click();
    await page.getByRole("button", { name: /continue to valuation questions/i }).click();
    await completeAdditionalQuestionsAsUnknown(page);
    const link = page.getByRole("link", { name: /open report/i });
    await expect(link).toBeVisible({ timeout: 60_000 });
    const href = await link.getAttribute("href");
    const id = href?.match(/\/report\/(\d+)\/view$/)?.[1];
    expect(id).toBeTruthy();
    return id!;
  }
  const first = await finishValuation();
  await page.getByRole("button", { name: "Prepare another report from these accounts" }).click();
  const second = await finishValuation();
  expect(second).not.toBe(first);
  await page.goto("/account");
  const history = page.getByRole("region", { name: "My reports" });
  await history.getByLabel(`Select report #${first} for comparison`).check();
  await history.getByLabel(`Select report #${second} for comparison`).check();
  await history.getByRole("button", { name: "Compare selected reports" }).click();
  const table = history.getByRole("table");
  await expect(table).toContainText("DCF - midpoint");
  await expect(table).toContainText("Indicated equity value");
  await expect(table.getByRole("columnheader", { name: "Equity change · NZD" })).toBeVisible();
  await expect(history.getByText(`Equity change is report #${second} minus report #${first}`, { exact: false })).toBeVisible();
});

test("two generated credit papers can be compared from report history", async ({ page }) => {
  test.setTimeout(240_000);
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Credit Comparison Workshop");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  async function finishCredit(amount: string) {
    await page.getByRole("button", { name: /bank credit paper/i }).click();
    await page.getByRole("button", { name: /^continue/i }).click();
    await page.getByRole("button", { name: /continue to lending questions/i }).click();
    await page.getByLabel(/what is the debt for/i).fill("Equipment purchase");
    await page.getByLabel(/facility amount requested/i).fill(amount);
    await page.getByLabel(/term of debt/i).fill("5");
    await page.getByLabel(/conservative funding cost/i).fill("8.5");
    await page.getByLabel(/repayment profile/i).selectOption("principal_and_interest");
    await page.getByLabel(/can the debt be secured/i).selectOption("fleet_and_property");
    await page.getByLabel(/lvr \/ advance rate/i).fill("60");
    await page.getByLabel(/estimated security value/i).fill("450000");
    await page.getByLabel(/security notes/i).fill("Verify collateral before committee.");
    await page.getByRole("button", { name: /continue to credit questions/i }).click();
    await completeAdditionalQuestionsAsUnknown(page);
    await expect(page.getByRole("link", { name: /open report/i })).toBeVisible({ timeout: 90_000 });
  }
  await finishCredit("250000");
  await page.getByRole("button", { name: "Prepare another report from these accounts" }).click();
  await finishCredit("300000");
  await page.goto("/account");
  const history = page.getByRole("region", { name: "My reports" });
  const choices = history.getByRole("checkbox", { name: /select report .* for comparison/i });
  await expect(choices).toHaveCount(2);
  await choices.nth(0).check();
  await choices.nth(1).check();
  await history.getByRole("button", { name: "Compare selected reports" }).click();
  await expect(history.getByRole("region", { name: "Credit screening figures" })).toContainText("Gross screening debt ceiling");
  const terms = history.getByRole("region", { name: "Facility terms" });
  await expect(terms).toContainText("$250,000");
  await expect(terms).toContainText("$300,000");
});

declare global {
  interface Window {
    axe: typeof axe;
  }
}

test("completed valuation report viewer renders the professional report safely", async ({ page, context }) => {
  // Two full-document accessibility scans can exceed the default on loaded hosts.
  test.setTimeout(120_000);
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Viewer E2E Ltd");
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
  await completeAdditionalQuestionsAsUnknown(page);
  const link = page.getByRole("link", { name: /open report/i });
  await expect(link).toBeVisible({ timeout: 60_000 });
  const reportHref = (await link.getAttribute("href")) ?? "";

  await page.goto("/account");
  await expect(page.getByRole("heading", { name: "My reports", level: 2 })).toBeVisible();
  const savedReport = page.getByRole("link", { name: /Viewer E2E Ltd — Valuation report/ });
  const savedReportHref = (await savedReport.getAttribute("href")) ?? "";
  expect(savedReportHref).toMatch(/^\/reports\/[1-9]\d*$/);
  await expect(page.getByText(/ready to read/i)).toBeVisible();
  await savedReport.click();
  await expect(page).toHaveURL(/\/reports\/[1-9]\d*$/);
  await expect(page.getByRole("link", { name: /open report/i })).toHaveAttribute("href", reportHref);

  const viewer = await context.newPage();
  await viewer.goto(reportHref);
  await expect(viewer.locator("script")).toHaveCount(0);
  await expect(viewer.getByRole("heading", { name: /demo indicative valuation report/i })).toBeVisible();
  await expect(viewer.getByText(/valuation snapshot/i)).toBeVisible();
  const reportBasis = viewer.locator(".cover-report-basis");
  await expect(reportBasis.getByText(/report basis/i)).toBeVisible();
  await expect(reportBasis.getByText(/fictional accounts/i)).toBeVisible();
  await expect(reportBasis.getByText(/invented revenue, earnings and balance sheet/i)).toBeVisible();
  await expect(reportBasis.getByText(/fictional answers/i)).toBeVisible();
  await expect(reportBasis.getByText(/illustrative owner inputs only/i)).toBeVisible();
  await expect(reportBasis.getByText(/public-source trail/i)).toBeVisible();
  await expect(reportBasis.getByText(/accountiq model/i)).toBeVisible();
  const coverBrief = viewer.locator(".cover-brief");
  await expect(coverBrief.getByText(/prepared for/i)).toBeVisible();
  await expect(coverBrief.getByText("Viewer E2E Ltd")).toBeVisible();
  await expect(coverBrief.getByText(/prepared by/i)).toBeVisible();
  await expect(coverBrief.getByText("AccountIQ")).toBeVisible();
  await expect(coverBrief.getByText(/basis of value/i)).toBeVisible();
  await expect(coverBrief.getByText(/demo data only - not for reliance/i)).toBeVisible();
  await expect(viewer.getByRole("heading", { name: /basis of preparation/i })).toBeVisible();
  await expect(viewer.getByText(/questions intentionally not asked/i)).toBeVisible();
  await expect(viewer.getByRole("cell", { name: "Management-confirmed private input" }).first()).toBeVisible();
  await expect(viewer.getByRole("link", { name: /download pdf/i })).toBeVisible();
  await expect(viewer.getByText(/pdf download ready/i)).toBeVisible();
  await expect(viewer.getByText(/professional pdf export is ready/i)).toHaveCount(0);

  const reportTools = viewer.getByRole("navigation", { name: "Report tools" });
  await expect(reportTools.getByRole("link", { name: /back to my reports/i })).toHaveAttribute("href", /\/account$/);
  for (const viewport of [{ width: 1365, height: 900 }, { width: 390, height: 844 }]) {
    await viewer.setViewportSize(viewport);
    await reportTools.getByRole("link", { name: "Contents", exact: true }).click();
    await expect(viewer).toHaveURL(/#report-contents$/);
    const contents = viewer.locator("#report-contents");
    const firstEntry = contents.locator("ol a").first();
    const target = await firstEntry.getAttribute("href");
    expect(target).toMatch(/^#[a-z_]+$/);
    await firstEntry.click();
    await expect(viewer).toHaveURL(new RegExp(`${target}$`));
    const section = viewer.locator(target!);
    await expect(section).toBeFocused();
    await expect.poll(async () => section.evaluate((element) => {
      const toolbar = document.querySelector(".viewer-toolbar")!;
      return element.getBoundingClientRect().top - toolbar.getBoundingClientRect().bottom;
    })).toBeGreaterThanOrEqual(-2);
    await section.getByRole("link", { name: /back to contents from/i }).click();
    await expect(viewer).toHaveURL(/#report-contents$/);
  }

  // Keep the report-specific styles accessible when source content contains
  // a blue financial bar and an inline source link.
  await viewer.evaluate(() => {
    const report = document.querySelector("main.report");
    if (!report) throw new Error("Rendered report root is missing");
    const trend = document.createElement("div");
    trend.className = "financial-trend-visual";
    const bar = document.createElement("div");
    bar.className = "financial-trend-bar revenue";
    const fill = document.createElement("span");
    fill.style.width = "85%";
    const value = document.createElement("strong");
    value.textContent = "$1,250,000";
    bar.append(fill, value);
    trend.append(bar);
    const source = document.createElement("p");
    source.append("Source: ");
    const link = document.createElement("a");
    link.href = "https://www.rbnz.govt.nz/statistics";
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = "Reserve Bank of New Zealand";
    source.append(link);
    trend.append(source);
    report.append(trend);
  });

  await viewer.addScriptTag({ content: axe.source });
  for (const viewport of [{ width: 1365, height: 900 }, { width: 390, height: 844 }]) {
    await viewer.setViewportSize(viewport);
    const auditResults = await viewer.evaluate(async () => {
      const reportSections = Array.from(document.querySelectorAll<HTMLElement>("main.report > .report-page"));
      const representativeSections = [
        document.querySelector<HTMLElement>(".viewer-toolbar"),
        document.querySelector<HTMLElement>("main.report > .cover"),
        reportSections.find((section) => section.classList.contains("contents")),
        reportSections.find((section) => section.classList.contains("basis-page")),
        reportSections.find((section) => !section.classList.contains("contents") && !section.classList.contains("basis-page")),
        document.querySelector<HTMLElement>(".financial-trend-visual"),
      ].filter((section): section is HTMLElement => Boolean(section));

      const audit = await window.axe.run(document, {
        runOnly: {
          type: "tag",
          values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"],
        },
        rules: { "color-contrast": { enabled: false } },
      });

      const contrastViolations = [];
      for (const section of representativeSections) {
        const contrastAudit = await window.axe.run(section, {
          runOnly: { type: "rule", values: ["color-contrast"] },
        });
        contrastViolations.push(...contrastAudit.violations);
      }

      return [...audit.violations, ...contrastViolations].map((violation) => ({
        id: violation.id,
        impact: violation.impact,
        targets: violation.nodes.flatMap((node) => node.target),
      }));
    });
    expect(auditResults, `Report accessibility violations at ${viewport.width}px`).toEqual([]);
  }
  await reportTools.getByRole("link", { name: /back to my reports/i }).click();
  await expect(viewer).toHaveURL(/\/account$/);
  await expect(viewer.getByRole("heading", { name: "My reports", level: 2 })).toBeVisible();
});
