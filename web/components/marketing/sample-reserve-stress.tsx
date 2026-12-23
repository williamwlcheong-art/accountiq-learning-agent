"use client";

import { useState } from "react";
import { postJson } from "@/lib/api-client";

type Result = {
  status: "baseline_below_reserve" | "breach_found" | "no_breach_in_range" | "unavailable";
  margin_reduction_pp: number | null;
  maximum_tested_reduction_pp: number | null;
  first_breach_year: number | null;
  lowest_cash: number | null;
  lowest_year: number | null;
};

export function SampleReserveStress({ choices }: {
  choices: { growth: string; margin: string; investment: string };
}) {
  const [result, setResult] = useState<Result | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);

  async function run() {
    setBusy(true);
    setError(false);
    setResult(null);
    try {
      setResult(await postJson<Result>("/public/sample-scenario/reverse-stress", choices));
    } catch {
      setError(true);
    } finally {
      setBusy(false);
    }
  }

  return <section aria-label="Fictional cash reserve stress test">
    <h3>How far could margin fall?</h3>
    <p>Test the applied fictional base case against a NZ$100,000 cash reserve at each year end. Growth and other assumptions stay fixed.</p>
    <button type="button" className="button button-secondary" disabled={busy} onClick={() => void run()}>
      {busy ? "Testing margin…" : "Test fictional cash reserve"}
    </button>
    {error && <p role="alert">The fictional stress test is unavailable. Please try again.</p>}
    {result && <div role="status">
      <p>{result.status === "breach_found"
        ? `A ${result.margin_reduction_pp?.toFixed(2)} percentage-point margin reduction first breaches the reserve on the 0.01-point test grid.`
        : result.status === "baseline_below_reserve" ? "The base case already falls below the reserve."
          : result.status === "no_breach_in_range" ? `No breach through a ${result.maximum_tested_reduction_pp?.toFixed(2)} percentage-point reduction within the model limits.`
            : "The cash reserve test could not be calculated."}</p>
      {result.first_breach_year !== null && <p>First year-end breach in year {result.first_breach_year}.</p>}
      {result.lowest_cash !== null && <p>Lowest tested year-end cash NZ${result.lowest_cash.toLocaleString("en-NZ", { maximumFractionDigits: 2 })} in year {result.lowest_year}.</p>}
    </div>}
  </section>;
}
