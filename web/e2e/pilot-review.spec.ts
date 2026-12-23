import { expect, test } from "@playwright/test";
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import path from "node:path";

import { adminEmail, password, register } from "./helpers";

const reportId = 301;
const fingerprint = "a".repeat(64);
const checks = {
  financials: "Source years, reconciliation and financial classifications checked",
  adjustments: "Owner inputs and earnings adjustments confirmed or clearly limited",
  assumptions: "Valuation assumptions, sensitivity and source claims reviewed",
  document: "Entire final PDF, practical summary and limitations reviewed",
  engagement: "Client identity, engagement scope and reviewer authority confirmed",
};

test("operator searches and pages real pilot queue records", async ({ page }) => {
  test.skip(process.env.ACCOUNTIQ_E2E_PILOT_QUEUE_SEED !== "true", "Requires a generated disposable test database.");
  test.setTimeout(90_000);
  await register(page, adminEmail(), { landing: "admin" });
  const python = process.env.ACCOUNTIQ_E2E_PYTHON ?? path.resolve(process.cwd(), "../venv/bin/python");
  const { stdout } = await promisify(execFile)(python, [path.resolve(process.cwd(), "../scripts/seed_e2e_pilot_queue.py")]);
  const ids = JSON.parse(stdout) as { unconfirmed: number[]; waived: number; latest: number };
  await page.goto("/admin/pilot");
  await expect(page.getByRole("button", { name: `Review #${ids.latest}`, exact: true })).toBeVisible();
  await page.getByLabel("Find a business or report number").fill("Fictional Harbour");
  await page.getByLabel("Payment record").selectOption("unconfirmed");
  await page.getByRole("button", { name: "Apply queue filters" }).click();
  await expect(page.getByRole("button", { name: `Review #${ids.unconfirmed[0]}`, exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: `Review #${ids.waived}`, exact: true })).toHaveCount(0);
  await page.getByLabel("Find a business or report number").fill(`#${ids.waived}`);
  await page.getByLabel("Payment record").selectOption("waived");
  await page.getByRole("button", { name: "Apply queue filters" }).click();
  await page.getByRole("button", { name: `Review #${ids.waived}`, exact: true }).click();
  await expect(page.getByRole("heading", { name: `Fictional Harbour Advisory · Report #${ids.waived}` })).toBeVisible();
  await page.getByRole("button", { name: "Clear queue filters" }).click();
  await page.getByRole("button", { name: "Load older reports" }).click();
  await expect(page.getByRole("button", { name: `Review #${ids.unconfirmed[0]}`, exact: true })).toBeVisible();
});

test("operator can record a waiver, release a reviewed version, deliver it, and place it on hold", async ({ page }) => {
  await page.goto("/");
  const authUrl = new URL("/api/backend/auth/login", page.url()).toString();
  const login = await page.request.post(authUrl, { form: { email: adminEmail(), password } });
  if (login.status() === 401) {
    const registration = await page.request.post(
      new URL("/api/backend/auth/register", page.url()).toString(),
      { form: { email: adminEmail(), password } },
    );
    expect(registration.status()).toBe(201);
  } else {
    expect(login.status()).toBe(200);
  }

  let currentFingerprint = fingerprint;
  let paymentStatus = "unconfirmed";
  let deliveryStatus = "awaiting_review";
  let deliveredAt: string | undefined;
  let deliveryPayload: unknown;
  let failNextDetailRefresh = false;
  let rejectNextSummary = true;
  let conflictNextSummary = false;
  let summaryDigest = "c".repeat(64);
  let filteredQueueRequested = false;
  let savedSummary: unknown = null;
  let summaryReportFingerprint: string | null = null;
  const events: Array<{ operator_id: number; action: string; detail: string; created_at: string }> = [];
  const detail = () => ({
    report: {
      id: reportId,
      name: "Fictional Workshop Ltd",
      fingerprint: currentFingerprint,
      generation_mode: "evidence",
      status: "done",
    },
    review: { payment_status: paymentStatus, delivered_at: deliveredAt },
    checks,
    events,
    delivery_status: deliveryStatus,
    client_summary: summaryReportFingerprint === currentFingerprint ? savedSummary : null,
    summary_fingerprint: summaryReportFingerprint === currentFingerprint ? summaryDigest : null,
    suggested_evidence: "The report's DCF scenarios show indicative equity values of $100 to $200. Confirm the reporting currency, valuation date and assumptions before relying on this range.",
  });

  await page.route("**/api/backend/admin/pilot/reports**", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    const path = url.pathname;
    if (request.method() === "GET" && path.endsWith("/admin/pilot/reports")) {
      if (url.searchParams.has("search") || url.searchParams.has("payment")) {
        filteredQueueRequested = url.searchParams.get("search") === "Fictional Workshop"
          && url.searchParams.get("payment") === "unconfirmed";
        await route.fulfill({ json: { reports: [{ id: reportId, name: "Fictional Workshop Ltd", status: "done",
          generation_mode: "evidence", payment_status: paymentStatus, delivery_status: deliveryStatus }],
          operator_only: true, next_before_report_id: null } });
        return;
      }
      if (url.searchParams.get("before_report_id") === String(reportId)) {
        await route.fulfill({ json: { reports: [{
          id: reportId - 1, name: "Older fictional business", status: "done",
          generation_mode: "evidence", payment_status: "unconfirmed", delivery_status: "awaiting_review",
        }], operator_only: true, next_before_report_id: null } });
        return;
      }
      await route.fulfill({
        json: {
          reports: [{
            id: reportId,
            name: "Fictional Workshop Ltd",
            status: "done",
            generation_mode: "evidence",
            payment_status: paymentStatus,
            delivery_status: deliveryStatus,
          }],
          operator_only: true,
          next_before_report_id: reportId,
        },
      });
      return;
    }
    if (request.method() === "GET" && path.endsWith(`/admin/pilot/reports/${reportId}`)) {
      if (failNextDetailRefresh) {
        failNextDetailRefresh = false;
        await route.abort();
        return;
      }
      await route.fulfill({ json: detail() });
      return;
    }
    if (request.method() === "POST") {
      const action = path.split("/").at(-1);
      const body = request.postDataJSON() as {
        status?: string; note?: string; fingerprint?: string; previous_summary_fingerprint?: string | null; summary?: unknown;
      };
      if (action === "payment") {
        paymentStatus = body.status ?? "waived";
        events.push({ operator_id: 1, action: "payment_recorded", detail: JSON.stringify(body), created_at: "2026-11-29T00:00:00Z" });
      } else if (action === "client-summary") {
        expect(body.previous_summary_fingerprint).toBe(summaryReportFingerprint === currentFingerprint ? summaryDigest : null);
        if (rejectNextSummary) {
          rejectNextSummary = false;
          await route.fulfill({ status: 422, json: {
            detail: "The client summary cannot fit on one readable page. Shorten the evidence, issues or next steps and save again.",
          } });
          return;
        }
        if (conflictNextSummary) {
          conflictNextSummary = false;
          savedSummary = { ...(savedSummary as object), evidence: "Another operator reviewed the fictional evidence." };
          summaryDigest = "d".repeat(64);
          await route.fulfill({ status: 409, json: { detail: "The client summary changed." } });
          return;
        }
        savedSummary = body.summary;
        summaryDigest = "c".repeat(64);
        summaryReportFingerprint = body.fingerprint ?? null;
        events.push({ operator_id: 1, action: "client_summary_saved", detail: "Synthetic summary", created_at: "2026-11-29T00:00:30Z" });
      } else if (action === "release") {
        if (body.fingerprint !== currentFingerprint) {
          await route.fulfill({ status: 409, json: { detail: "The report changed." } });
          return;
        }
        deliveryStatus = "released";
        events.push({ operator_id: 1, action: "released", detail: JSON.stringify(body), created_at: "2026-11-29T00:01:00Z" });
      } else if (action === "delivered") {
        deliveryPayload = body;
        deliveredAt = "2026-11-29T00:02:00Z";
        failNextDetailRefresh = true;
        events.push({ operator_id: 1, action: "manual_delivery_recorded", detail: JSON.stringify(body), created_at: deliveredAt });
      } else if (action === "hold") {
        deliveryStatus = "awaiting_review";
        deliveredAt = undefined;
        events.push({ operator_id: 1, action: "held", detail: JSON.stringify(body), created_at: "2026-11-29T00:03:00Z" });
      }
      await route.fulfill({ json: { delivery_status: deliveryStatus, notification_sent: false } });
      return;
    }
    await route.fulfill({ status: 404, json: { detail: "Unexpected synthetic review request" } });
  });

  await page.goto("/admin/pilot");
  await expect(page.getByRole("heading", { name: "Review and release" })).toBeVisible();
  await page.getByLabel("Find a business or report number").fill("Fictional Workshop");
  await page.getByLabel("Payment record").selectOption("unconfirmed");
  await page.getByRole("button", { name: "Apply queue filters" }).click();
  await expect(page.getByRole("button", { name: `Review #${reportId}` })).toBeVisible();
  await expect.poll(() => filteredQueueRequested).toBe(true);
  await page.getByRole("button", { name: "Clear queue filters" }).click();
  await page.getByRole("button", { name: "Load older reports" }).click();
  await expect(page.getByRole("button", { name: `Review #${reportId - 1}` })).toBeVisible();
  await expect(page.getByRole("button", { name: "Load older reports" })).toHaveCount(0);
  await page.getByRole("button", { name: `Review #${reportId}` }).click();
  await expect(page.getByRole("heading", { name: "Fictional Workshop Ltd · Report #301" })).toBeVisible();
  await page.getByText("Review a suggested DCF evidence sentence").click();
  const copyEvidence = page.getByRole("button", { name: "Copy suggestion into empty evidence field" });
  await copyEvidence.click();
  await expect(page.getByLabel("What the evidence supports")).toHaveValue(/\$100 to \$200/);
  await expect(copyEvidence).toBeDisabled();
  await page.getByLabel("What the evidence supports").fill("Existing reviewer evidence remains intact.");
  await expect(copyEvidence).toBeDisabled();
  await page.getByLabel("What the evidence supports").fill("");
  const missingFields = page.getByText(/Fields still needed to save the client summary/);
  await expect(missingFields).toContainText("(16)");
  const releaseSteps = page.getByText(/Remaining release steps/);
  await expect(releaseSteps).toContainText("(8)");
  await releaseSteps.click();
  await expect(page.getByRole("link", { name: "Record payment evidence or an authorised waiver" })).toBeVisible();
  await missingFields.click();
  await page.getByRole("link", { name: "Purpose and reliance (8 characters)" }).click();
  await expect(page.getByLabel("Purpose and permitted reliance")).toBeFocused();
  const purpose = page.getByLabel("Purpose and permitted reliance");
  await purpose.fill("Unsaved fictional purpose");
  expect(await page.evaluate(() => !window.dispatchEvent(new Event("beforeunload", { cancelable: true })))).toBe(true);
  for (const control of [
    page.getByRole("button", { name: "Clear queue filters" }),
    page.getByRole("button", { name: "Refresh report version" }),
    page.getByRole("button", { name: `Review #${reportId}` }),
    page.getByRole("link", { name: "Dashboard", exact: true }),
    page.getByRole("button", { name: "Sign out" }),
  ]) {
    page.once("dialog", (dialog) => void dialog.dismiss());
    await control.click();
    await expect(purpose).toHaveValue("Unsaved fictional purpose");
    await expect(page).toHaveURL(/\/admin\/pilot(?:#.*)?$/);
  }
  page.once("dialog", (dialog) => void dialog.accept());
  await page.getByRole("button", { name: `Review #${reportId}` }).click();
  await expect(purpose).toHaveValue("");

  const internalNote = page.getByLabel("Internal reviewer conclusion and limitations");
  const reference = page.getByLabel("Invoice / waiver reference");
  await internalNote.fill("Unsaved synthetic review conclusion for this report.");
  await reference.fill("FICTIONAL-123");
  expect(await page.evaluate(() => !window.dispatchEvent(new Event("beforeunload", { cancelable: true })))).toBe(true);
  page.once("dialog", (dialog) => void dialog.dismiss());
  await page.getByRole("button", { name: "Apply queue filters" }).click();
  await expect(internalNote).toHaveValue(/Unsaved synthetic review/);
  page.once("dialog", (dialog) => void dialog.accept());
  await page.getByRole("button", { name: "Refresh report version" }).click();
  await expect(internalNote).toHaveValue("");
  await expect(reference).toHaveValue("");

  const release = page.getByRole("button", { name: "Release this reviewed version" });
  async function saveSummary() {
    await page.getByLabel("Purpose and permitted reliance").fill("Fictional indicative valuation for planning.");
    await page.getByLabel("Reviewer name, role and approved credentials").fill("Synthetic reviewer");
    await page.getByLabel("What the evidence supports").fill("The fictional accounts support an indicative range subject to review.");
    for (let i = 1; i <= 3; i++) {
      await page.getByLabel(`Issue ${i} affecting interpretation`).fill(`Fictional issue ${i} requires confirmation.`);
      const step = page.getByRole("group", { name: `Next step ${i}` });
      await step.getByLabel("Action or document").fill("Obtain supporting schedule");
      await step.getByLabel("Why it matters").fill("Confirm the financial assumptions.");
      await step.getByLabel("Owner and agreed timing").fill("Owner next month");
    }
    await page.getByLabel("Review conversation").fill("Arrange a discussion after reviewing the source.");
    await expect(missingFields).toHaveCount(0);
    const expectRejection = rejectNextSummary;
    await page.getByRole("button", { name: "Save client summary draft" }).click();
    if (expectRejection) {
      await expect(page.getByRole("alert").filter({ hasText: "Shorten the evidence" })).toBeVisible();
      await expect(page.getByLabel("What the evidence supports")).toHaveValue("The fictional accounts support an indicative range subject to review.");
      await expect(page.getByRole("button", { name: "Save client summary draft" })).toBeEnabled();
      await page.getByRole("button", { name: "Save client summary draft" }).click();
    }
    await expect(page.getByRole("link", { name: "Preview client summary PDF" })).toBeVisible();
  }
  await expect(release).toBeDisabled();
  await page.getByLabel("Payment evidence").selectOption("waived");
  await page.getByLabel("Invoice / waiver reference").fill("SYNTHETIC-UI-TEST");
  await page.getByLabel("Verification note / reason for waiver").fill("Fictional browser test only. No invoice, payment or client engagement exists.");
  await page.getByRole("button", { name: "Record payment evidence" }).click();
  await expect(page.getByRole("status")).toContainText("Payment evidence was recorded");
  await expect(page.getByRole("status")).toContainText("did not take payment or send an email");
  await saveSummary();
  await page.getByLabel("What the evidence supports").fill("Updated fictional evidence supports a limited indicative range.");
  conflictNextSummary = true;
  await page.getByRole("button", { name: "Save client summary draft" }).click();
  await expect(page.getByRole("region", { name: "Compare saved client summary" })).toContainText("Another operator reviewed");
  await expect(page.getByLabel("What the evidence supports")).toHaveValue("Updated fictional evidence supports a limited indicative range.");
  await page.getByRole("button", { name: "Keep my draft for review" }).click();
  await page.getByRole("button", { name: "Save client summary draft" }).click();
  await expect(page.getByRole("link", { name: "Preview client summary PDF" })).toBeVisible();

  await page.getByLabel("Internal reviewer conclusion and limitations")
    .fill("Synthetic UI verification only; this fictional report is not approved for a client and is not professional advice.");
  await page.getByLabel(checks.financials).check();
  await expect(release).toBeDisabled();
  for (const check of Object.values(checks).slice(1)) await page.getByLabel(check).check();
  await expect(releaseSteps).toHaveCount(0);
  await expect(release).toBeEnabled();
  currentFingerprint = "b".repeat(64);
  await release.click();
  await expect(page.getByRole("alert").filter({ hasText: "Refresh the report" })).toBeVisible();
  page.once("dialog", (dialog) => void dialog.accept());
  await page.getByRole("button", { name: "Refresh saved report" }).click();
  await expect(page.getByRole("status")).toContainText("The report changed");
  await expect(release).toBeDisabled();
  for (const check of Object.values(checks)) await expect(page.getByLabel(check)).not.toBeChecked();
  await expect(page.getByLabel("Internal reviewer conclusion and limitations")).toHaveValue("");
  await saveSummary();
  await page.getByLabel("Internal reviewer conclusion and limitations")
    .fill("Synthetic review of the updated version. No client report is approved.");
  for (const check of Object.values(checks)) await page.getByLabel(check).check();
  await expect(release).toBeEnabled();
  await release.click();
  await expect(page.getByRole("status")).toContainText("released for manual delivery");
  await expect(page.getByRole("link", { name: "Download released PDF" })).toHaveAttribute(
    "href",
    `/api/backend/admin/pilot/reports/${reportId}/released-pdf`,
  );
  await expect(page.getByRole("link", { name: "Download released client summary" })).toHaveAttribute(
    "href", `/api/backend/admin/pilot/reports/${reportId}/released-client-summary`,
  );
  await expect(page.getByRole("link", { name: "Download released handoff ZIP" })).toHaveAttribute(
    "href", `/api/backend/admin/pilot/reports/${reportId}/released-handoff`,
  );

  await page.getByLabel("Delivery record (recipient, channel, date and follow-up)")
    .fill("Synthetic verification only. No recipient was contacted and no document was sent.");
  await page.getByRole("button", { name: "Record completed manual delivery" }).click();
  await expect.poll(() => deliveryPayload).toMatchObject({ fingerprint: currentFingerprint, summary_fingerprint: "c".repeat(64) });
  await expect(page.getByRole("status")).toContainText("The delivery record was saved");
  await expect(page.getByRole("alert").filter({ hasText: "The action was saved" })).toBeVisible();
  await page.getByLabel("Reason to hold delivery").fill("Synthetic hold reason while the saved report is refreshed.");
  await expect(page.getByRole("button", { name: "Hold delivery" })).toBeDisabled();
  page.once("dialog", (dialog) => void dialog.accept());
  await page.getByRole("button", { name: "Refresh saved report" }).click();
  await expect(page.getByText(/Manual delivery recorded/)).toBeVisible();
  await expect(page.getByRole("button", { name: "Record completed manual delivery" })).toHaveCount(0);
  await expect(page.getByRole("alert").filter({ hasText: "The action was saved" })).toHaveCount(0);

  await expect(page.getByText(/Holding blocks future report downloads/)).toBeVisible();
  await page.getByLabel("Reason to hold delivery")
    .fill("Synthetic hold test only. Delivery should stop while an operator checks the version.");
  await page.getByRole("button", { name: "Hold delivery" }).click();
  await expect(page.getByRole("status")).toContainText("The report is on hold");
  await expect(page.getByText(/Release: awaiting review/)).toBeVisible();
  await expect(page.getByRole("link", { name: "Download released PDF" })).toHaveCount(0);
  await expect(page.getByText(/held/).last()).toBeVisible();
});
