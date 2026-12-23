import { expect, test } from "@playwright/test";
import { readFile } from "node:fs/promises";
import { expectNoHorizontalOverflow } from "./helpers";

test("owners and advisers can prepare a private scope draft without sending records", async ({ page }) => {
  const submissions: string[] = [];
  page.on("request", (request) => {
    if (request.method() !== "GET") submissions.push(request.url());
  });
  await page.setViewportSize({ width: 320, height: 850 });
  await page.goto("/pilot");
  const planner = page.getByRole("region", { name: "Prepare a scope discussion" });
  await expect(planner).toBeVisible();
  await planner.getByLabel("Your role").selectOption("Adviser");
  await planner.getByLabel("Purpose of the review").selectOption("Prepare for a future sale");
  await planner.getByLabel("Financial statements available").selectOption("Accounts still being gathered");
  await planner.getByLabel("Annual turnover band (optional)").selectOption("NZ$2m–$10m");
  await planner.getByLabel("Business scope").selectOption("One operating business");
  await planner.getByRole("button", { name: "Prepare scope draft" }).click();
  const draft = planner.getByLabel("Scope enquiry text");
  await expect(draft).toHaveValue(/My role: Adviser/);
  await expect(draft).toHaveValue(/Purpose: Prepare for a future sale/);
  await expect(draft).toHaveValue(/Annual turnover band: NZ\$2m–\$10m/);
  await expect(planner.getByText(/Suitability and the fee need a separate discussion/)).toBeVisible();
  await expect(planner.getByText(/Confirm your authority to discuss the client/)).toBeVisible();
  await expect(planner.getByText(/Missing periods may limit the review/)).toBeVisible();
  const email = planner.getByRole("link", { name: "Open prepared email draft" });
  if (process.env.ACCOUNTIQ_USABILITY_TEST_ENQUIRY_EMAIL) await expect(email).toHaveCount(1);
  if (await email.count()) {
    const href = (await email.getAttribute("href"))!;
    expect(new URL(href).searchParams.get("body")).toContain("My role: Adviser");
  } else {
    await expect(planner.getByText(/No enquiry address is available/)).toBeVisible();
  }
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    planner.getByRole("button", { name: "Download draft text" }).click(),
  ]);
  expect(download.suggestedFilename()).toBe("accountiq-pilot-scope-enquiry.txt");
  expect(await readFile((await download.path())!, "utf8")).toContain("My role: Adviser");
  await expectNoHorizontalOverflow(page);
  await planner.getByLabel("Your role").selectOption("Business owner");
  await expect(draft).toHaveCount(0);
  await expect(planner.getByText(/Confirm your authority to discuss the client/)).toHaveCount(0);
  await planner.getByRole("button", { name: "Prepare scope draft" }).click();
  await expect(draft).toHaveValue(/My role: Business owner/);
  await expect(planner.getByText(/Confirm who can authorise the review/)).toBeVisible();
  await planner.getByLabel("Financial statements available").selectOption("Two or three years of accounts available");
  await planner.getByRole("button", { name: "Prepare scope draft" }).click();
  await expect(planner.getByText(/Proposed fee NZ\$2,995/)).toBeVisible();
  await planner.getByRole("combobox", { name: "Business scope", exact: true }).selectOption("Multiple entities or a group");
  await planner.getByRole("button", { name: "Prepare scope draft" }).click();
  await expect(planner.getByText(/intercompany balances/)).toBeVisible();
  await expect(planner.getByText(/Proposed fee NZ\$2,995/)).toHaveCount(0);
  await expect(draft).toHaveValue(/Business scope: Multiple entities or a group/);
  expect(submissions).toEqual([]);
});
