import { expect, test } from "@playwright/test";
import path from "node:path";

import { expectNoHorizontalOverflow, register, regularEmail } from "./helpers";

test("account access fits narrow screens", async ({ page }) => {
  for (const width of [320, 390]) {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/login");
    await expect(page.getByLabel("Email address")).toBeVisible();
    await expectNoHorizontalOverflow(page);
    const createAccount = page.getByRole("button", { name: "Create account" });
    if (await createAccount.isVisible()) {
      await createAccount.click();
      await expect(page.getByLabel("Confirm password")).toBeVisible();
      await expectNoHorizontalOverflow(page);
    }
  }
});

test("wizard does not horizontally overflow on mobile", async ({ page }) => {
  await register(page, regularEmail());
  await page.goto("/wizard");
  await expect(page).toHaveURL(/\/wizard$/);
  await expectNoHorizontalOverflow(page);
  await page.getByLabel(/business name/i).fill("Mobile financial review");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /check your financial picture/i })).toBeVisible();
  const scenario = page.getByRole("region", { name: "Financial scenario model" });
  const scenarioSummary = scenario.getByText("Optional: model 3 years of income, cash flow and balance sheet");
  await expect(scenarioSummary).toBeVisible();
  await scenarioSummary.click();
  await expectNoHorizontalOverflow(page);
  await expect(page.getByRole("heading", { name: /choose your report/i })).toBeVisible();
  await expect(page.getByRole("note", { name: "Report access and pricing" })).toBeVisible();
  await expectNoHorizontalOverflow(page);
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /tell us about the business/i })).toBeVisible();
  await expectNoHorizontalOverflow(page);
});
