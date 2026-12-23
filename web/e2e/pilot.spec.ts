import { expect, test } from "@playwright/test";
import { expectNoHorizontalOverflow, register, regularEmail } from "./helpers";

test("pilot offer stays draft and contains no checkout or customer intake", async ({ page }) => {
  await page.goto("/pilot");
  await expect(page.getByRole("heading", { name: "Indicative SME Valuation and Exit-Readiness Review" })).toBeVisible();
  await expect(page.getByText(/Applications and payments are not open/)).toBeVisible();
  await expect(page.getByText(/GST treatment, contracting entity/)).toBeVisible();
  await expect(page.getByText("Proposed valuation fee: from NZ$1,995 excluding GST")).toBeVisible();
  await expect(page.getByText(/Bank credit papers are a separate service/)).toBeVisible();
  await expect(page.getByText(/Financial records are not being accepted yet/)).toBeVisible();
  await expect(page.getByText(/No secure intake channel is currently approved for this pilot/)).toBeVisible();
  await expect(page.getByText(/An initial enquiry is only a scope discussion/)).toBeVisible();
  await expect(page.getByRole("link", { name: "See the separately proposed credit-paper service." }))
    .toHaveAttribute("href", "/#credit-paper");
  await expect(page.getByRole("link", { name: "Read the sample reports guide" })).toHaveAttribute("href", "/sample-guide");
  await expect(page.getByRole("region", { name: "Prepare a scope discussion" }).locator("form")).toHaveCount(1);
  await expect(page.locator('input[type="file"]')).toHaveCount(0);
  await expect(page.getByRole("button", { name: /pay|buy|checkout/i })).toHaveCount(0);
  const sample = await page.request.get("/pilot-synthetic-sample-2026-12-15-r1.pdf");
  expect(sample.status()).toBe(200);
  expect(sample.headers()["content-type"]).toContain("application/pdf");
  const enquiry = page.getByRole("link", { name: "Ask about a private pilot" });
  if (await enquiry.count()) {
    const safetyNote = page.getByText(/This opens your email app for a scope discussion/);
    for (const width of [320, 390]) {
      await page.setViewportSize({ width, height: 844 });
      await expectNoHorizontalOverflow(page);
      const enquiryBox = await enquiry.boundingBox();
      const safetyBox = await safetyNote.boundingBox();
      expect(enquiryBox).not.toBeNull();
      expect(safetyBox).not.toBeNull();
      expect(enquiryBox!.y + enquiryBox!.height).toBeLessThanOrEqual(844);
      expect(safetyBox!.y).toBeGreaterThanOrEqual(enquiryBox!.y + enquiryBox!.height);
      expect(safetyBox!.y + safetyBox!.height).toBeLessThanOrEqual(844);
    }
  } else {
    await page.setViewportSize({ width: 390, height: 844 });
    await expectNoHorizontalOverflow(page);
  }
});

test("ordinary users cannot enter pilot review", async ({ page }) => {
  test.skip(
    /^(true|1|yes)$/i.test(process.env.ACCOUNTIQ_PILOT_MODE ?? ""),
    "Private-pilot mode closes registration; ordinary-user authorization is covered in the regular-access E2E run.",
  );
  await register(page, regularEmail());
  await page.goto("/admin/pilot");
  await expect(page).toHaveURL(/\/wizard$/);
  const response = await page.request.get("/api/backend/admin/pilot/reports");
  expect(response.status()).toBe(403);
});
