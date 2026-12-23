import { expect, test } from "@playwright/test";
import { expectNoHorizontalOverflow } from "./helpers";

for (const width of [320, 1280]) {
  test(`sample report reading check works at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 });
    const writes: string[] = [];
    page.on("request", (request) => {
      if (!["GET", "HEAD"].includes(request.method())) writes.push(request.method());
    });
    await page.goto("/sample-guide");
    const check = page.getByRole("region", { name: "Check your understanding" });
    await expect(check).toBeVisible();
    const groups = check.getByRole("group");
    await expect(groups).toHaveCount(4);
    await groups.nth(0).getByRole("radio").nth(0).check();
    await groups.nth(1).getByRole("radio").nth(0).check();
    await groups.nth(2).getByRole("radio").nth(1).check();
    await groups.nth(3).getByRole("radio").nth(0).check();
    await check.getByRole("button", { name: "Check answers" }).click();
    await expect(check.getByRole("status")).toContainText("0 of 4 correct");
    await expect(check.getByText("Review this answer", { exact: true })).toHaveCount(4);
    await expect(check.getByRole("link", { name: "Review the valuation example" })).toHaveAttribute("href", "#valuation-guide");
    await groups.nth(0).getByRole("radio").nth(1).check();
    await expect(check.getByRole("status")).toHaveCount(0);
    await groups.nth(1).getByRole("radio").nth(2).check();
    await groups.nth(2).getByRole("radio").nth(0).check();
    await groups.nth(3).getByRole("radio").nth(1).check();
    await check.getByRole("button", { name: "Check answers" }).click();
    await expect(check.getByRole("status")).toContainText("4 of 4 correct");
    await expect(check.getByText("Correct", { exact: true })).toHaveCount(4);
    await expectNoHorizontalOverflow(page);
    await check.getByRole("button", { name: "Reset answers" }).click();
    await expect(check.getByRole("radio", { checked: true })).toHaveCount(0);
    await expect(check.getByRole("status")).toHaveCount(0);
    expect(writes).toEqual([]);
  });
}
