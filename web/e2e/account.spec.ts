import { expect, test } from "@playwright/test";
import path from "node:path";
import { readFile } from "node:fs/promises";

import { expectNoHorizontalOverflow, register, regularEmail } from "./helpers";

test("workspace reveals more businesses and searches the entire portfolio", async ({ page }) => {
  await register(page, regularEmail());
  const businesses = Array.from({ length: 26 }, (_, index) => ({
    company_id: index + 1, business_name: `Client ${String(index + 1).padStart(2, "0")}`,
    sector: "Services", country: "NZ", document_count: 1, ready_document_count: 1,
    processing_document_count: 0, failed_document_count: 0, latest_upload_at: null,
    report_count: 0, latest_report_id: null, latest_report_type: null, latest_report_status: null,
    latest_report_at: null,
  }));
  const requests: string[] = [];
  await page.route("**/api/backend/wizard/workspace?*", (route) => {
    const params = new URL(route.request().url()).searchParams;
    requests.push(params.toString());
    const offset = Number(params.get("offset"));
    const query = (params.get("search") ?? "").toLowerCase();
    const matches = businesses.filter((business) => business.business_name.toLowerCase().includes(query));
    const pageBusinesses = matches.slice(offset, offset + 12);
    return route.fulfill({ json: { businesses: pageBusinesses, total: businesses.length, matching: matches.length,
      has_processing: false, next_offset: offset + pageBusinesses.length < matches.length ? offset + pageBusinesses.length : null } });
  });
  await page.goto("/workspace");
  await expect(page.getByRole("article")).toHaveCount(12);
  await expect(page.getByText("Showing 12 of 26 businesses.")).toBeVisible();
  await page.getByRole("button", { name: "Show more businesses" }).click();
  await expect(page.getByRole("article")).toHaveCount(24);
  await expect(page.getByRole("article", { name: "Client 13" })).toBeFocused();
  await page.getByLabel("Search businesses or clients").fill("Client 26");
  await expect(page.getByRole("article")).toHaveCount(1);
  await expect(page.getByRole("article", { name: "Client 26" })).toBeVisible();
  await page.getByRole("button", { name: "Clear search and filters" }).click();
  await expect(page.getByRole("article")).toHaveCount(12);
  await page.getByRole("button", { name: "Show more businesses" }).click();
  await page.getByRole("button", { name: "Show more businesses" }).click();
  await expect(page.getByRole("article")).toHaveCount(26);
  await expect(page.getByRole("button", { name: "Show more businesses" })).toHaveCount(0);
  expect(requests.some((request) => new URLSearchParams(request).get("offset") === "24")).toBe(true);
  expect(requests.some((request) => new URLSearchParams(request).get("search") === "Client 26")).toBe(true);
});

test("workspace search failure can return to previous results or retry", async ({ page }) => {
  await register(page, regularEmail());
  let searchFails = true;
  const business = {
    company_id: 42, business_name: "Harbour Tools", sector: "Services", country: "NZ",
    document_count: 1, ready_document_count: 1, processing_document_count: 0, failed_document_count: 0,
    latest_upload_at: null, report_count: 0, latest_report_id: null, latest_report_type: null,
    latest_report_status: null, latest_report_at: null,
  };
  await page.route("**/api/backend/wizard/workspace?*", (route) => {
    const search = new URL(route.request().url()).searchParams.get("search");
    if (search === "Harbour" && searchFails) return route.fulfill({ status: 503 });
    const businesses = search ? [business] : [business, { ...business, company_id: 43, business_name: "Kauri Services" }];
    return route.fulfill({ json: { businesses, total: 2, matching: businesses.length,
      has_processing: false, next_offset: null } });
  });
  await page.goto("/workspace");
  await expect(page.getByRole("article", { name: "Harbour Tools" })).toBeVisible();
  const search = page.getByLabel("Search businesses or clients");
  await search.fill("Harbour");
  const error = page.getByRole("alert").filter({ hasText: "We could not update the business results" });
  await expect(error).toContainText("Results for the current search are unavailable");
  await expect(page.getByText("Updating business results…")).toHaveCount(0);
  await page.getByRole("button", { name: "Return to previous results" }).click();
  await expect(search).toHaveValue("");
  await expect(page.getByRole("article", { name: "Harbour Tools" })).toBeVisible();
  await search.fill("Harbour");
  await expect(error).toBeVisible();
  searchFails = false;
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.getByRole("article", { name: "Harbour Tools" })).toBeVisible();
  await expect(search).toHaveValue("Harbour");
  await expect(error).toHaveCount(0);
});

test("new account has a clear empty report state and can start an application", async ({ page }) => {
  const email = regularEmail();
  await register(page, email);

  await page.goto("/account");
  await expect(page.getByRole("heading", { name: "Account", level: 1 })).toBeVisible();
  await expect(page.getByRole("main").getByText(email, { exact: true })).toBeVisible();
  await expect(page.getByRole("link", { name: "AccountIQ Workspace" })).toHaveAttribute("href", "/workspace");
  await expect(page.getByRole("heading", { name: "My reports", level: 2 })).toBeVisible();
  await expect(page.getByText("Member since").locator("..").locator("dd")).toHaveText(/\d{1,2} \w{3} \d{4}/);
  await expect(page.getByText(/your reports will appear here as soon as preparation starts/i)).toBeVisible();

  await page.getByRole("link", { name: "Prepare a report" }).click();
  await expect(page).toHaveURL(/\/wizard$/);
});

test("report history filters, loads older results and retains results after an error", async ({ page }) => {
  await register(page, regularEmail());
  await page.goto("/account");
  const report = (id: number, status = "done", delivery_status = "released") => ({
    id, business_name: "Harbour Tools", report_type: "valuation_advisory", status,
    delivery_status, purchase_status: null, created_at: "2026-11-06 22:00:00",
  });
  let fail = true;
  await page.route("**/api/backend/wizard/report-history?*", async (route) => {
    const query = new URL(route.request().url()).searchParams;
    if (query.get("before_report_id")) return route.fulfill({ json: {
      reports: [report(10, "done", "awaiting_review")], next_before_report_id: null,
    } });
    if (fail) { fail = false; return route.fulfill({ status: 503 }); }
    expect(query.get("search")).toBe("Harbour");
    expect(query.get("report_type")).toBe("valuation_advisory");
    return route.fulfill({ json: { reports: [report(20)], next_before_report_id: 20 } });
  });
  const history = page.getByRole("region", { name: "My reports" });
  await history.getByLabel("Search business or report number").fill("Harbour");
  await history.getByLabel("Report type").selectOption("valuation_advisory");
  await history.getByRole("button", { name: "Apply report filters" }).click();
  await expect(history.getByRole("alert")).toContainText("could not be updated");
  await history.getByRole("button", { name: "Apply report filters" }).click();
  await expect(history.getByRole("link", { name: /Valuation report #20/ })).toHaveAttribute("href", "/reports/20");
  await history.getByRole("button", { name: "Load older reports" }).click();
  await expect(history.getByRole("link", { name: /Valuation report #10/ })).toBeVisible();
  await expect(history.getByText("Awaiting operator review")).toBeVisible();
  await expect(history.getByRole("button", { name: "Load older reports" })).toHaveCount(0);
  await page.setViewportSize({ width: 320, height: 720 });
  await expectNoHorizontalOverflow(page);
});

test("owners can compare released valuation summaries and clear the selection", async ({ page }) => {
  await register(page, regularEmail());
  await page.goto("/account");
  const reports = [20, 19, 18].map((id) => ({ id, company_id: id === 18 ? 2 : 1,
    business_name: id === 18 ? "Other Client" : "Harbour Tools", report_type: "valuation_advisory",
    status: "done", delivery_status: "released", purchase_status: null, created_at: "2026-11-06 22:00:00" }));
  await page.route("**/api/backend/wizard/report-history?*", (route) => {
    const search = new URL(route.request().url()).searchParams.get("search");
    return route.fulfill({ json: { reports: search === "Other" ? reports.slice(2) : reports, next_before_report_id: null } });
  });
  await page.route("**/api/backend/wizard/report-comparison?*", (route) => {
    const query = new URL(route.request().url()).searchParams;
    expect([query.get("first"), query.get("second")]).toEqual(["20", "19"]);
    return route.fulfill({ json: { business_name: "Harbour Tools", reports: reports.slice(0, 2).map((report) => ({
      id: report.id, created_at: report.created_at, requested_valuation_date: "2026-06-30", purpose: "Sale", demo: false,
      rows: { "DCF - midpoint": ["10% discount rate", "$100", "$90", "$10", "$80"] },
    })) } });
  });
  const history = page.getByRole("region", { name: "My reports" });
  await history.getByRole("button", { name: "Apply report filters" }).click();
  await history.getByLabel("Select report #20 for comparison").check();
  await expect(history.getByRole("region", { name: "Selected reports" })).toContainText("Harbour Tools");
  await expect(history.getByLabel("Select report #18 for comparison")).toBeDisabled();
  await history.getByLabel("Search business or report number").fill("Other");
  await history.getByRole("button", { name: "Apply report filters" }).click();
  await expect(history.getByLabel("Select report #20 for comparison")).toHaveCount(0);
  await expect(history.getByRole("region", { name: "Selected reports" })).toContainText("#20");
  await expect(history.getByLabel("Select report #18 for comparison")).toBeDisabled();
  await history.getByRole("button", { name: "Clear report filters" }).click();
  await history.getByLabel("Select report #19 for comparison").check();
  await history.getByRole("button", { name: "Compare selected reports" }).click();
  await expect(history.getByRole("table")).toContainText("DCF - midpoint");
  await expect(history.getByRole("table")).toContainText("Indicated equity value");
  await expect(history.getByRole("table")).toContainText("Requested valuation date 2026-06-30");
  await history.getByRole("button", { name: "Clear selection" }).click();
  await expect(history.getByRole("table")).toHaveCount(0);
  await expect(history.getByLabel("Select report #18 for comparison")).toBeEnabled();
  await history.getByLabel("Select report #18 for comparison").check();
  await history.getByRole("button", { name: "Remove report #18" }).click();
  await expect(history.getByRole("region", { name: "Selected reports" })).toHaveCount(0);
});

test("advisers can compare released credit screening figures and facility terms", async ({ page }) => {
  await register(page, regularEmail());
  await page.goto("/account");
  const reports = [30, 29, 28, 27].map((id) => ({
    id, company_id: 1, business_name: "Harbour Tools",
    report_type: id === 28 ? "valuation_advisory" : "bank_credit_paper",
    status: "done", delivery_status: id === 27 ? "awaiting_review" : "released",
    purchase_status: null, created_at: "2026-11-06 22:00:00",
  }));
  await page.route("**/api/backend/wizard/report-history?*", (route) =>
    route.fulfill({ json: { reports, next_before_report_id: null } }));
  await page.route("**/api/backend/wizard/report-comparison?*", (route) => {
    expect(new URL(route.request().url()).searchParams.get("first")).toBe("30");
    return route.fulfill({ json: { business_name: "Harbour Tools", report_type: "bank_credit_paper",
      reports: reports.slice(0, 2).map((report) => ({ id: report.id, created_at: report.created_at, demo: false,
        credit_sections: {
          screening: { headers: ["Metric", "Base case", "Threshold / interpretation", "Comment"],
            rows: [["Gross screening debt ceiling", report.id === 30 ? "$100,000" : "$80,000", "Before existing debt", "Not approval"]] },
          facility: { headers: ["Facility term", "Proposed / supplied detail", "Credit treatment"],
            rows: [["Amount requested", "$50,000", "Verify collateral"]] },
        },
      })),
    } });
  });
  const history = page.getByRole("region", { name: "My reports" });
  await history.getByRole("button", { name: "Apply report filters" }).click();
  await history.getByLabel("Select report #30 for comparison").check();
  await expect(history.getByLabel("Select report #28 for comparison")).toBeDisabled();
  await expect(history.getByLabel("Select report #27 for comparison")).toHaveCount(0);
  await history.getByLabel("Select report #29 for comparison").check();
  await history.getByRole("button", { name: "Compare selected reports" }).click();
  const screening = history.getByRole("region", { name: "Credit screening figures" });
  await expect(screening).toContainText("$100,000");
  await expect(screening).toContainText("$80,000");
  await expect(screening).toContainText("Before existing debt");
  await expect(history.getByRole("region", { name: "Facility terms" })).toContainText("Verify collateral");
  await page.setViewportSize({ width: 320, height: 720 });
  await expectNoHorizontalOverflow(page);
});

test("new account sees an honest empty business workspace", async ({ page }) => {
  await register(page, regularEmail(), { landing: "workspace" });
  await page.goto("/workspace");

  await expect(page.getByRole("heading", { name: "Your businesses & clients" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "No businesses yet" })).toBeVisible();
  await expect(page.getByText(/add a business profile now, or upload statements/i)).toBeVisible();
  await expect(page.getByRole("button", { name: "Add a business", exact: true })).toBeVisible();
  await expect(page.getByRole("link", { name: "Prepare your first report" })).toHaveAttribute("href", "/wizard?new_application=true");
  await page.getByRole("link", { name: "My reports" }).click();
  await expect(page).toHaveURL(/\/account$/);
  await expect(page.getByRole("heading", { name: "My reports" })).toBeVisible();
});

test("adviser workspace groups businesses and offers saved statements and report links", async ({ page }) => {
  await register(page, regularEmail());
  await page.route("**/api/backend/wizard/workspace?*", async (route) => {
    await route.fulfill({ json: { businesses: [{
      company_id: 42,
      business_name: "Harbour Engineering Limited",
      sector: "Engineering",
      country: "NZ",
      document_count: 4,
      ready_document_count: 2,
      processing_document_count: 1,
      failed_document_count: 1,
      latest_upload_at: "2026-11-06 22:00:00",
      report_count: 1,
      latest_report_id: 900,
      latest_report_type: "valuation_advisory",
      latest_report_status: "done",
      latest_report_at: "2026-11-06 23:00:00",
      saved_application_step: "intake",
      saved_application_updated_at: "2026-11-06 22:30:00",
    }] } });
  });
  await page.goto("/workspace");

  await expect(page.getByRole("heading", { name: "Harbour Engineering Limited" })).toBeVisible();
  const businessStatus = page.getByRole("list", { name: "Harbour Engineering Limited file and report status" });
  await expect(businessStatus.locator("li").nth(0)).toContainText("2");
  await expect(businessStatus.locator("li").nth(0)).toContainText("ready to use");
  await expect(page.getByText(/1 file is still being read/i)).toBeVisible();
  await expect(page.getByText(/1 file needs attention/i)).toBeVisible();
  await expect(page.getByRole("link", { name: "Resume saved application" })).toHaveAttribute("href", "/wizard?company_id=42");
  await expect(page.getByText(/application in progress, last saved/i)).toBeVisible();
  await expect(page.getByRole("link", { name: "Add statements" })).toHaveAttribute("href", "/wizard?company_id=42&add_statements=true");
  await expect(page.getByRole("link", { name: "Open latest valuation report" })).toHaveAttribute("href", "/reports/900");
  const latestCard = page.getByRole("article").filter({ has: page.getByRole("link", { name: "Open latest valuation report" }) });
  await expect(latestCard.getByText("Suggested next step")).toBeVisible();
  await expect(latestCard.getByText(/Resume your saved application/)).toBeVisible();
  await expect(latestCard.getByRole("link", { name: "Resume saved application" })).toHaveClass(/button-primary/);
  await expect(page.getByRole("link", { name: "Add a business or statements" })).toHaveAttribute("href", "/wizard?new_application=true");
  await page.setViewportSize({ width: 390, height: 844 });
  await expectNoHorizontalOverflow(page);
});

test("advisers can find clients and browse each business's statement and report history", async ({ page }) => {
  await register(page, regularEmail());
  const base = {
    document_count: 1, ready_document_count: 1, processing_document_count: 0, failed_document_count: 0,
    latest_upload_at: "2026-11-06 22:00:00", report_count: 0, latest_report_id: null,
    latest_report_type: null, latest_report_status: null, latest_report_at: null, country: "NZ",
  };
  await page.route("**/api/backend/wizard/workspace?*", (route) => route.fulfill({ json: { businesses: [
    { ...base, company_id: 42, business_name: "Harbour Engineering", sector: "Engineering", failed_document_count: 1,
      report_count: 1, latest_report_id: 80, latest_report_type: "valuation_advisory", latest_report_status: "done", latest_report_delivery_status: "awaiting_review" },
    { ...base, company_id: 99, business_name: "Alpine Foods", sector: "Food", saved_application_step: "intake" },
    { ...base, company_id: 100, business_name: "River Design", sector: "Design", processing_document_count: 1 },
  ] } }));
  let historyRequests = 0;
  await page.route("**/api/backend/wizard/company/42/history*", async (route) => {
    historyRequests += 1;
    if (historyRequests === 1) return route.fulfill({ status: 503 });
    const cursor = new URL(route.request().url()).searchParams.get("before_report_id");
    return route.fulfill({ json: {
      company_id: 42, business_name: "Harbour Engineering",
      documents: cursor ? null : [{ id: 10, filename: "Annual accounts.pdf", extraction_status: "done", created_at: "2026-11-06 22:00:00" }],
      reports: cursor
        ? [{ id: 70, report_type: "bank_credit_paper", status: "done", delivery_status: "standard", purchase_status: null, created_at: "2026-10-01 00:00:00" }]
        : [{ id: 80, report_type: "valuation_advisory", status: "done", delivery_status: "awaiting_review", purchase_status: null, created_at: "2026-11-01 00:00:00" }],
      next_before_report_id: cursor ? null : 80,
    } });
  });
  await page.goto("/workspace");
  const search = page.getByLabel("Search businesses or clients");
  await search.fill("food");
  await expect(page.getByRole("heading", { name: "Alpine Foods" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Harbour Engineering" })).toHaveCount(0);
  await search.fill("no match");
  await expect(page.getByRole("heading", { name: "No matching businesses" })).toBeVisible();
  await page.getByRole("button", { name: "Clear search and filters" }).click();
  await page.getByLabel("Filter by activity").selectOption("attention");
  await expect(page.getByRole("heading", { name: "Harbour Engineering" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Alpine Foods" })).toHaveCount(0);
  await page.getByLabel("Filter by activity").selectOption("saved");
  await expect(page.getByRole("heading", { name: "Alpine Foods" })).toBeVisible();
  await page.getByRole("button", { name: "Clear search and filters" }).click();
  await page.getByLabel("Sort businesses").selectOption("name");
  await expect(page.getByRole("article").first()).toContainText("Alpine Foods");
  const harbour = page.getByRole("article").filter({ has: page.getByRole("heading", { name: "Harbour Engineering" }) });
  await expect(harbour.getByRole("link", { name: "View latest report status · Awaiting operator review" })).toHaveAttribute("href", "/reports/80");
  await expect(harbour.getByText(/View the latest report status for its current stage/)).toBeVisible();
  await expect(harbour.getByRole("link", { name: "View latest report status · Awaiting operator review" })).toHaveClass(/button-primary/);
  await harbour.getByText("Statement and report history").click();
  await expect(harbour.getByText("We could not load this business’s history. Please try again.")).toBeVisible();
  await harbour.getByRole("button", { name: "Try again" }).click();
  await expect(harbour.getByRole("link", { name: /Annual accounts.pdf/ })).toHaveAttribute("href", "/api/backend/wizard/document/10/source");
  await expect(harbour.getByText("Awaiting operator review", { exact: true })).toBeVisible();
  await expect(harbour.getByRole("link", { name: /Valuation report · View status/ })).toHaveAttribute("href", "/reports/80");
  await harbour.getByRole("button", { name: "Load older reports" }).click();
  await expect(harbour.getByRole("link", { name: /Credit paper · Open report/ })).toHaveAttribute("href", "/reports/70");
  await expect(harbour.getByRole("button", { name: "Load older reports" })).toHaveCount(0);
  expect(historyRequests).toBe(3);
  await page.setViewportSize({ width: 320, height: 720 });
  await expectNoHorizontalOverflow(page);
});

test("workspace shows older processing reports when the latest report is ready", async ({ page }) => {
  test.setTimeout(90_000);
  // Exercise foreground polling even when the test runner has other windows open.
  await page.addInitScript(() => {
    Object.defineProperty(document, "hidden", { configurable: true, get: () => false });
    Object.defineProperty(document, "visibilityState", { configurable: true, get: () => "visible" });
  });
  await register(page, regularEmail());
  let requests = 0;
  await page.route("**/api/backend/wizard/workspace?*", (route) => {
    requests += 1;
    const processing = requests < 3;
    return route.fulfill({ json: {
      businesses: [{
        company_id: 42, business_name: "Harbour Engineering", sector: "Engineering", country: "NZ",
        document_count: 1, ready_document_count: 1, processing_document_count: 0, failed_document_count: 0,
        latest_upload_at: "2026-11-06 22:00:00", report_count: 2, processing_report_count: processing ? 1 : 0,
        latest_report_id: 80, latest_report_type: "valuation_advisory", latest_report_status: "done",
        latest_report_delivery_status: "standard", latest_report_at: "2026-11-07 22:00:00",
      }],
      total: 1, matching: 1, has_processing: processing, next_offset: null,
    } });
  });
  await page.goto("/workspace");
  const business = page.getByRole("article", { name: "Harbour Engineering" });
  await expect(business.getByText("1 report is being prepared.", { exact: false })).toBeVisible();
  await expect(business.getByRole("link", { name: "Open latest valuation report" })).toBeVisible();
  await expect(business.getByText(/Open the latest report to review its findings/)).toBeVisible();
  await expect(business.getByRole("link", { name: "Open latest valuation report" })).toHaveClass(/button-primary/);
  await page.getByRole("button", { name: "Refresh processing status" }).click();
  await expect(business.getByText("1 report is being prepared.", { exact: false })).toHaveCount(0, { timeout: 20_000 });
});

test("open business history refreshes processing and retains older reports after an outage", async ({ page }) => {
  await register(page, regularEmail());
  await page.route("**/api/backend/wizard/workspace?*", (route) => route.fulfill({ json: { businesses: [{
    company_id: 42, business_name: "Harbour Engineering", sector: "Engineering", country: "NZ",
    document_count: 1, ready_document_count: 1, processing_document_count: 0, failed_document_count: 0,
    latest_upload_at: null, report_count: 2, latest_report_id: null, latest_report_type: null,
    latest_report_status: null, latest_report_at: null,
  }] } }));
  const report = (id: number, status: string) => ({ id, status, report_type: "valuation_advisory",
    created_at: "2026-11-06 22:00:00", purchase_status: null, delivery_status: "standard" });
  let firstPageRequests = 0;
  await page.route("**/api/backend/wizard/company/42/history*", async (route) => {
    const cursor = new URL(route.request().url()).searchParams.get("before_report_id");
    if (cursor) return route.fulfill({ json: { company_id: 42, business_name: "Harbour Engineering",
      documents: null, reports: [report(70, "done")], next_before_report_id: null } });
    firstPageRequests += 1;
    if (firstPageRequests === 2) return route.fulfill({ status: 503 });
    return route.fulfill({ json: { company_id: 42, business_name: "Harbour Engineering",
      documents: [{ id: 10, filename: "Accounts.pdf", created_at: "2026-11-06 22:00:00",
        extraction_status: firstPageRequests === 1 ? "processing" : "done" }],
      reports: [{ ...report(80, firstPageRequests === 1 ? "generating" : "done"),
        delivery_status: firstPageRequests === 3 ? "awaiting_review" : firstPageRequests >= 4 ? "released" : "standard" }],
      next_before_report_id: 80 } });
  });
  await page.goto("/workspace");
  await page.getByText("Statement and report history").click();
  await expect(page.getByText(/Being read · Added/)).toBeVisible();
  await page.getByRole("button", { name: "Load older reports" }).click();
  await expect(page.getByRole("link", { name: /Valuation report · Open report/ })).toHaveAttribute("href", "/reports/70");
  await expect(page.getByText(/History could not be refreshed/)).toBeVisible({ timeout: 15000 });
  await page.getByRole("button", { name: "Retry refresh now" }).click();
  await expect(page.getByText(/Read · review before use · Added/)).toBeVisible({ timeout: 15000 });
  await expect(page.getByRole("link", { name: "Review business figures" })).toHaveAttribute("href", "/wizard?company_id=42&review_figures=true");
  await expect(page.getByText("Awaiting operator review", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Refresh history" }).click();
  await expect(page.getByRole("link", { name: /Valuation report · Open report/ })).toHaveCount(2);
  await expect(page.getByRole("link", { name: /Valuation report · Open report/ }).last()).toHaveAttribute("href", "/reports/70");
});

test("real statement review opens from business history after saving", async ({ page }) => {
  test.skip(process.env.ACCOUNTIQ_E2E_REAL_INGESTION !== "true", "Uses isolated local PDF ingestion.");
  test.setTimeout(180_000);
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Fictional Review Workshop");
  await page.setInputFiles('input[type="file"]', path.resolve(process.cwd(), "../tests/fixtures/synthetic-nz-financial-statements-scan.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /choose your report|check .*figures|choose the source/i })).toBeVisible({ timeout: 90_000 });
  await page.goto("/workspace");
  const business = page.getByRole("article").filter({ has: page.getByRole("heading", { name: "Fictional Review Workshop" }) });
  await business.getByText("Statement and report history").click();
  await business.getByRole("link", { name: "Review business figures" }).click();
  await expect(page.getByRole("heading", { name: /choose your report|check .*figures|choose the source/i })).toBeVisible({ timeout: 90_000 });
  await expect(page.getByText("Business: Fictional Review Workshop")).toBeVisible();
});

test("an uploaded statement appears in its business history and opens for its owner", async ({ page }) => {
  await register(page, regularEmail());
  await page.getByLabel(/business name/i).fill("Fictional Harbour Studio");
  await page.setInputFiles('input[type="file"]', path.join(process.cwd(), "e2e/fixtures/conflicting-pnl-captions.pdf"));
  await page.getByRole("button", { name: /continue/i }).click();
  await expect(page.getByRole("heading", { name: /check the extracted source lines|choose your report/i })).toBeVisible({ timeout: 30_000 });
  await page.goto("/workspace");
  const business = page.getByRole("article").filter({ has: page.getByRole("heading", { name: "Fictional Harbour Studio" }) });
  await business.getByText("Statement and report history").click();
  const source = business.getByRole("link", { name: /conflicting-pnl-captions.pdf/ });
  await expect(source).toBeVisible();
  const href = await source.getAttribute("href");
  if (!href) throw new Error("The statement should link to its source.");
  const response = await page.request.get(href);
  expect(response.status()).toBe(200);
  expect(response.headers()["content-type"]).toContain("application/pdf");
  await expect(business.getByText("No reports have been started for this business.")).toBeVisible();
});

test("workspace refreshes processing status and recovers after a failed refresh", async ({ page }) => {
  await register(page, regularEmail());
  await page.clock.install();
  let requests = 0;
  const business = {
    company_id: 42, business_name: "Harbour Engineering Limited", sector: "Engineering", country: "NZ",
    document_count: 1, ready_document_count: 0, processing_document_count: 1, failed_document_count: 0,
    latest_upload_at: null, report_count: 1, latest_report_id: 901, latest_report_type: "valuation_advisory",
    latest_report_status: "generating", latest_report_at: null,
  };
  await page.route("**/api/backend/wizard/workspace?*", (route) => {
    requests += 1;
    if (requests === 2) return route.fulfill({ status: 503 });
    return route.fulfill({ json: { businesses: [{ ...business,
      ...(requests >= 3 ? { ready_document_count: 1, processing_document_count: 0, latest_report_status: "done" } : {}),
    }] } });
  });
  await page.goto("/workspace");
  await expect(page.getByText(/processing status refreshes automatically/i)).toBeVisible();
  await page.clock.fastForward(5000);
  await expect(page.getByText(/status could not be refreshed/i)).toBeVisible();
  await page.clock.fastForward(5000);
  await expect(page.getByRole("link", { name: "Open latest valuation report" })).toBeVisible();
  await expect(page.getByText(/status could not be refreshed/i)).toHaveCount(0);
  await page.clock.fastForward(10000);
  expect(requests).toBe(3);
});

test("workspace shows plain-language report status and a route back to payment", async ({ page }) => {
  await register(page, regularEmail());
  await page.route("**/api/backend/wizard/workspace?*", async (route) => {
    await route.fulfill({ json: { businesses: [{
      company_id: 42,
      business_name: "Harbour Engineering Limited",
      sector: "Engineering",
      country: "NZ",
      document_count: 1,
      ready_document_count: 1,
      processing_document_count: 0,
      failed_document_count: 0,
      latest_upload_at: "2026-11-06 22:00:00",
      report_count: 1,
      latest_report_id: 901,
      latest_report_type: "valuation_advisory",
      latest_report_status: "pending_payment",
      latest_report_at: "2026-11-06 23:00:00",
    }] } });
  });

  await page.goto("/workspace");
  await expect(page.getByRole("link", { name: "View latest report status · Awaiting payment" }))
    .toHaveAttribute("href", "/reports/901");
  await expect(page.getByText(/pending_payment|pending payment/i)).toHaveCount(0);
  await page.setViewportSize({ width: 320, height: 720 });
  await expectNoHorizontalOverflow(page);
});

test("business workspace dates stay in New Zealand time for users elsewhere", async ({ browser }) => {
  const context = await browser.newContext({ timezoneId: "America/Los_Angeles" });
  const page = await context.newPage();
  await register(page, regularEmail());
  await page.route("**/api/backend/wizard/workspace?*", async (route) => {
    await route.fulfill({ json: { businesses: [{
      company_id: 42,
      business_name: "Harbour Engineering Limited",
      sector: "Engineering",
      country: "NZ",
      document_count: 1,
      ready_document_count: 1,
      processing_document_count: 0,
      failed_document_count: 0,
      latest_upload_at: "2026-11-06 22:00:00",
      report_count: 1,
      latest_report_id: 900,
      latest_report_type: "valuation_advisory",
      latest_report_status: "done",
      latest_report_at: "2026-11-06 23:00:00",
      saved_application_step: "intake",
      saved_application_updated_at: "2026-11-06 22:30:00",
    }] } });
  });
  await page.goto("/workspace");

  await expect(page.getByText(
    "Latest statement added 7 Nov 2026. Latest report 7 Nov 2026. Application in progress, last saved 7 Nov 2026.",
  )).toBeVisible();
  await context.close();
});

test("business workspace can open ready statements without uploading them again", async ({ page }) => {
  await register(page, regularEmail());
  await page.route("**/api/backend/wizard/workspace?*", async (route) => {
    await route.fulfill({ json: { businesses: [{
      company_id: 42, business_name: "Harbour Engineering Limited", sector: null, country: "NZ",
      document_count: 1, ready_document_count: 1, processing_document_count: 0,
      failed_document_count: 0, latest_upload_at: "2026-11-06 22:00:00", report_count: 0,
      latest_report_id: null, latest_report_type: null, latest_report_status: null, latest_report_at: null,
    }] } });
  });
  await page.route("**/api/backend/wizard/draft*", async (route) => {
    if (route.request().method() === "GET") await route.fulfill({ json: null });
    else await route.fulfill({ json: { saved: true } });
  });
  await page.route("**/api/backend/wizard/company/42/documents", async (route) => {
    await route.fulfill({ json: { company_id: 42, business_name: "Harbour Engineering Limited", demo_mode: true,
      documents: [{ id: 100, filename: "FY2025-accounts.pdf", extraction_status: "done" }] } });
  });
  await page.route("**/api/backend/wizard/document/100/status", async (route) => {
    await route.fulfill({ json: { id: 100, extraction_status: "done", message: "Ready", demo_mode: true } });
  });
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    await route.fulfill({ json: {
      rows: [], financial_ratio_table: { headers: [], rows: [] }, status: "ready", generation_mode: "demo",
      document_ids: [100], conflicts: [], unresolved_conflict_ids: [], invalid_override_ids: [], warnings: [],
      balance_sheet: { ready: true, warnings: [], issues: [], periods: [] },
      cash_flow: { ready: true, warnings: [], issues: [], periods: [] },
      readiness: {
        valuation_advisory: { ready: true, requires_debt_confirmation: false, requires_cash_confirmation: false, issues: [], warnings: [], follow_up_items: [] },
        bank_credit_paper: { ready: true, requires_debt_confirmation: false, requires_cash_confirmation: false, issues: [], warnings: [], follow_up_items: [] },
      },
    } });
  });

  await page.goto("/workspace");
  await page.getByRole("link", { name: "Use ready statements" }).click();
  await expect(page).toHaveURL(/\/wizard$/);
  await expect(page.getByRole("heading", { name: "Choose your report" })).toBeVisible();
  await expect(page.getByText("Business: Harbour Engineering Limited")).toBeVisible();
  await expect(page.getByLabel(/business name/i)).toHaveCount(0);
});

test("review figures opens the financial review even with a saved intake draft", async ({ page }) => {
  await register(page, regularEmail());
  await page.route("**/api/backend/wizard/draft*", (route) => route.fulfill({ json:
    route.request().method() === "GET" ? {
      version: 1, step: "intake", business_name: "Harbour Engineering Limited", company_id: 42,
      document_ids: [100], report_type: "valuation_advisory", report_id: null,
      intake_drafts: { valuation_advisory: { valuationAnswers: { valuation_purpose: "sale_or_transaction" } } },
      overrides: {},
    } : { saved: true },
  }));
  await page.route("**/api/backend/wizard/document/100/status", (route) => route.fulfill({
    json: { id: 100, extraction_status: "done", message: "Ready", demo_mode: true },
  }));
  await page.route("**/api/backend/wizard/financial-review", (route) => route.fulfill({ json: {
    rows: [], financial_ratio_table: { headers: [], rows: [] }, status: "ready", generation_mode: "demo",
    document_ids: [100], conflicts: [], unresolved_conflict_ids: [], invalid_override_ids: [], warnings: [],
    balance_sheet: { ready: true, warnings: [], issues: [], periods: [] },
    cash_flow: { ready: true, warnings: [], issues: [], periods: [] },
    readiness: {
      valuation_advisory: { ready: true, requires_debt_confirmation: false, requires_cash_confirmation: false, issues: [], warnings: [], follow_up_items: [] },
      bank_credit_paper: { ready: true, requires_debt_confirmation: false, requires_cash_confirmation: false, issues: [], warnings: [], follow_up_items: [] },
    },
  } }));
  await page.goto("/wizard?company_id=42&review_figures=true");
  await expect(page.getByRole("heading", { name: "Choose your report" })).toBeVisible();
  await expect(page.getByText("Business: Harbour Engineering Limited")).toBeVisible();
});

test("restoring a draft checks every statement before requesting financial review", async ({ page }) => {
  await register(page, regularEmail());
  let reviewRequests = 0;
  await page.route("**/api/backend/wizard/draft*", (route) => route.fulfill({ json:
    route.request().method() === "GET" ? {
      version: 1, step: "intake", business_name: "Harbour Engineering Limited", company_id: 42,
      document_ids: [100, 101], report_type: "valuation_advisory", report_id: null,
      intake_drafts: {}, overrides: {},
    } : { saved: true },
  }));
  await page.route("**/api/backend/wizard/document/*/status", (route) => {
    const failed = route.request().url().includes("/101/");
    return route.fulfill({ json: { id: failed ? 101 : 100, extraction_status: failed ? "failed" : "done",
      message: failed ? "Statement could not be read" : "Ready", demo_mode: true } });
  });
  await page.route("**/api/backend/wizard/financial-review", (route) => {
    reviewRequests += 1;
    return route.fulfill({ status: 409 });
  });
  await page.goto("/wizard?company_id=42&review_figures=true");
  await expect(page.getByRole("button", { name: "Continue with ready statements" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Upload clearer statements" })).toBeVisible();
  expect(reviewRequests).toBe(0);
});

test("switching businesses opens separate applications and preserves each client's answers", async ({ page }) => {
  await register(page, regularEmail());
  await page.route("**/api/backend/wizard/workspace?*", async (route) => {
    await route.fulfill({ json: { businesses: [
      {
        company_id: 42, business_name: "Harbour Engineering Limited", sector: null, country: "NZ",
        document_count: 1, ready_document_count: 1, processing_document_count: 0,
        failed_document_count: 0, latest_upload_at: "2026-11-06 22:00:00", report_count: 0,
        latest_report_id: null, latest_report_type: null, latest_report_status: null, latest_report_at: null,
      },
      {
        company_id: 99, business_name: "Prior Client Limited", sector: null, country: "NZ",
        document_count: 1, ready_document_count: 1, processing_document_count: 0,
        failed_document_count: 0, latest_upload_at: "2026-11-05 22:00:00", report_count: 0,
        latest_report_id: null, latest_report_type: null, latest_report_status: null, latest_report_at: null,
        saved_application_step: "intake", saved_application_updated_at: "2026-11-06 22:00:00",
      },
    ] } });
  });
  await page.route("**/api/backend/wizard/draft*", async (route) => {
    if (route.request().method() !== "GET") {
      await route.fulfill({ json: { saved: true } });
      return;
    }
    const companyId = new URL(route.request().url()).searchParams.get("company_id");
    await route.fulfill({ json: companyId === "99" ? {
      version: 1, step: "intake", business_name: "Prior Client Limited", company_id: 99,
      document_ids: [501], report_type: "valuation_advisory", report_id: null,
      intake_drafts: { valuation_advisory: { valuationAnswers: { valuation_purpose: "sale_or_transaction" } } }, overrides: {},
    } : null });
  });
  await page.route("**/api/backend/wizard/company/42/documents", async (route) => {
    await route.fulfill({ json: { company_id: 42, business_name: "Harbour Engineering Limited", demo_mode: true,
      documents: [{ id: 100, filename: "Harbour-FY2025.pdf", extraction_status: "done" }] } });
  });
  await page.route("**/api/backend/wizard/document/*/status", async (route) => {
    const id = Number(route.request().url().match(/document\/(\d+)\//)?.[1]);
    await route.fulfill({ json: { id, extraction_status: "done", message: "Ready", demo_mode: true } });
  });
  await page.route("**/api/backend/wizard/financial-review", async (route) => {
    await route.fulfill({ json: {
      rows: [], financial_ratio_table: { headers: [], rows: [] }, status: "ready", generation_mode: "demo",
      document_ids: [100], conflicts: [], unresolved_conflict_ids: [], invalid_override_ids: [], warnings: [],
      balance_sheet: { ready: true, warnings: [], issues: [], periods: [] },
      cash_flow: { ready: true, warnings: [], issues: [], periods: [] },
      readiness: {
        valuation_advisory: { ready: true, requires_debt_confirmation: false, requires_cash_confirmation: false, issues: [], warnings: [], follow_up_items: [] },
        bank_credit_paper: { ready: true, requires_debt_confirmation: false, requires_cash_confirmation: false, issues: [], warnings: [], follow_up_items: [] },
      },
    } });
  });
  await page.goto("/workspace");
  await page.getByRole("link", { name: "Use ready statements" }).click();
  await expect(page.getByRole("heading", { name: "Choose your report" })).toBeVisible();
  await expect(page.getByText("Business: Harbour Engineering Limited")).toBeVisible();

  await page.goto("/workspace");
  await page.getByRole("link", { name: "Resume saved application" }).click();
  await expect(page.locator("#valuation-purpose")).toHaveValue("sale_or_transaction");
});

test("business deletion requires exact-name confirmation and explains what remains", async ({ page }) => {
  const email = regularEmail();
  await register(page, email);
  await page.route("**/api/backend/wizard/workspace?*", async (route) => {
    await route.fulfill({ json: { businesses: [{
      company_id: 42,
      business_name: "Harbour Engineering Limited",
      sector: "Engineering",
      country: "NZ",
      document_count: 2,
      ready_document_count: 2,
      processing_document_count: 0,
      failed_document_count: 0,
      latest_upload_at: "2026-11-06 22:00:00",
      report_count: 1,
      latest_report_id: 900,
      latest_report_type: "valuation_advisory",
      latest_report_status: "done",
      latest_report_at: "2026-11-06 23:00:00",
    }] } });
  });
  let confirmedName = "";
  await page.route("**/api/backend/wizard/company/42", async (route) => {
    expect(route.request().method()).toBe("DELETE");
    confirmedName = route.request().postDataJSON().confirm_business_name;
    await route.fulfill({ json: {
      deleted: true,
      active_store_cleanup_complete: true,
      backup_copies_removed: false,
      downloaded_or_delivered_copies_removed: false,
    } });
  });

  await page.goto("/workspace");
  await page.getByRole("button", { name: "Delete business data" }).click();
  await expect(page.getByText(/statements, extracted financial data, saved applications, reports and stored report files/i)).toBeVisible();
  await expect(page.getByText(/separate backups and reports already downloaded or delivered are not removed/i)).toBeVisible();
  const confirmation = page.getByLabel("Type Harbour Engineering Limited to confirm");
  const deleteButton = page.getByRole("button", { name: "Permanently delete business data" });
  await expect(deleteButton).toBeDisabled();
  await confirmation.fill("Harbour Engineering Ltd");
  await expect(deleteButton).toBeDisabled();
  await confirmation.fill("Harbour Engineering Limited");
  await expect(deleteButton).toBeEnabled();
  await page.setViewportSize({ width: 390, height: 844 });
  await expectNoHorizontalOverflow(page);
  await deleteButton.click();

  expect(confirmedName).toBe("Harbour Engineering Limited");
  await expect(page.getByRole("heading", { name: "No businesses yet" })).toBeVisible();
  await expect(page.getByRole("status")).toContainText("A minimal deletion log remains");
  await expect(page.getByRole("status")).toContainText("backup archives and reports already downloaded or delivered are not removed");
});

test("adding statements stays bound to the selected business", async ({ page }) => {
  await register(page, regularEmail());
  const file = await readFile(path.join(process.cwd(), "e2e/fixtures/sample.pdf"));
  const initial = await page.request.post("/api/backend/wizard/upload", {
    multipart: { business_name: "Selected Client Ltd", files: { name: "first.pdf", mimeType: "application/pdf", buffer: file } },
  });
  expect(initial.status()).toBe(201);
  const { company_id: companyId } = await initial.json() as { company_id: number };
  await page.goto("/workspace");
  const business = page.getByRole("article").filter({ hasText: "Selected Client Ltd" });
  await business.getByRole("link", { name: "Add statements" }).click();
  const name = page.getByLabel(/business name/i);
  await expect(name).toHaveValue("Selected Client Ltd");
  await expect(name).toHaveAttribute("readonly", "");
  await page.setInputFiles('input[type="file"]', {
    name: "second.pdf", mimeType: "application/pdf", buffer: Buffer.from("%PDF-1.4\n% second fictional statement"),
  });
  await page.evaluate(() => {
    const originalFetch = window.fetch.bind(window);
    window.fetch = (input, init) => {
      if (init?.body instanceof FormData && init.body.has("company_id")) {
        document.documentElement.dataset.testUploadCompany = String(init.body.get("company_id"));
      }
      return originalFetch(input, init);
    };
  });
  const uploadResponse = page.waitForResponse((response) =>
    response.url().endsWith("/api/backend/wizard/upload") && response.request().method() === "POST");
  await page.getByRole("button", { name: /continue/i }).click();
  const response = await uploadResponse;
  expect(response.status()).toBe(201);
  expect((await response.json()).company_id).toBe(companyId);
  await expect(page.locator("html")).toHaveAttribute("data-test-upload-company", String(companyId));
});

test("workspace distinguishes businesses with the same name", async ({ page }) => {
  await register(page, regularEmail());
  const summary = {
    business_name: "Harbour Limited", sector: null, country: "NZ", document_count: 1,
    ready_document_count: 1, processing_document_count: 0, failed_document_count: 0,
    latest_upload_at: null, report_count: 0, latest_report_id: null,
    latest_report_type: null, latest_report_status: null, latest_report_at: null,
  };
  await page.route("**/api/backend/wizard/workspace?*", (route) => route.fulfill({ json: {
    businesses: [
      { ...summary, company_id: 42, exchange: "Private" },
      { ...summary, company_id: 43, exchange: "NZX" },
    ],
  } }));
  await page.goto("/workspace");
  const first = page.getByRole("article").filter({ hasText: "Business reference #42" });
  const second = page.getByRole("article").filter({ hasText: "Business reference #43" });
  await expect(first.getByRole("link", { name: "Add statements" })).toHaveAttribute("href", "/wizard?company_id=42&add_statements=true");
  await expect(second.getByRole("link", { name: "Add statements" })).toHaveAttribute("href", "/wizard?company_id=43&add_statements=true");
});
