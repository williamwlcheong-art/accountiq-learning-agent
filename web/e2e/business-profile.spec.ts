import { expect, test } from "@playwright/test";
import axe from "axe-core";
import { readFile } from "node:fs/promises";
import path from "node:path";

import { expectNoHorizontalOverflow, register, regularEmail } from "./helpers";

test("business profile saves review notes and detects another session", async ({ page }) => {
  await register(page, regularEmail());
  const file = await readFile(path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  const upload = await page.request.post("/api/backend/wizard/upload", {
    multipart: { business_name: "Profile Harbour Ltd", files: { name: "statement.pdf", mimeType: "application/pdf", buffer: file } },
  });
  expect(upload.status()).toBe(201);
  const { company_id: id } = await upload.json() as { company_id: number };
  const api = `/api/backend/wizard/company/${id}/business-profile`;
  await page.goto("/workspace");
  await page.getByRole("article", { name: "Profile Harbour Ltd" }).getByRole("link", { name: "Business profile" }).click();
  await expect(page.getByRole("heading", { name: "Profile Harbour Ltd business profile" })).toBeVisible();
  await page.getByLabel("Industry or sector").fill("Engineering");
  await page.getByLabel("Products and services").fill("Machined components");
  await page.getByRole("button", { name: "Add adjustment note" }).click();
  await page.getByLabel("Description", { exact: true }).fill("One-off cost");
  await page.getByLabel("Signed amount").fill("1200");
  await page.getByLabel("Financial period").fill("FY2025");
  await page.getByLabel("Reason and evidence").fill("Check invoice");
  await page.getByRole("button", { name: "Save profile" }).click();
  await expect(page.getByRole("status")).toHaveText("Business profile saved.");
  await page.reload();
  await expect(page.getByLabel("Products and services")).toHaveValue("Machined components");
  await expect(page.getByLabel("Signed amount")).toHaveValue("1200");
  const current = await (await page.request.get(api)).json() as { version: number };
  const other = await page.request.put(api, { data: { expected_version: current.version, sector: "Other session" } });
  expect(other.status()).toBe(200);
  await page.getByLabel("Business overview").fill("Unsaved local edit");
  await page.getByRole("button", { name: "Save profile" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "changed in another session" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Save profile" })).toBeDisabled();
  page.once("dialog", (dialog) => void dialog.accept());
  await page.getByRole("button", { name: "Reload saved profile" }).click();
  await expect(page.getByLabel("Industry or sector")).toHaveValue("Other session");
  await page.setViewportSize({ width: 320, height: 720 });
  await expectNoHorizontalOverflow(page);
});

test("business profile explains inaccessible businesses", async ({ page }) => {
  await register(page, regularEmail());
  await page.goto("/workspace/999999999/profile");
  await expect(page.getByRole("alert").filter({ hasText: "could not be found in your workspace" })).toBeVisible();
});

test("owners can create a business before receiving statements", async ({ page }) => {
  await register(page, regularEmail(), { landing: "workspace" });
  await page.goto("/workspace");
  await page.getByRole("button", { name: "Add a business", exact: true }).click();
  await expect(page.getByLabel("Business or client name")).toBeFocused();
  await page.getByLabel("Business or client name").fill("Harbour New Client Ltd");
  await page.getByRole("button", { name: "Create business profile" }).click();
  await expect(page.getByRole("heading", { name: "Harbour New Client Ltd business profile" })).toBeVisible();
  const id = Number(new URL(page.url()).pathname.split("/")[2]);
  await page.getByLabel("Products and services").fill("Engineering services");
  await page.getByRole("button", { name: "Save profile" }).click();
  await expect(page.getByRole("status").filter({ hasText: "Business profile saved." })).toBeVisible();
  await page.getByRole("link", { name: "Back to businesses & clients" }).click();
  const card = page.getByRole("article", { name: "Harbour New Client Ltd" });
  await expect(card).toContainText("0 statements");
  await expect(card.getByText("No completed statements yet")).toBeVisible();
  await page.getByRole("button", { name: "Add a business", exact: true }).click();
  await page.getByLabel("Business or client name").fill("harbour new client ltd");
  await page.getByRole("button", { name: "Create business profile" }).click();
  await expect(page.getByRole("link", { name: "Open its profile" })).toHaveAttribute("href", `/workspace/${id}/profile`);
  page.once("dialog", (dialog) => void dialog.accept());
  await page.getByRole("button", { name: "Cancel" }).click();
  await card.getByRole("link", { name: "Add statements" }).click();
  await expect(page.getByLabel(/business name/i)).toHaveValue("Harbour New Client Ltd");
  await expect(page.getByLabel(/business name/i)).toHaveAttribute("readonly", "");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  const response = page.waitForResponse((item) =>
    item.url().endsWith("/api/backend/wizard/upload") && item.request().method() === "POST");
  await page.getByRole("button", { name: /continue/i }).click();
  const uploaded = await response;
  expect(uploaded.status()).toBe(201);
  expect((await uploaded.json()).company_id).toBe(id);
});

test("business creation and profile controls are accessible on desktop and phone", async ({ page }) => {
  test.setTimeout(90_000);
  await register(page, regularEmail(), { landing: "workspace" });
  await page.goto("/workspace");
  await page.getByRole("button", { name: "Add a business", exact: true }).click();
  async function audit() {
    await page.addScriptTag({ content: axe.source });
    const violations = await page.evaluate(async () => {
      const result = await window.axe.run(document, {
        runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"] },
      });
      return result.violations.map((item) => ({ id: item.id, targets: item.nodes.map((node) => node.target) }));
    });
    expect(violations).toEqual([]);
    await expectNoHorizontalOverflow(page);
  }
  for (const width of [1365, 320]) {
    await page.setViewportSize({ width, height: 850 });
    await audit();
  }
  await page.getByLabel("Business or client name").fill("Accessible Client Ltd");
  await page.getByRole("button", { name: "Create business profile" }).click();
  await page.getByRole("button", { name: "Add adjustment note" }).click();
  for (const width of [1365, 320]) {
    await page.setViewportSize({ width, height: 850 });
    await audit();
  }
});
