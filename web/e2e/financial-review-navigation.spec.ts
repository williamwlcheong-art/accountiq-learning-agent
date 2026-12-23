import { expect, test } from "@playwright/test";
import axe from "axe-core";
import path from "node:path";
import { expectNoHorizontalOverflow, register, regularEmail } from "./helpers";

test("financial review navigation opens the relevant section and scenario", async ({ page }) => {
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Navigation Workshop Limited");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: "Check your financial picture" })).toBeVisible();

  const navigation = page.getByRole("navigation", { name: "Financial review sections" });
  await page.addScriptTag({ content: axe.source });
  for (const width of [1365, 320]) {
    await page.setViewportSize({ width, height: 844 });
    await expectNoHorizontalOverflow(page);
    const violations = await navigation.evaluate(async (element) => {
      const engine = (window as unknown as { axe: typeof axe }).axe;
      return (await engine.run(element, {
        runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"] },
      })).violations.map((violation) => violation.id);
    });
    expect(violations).toEqual([]);
    await navigation.getByRole("link", { name: "Reported figures" }).click();
    await expect(page.getByRole("heading", { name: "Reported financial figures" })).toBeFocused();
    await navigation.getByRole("link", { name: "Balance-sheet analysis" }).click();
    await expect(page.getByRole("heading", { name: "Balance-sheet and cash-flow analysis" })).toBeFocused();
    await navigation.getByRole("link", { name: "Historical cash flow" }).click();
    await expect(page.getByRole("heading", { name: "Historical cash flow" })).toBeFocused();
    await navigation.getByRole("button", { name: "Open financial scenario" }).click();
    const scenario = page.getByRole("region", { name: "Financial scenario model" });
    await expect(scenario.getByRole("heading", { name: "Build a 3-year financial scenario" })).toBeVisible();
    await expect(scenario.locator(":scope > details > summary")).toBeFocused();
    await expectNoHorizontalOverflow(page);
  }
});
