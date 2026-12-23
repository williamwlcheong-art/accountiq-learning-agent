import { defineConfig, devices } from "@playwright/test";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";

const frontendCommand = process.env.PLAYWRIGHT_FRONTEND_COMMAND ?? "npm run dev";
const frontendPort = process.env.PLAYWRIGHT_FRONTEND_PORT ?? "3000";
const baseURL = process.env.PLAYWRIGHT_BASE_URL ?? `http://127.0.0.1:${frontendPort}`;
const frontendURL = process.env.PLAYWRIGHT_FRONTEND_URL ?? baseURL;
const backendPort = process.env.ACCOUNTIQ_E2E_BACKEND_PORT ?? "8765";
const backendOrigin = (process.env.PLAYWRIGHT_BACKEND_ORIGIN ?? `http://127.0.0.1:${backendPort}`).replace(/\/+$/, "");
const backendURL = process.env.PLAYWRIGHT_BACKEND_URL ?? `${backendOrigin}/health`;
const reuseExistingServer = process.env.PLAYWRIGHT_REUSE_EXISTING_SERVERS?.trim().toLowerCase() === "true";
const callerTempRoot = process.env.ACCOUNTIQ_E2E_DATA_ROOT?.trim();
const generatedTempRoot = !callerTempRoot;
const e2eDataRoot = callerTempRoot ?? mkdtempSync(path.join(tmpdir(), "accountiq-e2e-"));
if (generatedTempRoot) {
  process.env.ACCOUNTIQ_E2E_DATA_ROOT = e2eDataRoot;
  process.env.ACCOUNTIQ_E2E_CLEANUP_TEMP_ROOT = "true";
}
const e2eFiles = process.env.ACCOUNTIQ_E2E_DATA_DIR ?? path.join(e2eDataRoot, "data");
const e2eDatabase = process.env.ACCOUNTIQ_E2E_DB_PATH ?? path.join(e2eFiles, "accountiq_e2e.db");

export default defineConfig({
  testDir: "./e2e",
  globalTeardown: "./e2e/global-teardown.ts",
  timeout: 45_000,
  expect: { timeout: 10_000 },
  fullyParallel: false,
  workers: 1,
  use: {
    baseURL,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [
    { name: "chromium", use: { ...devices["Desktop Chrome"] } },
    { name: "mobile", use: { ...devices["Pixel 5"] }, testMatch: /responsive\.spec\.ts/ },
  ],
  webServer: [
    {
      command: "../scripts/start-e2e-backend.sh",
      url: backendURL,
      reuseExistingServer,
      timeout: 60_000,
      env: {
        ACCOUNTIQ_E2E_BACKEND_PORT: backendPort,
        APP_BASE_URL: process.env.APP_BASE_URL ?? baseURL,
        ACCOUNTIQ_E2E_DB_PATH: e2eDatabase,
        ACCOUNTIQ_E2E_DATA_DIR: e2eFiles,
        ACCOUNTIQ_E2E_MODE: process.env.ACCOUNTIQ_E2E_MODE ?? "true",
        ACCOUNTIQ_E2E_REAL_INGESTION: process.env.ACCOUNTIQ_E2E_REAL_INGESTION ?? "false",
        ACCOUNTIQ_PILOT_MODE: process.env.ACCOUNTIQ_PILOT_MODE ?? "false",
        ACCOUNTIQ_PILOT_OPENAI_EXTRACTION_ENABLED:
          process.env.ACCOUNTIQ_PILOT_OPENAI_EXTRACTION_ENABLED ?? "false",
        ACCOUNTIQ_SELF_REGISTRATION_ENABLED: process.env.ACCOUNTIQ_SELF_REGISTRATION_ENABLED ?? "false",
        FASTAPI_ORIGIN: backendOrigin,
      },
    },
    {
      command: frontendCommand,
      url: frontendURL,
      reuseExistingServer,
      timeout: 60_000,
      env: {
        FASTAPI_ORIGIN: backendOrigin,
        // Standalone Next uses HOSTNAME as its bind address. Keep test servers
        // reachable on loopback even when the shell supplies a machine name.
        HOSTNAME: "127.0.0.1",
        ACCOUNTIQ_E2E_MODE: process.env.ACCOUNTIQ_E2E_MODE ?? "true",
        ACCOUNTIQ_E2E_DIST_DIR: process.env.ACCOUNTIQ_E2E_DIST_DIR ?? ".next-e2e",
        ACCOUNTIQ_E2E_REAL_INGESTION: process.env.ACCOUNTIQ_E2E_REAL_INGESTION ?? "false",
        ACCOUNTIQ_USABILITY_SANDBOX: process.env.ACCOUNTIQ_USABILITY_SANDBOX ?? "false",
        ACCOUNTIQ_DEPLOYMENT_ENV: process.env.ACCOUNTIQ_DEPLOYMENT_ENV ?? "local",
        ACCOUNTIQ_SELF_REGISTRATION_ENABLED: process.env.ACCOUNTIQ_SELF_REGISTRATION_ENABLED ?? "false",
        PORT: frontendPort,
        ACCOUNTIQ_PILOT_MODE: process.env.ACCOUNTIQ_PILOT_MODE ?? "false",
        ACCOUNTIQ_PUBLIC_PILOT_ENQUIRY_EMAIL_APPROVED:
          process.env.ACCOUNTIQ_PUBLIC_PILOT_ENQUIRY_EMAIL_APPROVED ?? "false",
        ACCOUNTIQ_PUBLIC_PILOT_ENQUIRY_EMAIL:
          process.env.ACCOUNTIQ_PUBLIC_PILOT_ENQUIRY_EMAIL ?? "",
      },
    },
  ],
});
