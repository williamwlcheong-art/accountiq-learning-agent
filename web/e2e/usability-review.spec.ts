import { expect, test } from "@playwright/test";
import { readFile } from "node:fs/promises";
import axe from "axe-core";
import { parseReviewRecord, reviewActionPlan, reviewCoverage, reviewProtocolAudit, reviewSummary, reviewTasks, type ReviewCode, type ReviewRecord } from "../lib/usability-review";
import { parseSelfReview, parseSelfReviewCollection, summarizeSelfReviews } from "../lib/self-guided-review";

function example(code: ReviewCode, mode: "public" | "workspace"): ReviewRecord {
  return {
    version: 1, code, mode, date: "2026-12-15", device: "desktop", consent: true,
    observations: reviewTasks(mode, code).map(([task]) => ({
      task, outcome: "unaided", minutes: 2, confidence: 4, severity: 0, note: "",
    })),
  };
}

test("protocol audit identifies missing participants, devices and safety follow-up", () => {
  const empty = reviewProtocolAudit([]);
  expect(empty[0].status).toBe("review_needed");
  expect(empty[0].tasks[0].missingCodes).toEqual(["O1", "O2", "A1", "A2"]);
  expect(empty[0].deviceGaps).toHaveLength(2);
  expect(empty[1].tasks.find((task) => task.task === "switch")?.missingCodes).toEqual(["A1", "A2"]);
  expect(empty[1].deviceGaps).toEqual([]);

  const records = (["O1", "O2", "A1", "A2"] as const).map((code) => example(code, "public"));
  records[2].device = "mobile";
  expect(reviewProtocolAudit(records)[0].status).toBe("coverage_recorded");
  records[0].observations[0].severity = 3;
  records[1].observations[1].severity = 2;
  records[2].observations[1].severity = 2;
  records[3].observations[2].outcome = "assisted";
  const audit = reviewProtocolAudit(records)[0];
  expect(audit.status).toBe("review_needed");
  expect(audit.tasks[0].action).toContain("fresh participant");
  expect(audit.tasks[1].action).toBe("Revise and retest");
  expect(audit.tasks[2].assistedOrLowConfidenceCodes).toEqual(["A2"]);
  expect(JSON.stringify(audit)).not.toContain('"note"');

  const duplicated = reviewProtocolAudit([...records, records[0]])[0];
  expect(duplicated.duplicateCodes).toEqual(["O1"]);
  expect(duplicated.tasks[0].missingCodes).toContain("O1");
});

test("self-guided imports validate task coverage and keep self-reports separate", () => {
  const review = { version: 1, type: "self-reported usability", role: "owner", mode: "public",
    responses: { service: "clear", valuation: "somewhat", credit: "unclear", next: "clear" },
    issues: { valuation: "terminology", credit: "numbers" } };
  const parsed = parseSelfReview(review);
  const summary = summarizeSelfReviews([{ code: "O1", review: parsed }]);
  expect(summary[0].tasks.find((task) => task.task === "credit")).toMatchObject({ unclear: 1, reasons: { numbers: 1 } });
  expect(summary[0].tasks[0].byRole).toEqual({ owner: 1, adviser: 0, other: 0 });
  expect(summary[1].count).toBe(0);
  for (const invalid of [
    { ...review, name: "unexpected" },
    { ...review, responses: { ...review.responses, next: undefined } },
    { ...review, issues: { ...review.issues, service: "other" } },
    { ...review, issues: { valuation: "terminology" } },
    { ...review, responses: { ...review.responses, switch: "clear" } },
  ]) expect(() => parseSelfReview(invalid)).toThrow();
  const collection = { version: 1, type: "self-reported usability summary", records: [{ code: "O1", review: parsed }] };
  expect(parseSelfReviewCollection(collection)).toEqual(collection.records);
  expect(() => parseSelfReviewCollection({ ...collection, records: [...collection.records, ...collection.records] })).toThrow();
  expect(() => parseSelfReviewCollection({ ...collection, records: [{ code: "A1", review: parsed }] })).toThrow();
});

test("anonymous review records validate fields and flag repeated or critical issues", () => {
  const first = example("O1", "public");
  const second = example("O2", "public");
  first.observations[0].severity = 2;
  second.observations[0].severity = 2;
  second.observations[1].severity = 3;
  expect(parseReviewRecord(first)).toEqual(first);
  expect(reviewSummary([first, second], "public")[0].action).toBe("Revise and retest");
  expect(reviewSummary([first, second], "public")[1].action).toBe("Stop and retest");
  first.observations[2].outcome = "assisted";
  first.observations[2].note = "Private free text must stay out of the plan";
  const plan = reviewActionPlan([first, second]);
  expect(plan.map((item) => item.priority)).toEqual(["Retest before release", "Revise and retest", "Investigate"]);
  expect(plan[2].sessionCodes).toEqual(["O1"]);
  expect(JSON.stringify(plan)).not.toContain("Private free text");
  expect(reviewTasks("workspace", "A1")).toHaveLength(6);
  expect(reviewTasks("workspace", "O1")).toHaveLength(5);
  expect(reviewCoverage([first, second, example("A1", "workspace")], "public"))
    .toEqual({ records: 2, owners: 2, advisers: 0, desktop: 2, mobile: 0 });
  for (const invalid of [
    { ...first, name: "Unexpected field" },
    { ...first, consent: false },
    { ...first, code: ["O1"] },
    { ...first, date: "2026-02-31" },
    { ...first, observations: first.observations.slice(1) },
    { ...first, observations: first.observations.map((item, index) => index ? item : { ...item, severity: 4 }) },
  ]) expect(() => parseReviewRecord(invalid)).toThrow();
});

test("facilitator review is local-only and supports anonymous recording and import", async ({ page }) => {
  const local = process.env.ACCOUNTIQ_USABILITY_SANDBOX === "true"
    && process.env.ACCOUNTIQ_E2E_MODE === "true"
    && process.env.ACCOUNTIQ_E2E_REAL_INGESTION === "true"
    && process.env.ACCOUNTIQ_DEPLOYMENT_ENV === "test"
    && process.env.ACCOUNTIQ_SELF_REGISTRATION_ENABLED === "true";
  if (!local) {
    const response = await page.goto("/usability-review");
    expect(response?.status()).toBe(404);
    await expect(page.getByRole("heading", { name: "Local usability reviews" })).toHaveCount(0);
    return;
  }
  await page.goto("/");
  await page.getByRole("link", { name: "Facilitator observation sheets" }).click();
  await expect(page.getByRole("heading", { name: "Local usability reviews" })).toBeVisible();
  await page.getByText("Public pages · Review needed", { exact: true }).click();
  await expect(page.getByRole("region", { name: "public protocol coverage" })).toBeVisible();
  await expect(page.getByText("Record a mobile check with at least one participant.")).toBeVisible();
  const selfReview = page.getByRole("region", { name: "Try a self-guided review" });
  const [creditGuide] = await Promise.all([
    page.waitForEvent("popup"), selfReview.getByRole("link", { name: "Open credit sample guide (new tab)" }).click(),
  ]);
  await expect(creditGuide).toHaveURL(/\/sample-guide#credit-guide$/);
  await expect(creditGuide.locator("#credit-guide")).toBeVisible();
  await creditGuide.close();
  await selfReview.getByLabel("Your role").selectOption("owner");
  for (const answer of await selfReview.getByLabel("How did it go?").all()) {
    await answer.selectOption("somewhat");
  }
  for (const reason of await selfReview.getByLabel("What made this difficult?").all()) {
    await reason.selectOption("terminology");
  }
  const warnsOnExit = () => page.evaluate(() => {
    const event = new Event("beforeunload", { cancelable: true });
    return !window.dispatchEvent(event);
  });
  expect(await warnsOnExit()).toBe(true);
  await selfReview.getByLabel("Review area").selectOption("workspace");
  await expect(selfReview.getByRole("alert")).toContainText("clears the current answers");
  await selfReview.getByRole("button", { name: "Keep current answers" }).click();
  await expect(selfReview.getByLabel("Review area")).toHaveValue("public");
  await expect(selfReview.getByLabel("How did it go?").first()).toHaveValue("somewhat");
  const [selfDownload] = await Promise.all([
    page.waitForEvent("download"), selfReview.getByRole("button", { name: "Download my review" }).click(),
  ]);
  const selfRecord = JSON.parse(await readFile((await selfDownload.path())!, "utf8"));
  expect(selfRecord).toEqual({ version: 1, type: "self-reported usability", role: "owner", mode: "public",
    responses: { service: "somewhat", valuation: "somewhat", credit: "somewhat", next: "somewhat" },
    issues: { service: "terminology", valuation: "terminology", credit: "terminology", next: "terminology" } });
  await expect(selfReview.getByRole("status")).toContainText("Nothing was sent");
  expect(await warnsOnExit()).toBe(false);
  await selfReview.getByLabel("Your role").selectOption("adviser");
  await selfReview.getByLabel("Review area").selectOption("workspace");
  await expect(selfReview.getByLabel("How did it go?")).toHaveCount(6);
  await expect(selfReview.getByText("Use Statement and report history to find saved reports.", { exact: false })).toBeVisible();
  await expect(selfReview.getByRole("link", { name: "Open your workspace (new tab)" }).first()).toHaveAttribute("href", "/workspace");
  for (const answer of await selfReview.getByLabel("How did it go?").all()) {
    await answer.selectOption("clear");
  }
  await expect(selfReview.getByLabel("What made this difficult?")).toHaveCount(0);
  const [workspaceDownload] = await Promise.all([
    page.waitForEvent("download"), selfReview.getByRole("button", { name: "Download my review" }).click(),
  ]);
  const workspaceRecord = JSON.parse(await readFile((await workspaceDownload.path())!, "utf8"));
  expect(workspaceRecord).toEqual({ version: 1, type: "self-reported usability", role: "adviser", mode: "workspace",
    responses: { workspace: "clear", source: "clear", analysis: "clear", scenario: "clear", report: "clear", switch: "clear" }, issues: {} });
  const collector = page.getByRole("region", { name: "Collect self-guided reviews" });
  const selfImport = collector.getByLabel("Import self-guided review JSON");
  const file = (record: unknown) => ({ name: "review.json", mimeType: "application/json", buffer: Buffer.from(JSON.stringify(record)) });
  await selfImport.setInputFiles(file(workspaceRecord));
  await expect(collector.getByRole("alert")).toContainText("matching the review's role");
  await collector.getByLabel("Anonymous participant code").selectOption("A1");
  await selfImport.setInputFiles(file(workspaceRecord));
  await expect(collector.getByRole("heading", { name: "Workspace self-reported summary" })).toBeVisible();
  await selfImport.setInputFiles(file(workspaceRecord));
  await expect(collector.getByRole("alert")).toContainText("already recorded");
  await collector.getByLabel("Anonymous participant code").selectOption("O1");
  await selfImport.setInputFiles(file(selfRecord));
  await expect(collector.getByRole("heading", { name: "Public pages self-reported summary" })).toBeVisible();
  expect(await warnsOnExit()).toBe(true);
  const [collected] = await Promise.all([
    page.waitForEvent("download"), collector.getByRole("button", { name: "Download self-reported summary" }).click(),
  ]);
  const collectedData = JSON.parse(await readFile((await collected.path())!, "utf8"));
  expect(collectedData.type).toBe("self-reported usability summary");
  expect(collectedData.summary[0].tasks[0].reasons).toEqual({ terminology: 1 });
  expect(await warnsOnExit()).toBe(false);
  const removeReview = collector.getByRole("button", { name: "Remove self-guided review" });
  while (await removeReview.count()) await removeReview.first().click();
  await collector.getByLabel("Restore saved collection JSON").setInputFiles(file(collectedData));
  await expect(collector.getByRole("status")).toContainText("Saved collection restored");
  await expect(collector.getByRole("heading", { name: "Workspace self-reported summary" })).toBeVisible();
  await expect(collector.getByRole("heading", { name: "Public pages self-reported summary" })).toBeVisible();
  expect(await warnsOnExit()).toBe(false);
  await page.getByRole("button", { name: "Start observation sheet" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "Confirm consent" })).toBeVisible();
  await page.getByLabel("Session date").fill("2026-12-15");
  await page.getByRole("checkbox", { name: /participant agreed/ }).check();
  await page.getByRole("button", { name: "Start observation sheet" }).click();
  await page.getByRole("button", { name: "Add session to review" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "Complete the outcome" })).toBeVisible();
  const tasks = page.getByRole("group").filter({ has: page.getByLabel("Outcome") });
  await expect(tasks).toHaveCount(5);
  await page.addScriptTag({ content: axe.source });
  const audit = () => page.evaluate(async () => {
    const result = await window.axe.run(document, { runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "best-practice"] } });
    return result.violations.map((item) => ({ id: item.id, targets: item.nodes.flatMap((node) => node.target) }));
  });
  expect(await audit()).toEqual([]);
  for (const task of await tasks.all()) {
    await task.getByLabel("Outcome").selectOption("unaided");
    await task.getByLabel("Time in minutes").fill("2");
    await task.getByLabel("Confidence").selectOption("4");
    await task.getByLabel("Issue severity").selectOption("2");
  }
  await page.getByRole("button", { name: "Add session to review" }).click();
  await expect(page.getByRole("heading", { name: "Public pages summary" })).toBeVisible();
  expect(await warnsOnExit()).toBe(true);
  await page.getByRole("button", { name: "Edit record" }).click();
  await tasks.first().getByLabel("Issue severity").selectOption("3");
  await page.getByRole("button", { name: "Cancel changes" }).click();
  await expect(page.getByText("Changes discarded. The previous record is unchanged.")).toBeVisible();
  await page.getByRole("button", { name: "Edit record" }).click();
  await tasks.first().getByLabel("Issue severity").selectOption("3");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByText("Session updated. Download the revised record before leaving the page.")).toBeVisible();
  const [download] = await Promise.all([
    page.waitForEvent("download"), page.getByRole("button", { name: "Download record" }).click(),
  ]);
  const filePath = await download.path();
  expect(filePath).toBeTruthy();
  expect(parseReviewRecord(JSON.parse(await readFile(filePath!, "utf8")) as unknown).code).toBe("O1");
  expect(await warnsOnExit()).toBe(false);
  const input = page.getByLabel("Import anonymous session JSON files");
  await input.setInputFiles({ name: "O2.json", mimeType: "application/json", buffer: Buffer.from(JSON.stringify(example("O2", "public"))) });
  await expect(page.getByText("Imported 1 anonymous session record(s) into this review.")).toBeVisible();
  await input.setInputFiles({ name: "O2.json", mimeType: "application/json", buffer: Buffer.from(JSON.stringify(example("O2", "public"))) });
  await expect(page.getByRole("alert").filter({ hasText: "already exists" })).toBeVisible();
  await page.evaluate(() => {
    const original = File.prototype.text;
    File.prototype.text = function () {
      return new Promise<string>((resolve, reject) => {
        window.addEventListener("release-review-import", () => {
          File.prototype.text = original;
          original.call(this).then(resolve, reject);
        }, { once: true });
      });
    };
  });
  await input.setInputFiles({ name: "A1.json", mimeType: "application/json", buffer: Buffer.from(JSON.stringify(example("A1", "workspace"))) });
  await expect(input).toBeDisabled();
  await expect(page.getByRole("button", { name: "Start observation sheet" })).toBeDisabled();
  await expect(page.getByRole("button", { name: "Edit record" }).first()).toBeDisabled();
  await page.evaluate(() => window.dispatchEvent(new Event("release-review-import")));
  await expect(page.getByRole("heading", { name: "Workspace summary" })).toBeVisible();
  await expect(input).toBeEnabled();
  const [summary] = await Promise.all([
    page.waitForEvent("download"), page.getByRole("button", { name: "Download summary without notes" }).click(),
  ]);
  const summaryPath = await summary.path();
  expect(summaryPath).toBeTruthy();
  const content = JSON.parse(await readFile(summaryPath!, "utf8"));
  expect(content.recordCount).toBe(3);
  expect(content.coverage.public.owners).toBe(2);
  expect(content.public[0].action).toBe("Stop and retest");
  expect(content.actionPlan[0]).toMatchObject({ task: "service", priority: "Retest before release", sessionCodes: ["O1"] });
  expect(content.protocolAudit[0].status).toBe("review_needed");
  expect(content.protocolAudit[0].tasks[0]).toMatchObject({ missingCodes: ["A1", "A2"], criticalCodes: ["O1"] });
  expect(content.protocolAudit[1].tasks.find((task: { task: string }) => task.task === "switch").missingCodes).toEqual(["A2"]);
  await expect(page.getByRole("region", { name: "Follow-up actions" })).toContainText("Retest before release");
  expect(content.workspace).toHaveLength(6);
  expect(JSON.stringify(content)).not.toContain('"note"');
  await page.setViewportSize({ width: 320, height: 800 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320);
  expect(await audit()).toEqual([]);
});
