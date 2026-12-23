import { expect, test } from "@playwright/test";
import { register, regularEmail } from "./helpers";

test("a stalled server report lookup returns a recoverable page", async ({ page, request }) => {
  const control = process.env.ACCOUNTIQ_E2E_REPORT_PROXY_CONTROL;
  test.skip(!control, "Requires the isolated report fault proxy.");
  test.setTimeout(60_000);
  await register(page, regularEmail());
  const setMode = async (mode: string) => {
    const response = await request.post(`${control}/__test_control`, { data: mode });
    expect(response.status()).toBe(204);
  };
  let recovered = false;
  await page.route("**/api/backend/wizard/report/987654321/status", (route) => recovered
    ? route.fulfill({ json: {
      id: 987654321, report_type: "valuation_advisory", status: "generating",
      error_message: null, created_at: "2026-11-14T00:00:00Z", completed_at: null,
    } })
    : route.fulfill({ status: 503, json: { detail: "temporary test outage" } }));
  try {
    await setMode("report_stall");
    await page.goto("/reports/987654321", { timeout: 20_000 });
    await expect(page.getByRole("heading", { name: "Report status temporarily unavailable" })).toBeVisible();
    recovered = true;
    await setMode("normal");
    await page.getByRole("button", { name: "Check status again" }).click();
    await expect(page.getByRole("heading", { name: "Preparing your valuation report" })).toBeVisible();
  } finally {
    await setMode("normal");
  }
});

test("report page distinguishes a service outage from a missing report", async ({ page, request }) => {
  const control = process.env.ACCOUNTIQ_E2E_REPORT_PROXY_CONTROL;
  test.skip(!control, "Requires the isolated report fault proxy.");
  await register(page, regularEmail());
  const setMode = async (mode: string) => {
    const response = await request.post(`${control}/__test_control`, { data: mode });
    expect(response.status()).toBe(204);
  };
  try {
    await setMode("report_unavailable");
    await page.goto("/reports/987654321");
    await expect(page.getByRole("heading", { name: "Report status temporarily unavailable" })).toBeVisible();
    await expect(page.getByRole("button", { name: "Check status again" })).toBeVisible();
  } finally {
    await setMode("normal");
  }
  const response = await page.goto("/reports/987654321");
  expect(response?.status()).toBe(404);
});

test("workspace authentication outage can be retried without signing in again", async ({ page, request }) => {
  const control = process.env.ACCOUNTIQ_E2E_REPORT_PROXY_CONTROL;
  test.skip(!control, "Requires the isolated authentication fault proxy.");
  await register(page, regularEmail());
  const setMode = async (mode: string) => {
    const response = await request.post(`${control}/__test_control`, { data: mode });
    expect(response.status()).toBe(204);
  };
  try {
    await setMode("auth_unavailable");
    await page.goto("/account");
    await expect(page.getByRole("heading", { name: "AccountIQ could not load this page" })).toBeVisible();
    await setMode("normal");
    await page.getByRole("button", { name: "Try again" }).click();
    await expect(page.getByRole("heading", { name: "My reports", level: 2 })).toBeVisible();
    expect(new URL(page.url()).pathname).toBe("/account");
  } finally {
    await setMode("normal");
  }
});
