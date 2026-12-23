import { expect, test } from "@playwright/test";

import { apiFetch } from "../lib/api-client";

test("API client hides server details but preserves actionable input errors", async () => {
  const originalFetch = globalThis.fetch;

  try {
    globalThis.fetch = async () => new Response(
      JSON.stringify({ detail: "sqlite traceback at /private/customer-records.db" }),
      { status: 500, headers: { "Content-Type": "application/json" } },
    );
    await expect(apiFetch("/test-endpoint")).rejects.toMatchObject({
      status: 500,
      message: "AccountIQ could not complete this request. Please try again in a moment.",
    });

    globalThis.fetch = async () => new Response(
      JSON.stringify({ detail: "Revenue must be confirmed against the original statement." }),
      { status: 400, headers: { "Content-Type": "application/json" } },
    );
    await expect(apiFetch("/test-endpoint")).rejects.toMatchObject({
      status: 400,
      message: "Revenue must be confirmed against the original statement.",
    });

    globalThis.fetch = async () => new Response(JSON.stringify({ detail: [
      { loc: ["body", "cash_tax_rate_pct"], type: "float_parsing", input: "private value" },
      { loc: ["body", "base", "revenue"], type: "missing", msg: "private value" },
      { loc: ["body", "valuation_date"], type: "date_parsing" },
    ] }), { status: 422, headers: { "Content-Type": "application/json" } });
    await expect(apiFetch("/test-endpoint")).rejects.toMatchObject({
      status: 422,
      message: "Cash tax rate (%) must be a valid number. Revenue is required. Valuation date must be a valid date.",
    });

    globalThis.fetch = async () => new Response(JSON.stringify({ detail: { unexpected: true } }),
      { status: 422, headers: { "Content-Type": "application/json" } });
    await expect(apiFetch("/test-endpoint")).rejects.toMatchObject({ status: 422, message: "Check the entered information and try again." });

    globalThis.fetch = async () => new Response("<html>internal proxy details</html>",
      { status: 422, headers: { "Content-Type": "text/html" } });
    await expect(apiFetch("/test-endpoint")).rejects.toMatchObject({ status: 422, message: "Check the entered information and try again." });

    globalThis.fetch = async () => {
      throw new TypeError("Failed to fetch from internal host 127.0.0.1:8765");
    };
    await expect(apiFetch("/test-endpoint")).rejects.toMatchObject({
      status: 503,
      message: "AccountIQ could not reach the service. Check your connection and try again.",
    });
  } finally {
    globalThis.fetch = originalFetch;
  }
});
