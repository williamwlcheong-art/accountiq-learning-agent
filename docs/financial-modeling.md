# Three-year financial scenario model

AccountIQ's wizard includes an optional, deterministic three-year scenario for owner planning and first-pass adviser review. It does not feed valuation or credit conclusions automatically.

## Statements and calculations

The model projects an indicative income statement, a cash-flow statement grouped into operating, investing and financing activities, cash and interest-bearing debt, and an optional selected balance-sheet roll-forward.

Historical cash-flow review also keeps a separately reported exchange-rate
effect on cash and cash equivalents outside the three activity categories. It
includes that line only when checking the reported net movement in cash, and
shows it separately in the credit-paper table. General unrealised foreign
exchange gains or losses are not classified as this cash-flow line. This
follows the presentation described in [NZ IAS 7 paragraph 28](https://standards.xrb.govt.nz/standards-navigator/nz-ias-7/).

Forecast table headings use the projected calendar year-end when the source P&L establishes an exact annual cutoff (for example, “Year ending 31 March 2026”). For a fiscal label such as `FY2025` without an exact date, the model uses “Forecast year 1/2/3” and does not infer a cutoff. If a 29 February cutoff projects into a non-leap year, the displayed date uses 28 February.

For each forecast year it calculates:

- Revenue from the prior year and the entered growth rate; EBITDA from projected revenue and the entered margin.
- Depreciation and amortisation from projected revenue; EBIT as EBITDA less depreciation and amortisation.
- Interest from average opening and closing interest-bearing debt. Principal repayment is capped at debt outstanding.
- Estimated cash tax as the entered rate applied to positive EBIT after modelled interest. Loss utilisation, tax timing, tax credits and owner-specific tax are not forecast.
- Operating working capital from projected revenue and the entered ratio. Its annual increase or decrease changes cash.
- Operating cash flow as EBITDA less estimated cash tax and the increase in operating working capital; investing cash flow as negative capital expenditure; financing cash flow as negative interest, principal repayment and owner distributions.
- Closing cash from opening cash plus the three cash-flow categories. Closing debt carries forward after principal repayment.

Tax and interest rates can repeat annually or use a separate rate for each of
the three forecast years. Select “Enter tax and interest rates separately for
each year” to edit the schedule. Interest uses each year’s average debt and
rate. The same rates appear in the exported Excel inputs and in an attached
report appendix. A downside interest increase applies to each year’s rate.

The matched annual revenue and EBITDA are starting figures. The initial
forecast margin is copied from EBITDA divided by revenue. If either starting
figure is edited, use “Copy margin from current base figures” to recalculate
the separate forecast margin before running or rerunning the scenario. The
forecast uses the margin assumption for each projected year.

Cash available for debt service is EBITDA less estimated cash tax, the working-capital increase and capital expenditure. The model divides it by interest plus principal repayment to show an indicative coverage ratio. This is not a lender covenant calculation.

## Owner-entered downside sensitivity

The owner can optionally compare the current case with a downside sensitivity by entering a revenue-growth reduction, EBITDA-margin reduction and interest-rate increase in percentage points. AccountIQ applies those exact changes in every forecast year and reruns the same deterministic model. Tax, capex, working-capital ratios, principal repayments, owner distributions and starting balances remain at the current-case values. The comparison shows projected closing cash, closing interest-bearing debt, net debt, cash available for debt service and its indicative modelled coverage ratio, plus any downside funding alerts and selected balance-sheet status.

These changes are user inputs, not sourced assumptions or a probability-weighted forecast. The model rejects changes that would take revenue growth below -100%, EBITDA margin below -200% or interest rates above 100%. The downside sensitivity is saved with the application scenario and does not change valuation or credit report conclusions.

## Optional report appendix

The scenario remains outside a report unless the user checks “Include this recalculated scenario as an appendix in the selected report” after a successful calculation and while a valuation or credit paper is selected. Editing an input clears the result and the report-inclusion choice. The report submission contains allowlisted starting figures and assumptions, not the browser's calculated result. AccountIQ recalculates the appendix on the server and shows it after the report's core sections and disclaimer, with reporting periods, submitted inputs, income, cash-flow and debt-service outputs, selected balance-sheet status, downside case when entered, and model limitations.

The appendix is labelled as an editable, management-entered scenario that has not been audited or independently verified. It is not a complete prospective financial statement, valuation conclusion, covenant test or credit approval, and it does not change the report's historical analysis or conclusions. Missing or invalid required scenario inputs prevent inclusion. Missing optional balance-sheet inputs are shown as unavailable rather than completed with estimated amounts.

## Selected balance-sheet roll-forward

The selected balance-sheet schedule is shown only when opening values are supplied for one reporting date and pass validation: total assets, total liabilities, equity, net fixed assets, operating current assets excluding cash, operating current liabilities, cash, interest-bearing debt and net operating working capital. The opening accounting identity must balance within the greater of one currency unit or 0.5% of total assets. Gross operating current assets less gross operating current liabilities must agree with the net working-capital input within that tolerance. The asset components must fit within total assets; operating current liabilities and interest-bearing debt must fit within total liabilities.

The wizard pre-fills annual revenue and reported EBITDA only when the full-year period, currency and uploaded source document match. If the statement has no EBITDA line, it can derive a starting EBITDA from same-file annual source lines: EBIT plus depreciation and amortisation, or PBT plus depreciation and amortisation plus finance costs less reported interest income. The form labels a derived amount and explains the bridge. Depreciation for the forecast assumption must also come from the matched P&L file; a line in another file is left blank for review. It does not combine components across files, periods or currencies. If different revenue/EBITDA pairs exist for the latest period, or required bridge lines are missing or conflict, it withholds the starting figures and asks for source review. Duplicate same-date opening balance-sheet rows are left blank rather than selected. This also applies when multiple rows use recognized aliases for cash, debt or operating working-capital components; the affected fields are named for review. Review the source statements and resolve any duplicate or conflicting values before running the scenario.

Valuation uses the same source checks for calculated earnings. A selected
calculated EBITDA retains the source identity of its underlying bridge. The
valuation revenue and earnings base must share a source and compatible
reporting cutoff. An older matched period may be used with a warning. The
DCF accepts depreciation from that matched source, including an aligned
supporting cash-flow reconciliation. If no matched depreciation is available,
the valuation requires a supported maintenance-capex estimate and discloses
the unavailable depreciation tax shield. Separately reported fair-value or
finance items can require reviewer classification before a PBT bridge is used.

When statement analysis or report compilation sees an exact balance-sheet date, it combines only lines with that same date. Lines labelled only with a fiscal year remain visible but are excluded from dated net-debt, leverage and working-capital calculations until the source date is confirmed. If revenue's reporting cutoff cannot be matched to the balance sheet, the DCF uses a zero working-capital ratio and discloses that fallback in the assumptions. Valuation intake requests an explicit debt or cash amount where the dated balance sheet does not support the required bridge input.

The forecast also requires separate operating-current-asset and operating-current-liability percentages of revenue. It checks that the change in those gross balances reconciles to the net working-capital cash-flow movement. If the opening split, forecast split or reconciliation is missing or inconsistent, cash-flow and income projections remain available but the selected balance-sheet schedule is withheld. It is also withheld if any projected closing cash falls below zero: otherwise a negative cash asset could make the identity tie while implicitly treating an unfunded deficit as an overdraft. The cash-flow forecast and funding alert remain available, but this model does not add new borrowing or an overdraft. Projected total assets roll forward cash, gross operating current assets and net fixed assets. Projected total liabilities roll forward gross operating current liabilities and interest-bearing debt after principal repayment. Equity changes by indicative net profit after tax less owner distributions. Net operating working capital is shown as a memo balance, not as an extra asset. Other asset and liability balances remain constant, so this is a selected roll-forward and not a detailed balance-sheet forecast.

## Important limits

When the selected balance-sheet schedule is withheld, the wizard explains the detected issue and the relevant next check (for example, reconcile the opening statement, review operating balance classifications, adjust funding assumptions, or check statement scale). Income and cash-flow projections remain visible when their own calculations are valid. Evidence: [`14 December scenario status guidance`](pilot/VERIFICATION-RESULTS-2026-12-14-scenario-status-guidance-r1.json).

This scenario is an illustrative internal planning model. It is not a complete set of prospective financial statements, a valuation, a covenant test, credit approval, tax advice or accounting advice. It does not model new borrowing, equity contributions, acquisitions, disposals, impairments, detailed current/non-current classifications, or accounting policy adjustments. Verify the extracted opening figures, reporting period, currency and all assumptions against the underlying records before external use.

The model presents cash interest as a financing cash flow and income taxes as operating cash flows. Confirm that presentation against the entity's applicable accounting policy and reporting period. For NZ reporting context, see [XRB NZ IAS 7](https://www.xrb.govt.nz/standards/accounting-standards/for-profit-entities/nz-ias-7/) and [XRB FRS-42](https://standards.xrb.govt.nz/standards-navigator/frs-42/). AccountIQ does not claim this scenario is prepared in compliance with either standard.

## Boundary validation — 30 November 2026

The current engine is checked with a deterministic 500-case regression over
its supported assumption limits. It verifies cash, debt and net-cash movement
identities; the selected balance sheet either balances within its documented
tolerance or is withheld for projected negative cash or fixed assets. The
regression exercises all three outcomes. The focused test passed; the scenario
module passed **36 tests**, and the full backend suite passed **1,153 passed, 1
skipped**. Evidence:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-30-financial-scenario-stress-r1.json`](pilot/VERIFICATION-RESULTS-2026-11-30-financial-scenario-stress-r1.json).

The earlier 250-case result remains in its own record:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-29-scenario-boundary-stress-r1.json`](pilot/VERIFICATION-RESULTS-2026-11-29-scenario-boundary-stress-r1.json).
These are synthetic scenarios and do not prove that extracted figures,
assumptions or forecasts are correct for a real business.

## Fresh extraction-to-model replay — 5 December 2026

The current synthetic upload-to-report replay used market snapshot
`nz-market-intelligence-2026-q4-2026-12-05`. All 84 expected statement
source-period rows matched. The selected balance-sheet and cash-flow checks
passed, and the model server-recomputed both base and downside report
appendices. The FY2024–FY2026 image-only foreign-exchange effects reconciled to
NZ$1,250, NZ$1,000 and NZ$4,000 respectively. Both year-one selected balance
sheets balanced to NZ$0. Focused extraction, reconciliation, scenario,
valuation, credit, readiness and report-rendering tests passed (**570 passed**).
Evidence: [`docs/pilot/VERIFICATION-RESULTS-2026-12-05-production-and-financial-replay-r2.json`](pilot/VERIFICATION-RESULTS-2026-12-05-production-and-financial-replay-r2.json).

All inputs were fictional. These checks do not establish accuracy on unseen
business statements or make the scenario a complete prospective financial
statement, covenant test, valuation conclusion or credit decision.

## Credit facility repayment schedules

The bank-credit screening model distinguishes principal-and-interest, full-term interest-only, and staged interest-only then amortising terms. A staged facility requires whole-year term and grace-period inputs; its first-period principal is zero, and the requested balance is repaid evenly over the remaining term. Debt-service capacity uses the first amortising year's interest plus principal, while the coverage table retains a separate Year 1 interest-only row. For a full-term interest-only facility, the annual coverage proxy is interest-only and the repayment schedule shows the full balloon principal due at maturity. The paper must identify that balloon as outside the annual coverage proxy and require evidence of a repayment or refinance source.

These deterministic schedules are facility-screening proxies. They do not model intra-year payment timing, fees or floating-rate paths, existing borrower debt service, tax, capital expenditure or working-capital cash needs. The lender must confirm contractual repayment terms and covenant definitions before reliance.
