import { expect, test } from "@playwright/test";
import { register, regularEmail } from "./helpers";

test("failed statements can restore reviewed amounts before reupload", async ({ page }) => {
  await register(page, regularEmail());
  let restored = false;
  await page.route("**/api/backend/wizard/document/123/line-items", (route) => route.fulfill({
    json: {
      filename: "Fictional accounts.pdf", company_id: 17, extraction_status: "failed",
      restorable_values: restored ? [] : [
        { row_id: 42, label: "Revenue", period: "FY2025", value: 120, original_value: 100, currency: "NZD", unit: "thousands", source_page: 4 },
      ],
    },
  }));
  await page.route("**/api/backend/wizard/document/123/value-review/42", (route) => {
    restored = true;
    return route.fulfill({ json: { status: "restored" } });
  });
  await page.goto("/workspace/statements/123/recovery");
  await expect(page.getByRole("heading", { name: "Fictional accounts.pdf" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Open source page 4" })).toHaveAttribute("href", "/api/backend/wizard/document/123/source#page=4");
  await page.getByRole("button", { name: "Restore extracted amount" }).click();
  await expect(page.getByText("No reviewed amounts remain.", { exact: false })).toBeVisible();
  await expect(page.getByRole("link", { name: "Open statement upload" })).toHaveAttribute("href", "/wizard?company_id=17&add_statements=true");
});
