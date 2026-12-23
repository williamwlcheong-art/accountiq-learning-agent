import { expect, test } from "@playwright/test";

import { login, register, regularEmail } from "./helpers";

test("a stalled sign-in restores the form with recovery guidance", async ({ page }) => {
  await page.clock.install();
  await page.addInitScript(() => {
    const originalFetch = window.fetch.bind(window);
    window.fetch = (input, init) => {
      if (typeof input === "string" && input.endsWith("/auth/login")) {
        return new Promise<Response>((_resolve, reject) => {
          init?.signal?.addEventListener("abort", () => reject(new DOMException("Aborted", "AbortError")), { once: true });
        });
      }
      return originalFetch(input, init);
    };
  });
  await page.goto("/login");
  await page.getByLabel("Email address").fill("owner@example.invalid");
  await page.getByLabel("Password", { exact: true }).fill("fictional-password");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page.getByRole("button", { name: "Working..." })).toBeVisible();
  await page.clock.fastForward(16_000);
  await expect(page.getByRole("region", { name: "AccountIQ authentication" }).getByRole("alert"))
    .toContainText("Sign-in is taking longer than expected");
  await expect(page.getByRole("button", { name: "Sign in", exact: true })).toBeEnabled();
});

test("sign-in explains a temporary attempt limit", async ({ page }) => {
  await page.route("**/api/backend/auth/login", (route) => route.fulfill({
    status: 429, headers: { "Retry-After": "60" },
    json: { detail: "Too many sign-in attempts. Please try again later." },
  }));
  await page.goto("/login");
  await page.getByLabel("Email address").fill("owner@example.invalid");
  await page.getByLabel("Password", { exact: true }).fill("fictional-password");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  const alert = page.getByRole("region", { name: "AccountIQ authentication" }).getByRole("alert");
  await expect(alert).toContainText("Too many sign-in attempts");
  await expect(alert).toContainText("contact your pilot operator");
  await expect(page.getByRole("button", { name: "Sign in", exact: true })).toBeEnabled();
});

test("unauthenticated workspace redirects to login", async ({ page }) => {
  await page.goto("/workspace");
  await expect(page).toHaveURL(/\/login$/);
  await expect(page.getByRole("heading", { name: "AccountIQ", exact: true })).toBeVisible();
});

test("registration shortcut respects the current access configuration", async ({ page }) => {
  const response = await page.request.get("/api/backend/pilot/config");
  expect(response.ok()).toBeTruthy();
  const config = await response.json() as { operator_only: boolean; registration_available: boolean };
  await page.goto("/login?mode=register");
  await expect(page.getByLabel("Email address")).toBeEnabled();
  if (config.registration_available && !config.operator_only) {
    await expect(page.getByLabel("Confirm password")).toBeVisible();
    await page.getByRole("button", { name: "Sign in instead" }).click();
    await expect(page).toHaveURL(/\/login$/);
    await expect(page.getByLabel("Confirm password")).toHaveCount(0);
  } else {
    await expect(page.getByLabel("Confirm password")).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Sign in", exact: true })).toBeVisible();
  }
});

test("sign-in can be reloaded when application scripts fail to load", async ({ page }) => {
  const scripts = "**/_next/static/**/*.js";
  let blockScripts = true;
  await page.route(scripts, (route) => blockScripts ? route.abort() : route.continue());
  await page.goto("/login");
  await expect(page.getByLabel("Email address")).toBeDisabled();
  const reload = page.getByRole("link", { name: "reload the sign-in page" });
  await expect(reload).toBeVisible();
  blockScripts = false;
  await Promise.all([page.waitForNavigation(), reload.click()]);
  await expect(page.getByLabel("Email address")).toBeEnabled();
});

test("an interrupted registration explains how to recover", async ({ page }) => {
  await page.route("**/api/backend/auth/register", (route) => route.abort());
  await page.goto("/login");
  await page.getByRole("button", { name: "Create account", exact: true }).click();
  await page.getByLabel("Email address").fill(regularEmail());
  await page.getByLabel(/^Password$/).fill("correcthorse");
  await page.getByLabel(/confirm password/i).fill("correcthorse");
  await page.getByRole("button", { name: "Create account", exact: true }).click();
  await expect(page.getByRole("alert").filter({ hasText: "We couldn't confirm whether your account was created" })).toBeVisible();
  await page.getByRole("button", { name: "Sign in instead" }).click();
  await expect(page.getByRole("button", { name: "Sign in", exact: true })).toBeEnabled();
});

test("sign-in controls wait for hydration before accepting input", async ({ page }) => {
  let delayedChunkRequests = 0;
  let releaseHydrationBundle!: () => void;
  let signalHydrationBundleRequested!: () => void;
  const hydrationBundleGate = new Promise<void>((resolve) => { releaseHydrationBundle = resolve; });
  const hydrationBundleRequested = new Promise<void>((resolve) => { signalHydrationBundleRequested = resolve; });
  const delayedChunkPatterns = [
    "**/app_login_page_tsx_*.js",
    "**/components_auth_auth-card_tsx_*.js",
    // Production bundles use a route chunk with a content hash instead of
    // the development module names above. The auth card's code is also placed
    // in this shared vendor chunk, so hold both required production chunks.
    "**/_next/static/chunks/500-*.js",
    "**/_next/static/chunks/app/login/page-*.js",
  ];
  for (const pattern of delayedChunkPatterns) {
    await page.route(pattern, async (route) => {
      delayedChunkRequests += 1;
      signalHydrationBundleRequested();
      await hydrationBundleGate;
      await route.continue();
    });
  }

  await page.goto("/login", { waitUntil: "commit" });
  const email = page.getByLabel("Email address");
  const signIn = page.getByRole("button", { name: "Sign in" });
  try {
    await hydrationBundleRequested;
    expect(delayedChunkRequests).toBeGreaterThan(0);
    await expect(email).toBeDisabled();
    await expect(signIn).toBeDisabled();
    await expect(page.getByRole("status")).toContainText("Preparing secure account access");
  } finally {
    releaseHydrationBundle();
  }

  await expect(email).toBeEnabled({ timeout: 30_000 });
  await email.fill(regularEmail());
  await page.getByLabel("Password").fill("wrong-but-present");
  await signIn.click();
  await expect(page.locator(".alert-error")).toContainText("Incorrect email or password.");
  await expect(page.locator(".alert-error")).not.toContainText("Email and password are required.");
});

test("regular user registers into the business workspace, logs out, and can log in again", async ({ page }) => {
  const email = regularEmail();
  const workspaceDocuments: string[] = [];
  page.on("request", (request) => {
    if (request.isNavigationRequest() && request.resourceType() === "document"
      && new URL(request.url()).pathname === "/workspace") {
      workspaceDocuments.push(request.url());
    }
  });
  await register(page, email, { landing: "workspace" });
  await expect(page).toHaveURL(/\/workspace$/);
  await expect(page.getByRole("heading", { name: "Your businesses & clients" })).toBeVisible();
  expect(workspaceDocuments).toHaveLength(1);
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Your numbers.");
  await page.getByRole("navigation", { name: "Main navigation" }).getByRole("link", { name: "Operator sign in" }).click();
  await expect(page).toHaveURL(/\/wizard$/);
  await page.getByRole("button", { name: /sign out/i }).click();
  await expect(page).toHaveURL(/\/login$/);
  await login(page, email);
  await expect(page).toHaveURL(/\/workspace$/);
  await expect(page.getByRole("heading", { name: "Your businesses & clients" })).toBeVisible();
  expect(workspaceDocuments).toHaveLength(2);
});

test("short password is rejected in the browser", async ({ page }) => {
  await page.goto("/login");
  await page.getByRole("button", { name: /^create account$/i }).click();
  await page.getByLabel(/email address/i).fill(regularEmail());
  await page.getByLabel(/^password$/i).fill("short");
  await page.getByLabel(/confirm password/i).fill("short");
  await page.getByRole("button", { name: /^create account$/i }).click();
  await expect(page.locator(".alert-error")).toContainText("at least 8 characters");
});

test("password recovery uses a generic request and accepts the emailed token", async ({ page }) => {
  test.skip(
    process.env.ACCOUNTIQ_E2E_PASSWORD_RESET !== "true",
    "Run with fake SMTP configuration to exercise password recovery without sending email",
  );

  let requestCount = 0;
  let submittedToken = "";
  await page.route("**/api/backend/auth/password-reset/request", async (route) => {
    requestCount += 1;
    await route.fulfill({
      json: { message: "If an account exists, and email delivery is available, you will receive a reset link." },
    });
  });
  await page.route("**/api/backend/auth/password-reset/confirm", async (route) => {
    const form = await route.request().postDataBuffer();
    const body = form?.toString("utf8") ?? "";
    submittedToken = body.includes("synthetic-password-reset-token")
      ? "synthetic-password-reset-token"
      : "missing";
    await route.fulfill({ json: { ok: true } });
  });

  await page.goto("/login");
  const recoveryLink = page.getByRole("link", { name: "Forgot your password?" });
  const signInButton = page.getByRole("button", { name: "Sign in" });
  const linkBox = await recoveryLink.boundingBox();
  const buttonBox = await signInButton.boundingBox();
  if (!linkBox || !buttonBox) throw new Error("Password-recovery controls must be visible.");
  expect(linkBox.y).toBeGreaterThanOrEqual(buttonBox.y + buttonBox.height + 4);
  expect(linkBox.height).toBeGreaterThanOrEqual(44);
  await recoveryLink.click();
  await expect(page).toHaveURL(/\/forgot-password$/, { timeout: 30_000 });
  await page.getByLabel("Email address").fill("owner@example.invalid");
  await page.getByRole("button", { name: "Send reset link" }).click();
  await expect(page.getByRole("status")).toContainText("If an account exists");
  expect(requestCount).toBe(1);
  await expect(page.getByText(/reset link sent to owner@example.invalid/i)).toHaveCount(0);

  await page.goto("/reset-password#token=synthetic-password-reset-token");
  await expect(page.getByRole("heading", { name: "Choose a new password" })).toBeVisible();
  await expect(page.getByLabel("New password", { exact: true })).toBeVisible();
  await page.getByLabel("New password", { exact: true }).fill("replacement-password-123");
  await page.getByLabel("Confirm new password").fill("replacement-password-123");
  await page.getByRole("button", { name: "Set new password" }).click();
  await expect(page.getByRole("status")).toContainText("Your password has been changed");
  await expect(page).toHaveURL(/\/reset-password$/);
  expect(submittedToken).toBe("synthetic-password-reset-token");
});
