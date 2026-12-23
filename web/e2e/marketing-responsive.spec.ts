import { expect, test } from "@playwright/test";
import { expectNoHorizontalOverflow } from "./helpers";

test("marketing layout fits small phones, tablets and desktop", async ({ page }) => {
  await page.goto("/");
  for (const width of [320, 390, 768, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    await expectNoHorizontalOverflow(page);
    await page.getByRole("tab", { name: "Credit paper", exact: true }).click();
    await expectNoHorizontalOverflow(page);
    await page.getByRole("tab", { name: "Valuation", exact: true }).click();
  }
});

test("primary hero action and pilot status are visible without scrolling", async ({ page }) => {
  await page.goto("/");
  const hero = page.locator('section[aria-labelledby="hero-title"]');
  const primaryAction = hero.getByRole("link", { name: /Ask about the private pilot|Explore report options/ });
  const pilotStatus = hero.getByText(/The current private pilot is an operator-run valuation service by arrangement/);

  for (const [width, height] of [[1280, 720], [1024, 768], [390, 844]]) {
    await page.setViewportSize({ width, height });
    const actionBox = await primaryAction.boundingBox();
    const statusBox = await pilotStatus.boundingBox();
    expect(actionBox).not.toBeNull();
    expect(statusBox).not.toBeNull();
    expect(actionBox!.y).toBeGreaterThanOrEqual(0);
    expect(actionBox!.y + actionBox!.height).toBeLessThanOrEqual(height);
    expect(statusBox!.y).toBeGreaterThanOrEqual(0);
    expect(statusBox!.y + statusBox!.height).toBeLessThanOrEqual(height);
  }
});

test("sample guide tables stay inside small screens", async ({ page }) => {
  await page.goto("/sample-guide");
  const financialHistory = page.getByRole("table", { name: /Selected financial history/ });
  await expect(financialHistory).toBeVisible();
  for (const width of [320, 390, 768]) {
    await page.setViewportSize({ width, height: 900 });
    await expectNoHorizontalOverflow(page);
    await expect(financialHistory).toBeVisible();
  }
});

test("horizontally scrollable sample tables have names and keyboard access", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/sample-guide");

  const financialHistoryRegion = page.getByRole("region", { name: /Selected financial history/ });
  const cashFlowRegion = page.getByRole("region", { name: /Fictional historical cash flow/ });
  await expect(financialHistoryRegion).toHaveAttribute("tabindex", "0");
  await expect(cashFlowRegion).toHaveAttribute("tabindex", "0");

  await page.getByRole("link", { name: "Open the 29-page credit sample" }).focus();
  await page.keyboard.press("Tab");
  await expect(financialHistoryRegion).toBeFocused();
  await expect(financialHistoryRegion).toHaveCSS("outline-style", "solid");
});

test("mobile menu supports touch navigation, Escape and visible focus", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  const toggle = page.getByRole("button", { name: "Menu" });
  const nav = page.getByRole("navigation", { name: "Main navigation" });
  await expect(nav).toBeHidden();
  await toggle.click();
  await expect(page.getByRole("button", { name: "Close" })).toHaveAttribute("aria-expanded", "true");
  await nav.getByRole("link", { name: "Pricing", exact: true }).click();
  await expect(page).toHaveURL(/#pricing$/);
  await expect(nav).toBeHidden();
  await toggle.click();
  await nav.getByRole("link", { name: "Our reports" }).focus();
  await page.keyboard.press("Escape");
  await expect(nav).toBeHidden();
  await expect(toggle).toBeFocused();
  await expectNoHorizontalOverflow(page);
});
