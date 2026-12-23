import { expect, Page } from "@playwright/test";

export const regularEmail = () => `regular-${Date.now()}-${Math.random().toString(16).slice(2)}@example.com`;
export const adminEmail = () => "owner-e2e@example.com";
export const password = "correcthorse";

export async function register(
  page: Page,
  email: string,
  { landing = "wizard" }: { landing?: "admin" | "workspace" | "wizard" } = {},
) {
  await page.goto("/login");
  const createAccount = page.getByRole("button", { name: /^create account$/i });
  await expect(createAccount).toBeVisible();
  await createAccount.click();
  await expect(page.getByLabel(/confirm password/i)).toBeVisible();
  await page.getByLabel(/email address/i).fill(email);
  await page.getByLabel(/^password$/i).fill(password);
  await page.getByLabel(/confirm password/i).fill(password);
  await page.getByRole("button", { name: /^create account$/i }).click();
  await expect(page).toHaveURL(/\/(admin|wizard|workspace)$/, { timeout: 30_000 });
  if (landing === "admin") {
    await expect(page).toHaveURL(/\/admin$/);
    return;
  }
  if (landing === "wizard" && new URL(page.url()).pathname === "/workspace") {
    await page.goto("/wizard");
  }
}

export async function login(page: Page, email: string) {
  await page.goto("/login");
  await page.getByLabel(/email address/i).fill(email);
  await page.getByLabel(/^password$/i).fill(password);
  await page.getByRole("button", { name: /^sign in$/i }).click();
}

export async function expectNoHorizontalOverflow(page: Page) {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth);
  expect(overflow).toBe(false);
}

// Fixture journeys deliberately declare management facts unknown. Full-answer
// and conditional-calculation acceptance is covered separately.
export async function completeAdditionalQuestionsAsUnknown(page: Page) {
  const interview = page.locator(".adaptive-interview");
  await expect(interview).toBeVisible();
  await expect(interview.getByRole("navigation", { name: "Additional evidence steps" })).toBeVisible();
  for (let group = 0; group < 8; group += 1) {
    if (await page.getByRole("heading", { name: "Review what the report can support" }).isVisible()) break;
    await expect(interview.locator(".interview-question").first()).toBeVisible();
    const markUnknown = interview.getByRole("button", { name: "Mark unanswered as unknown and continue" });
    const current = await interview.locator("h1").textContent();
    if (await markUnknown.isVisible()) {
      await expect(markUnknown).toBeEnabled();
      await markUnknown.click();
      await expect(interview.locator("h1")).not.toHaveText(current ?? "");
      continue;
    }
    const next = interview.getByRole("button", { name: /^continue$/i });
    await expect(next).toBeEnabled();
    await next.click();
    await expect(interview.locator("h1")).not.toHaveText(current ?? "");
  }
  await expect(page.getByRole("heading", { name: "Review what the report can support" })).toBeVisible();
  await page.getByRole("button", { name: "Prepare preliminary draft with gaps" }).click();
}
