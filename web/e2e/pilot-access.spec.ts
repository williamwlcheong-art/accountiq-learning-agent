import { expect, test } from "@playwright/test";
import { register, regularEmail } from "./helpers";

test("pilot access settings fail closed and recover", async ({ page, request }) => {
  const control = process.env.ACCOUNTIQ_TEST_PROXY_CONTROL;
  test.skip(!control, "Requires the isolated pilot configuration proxy");
  const setMode = async (mode: string) => {
    const response = await request.post(control!, { data: mode, headers: { "content-type": "text/plain" } });
    expect(response.status()).toBe(204);
  };
  await setMode("normal");
  try {
    await register(page, regularEmail());
    for (const [mode, route] of [["unavailable", "/wizard"], ["malformed", "/workspace"]]) {
      await setMode(mode);
      await page.goto(route);
      await expect(page.getByRole("heading", { name: "Workspace access temporarily unavailable" })).toBeVisible();
      await expect(page.locator('input[type="file"]')).toHaveCount(0);
      await expect(page.getByRole("link", { name: "Try again" })).toBeVisible();
      await setMode("normal");
      await page.getByRole("link", { name: "Try again" }).click();
      await expect(page.getByRole("heading", { name: "Workspace access temporarily unavailable" })).toHaveCount(0);
    }
  } finally {
    await setMode("normal");
  }
});
