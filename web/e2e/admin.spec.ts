import { expect, test } from "@playwright/test";
import path from "node:path";

import { adminEmail, register } from "./helpers";

test("owner email registers as admin and can use admin workflows", async ({ page }) => {
  await register(page, adminEmail(), { landing: "admin" });
  await expect(page).toHaveURL(/\/admin$/);

  await page.getByRole("link", { name: /companies/i }).click();
  await page.getByRole("button", { name: /add company/i }).click();
  await page.getByLabel(/company name/i).fill("Admin E2E Ltd");
  await page.getByLabel(/sector/i).fill("Professional Services");
  await page.getByRole("button", { name: /save company/i }).click();
  await expect(page.getByText("Admin E2E Ltd")).toBeVisible();

  await page.getByRole("button", { name: /edit profile/i }).click();
  await expect(page.getByRole("heading", { name: /business profile/i })).toBeVisible();
  await page.getByLabel(/business description/i).fill(
    "Professional services company with recurring advisory revenue, a diversified customer base, and a stable operating footprint.",
  );
  await page.getByRole("button", { name: /save profile/i }).click();
  await expect(page.getByText(/business profile saved/i)).toBeVisible();
  await page.getByLabel(/^name$/i).fill("Jane Smith");
  await page.getByLabel(/title/i).fill("Managing Director");
  await page.getByLabel(/bio/i).fill("Leads operations and client delivery.");
  await page.getByRole("button", { name: /add member/i }).click();
  await expect(page.getByText(/team member added/i)).toBeVisible();
  await page.getByLabel(/^label$/i).fill("Owner salary above market");
  await page.getByLabel(/amount/i).fill("80000");
  await page.getByLabel(/rationale/i).fill("Normalise owner remuneration to market level.");
  await page.getByRole("button", { name: /add adjustment/i }).click();
  await expect(page.getByText(/adjustment added/i)).toBeVisible();
  await expect(page.locator("tr").filter({ hasText: "Admin E2E Ltd" }).getByText("4/4 complete")).toBeVisible();

  await page.getByRole("link", { name: /upload pdf/i }).click();
  await expect(page.getByText(/uploading for: admin e2e ltd/i)).toBeVisible();
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /upload/i }).click();
  await expect(page.getByText("done")).toBeVisible({ timeout: 15_000 });

  await page.getByRole("link", { name: /documents/i }).click();
  await expect(page.getByText("sample.pdf")).toBeVisible();

  await page.getByRole("link", { name: /financials/i }).click();
  await expect(page.getByText(/revenue/i)).toBeVisible({ timeout: 15_000 });

  await page.getByRole("link", { name: /settings/i }).click();
  const pilotMode = /^(true|1|yes|on)$/i.test(process.env.ACCOUNTIQ_PILOT_MODE ?? "");
  if (pilotMode) {
    await expect(page.getByRole("heading", { name: "Private pilot configuration" })).toBeVisible();
    await expect(page.getByLabel(/openai api key/i)).toHaveCount(0);
    await expect(page.getByLabel(/openai model/i)).toHaveCount(0);
  } else {
    await expect(page.getByLabel(/openai api key/i)).toBeVisible();
    await expect(page.getByLabel(/openai model/i)).toHaveValue("gpt-5.4-mini");
    await expect(page.getByText("Live API key: not configured", { exact: true })).toBeVisible();
  }
  await expect(page.locator("body")).not.toContainText("sk-e2e-placeholder");
  // Playwright starts the backend with ACCOUNTIQ_E2E_MODE=true and a
  // placeholder key. Fixture statements must stay local even outside pilot mode.
  await expect(page.getByRole("status")).toContainText("Statement extraction runs locally.");
});
