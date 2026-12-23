import { readFileSync } from "node:fs";
import { runInNewContext } from "node:vm";
import ts from "typescript";

// Run the same TypeScript calculation used by the public and workspace previews.
const source = readFileSync(new URL("../lib/monthly-cash-timing.ts", import.meta.url), "utf8");
const compiled = ts.transpileModule(source, {
  compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020 },
}).outputText;
const exports = {};
runInNewContext(compiled, { exports });
const cases = JSON.parse(readFileSync(0, "utf8"));
const keys = ["cash_flow_from_operations", "cash_flow_from_investing", "cash_flow_from_financing"];
const activities = ["operations", "investing", "financing"];
let monthsCompared = 0;
for (const item of cases) {
  const weights = exports.sampleTimingWeights(item.timing);
  for (let index = 0; index < 12; index++) {
    for (let activity = 0; activity < keys.length; activity++) {
      if (Math.round(Number(weights[index][keys[activity]]) * 100) !== item.schedule[activities[activity]][index]) {
        throw new Error(`${item.name} month ${index + 1}: allocation preset mismatch`);
      }
    }
  }
  const actual = exports.calculateMonthlyCash(item.projection, weights, item.financing);
  const expected = item.expected;
  if (expected.status !== "available") {
    if (!actual.error) throw new Error(`${item.name}: expected unavailable`);
    continue;
  }
  if (!actual.months || actual.months.length !== 12) throw new Error(`${item.name}: preview unavailable`);
  for (let index = 0; index < 12; index++) {
    for (const field of ["month", "opening", ...activities, "rounding", "closing"]) {
      if (actual.months[index][field] !== expected.months[index][field]) {
        throw new Error(`${item.name} month ${index + 1} ${field}: ${actual.months[index][field]} != ${expected.months[index][field]}`);
      }
    }
    if (item.financing) {
      for (const key of exports.financingKeys) {
        if (actual.months[index].financingComponents[key] !== expected.months[index].financing_components[key]) {
          throw new Error(`${item.name} month ${index + 1} ${key}: financing component mismatch`);
        }
      }
    }
    monthsCompared++;
  }
  const lowest = actual.months.reduce((a, b) => b.closing < a.closing ? b : a);
  const first = actual.months.find((month) => month.closing < 0)?.month ?? null;
  if (lowest.month !== expected.lowest_month || first !== expected.first_shortfall_month
      || Math.max(0, -lowest.closing) !== expected.cash_needed_to_avoid_shortfall
      || actual.roundingAdjustment !== expected.rounding_adjustment) {
    throw new Error(`${item.name}: summary mismatch`);
  }
}
console.log(`${cases.length} cases and ${monthsCompared} monthly rows matched.`);
