import { expect, test } from "@playwright/test";
import axe from "axe-core";
import path from "node:path";

import { expectNoHorizontalOverflow, register, regularEmail } from "./helpers";

declare global {
  interface Window {
    axe: typeof axe;
  }
}

const viewportSizes = [
  { width: 1365, height: 900 },
  { width: 390, height: 844 },
];
const axeTags = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"];

test("prepared pilot scope is accessible and updates after edits on desktop and phone", async ({ page }) => {
  test.setTimeout(90_000);
  await page.goto("/pilot");
  const planner = page.getByRole("region", { name: "Prepare a scope discussion" });
  await planner.getByLabel("Your role").selectOption("Business owner");
  await planner.getByLabel("Purpose of the review").selectOption("Understand business value");
  await planner.getByLabel("Financial statements available").selectOption("One year available");
  await planner.getByLabel("Business scope").selectOption("One operating business");
  await planner.getByRole("button", { name: "Prepare scope draft" }).click();
  await expect(planner.getByLabel("Scope enquiry text")).toHaveValue(/My role: Business owner/);
  for (const viewport of viewportSizes) {
    await page.setViewportSize(viewport);
    await expectNoHorizontalOverflow(page);
    await page.addScriptTag({ content: axe.source });
    const violations = await page.evaluate(async (tags) => {
      const result = await window.axe.run(document, { runOnly: { type: "tag", values: tags } });
      return result.violations.map((item) => ({ id: item.id, targets: item.nodes.map((node) => node.target) }));
    }, axeTags);
    expect(violations, `Pilot scope at ${viewport.width}px`).toEqual([]);
  }
  await planner.getByLabel("Your role").selectOption("Adviser");
  await expect(planner.getByLabel("Scope enquiry text")).toHaveCount(0);
  await planner.getByRole("button", { name: "Prepare scope draft" }).click();
  await expect(planner.getByLabel("Scope enquiry text")).toHaveValue(/My role: Adviser/);
});

test("public and authenticated owner pages pass accessibility checks on desktop and mobile", async ({ page }) => {
  test.setTimeout(120_000);
  const results: Array<{
    path: string;
    width: number;
    violations: Array<{ id: string; impact: string | null | undefined; targets: unknown[] }>;
  }> = [];
  const audit = async (path: string, width: number, height: number) => {
    await page.setViewportSize({ width, height });
    await page.goto(path, { waitUntil: "domcontentloaded" });
    await expect(page.getByRole("main").getByRole("heading").first()).toBeVisible({ timeout: 20_000 });
    await page.addScriptTag({ content: axe.source });
    const violations = await page.evaluate(async (tags) => {
      const result = await window.axe.run(document, { runOnly: { type: "tag", values: tags } });
      return result.violations.map((violation) => ({
        id: violation.id,
        impact: violation.impact,
        targets: violation.nodes.flatMap((node) => node.target),
      }));
    }, axeTags);
    results.push({ path, width, violations });
  };

  for (const path of ["/", "/pilot", "/sample-guide", "/guide", "/login"]) {
    for (const viewport of viewportSizes) await audit(path, viewport.width, viewport.height);
  }

  await register(page, regularEmail());
  for (const path of ["/account", "/workspace", "/wizard"]) {
    for (const viewport of viewportSizes) await audit(path, viewport.width, viewport.height);
  }

  const failures = results.filter((result) => result.violations.length > 0);
  expect(failures, JSON.stringify(results, null, 2)).toEqual([]);
});

test("financial scenario yearly rate controls are accessible on desktop and mobile", async ({ page }) => {
  test.setTimeout(180_000);
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Accessibility Example Limited");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  const scenario = page.getByRole("region", { name: "Financial scenario model" });
  await scenario.getByText("Optional: model 3 years of income, cash flow and balance sheet").click();
  await scenario.getByLabel("Enter tax and interest rates separately for each year").check();
  for (const viewport of viewportSizes) {
    await page.setViewportSize(viewport);
    await expect(scenario.getByLabel("Forecast year 3 interest rate (%)")).toBeVisible();
    await expectNoHorizontalOverflow(page);
    await page.addScriptTag({ content: axe.source });
    const violations = await page.evaluate(async (tags) => {
      const result = await window.axe.run(document, { runOnly: { type: "tag", values: tags } });
      return result.violations.map((violation) => ({ id: violation.id, targets: violation.nodes.map((node) => ({ target: node.target, summary: node.failureSummary })) }));
    }, axeTags);
    expect(violations, `Scenario accessibility at ${viewport.width}px`).toEqual([]);
  }
});
