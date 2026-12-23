"use client";

import { useState } from "react";
import { postJson } from "@/lib/api-client";

type StressResult = {
  status: "baseline_below_reserve" | "breach_found" | "no_breach_in_range" | "unavailable";
  frequency: "month_end" | "year_end";
  currency: string | null;
  minimum_cash_reserve: number;
  margin_reduction_pp: number | null;
  maximum_tested_reduction_pp: number | null;
  lowest_cash: number | null;
  lowest_year: number | null;
  lowest_month: number | null;
  first_breach_year: number | null;
  first_breach_month: number | null;
};

type ForecastPeriod = { year: number; cash_timing_month_labels?: string[] | null };

export function ScenarioReverseStress({ payload, periods }: { payload: Record<string, unknown>; periods: ForecastPeriod[] }) {
  const [result, setResult] = useState<StressResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function run() {
    setBusy(true);
    setError("");
    setResult(null);
    try {
      setResult(await postJson<StressResult>("/wizard/financial-scenario/reverse-stress", payload));
    } catch (err) {
      setError(err instanceof Error ? err.message : "The reverse stress test could not be completed. Try again.");
    } finally {
      setBusy(false);
    }
  }

  const money = (value: number) => `${result?.currency ?? "Currency units"} ${value.toLocaleString("en-NZ", { maximumFractionDigits: 2 })}`;
  const monthName = (year: number | null, month: number | null) => month === null || year === null
    ? undefined : periods.find((period) => period.year === year)?.cash_timing_month_labels?.[month - 1];
  const monthDescription = (year: number | null, month: number | null) => month === null ? ""
    : `, month ${month}${monthName(year, month) ? ` (${monthName(year, month)})` : ""}`;
  return <section aria-label="Cash reserve reverse stress test">
    <h5>Cash reserve reverse stress test</h5>
    <p>Find how far EBITDA margin can fall across all three years before cash drops below your reserve. Other assumptions stay unchanged. This exploration does not change the saved scenario or report.</p>
    <button className="button button-secondary" type="button" onClick={run} disabled={busy}>
      {busy ? "Testing margin…" : "Run reverse stress test"}
    </button>
    {error && <p className="alert alert-error" role="alert">{error}</p>}
    {result && <div role="status">
      <p>{result.status === "unavailable" ? "Cash timing could not be evaluated within the supported range. Review the scenario inputs."
        : result.status === "baseline_below_reserve" ? "The base case already falls below the reserve."
          : result.status === "breach_found" ? `A ${result.margin_reduction_pp?.toFixed(2)} percentage-point margin reduction first breaches the reserve on the 0.01-point test grid.`
            : `No breach found through a ${result.maximum_tested_reduction_pp?.toFixed(2)} percentage-point reduction within the model’s margin limits.`}</p>
      {result.lowest_cash !== null && result.lowest_year !== null && <p>
        Lowest cash at the tested level {money(result.lowest_cash)} in year {result.lowest_year}
        {monthDescription(result.lowest_year, result.lowest_month)}. Reserve {money(result.minimum_cash_reserve)}.
      </p>}
      {result.first_breach_year !== null && <p>
        First reserve breach in year {result.first_breach_year}
        {monthDescription(result.first_breach_year, result.first_breach_month)} at the tested margin.
      </p>}
      <p className="field-hint">Basis {result.frequency === "month_end" ? "saved month-end cash balances" : "year-end cash balances only"}. This is a modelled threshold, not a forecast of actual losses.</p>
    </div>}
  </section>;
}
