import { expect, test } from "@playwright/test";
import { getPilotEnquiryHref } from "../lib/pilot-enquiry";

test("development enquiry contact is limited to loopback previews", () => {
  const settings: Record<string, string> = {
    NODE_ENV: "development",
    ACCOUNTIQ_USABILITY_SANDBOX: "false",
    NEXT_PUBLIC_PILOT_ENQUIRY_EMAIL: "local-preview@example.invalid",
  };
  const original = { ...process.env };
  try {
    Object.assign(process.env, settings);
    expect(getPilotEnquiryHref("localhost:3000")).toMatch(/^mailto:local-preview@example\.invalid\?/);
    expect(getPilotEnquiryHref("127.0.0.1:3000")).toMatch(/^mailto:local-preview@example\.invalid\?/);
    expect(getPilotEnquiryHref("example.com")).toBeNull();
    expect(getPilotEnquiryHref()).toBeNull();
  } finally {
    for (const key of Object.keys(settings)) {
      if (original[key] === undefined) delete process.env[key];
      else process.env[key] = original[key];
    }
  }
});

test("production exposes only the explicitly approved contact", () => {
  const settings: Record<string, string> = {
    NODE_ENV: "production",
    ACCOUNTIQ_USABILITY_SANDBOX: "false",
    ACCOUNTIQ_PUBLIC_PILOT_ENQUIRY_EMAIL_APPROVED: "false",
    ACCOUNTIQ_PUBLIC_PILOT_ENQUIRY_EMAIL: "approved@example.invalid",
    NEXT_PUBLIC_PILOT_ENQUIRY_EMAIL: "local-preview@example.invalid",
  };
  const original = { ...process.env };
  try {
    Object.assign(process.env, settings);
    expect(getPilotEnquiryHref("example.com")).toBeNull();
    expect(getPilotEnquiryHref("localhost")).toBeNull();
    process.env.ACCOUNTIQ_PUBLIC_PILOT_ENQUIRY_EMAIL_APPROVED = "true";
    expect(getPilotEnquiryHref("example.com")).toMatch(/^mailto:approved@example\.invalid\?/);
  } finally {
    for (const key of Object.keys(settings)) {
      if (original[key] === undefined) delete process.env[key];
      else process.env[key] = original[key];
    }
  }
});

test("standalone usability contact requires every local test condition", () => {
  const settings: Record<string, string> = {
    NODE_ENV: "production",
    ACCOUNTIQ_USABILITY_SANDBOX: "true",
    ACCOUNTIQ_DEPLOYMENT_ENV: "test",
    ACCOUNTIQ_E2E_MODE: "true",
    ACCOUNTIQ_SELF_REGISTRATION_ENABLED: "true",
    ACCOUNTIQ_E2E_REAL_INGESTION: "true",
    ACCOUNTIQ_PUBLIC_PILOT_ENQUIRY_EMAIL_APPROVED: "false",
    ACCOUNTIQ_USABILITY_TEST_ENQUIRY_EMAIL: "pilot-test@example.invalid",
  };
  const original = { ...process.env };
  try {
    Object.assign(process.env, settings);
    expect(getPilotEnquiryHref("127.0.0.1:3000")).toMatch(/^mailto:pilot-test@example\.invalid\?/);
    expect(getPilotEnquiryHref("localhost:3000")).toMatch(/^mailto:pilot-test@example\.invalid\?/);
    expect(getPilotEnquiryHref("example.com")).toBeNull();
    for (const key of ["ACCOUNTIQ_USABILITY_SANDBOX", "ACCOUNTIQ_DEPLOYMENT_ENV", "ACCOUNTIQ_E2E_MODE", "ACCOUNTIQ_SELF_REGISTRATION_ENABLED", "ACCOUNTIQ_E2E_REAL_INGESTION"]) {
      const value = process.env[key];
      delete process.env[key];
      expect(getPilotEnquiryHref("127.0.0.1:3000")).toBeNull();
      process.env[key] = value;
    }
  } finally {
    for (const key of Object.keys(settings)) {
      if (original[key] === undefined) delete process.env[key];
      else process.env[key] = original[key];
    }
  }
});
