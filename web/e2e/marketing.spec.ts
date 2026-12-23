import { expect, test } from "@playwright/test";
import { readFile } from "node:fs/promises";
import path from "node:path";

test("owner and adviser guide explains the review and links to fictional samples", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("navigation", { name: "Footer navigation" }).getByRole("link", { name: "Owner and adviser guide" }).click();
  await expect(page.getByRole("heading", { name: "Using AccountIQ" })).toBeVisible();
  await page.getByRole("link", { name: "For business owners" }).click();
  await expect(page).toHaveURL(/\/guide#owner$/);
  await expect(page.getByRole("heading", { name: "For business owners" })).toBeVisible();
  await page.getByRole("link", { name: "For advisers" }).click();
  await expect(page).toHaveURL(/\/guide#adviser$/);
  await expect(page.getByRole("heading", { name: "For advisers" })).toBeVisible();
  await page.getByRole("link", { name: "Review steps" }).click();
  await expect(page.getByRole("heading", { name: "How the review works" })).toBeVisible();
  await page.getByRole("link", { name: "Financial terms" }).click();
  await expect(page).toHaveURL(/\/guide#terms$/);
  const terms = page.getByRole("region", { name: "Financial terms in plain language" });
  await expect(terms.getByText("Operating working capital", { exact: true })).toBeVisible();
  await expect(terms).toContainText("An increase generally uses cash.");
  await page.getByRole("link", { name: "Read the sample reports guide" }).click();
  await expect(page.getByRole("heading", { name: "How to read the AccountIQ sample reports" })).toBeVisible();
});

test("local usability sandbox explains disposable access without changing the public homepage", async ({ page }) => {
  const localSandbox = process.env.ACCOUNTIQ_USABILITY_SANDBOX?.trim().toLowerCase() === "true"
    && process.env.ACCOUNTIQ_DEPLOYMENT_ENV?.trim().toLowerCase() === "test"
    && process.env.ACCOUNTIQ_SELF_REGISTRATION_ENABLED?.trim().toLowerCase() === "true"
    && process.env.ACCOUNTIQ_E2E_REAL_INGESTION?.trim().toLowerCase() === "true";

  await page.goto("/");
  const notice = page.getByRole("status").filter({ hasText: "Local usability sandbox" });
  if (localSandbox) {
    await expect(notice).toBeVisible();
    await expect(notice).toContainText("Start by downloading the fictional statement PDF. Then create a disposable test account and upload that file.");
    await expect(notice).toContainText("Never enter real business or client records");
    await expect(notice).toContainText("Email sending and live AI are disabled");
    await expect(notice).toContainText("an enquiry link only opens an unsent draft");
    await expect(page.getByRole("link", { name: "Download fictional statement sample (PDF)", exact: true }))
      .toHaveAttribute("href", "/api/test-fixtures/statement-pack");
    await expect(page.getByRole("link", { name: "Create a test account", exact: true })).toHaveAttribute("href", "/login?mode=register");
    await expect(page.getByRole("link", { name: "Start a test account", exact: true })).toHaveAttribute("href", "/login?mode=register");
    await expect(page.getByRole("link", { name: "Test account sign in" }).first()).toHaveAttribute("href", "/login");
    await expect(page.getByText("Customer registration and uploads are closed. Current access follows the agreed pilot arrangements.")).toHaveCount(0);
    for (const width of [320, 390]) {
      await page.setViewportSize({ width, height: 844 });
      await expect(notice).toBeVisible();
      await expect(page.getByRole("link", { name: "Download fictional statement sample (PDF)", exact: true })).toBeVisible();
      await expect(page.getByRole("link", { name: "Start a test account", exact: true })).toBeVisible();
      const documentWidth = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(documentWidth).toBeLessThanOrEqual(width);
    }
    await page.getByRole("link", { name: "Create a test account", exact: true }).click();
    await expect(page.getByLabel("Confirm password")).toBeVisible();
    await expect(page.getByRole("button", { name: "Create account", exact: true })).toBeVisible();
    await page.getByRole("button", { name: "Sign in instead" }).click();
    await expect(page.getByRole("button", { name: "Sign in", exact: true })).toBeVisible();
    await expect(page.getByLabel("Confirm password")).toHaveCount(0);
  } else {
    await expect(notice).toHaveCount(0);
    await expect(page.getByRole("link", { name: "Operator sign in" }).first()).toHaveAttribute("href", "/login");
    await expect(page.getByRole("link", { name: "Create a test account", exact: true })).toHaveCount(0);
    await expect(page.getByText("Customer registration and uploads are closed. Current access follows the agreed pilot arrangements.")).toBeVisible();
  }
});

test("fictional statement sample is downloadable only in the dedicated local sandbox", async ({ page }) => {
  const localSandbox = process.env.ACCOUNTIQ_USABILITY_SANDBOX?.trim().toLowerCase() === "true"
    && process.env.ACCOUNTIQ_E2E_MODE?.trim().toLowerCase() === "true"
    && process.env.ACCOUNTIQ_DEPLOYMENT_ENV?.trim().toLowerCase() === "test"
    && process.env.ACCOUNTIQ_SELF_REGISTRATION_ENABLED?.trim().toLowerCase() === "true"
    && process.env.ACCOUNTIQ_E2E_REAL_INGESTION?.trim().toLowerCase() === "true";

  await page.goto("/", { waitUntil: "commit" });
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  const fixtureLink = page.getByRole("link", { name: "Download fictional statement sample (PDF)", exact: true });
  if (!localSandbox) {
    await expect(fixtureLink).toHaveCount(0);
    const response = await page.request.get("/api/test-fixtures/statement-pack");
    expect(response.status()).toBe(404);
    return;
  }

  await expect(fixtureLink).toHaveAttribute("href", "/api/test-fixtures/statement-pack");
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    fixtureLink.click(),
  ]);
  expect(download.suggestedFilename()).toBe("AccountIQ-fictional-statement-sample.pdf");
  const downloadedPath = await download.path();
  if (!downloadedPath) throw new Error("The fictional statement sample should download to a local test file.");

  const [downloaded, fixture] = await Promise.all([
    readFile(downloadedPath),
    readFile(path.resolve(process.cwd(), "../tests/fixtures/synthetic-nz-financial-statements-scan.pdf")),
  ]);
  expect(downloaded).toEqual(fixture);
});

test("public website explains both reports and transparent proposed pricing", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveTitle("AccountIQ | Business valuations & credit papers");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Your numbers.");
  const hero = page.locator('section[aria-labelledby="hero-title"]');
  await expect(hero).toContainText("Understand a business's potential value and funding story.");
  await expect(hero).toContainText(/financial statements\. No documents are needed for a scope enquiry/);
  await expect(hero).not.toContainText("Start with the accounts you already have.");
  await expect(page.getByRole("heading", { name: "Business valuation", exact: true })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Credit paper", exact: true })).toBeVisible();
  const valuation = page.getByRole("article", { name: "Valuation proposed pricing" });
  const credit = page.getByRole("article", { name: "Credit paper proposed pricing" });
  await expect(valuation).toContainText("NZ$1,995");
  await expect(credit).toContainText("NZ$1,495");
  await expect(valuation).toContainText("One business, up to three financial years");
  await expect(credit).toContainText("One borrower, one proposed facility");
  await expect(page.locator("#pricing")).toContainText("Online checkout is not open");
  await expect(page.getByLabel("Proposed valuation fee bands")).toContainText("NZ$2,995");
  await expect(page.getByLabel("Proposed valuation fee bands")).toContainText("From NZ$3,995");
  await expect(valuation).toContainText("Human review and one findings discussion");
  await expect(valuation).toContainText("excl. GST");
  await expect(credit).toContainText("excl. GST");
  await expect(page.getByRole("button", { name: /pay|buy|checkout/i })).toHaveCount(0);
  await expect(page.locator("#sources")).toContainText("company website");
  await expect(page.locator("#sources")).toContainText("only when actually available");
});

test("homepage labels the fictional example as a sample report format", async ({ page }) => {
  await page.goto("/");
  const sampleLink = page.getByRole("link", { name: "See a sample report format" });
  await expect(sampleLink).toHaveAttribute("href", "#sample");
  await expect(page.getByRole("link", { name: "See a real report format" })).toHaveCount(0);
  await expect(page.locator("#sample")).toContainText("Both examples use entirely fictional businesses");
});

test("private pilot enquiry link uses only a configured public email address", async ({ page }) => {
  await page.goto("/");
  const heroLink = page.getByRole("link", { name: "Ask about the private pilot", exact: true });
  const homeLink = page.getByRole("link", { name: "Ask about the private valuation pilot" });
  const localSandbox = await page.getByRole("status").filter({ hasText: "Local usability sandbox" }).count() > 0;

  if ((await homeLink.count()) === 0) {
    await expect(heroLink).toHaveCount(0);
    if (localSandbox) {
      await expect(page.getByRole("link", { name: "Start a test account", exact: true })).toHaveAttribute("href", "/login?mode=register");
    } else {
      await expect(page.getByRole("link", { name: "Explore report options", exact: true })).toHaveAttribute("href", "#reports");
    }
    const closing = page.locator('section[aria-labelledby="closing-title"]');
    await expect(closing).toContainText("Private pilot enquiry details are not currently available on this site.");
    await expect(closing).not.toContainText(/ask about the private pilot/i);
    await page.goto("/pilot");
    await expect(page.getByRole("link", { name: "Ask about a private pilot" })).toHaveCount(0);
    return;
  }

  const homeHref = await homeLink.getAttribute("href");
  if (!homeHref) throw new Error("A configured pilot enquiry link must have a destination.");
  expect(homeHref).toMatch(/^mailto:[^\s?]+\?subject=AccountIQ%20private%20valuation%20pilot%20enquiry&body=/);
  const query = homeHref.split("?")[1];
  if (!query) throw new Error("A configured pilot enquiry link must contain its draft fields.");
  const draft = new URLSearchParams(query);
  expect(draft.get("subject")).toBe("AccountIQ private valuation pilot enquiry");
  expect(draft.get("body")).toContain("My role (business owner / adviser):");
  expect(draft.get("body")).toContain("Business size (optional):");
  expect(draft.get("body")).toContain("I will not attach financial statements, client information or account credentials.");
  const configuredEmail = process.env.NEXT_PUBLIC_PILOT_ENQUIRY_EMAIL?.trim();
  if (configuredEmail) {
    expect(homeHref.startsWith(`mailto:${configuredEmail}?`)).toBe(true);
  }
  if (localSandbox) {
    await expect(page.getByRole("link", { name: "Start a test account", exact: true })).toHaveAttribute("href", "/login?mode=register");
    await expect(page.getByRole("link", { name: "Preview the unsent enquiry draft" })).toHaveAttribute("href", homeHref);
  } else {
    await expect(heroLink).toHaveAttribute("href", homeHref);
  }
  await expect(page.getByRole("link", { name: "Explore report options", exact: true })).toHaveCount(0);
  await expect(page.getByText(/do not send financial statements, client information or account credentials/i)).toBeVisible();
  await expect(page.locator('section[aria-labelledby="closing-title"]')).toContainText("Review the fictional sample or ask about the private pilot.");
  await page.goto("/pilot");
  await expect(page.getByRole("link", { name: "Ask about a private pilot" })).toHaveAttribute("href", homeHref);
});

test("private pilot enquiry instructions stay below the call to action on desktop and mobile", async ({ page }) => {
  await page.goto("/pilot");
  const enquiryLink = page.getByRole("link", { name: "Ask about a private pilot" });
  test.skip(await enquiryLink.count() === 0, "Requires a configured pilot enquiry address");
  const instructions = page.getByText(/This opens your email app for a scope discussion/);

  for (const width of [390, 1280]) {
    await page.setViewportSize({ width, height: 900 });
    await expect(enquiryLink).toBeVisible();
    await expect(instructions).toBeVisible();
    const linkBox = await enquiryLink.boundingBox();
    const instructionsBox = await instructions.boundingBox();
    if (!linkBox || !instructionsBox) throw new Error("Pilot enquiry elements need visible layout boxes.");
    expect(instructionsBox.y).toBeGreaterThanOrEqual(linkBox.y + linkBox.height);
  }
});

test("unapproved pilot contact is omitted from production pages", async ({ page }) => {
  test.skip(
    process.env.ACCOUNTIQ_E2E_PRODUCTION_BUILD?.trim() !== "true" ||
      process.env.ACCOUNTIQ_PUBLIC_PILOT_ENQUIRY_EMAIL_APPROVED?.trim().toLowerCase() === "true",
    "Requires a production build without public-contact approval",
  );

  for (const route of ["/", "/pilot"]) {
    const response = await page.goto(route);
    expect(response?.status()).toBe(200);
    await expect(page.locator('a[href^="mailto:"]')).toHaveCount(0);
    await expect(page.getByRole("link", { name: "Ask about the private valuation pilot" })).toHaveCount(0);
    await expect(page.getByRole("link", { name: "Ask about a private pilot" })).toHaveCount(0);
  }
});

test("private-pilot sign-in routes prospective owners to the enquiry proposal", async ({ page }) => {
  const publicContactApproved = process.env.ACCOUNTIQ_PUBLIC_PILOT_ENQUIRY_EMAIL_APPROVED?.trim().toLowerCase() === "true";
  const productionContactUnavailable =
    process.env.ACCOUNTIQ_E2E_PRODUCTION_BUILD?.trim() === "true" && !publicContactApproved;
  test.skip(
    process.env.ACCOUNTIQ_PILOT_MODE?.trim().toLowerCase() !== "true" || productionContactUnavailable,
    "Requires private-pilot mode and an approved test contact in production",
  );

  await page.goto("/login");
  await expect(page.getByText("Private pilot · Operator sign-in only. Customer registration is closed.")).toBeVisible();
  await expect(page.getByRole("button", { name: /create account/i })).toHaveCount(0);

  await page.getByRole("link", { name: "review the private pilot proposal" }).click();
  await expect(page).toHaveURL(/\/pilot$/);

  const email = publicContactApproved
    ? process.env.ACCOUNTIQ_PUBLIC_PILOT_ENQUIRY_EMAIL?.trim()
    : process.env.NEXT_PUBLIC_PILOT_ENQUIRY_EMAIL?.trim();
  expect(email).toBeTruthy();
  const enquiryLink = page.getByRole("link", { name: "Ask about a private pilot" });
  const proposalHref = await enquiryLink.getAttribute("href");
  if (!proposalHref) throw new Error("The pilot proposal needs an enquiry destination.");
  expect(proposalHref.startsWith(`mailto:${email}?`)).toBe(true);
  const proposalQuery = proposalHref.split("?")[1];
  if (!proposalQuery) throw new Error("The pilot enquiry needs a prepared draft body.");
  const proposalDraft = new URLSearchParams(proposalQuery);
  expect(proposalDraft.get("subject")).toBe("AccountIQ private valuation pilot enquiry");
  expect(proposalDraft.get("body")).toContain("I will not attach financial statements, client information or account credentials.");
  await expect(page.getByText(/do not attach or send financial statements, client information or account credentials/i)).toBeVisible();
  await page.evaluate(() => {
    Object.defineProperty(navigator, "clipboard", {
      configurable: true,
      value: { writeText: async () => { throw new Error("Clipboard unavailable"); } },
    });
  });
  await page.getByRole("button", { name: "Copy enquiry draft" }).click();
  await expect(page.getByRole("status")).toContainText("Select and copy the draft");
  const copyableDraft = page.getByLabel("Enquiry draft");
  await expect(copyableDraft).toBeFocused();
  expect(await copyableDraft.inputValue()).toContain(`To: ${email}`);
  await expect(copyableDraft).toHaveValue(/I will not attach financial statements/);
  await page.evaluate(() => {
    Object.defineProperty(navigator, "clipboard", {
      configurable: true,
      value: { writeText: async (text: string) => { document.body.dataset.copiedDraft = text; } },
    });
  });
  await page.getByRole("button", { name: "Copy enquiry draft" }).click();
  await expect(page.getByRole("status")).toContainText("Enquiry draft copied");
  expect(await page.locator("body").getAttribute("data-copied-draft")).toContain(`To: ${email}`);
});

test("search and social metadata use the same qualified proposed-pricing copy", async ({ page }) => {
  await page.goto("/");
  const description = await page.locator('meta[name="description"]').getAttribute("content");
  const socialDescription = await page.locator('meta[property="og:description"]').getAttribute("content");

  expect(description).toBeTruthy();
  expect(socialDescription).toBe(description);
  expect(socialDescription).toContain("proposed pricing");
  expect(socialDescription).toContain("financial records are not accepted");
  expect(socialDescription).toContain("Private pilot by arrangement");
  expect(socialDescription?.length).toBeLessThanOrEqual(160);
  expect(socialDescription).not.toContain("Turn your financial statements into");
  expect(socialDescription).not.toMatch(/affordable|low.cost|best.value/i);
});

test("report previews work with pointer and keyboard without implying a client result", async ({ page }) => {
  await page.goto("/");
  const valuation = page.getByRole("tab", { name: "Valuation", exact: true });
  const credit = page.getByRole("tab", { name: "Credit paper", exact: true });
  await credit.click();
  await expect(credit).toHaveAttribute("aria-selected", "true");
  await expect(page.getByRole("tabpanel")).toContainText("Repayment capacity");
  await credit.press("ArrowLeft");
  await expect(valuation).toBeFocused();
  await expect(valuation).toHaveAttribute("aria-selected", "true");
  await expect(page.getByRole("tabpanel")).toContainText("NZ$690k");
  await expect(page.getByRole("tabpanel")).toContainText("NZ$797k");
  await expect(page.getByRole("tabpanel")).toContainText("NZ$1.35m");
  await valuation.press("End");
  await expect(credit).toBeFocused();
  await credit.press("Home");
  await expect(valuation).toBeFocused();
  await expect(page.getByText(/Illustrative layout, not a client result/)).toBeVisible();
});

test("navigation, disclosure and sign-in links lead to their actual destinations", async ({ page }) => {
  await page.goto("/");
  const nav = page.getByRole("navigation", { name: "Main navigation" });
  for (const [label, id] of [["Our reports", "reports"], ["How it works", "how-it-works"], ["The evidence", "sources"], ["Pricing", "pricing"]]) {
    await nav.getByRole("link", { name: label, exact: true }).click();
    await expect(page).toHaveURL(new RegExp(`#${id}$`));
    await expect(page.locator(`#${id}`)).toBeInViewport();
  }
  const question = page.locator("summary").filter({ hasText: "Where does the supporting information come from?" });
  await question.focus();
  await question.press("Enter");
  await expect(page.getByText(/Paid transaction databases are not included automatically/)).toBeVisible();
  const localSandbox = process.env.ACCOUNTIQ_USABILITY_SANDBOX?.trim().toLowerCase() === "true"
    && process.env.ACCOUNTIQ_DEPLOYMENT_ENV?.trim().toLowerCase() === "test"
    && process.env.ACCOUNTIQ_SELF_REGISTRATION_ENABLED?.trim().toLowerCase() === "true"
    && process.env.ACCOUNTIQ_E2E_REAL_INGESTION?.trim().toLowerCase() === "true";
  const signInLabel = localSandbox ? "Test account sign in" : "Operator sign in";
  await nav.getByRole("link", { name: signInLabel, exact: true }).click();
  await expect(page).toHaveURL(/\/login$/);
  await page.getByRole("link", { name: "Back to the AccountIQ website" }).click();
  await expect(page).toHaveURL(/\/$/);
});

test("marketing journey explains how the operator-run pilot handles statements", async ({ page }) => {
  await page.goto("/");
  const localSandbox = process.env.ACCOUNTIQ_USABILITY_SANDBOX?.trim().toLowerCase() === "true"
    && process.env.ACCOUNTIQ_DEPLOYMENT_ENV?.trim().toLowerCase() === "test"
    && process.env.ACCOUNTIQ_SELF_REGISTRATION_ENABLED?.trim().toLowerCase() === "true"
    && process.env.ACCOUNTIQ_E2E_REAL_INGESTION?.trim().toLowerCase() === "true";
  const hero = page.locator('section[aria-labelledby="hero-title"]');
  await expect(page.locator("#main-content")).toContainText(/The current private pilot is an operator-run valuation service by arrangement/);
  if (localSandbox) {
    await expect(page.locator('section[aria-labelledby="closing-title"]')).toContainText(/No documents are needed for an initial scope discussion/i);
  } else {
    await expect(hero).toContainText(/No documents are needed for a scope enquiry/i);
  }
  await expect(page.locator("#how-it-works").getByText(/do not email statements, client information or credentials/i)).toBeVisible();
  await expect(page.locator("#how-it-works")).toContainText("Scope first; records remain closed");
  await expect(page.locator("#how-it-works")).toContainText("No approved secure intake channel is available");
  await expect(page.locator("#how-it-works")).toContainText(/do not email statements, client information or credentials/i);
  await expect(page.locator("#how-it-works")).not.toContainText("operator arranges the agreed secure file channel");
  await expect(page.locator("#how-it-works")).toContainText(/operator reviews extracted figures/i);
  await expect(page.locator("#how-it-works")).not.toContainText("Upload your accounts");
  await expect(page.locator("#credit-paper")).toContainText("outside the current valuation pilot");
  const signInLabel = localSandbox ? "Test account sign in" : "Operator sign in";
  await expect(page.getByRole("navigation", { name: "Main navigation" }).getByRole("link", { name: signInLabel, exact: true })).toBeVisible();
  const closing = page.locator('section[aria-labelledby="closing-title"]');
  if (await closing.getByRole("link", { name: "Ask about the private valuation pilot" }).count()) {
    await expect(closing).toContainText("No documents are needed for an initial scope discussion.");
    await expect(closing).toContainText("No secure record-intake channel is approved yet.");
  } else {
    await expect(closing).toContainText("Private pilot enquiry details are not currently available on this site.");
  }
  await expect(closing).not.toContainText("prepare your statements");
  await expect(page.getByRole("navigation", { name: "Footer navigation" }).getByRole("link", { name: signInLabel, exact: true })).toBeVisible();

  const financialInformation = page.locator("summary").filter({ hasText: "What financial information do I need?" });
  await financialInformation.click();
  await expect(page.getByText(/not accepting financial records yet/)).toBeVisible();
  await expect(page.locator("details[open]")).toContainText(/do not email or attach statements, client information or credentials/i);
  await expect(page.locator("details[open]")).toContainText("not accepting financial records yet");
});

test("valuation and credit sample links serve real PDFs with clear limitations", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("#sample")).toContainText("PDF · 41 pages");
  await expect(page.locator("#sample")).toContainText("PDF · 29 pages");
  const guideLink = page.getByRole("link", { name: "Read the sample reports guide" });
  await expect(guideLink).toHaveAttribute("href", "/sample-guide");
  await guideLink.click();
  await expect(page).toHaveURL(/\/sample-guide$/);
  await expect(page.getByRole("heading", { name: "How to read the AccountIQ sample reports" })).toBeVisible();
  await expect(page.getByText(/do not email statements, client information or account credentials/)).toBeVisible();
  await expect(page.getByText(/No secure intake channel is approved yet, so the pilot cannot accept financial records/)).toBeVisible();
  await expect(page.getByRole("link", { name: "Open the 41-page valuation sample" }))
    .toHaveAttribute("href", "/pilot-synthetic-sample-2026-12-15-r1.pdf");
  await expect(page.getByRole("link", { name: "Open the 29-page credit sample" }))
    .toHaveAttribute("href", "/bank-credit-synthetic-sample-2026-12-15-r2.pdf");
  await expect(page.locator("main")).toContainText("the credit report is prepared on 15 December 2026");
  await expect(page.locator("main")).toContainText("nz-market-intelligence-2026-q4-2026-12-15");
  await expect(page.locator("main")).toContainText("checked as at 15 December 2026");
  const valuationHistory = page.getByRole("table", { name: /Selected financial history/ });
  await expect(valuationHistory).toContainText("NZ$1,350,000");
  await expect(valuationHistory).toContainText("NZ$175,000");
  await expect(valuationHistory).toContainText("NZ$90,720");
  await expect(page.getByText(/gross screening debt ceiling is NZ\$355,000 before existing obligations/)).toBeVisible();
  const creditRegion = page.getByRole("region", { name: "2. Bank credit paper" });
  await expect(creditRegion).toContainText("2.95x");
  await expect(creditRegion).toContainText(/negative net debt \/ EBITDA ratio means forecast closing cash exceeds interest-bearing debt/i);
  const cashFlowTable = page.getByRole("table", { name: /Fictional historical cash flow/ });
  await expect(cashFlowTable).toContainText("FX effect");
  await expect(cashFlowTable).toContainText("NZ$155,000");
  await expect(cashFlowTable).toContainText("(NZ$50,000)");
  await expect(cashFlowTable).toContainText("(NZ$94,000)");
  await expect(cashFlowTable).toContainText("+NZ$4,000");
  await expect(cashFlowTable).toContainText("NZ$15,000");
  await page.goto("/");
  const samples = [
    ["Open the sample valuation report", "/pilot-synthetic-sample-2026-12-15-r1.pdf"],
    ["Preview a fictional bank credit paper", "/bank-credit-synthetic-sample-2026-12-15-r2.pdf"],
  ] as const;
  for (const [label, path] of samples) {
    const link = page.getByRole("link", { name: label, exact: true });
    await expect(link).toHaveAttribute("href", path);
    await expect(link).toHaveAttribute("target", "_blank");
    const sample = await page.request.get(path);
    expect(sample.status()).toBe(200);
    expect(sample.headers()["content-type"]).toContain("application/pdf");
    expect((await sample.body()).subarray(0, 5).toString()).toBe("%PDF-");
  }
  await expect(page.locator("#sample")).toContainText("Both examples use entirely fictional businesses");
  await expect(page.locator("#sample")).toContainText("Not for reliance");
});
