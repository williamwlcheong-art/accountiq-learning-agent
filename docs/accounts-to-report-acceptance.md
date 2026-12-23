# Accounts to report acceptance

Active goal: ingest the supplied multi-year financial statements and deliver a
valuation report and bank credit paper through the customer application.

## Re-run the official Comvita statement-to-credit route — 15 December 2026 revision 2

The current application replayed the official Comvita FY2026 Annual Report,
published 28 August 2026, through upload, extraction, source review, financial
analysis and credit-paper generation. The source presents NZD thousands; its
income and cash-flow periods are the years ended 30 June 2025 and 2026, and its
balance-sheet periods are as at those dates. All **56 specified source rows**
matched within NZ$1 with exact source period, caption, source page, filename
and currency; 36 line items produced 72 period rows, entity identity matched
and no conflicts remained.

The FY2025/FY2026 balance sheets and both periods' current-asset and
current-liability components reconcile. FY2025 activity reconciles before FX,
while its opening cash comparison is unavailable; FY2026 activity plus the
separate exchange effect reconciles to closing cash. EBITDA is transparently
derived from operating profit and D&A in the cash-flow reconciliation note.
The generated 24-page credit PDF and 15-section HTML passed audits. Visual
review of pages 1, 10, 12 and 24 found the report legible with no clipping or
overlap.

The report identifies that trade-and-other-payables are combined, excludes
that figure from pure trade-payables, operating working-capital, NTOA and
borrowing-base calculations, and requests the missing detail. Loans and
leases remain combined in the debt captions; right-of-use asset book value is
excluded from collateral proxies. Facility inputs are fictional QA values.
Focused extraction, reconciliation, model and report tests passed **487
cases**; the full backend suite passed **1,314 tests with 1 skipped**, plus
one existing Starlette/httpx deprecation warning. See the [replay evidence](pilot/VERIFICATION-RESULTS-2026-12-15-comvita-current-credit-replay-r2.json).

This listed-company case does not establish unseen-SME accuracy or owner and
adviser acceptance. It remains a screening draft, not a credit decision.

## Fresh current-code source-to-report replay — 15 December 2026 revision 3

The current code processed fictional FY2025/FY2024 and FY2026/FY2025 statements
plus an image-only cash-flow FX schedule through real upload, extraction, source
review, reconciliation, historical analysis, three-year scenario modeling,
valuation and bank-credit report generation. All **84 expected source-period
rows** tied to the selected business; six source conflicts were resolved; the
balance-sheet and cash-flow identities passed; and FX effects of NZ$1,250,
NZ$1,000 and NZ$4,000 reconciled for FY2024–FY2026.

Server recomputed the base and downside cases and the displayed debt schedule.
The opening NZ$3,000 difference remained labelled `within_review_tolerance`
with the threshold visible in both reports. The report withheld a FY2025 PBT
bridge and three credit ratios because exact source-period alignment was not
established, while retaining reported EBITDA and the withholding reason. The
41-page valuation and 28-page credit artifacts passed their content, HTML and
PDF audits and referenced the 15 December market snapshot. Unpaid and
unreleased downloads remained blocked. Twelve separate arithmetic checks tied
the P&L bridges, cash movement, closing balances, debt-service coverage and
balance tolerances. Visual review of valuation pages 1 and 39–41 and credit
pages 1 and 26–28 found no clipping. See the [verification record](pilot/VERIFICATION-RESULTS-2026-12-15-current-source-to-report-r3.json).

The statements were fictional. This confirms the current deterministic path on
these fixtures; unseen-SME accuracy, independent owner/adviser acceptance and
professional acceptance remain unverified.

## Replay the current report routes against the 14 December market snapshot — 14 December 2026

The immutable quarter snapshot `nz-market-intelligence-2026-q4-2026-12-14` now supplies both report routes. The fresh synthetic replay uploaded FY2025 and FY2026 annual statements plus an image-only cash-flow FX schedule through FastAPI with demo and E2E modes disabled. All 84 expected P&L, balance-sheet and cash-flow source-period rows matched. Six overlapping-source conflicts were resolved; the FY2024/FY2025/FY2026 exchange-rate effects of NZ$1,250/NZ$1,000/NZ$4,000 reconciled; and source-statement balance and cash-flow checks passed.

The replay generated a 41-page valuation report and a separate 26-page bank credit paper. Both carried the new market snapshot and passed content, HTML and PDF audits. The server recomputed base/downside scenarios and preserved a synthetic NZ$3,000 opening balance difference as `within_review_tolerance`, with the residual and tolerance rendered in both reports. Visual review covered valuation pages 11–12 and 40–41 and credit pages 16–17 and 25–26. The source ledger now renders the snapshot review date as a date rather than fabricating midnight with a fixed timezone offset.

The focused market/sector suite passed **25 tests**, the sample archive checks passed **9 tests**, and the full backend suite passed **1,286 tests, with 1 skipped** and one existing Starlette/httpx deprecation warning. Evidence: [`14 December market refresh and report replay`](pilot/VERIFICATION-RESULTS-2026-12-14-market-refresh-source-to-report-r1.json).

All accounts and assumptions in this replay were fictional. It confirms the current deterministic source-to-report path on these fixtures; it does not establish accuracy on unseen SME statements, independent owner/adviser usability, professional acceptance or lender acceptance.

## Withhold balance sheets when model arithmetic exceeds numeric range — 14 December 2026

A stress probe found finite but extreme scenario inputs that overflowed opening or projected balance-sheet arithmetic. The resulting `NaN` could bypass the balance-tolerance comparison, and `Infinity` could make an API response invalid JSON. The model now withholds the affected balance sheet with an explicit numeric-range status and explanation in the report appendix; income and cash-flow projections remain available when their own calculations are finite. API and report regressions passed, along with a 1,500-case randomized roll-forward audit.

The full backend suite passed **1,289 tests with 1 skipped**. A fresh synthetic report replay passed both valuation and credit audits, and three targeted production browser checks passed. Evidence: [`scenario numeric-range verification`](pilot/VERIFICATION-RESULTS-2026-12-14-scenario-numeric-range-r1.json). This does not establish accuracy on unseen SME statements or independent owner/adviser acceptance.

## Carry supporting D&A through the report — 9 December 2026

The AFT FY2025 source replay now extracts the separately titled cash-flow
reconciliation on printed page 72 / PDF page 74. Its exact depreciation,
right-of-use depreciation and amortisation captions total NZ$2.669m for FY2025
and NZ$2.013m for FY2024. The aligned operating-profit bridge produces EBITDA
of NZ$20.317m and NZ$26.248m. The credit paper exposes the source caption,
period, file and page, identifies the amount as supplemental D&A rather than
P&L EBITDA, and excludes it from cash-flow activity totals.

The fresh report replay matched all 47 expected source rows and passed its
HTML/PDF text audit. The full backend suite passed **1,284 tests, with 1
skipped**. Evidence:
[`AFT supporting D&A replay r2`](pilot/VERIFICATION-RESULTS-2026-12-09-aft-public-report-replay-r2.json).

This AFT replay is credit-only: its source review did not establish a
valuation-ready EBITDA basis, so the valuation route was not used. Historical
real-account SME valuation replays are documented below, but they predate this
latest code checkpoint and do not establish current-code accuracy on unseen
statements or independent owner/adviser acceptance. The listed-company AFT
case is not a customer valuation or lender decision.

## Exercise the report path on an official NZX annual report — 9 December 2026

The source-backed AFT Pharmaceuticals FY2025 Annual Report replay covered
FY2025/FY2024 P&L and cash-flow values plus balance sheets at 31 March 2025 and
2024. The report identifies NZD thousands. All **47 specified normalized rows**
matched within NZ$1. The app retained separate PP&E and right-of-use asset rows,
recognized a current related-party loan, and generated a 23-page bank credit
paper. Its HTML audit and PDF text checks passed. Evidence:
[`AFT public report replay r1`](pilot/VERIFICATION-RESULTS-2026-12-09-aft-public-report-replay-r1.json).

The test caught three material classifications: report-year text could reverse
the 2025/2024 columns, total comprehensive income could be treated as NPAT, and
right-of-use assets could be combined with owned fixed assets. It also found
the singular current “Related party loan” was not counted as debt. The report
now shows the NZ$2.771m right-of-use asset separately, excludes its book value
from collateral proxies, and includes the NZ$1.083m loan in FY2025 current
classified debt. Combined receivables/payables remain outside working-capital
and collateral calculations until their contents are confirmed.

The valuation route was not run because this source review did not produce a
valuation-ready EBITDA basis. The generated credit document is a screening
draft with fictional QA facility assumptions and outstanding business context;
its information review was `needs_information` (0 of 14 context questions
answered), so its completed generation status is not a lender decision. This
one listed-company report does not establish
accuracy on unseen SME statements. Focused backend suites passed **346**; the
full backend suite passed **1,275 tests, with 1 skipped**.

## Preserve exact credit forecast periods — 9 December 2026

A synthetic report replay found a repeated FY2026 source-period label in the
credit forecast. The compiler now prints each exact source date once, and its
integration verifier checks the exact FY2024, FY2025 and FY2026 headers. The
fresh run matched 84 statement rows, reconciled the scanned FX schedule and
passed valuation and credit HTML/PDF audits. The full backend suite passed
**1,271 tests, with 1 skipped**. Evidence:
[`credit period-label replay r1`](pilot/VERIFICATION-RESULTS-2026-12-09-credit-period-label-r1.json).

These statements were fictional; the replay does not establish accuracy on
unseen SME accounts.

## Withhold incompatible P&L captions and ratios — 9 December 2026

A valuation compiler probe found that conflicting Revenue/Sales aliases could
be silently resolved and that EBITDA margin could combine different year-end
dates or currencies. The performance table now surfaces source-line conflicts,
marks incompatible margins `Not comparable` or `Currency mismatch`, retains
source-period detail and withholds dependent P&L bridges, including derived
fallbacks that would otherwise bypass a conflict. Report instructions preserve
these statuses.

The focused valuation/report suite passed **455 tests** and the full backend
suite passed **1,270 with 1 skipped**. Current development and standalone
production browser runs each passed **100 tests with 5 gated skips**. A
separate parser-to-screen run passed on the synthetic conflicting-P&L PDF;
production pilot sign-in, reset and closed-checkout gates also passed. Evidence:
[`P&L source compatibility`](pilot/VERIFICATION-RESULTS-2026-12-09-pnl-source-compatibility-r1.json)
and
[`current browser readiness`](pilot/VERIFICATION-RESULTS-2026-12-09-current-browser-readiness-r1.json).

These checks do not establish accuracy on unseen SME statements, professional
acceptance or suitability for a lender decision.

## Withhold ratios when source dates or aliases conflict — 8 December 2026

A calculation probe showed that the valuation and statement-review ratio
builder could return a 2.00x current ratio using current assets dated 31 March
2025 and current liabilities dated 31 December 2025. It could also accept
different current-asset captions for the same period without stopping for
review. The builder now retains source periods/currencies for each input,
resolves caption aliases, and withholds calculations when dates, annual
cutoffs, currencies or source lines do not align. The valuation compilation
integration test now verifies that `Review source lines` reaches the compiled
ratio table; report-writing instructions tell the narrative to retain that
status.

Synthetic checks also cover period-mismatched margins and revenue growth, and
same-period balance-sheet alias conflicts through the review API and browser.
The standalone production browser run passed 100 tests with 5 expected
configuration-gated skips and no failures; the full backend suite passed 1,257
with 1 skipped. Frontend typecheck/lint and the optimized production build and
contact audit also passed.
The exact regression evidence and final suite results are in
[`financial ratio source-alignment r1`](pilot/VERIFICATION-RESULTS-2026-12-08-financial-ratio-source-alignment-r1.json).
No client records were used. This does not establish accuracy on unseen
statements or replace independent owner/adviser acceptance.

## Extend the audited Turners statement regression — 8 December 2026

The existing source-transcribed Turners FY2026 regression now covers the
audited income statement, balance sheet, cash-flow statement and Note 8.2
borrowings schedule (printed pages 45, 47–48 and 62). It checks NZD thousands,
both years' balance-sheet identities, the FY2026 cash roll-forward, the
current/non-current principal split, lease liabilities retained separately,
and gross/net debt produced by the credit model. The focused rule-extractor
suite passed **51 tests** and the financial-metrics suite passed **32 tests**.
The fixture is transcribed from the official annual report; this is not a new
full-PDF ingestion replay and does not establish accuracy on unseen SME
statements.

## Clarify the scenario appendix and refresh public samples — 8 December 2026

Visual review found a repeated general scenario limitation and crowded
measure/value columns in both report appendices. The report now shows the
scope caveat once while preserving the separate management-input and model
warnings. The PDF table gives longer measure labels room before the base and
downside figures. New immutable 8 December revision 2 sample PDFs were
regenerated from the current upload-to-report path and linked from the public
homepage, pilot page and sample guide; revision 1 remains unchanged. The focused
scenario, renderer, report-validation and artifact suite passed **160 tests**.
The full backend suite passed **1,249 tests with 1 skipped**; typecheck and
lint passed. The refreshed standalone production browser suite passed **100
tests with 5 expected gated skips** and no failures. The 41-page valuation and
26-page credit appendices were rendered and visually checked after the
correction. Evidence:
[`sample parity r2`](pilot/VERIFICATION-RESULTS-2026-12-08-sample-parity-r2.json).

All example accounts are fictional. The correction does not establish accuracy
on unseen SME statements or independent owner/adviser acceptance.

## Fresh current-build statement-to-report replay — 8 December 2026

Two fictional annual statement PDFs and an image-only FX schedule passed through
actual upload, local extraction, source review, reconciliation, three-year
scenario modeling, valuation and bank-credit report routes. All **84/84**
expected FY2024–FY2026 source-period rows matched; six conflicts were resolved;
scanned FX effects of NZ$1,250, NZ$1,000 and NZ$4,000 reconciled. Both reports
passed content, HTML and PDF audits (41-page valuation, 26-page credit paper).
Base and downside scenario appendices were server-recomputed and retained the
intentional NZ$3,000 balance difference with separate review-tolerance labels.
Unpaid release and pre-release downloads stayed blocked. Evidence:
[`current source-to-report replay`](pilot/VERIFICATION-RESULTS-2026-12-08-active-goal-source-to-report-r1.json).

All inputs were fictional. This does not verify unseen-statement accuracy or
replace independent owner/adviser review.

## Recheck audited debt maturity and credit-paper caveat — 8 December 2026

A replay of Ryman's audited FY2025 statement and note pages confirmed the
cash-flow activity totals, net cash movement and consecutive cash balances tie;
balance-sheet equity plus liabilities also ties to total assets. The statement
reports total interest-bearing debt without a current/non-current principal
split. A separate contractual-liquidity note includes interest and other
liabilities, so the extractor does not use those cash-flow amounts as principal
buckets.

Credit readiness now flags that an aggregate debt maturity split is unestablished,
and the compiled credit-paper table instructs the reviewer to confirm the
borrowings notes and a current lender debt schedule. The source-transcribed
regression verifies the cash-flow and balance-sheet identities and rejects
misclassification of the contractual maturity table. Focused checks passed 3;
the full backend suite passed 1,245 with 1 skipped. Evidence:
[`Ryman credit maturity review`](pilot/VERIFICATION-RESULTS-2026-12-08-ryman-credit-maturity-r1.json).

This is one audited listed-company source replay, not a customer SME validation;
it does not replace independent owner/adviser acceptance.

## Recheck reports after net-cash ratio wording fix — 7 December 2026

After the report appendix label was clarified to say a negative net debt / EBITDA
ratio means net cash, the scenario regression passed (**38 tests**) and the
full backend suite passed (**1,240 passed, 1 skipped**). A fresh isolated
statement-to-report replay again matched all 84 source-period rows, resolved
six overlaps, reconciled the three scanned FX effects, and passed the valuation
content/HTML/PDF and credit HTML/PDF audits. Rendered valuation pages 40–41 and credit
pages 25–26 were visually checked; the ratio label, balance-check residual and
model warnings were legible without clipping. The ratio and financial amounts
were not changed. Evidence:
[`post-fix source-to-report replay`](pilot/VERIFICATION-RESULTS-2026-12-07-current-code-source-to-report-r2.json).

This uses fictional accounts and does not replace independent business-owner
and adviser review or establish accuracy on unseen records.

## Re-run full extraction-to-report path on current code — 7 December 2026

The isolated verifier processed two fictional annual-account PDFs and an
image-only FX page through the current upload, extraction, review,
reconciliation, scenario, valuation and credit routes. All **84/84** expected
FY2024–FY2026 source rows matched; six source overlaps were resolved; the
NZ$1,250 / NZ$1,000 / NZ$4,000 FX effects reconciled; and both reports passed
their content, HTML and PDF audits. Server-recomputed base/downside scenarios
matched the report appendices. A deliberate NZ$3,000 opening balance-sheet
residual and its 0.5% review thresholds were visible in both reports.
Unreleased downloads and unpaid report release remained blocked. The 41-page
valuation and 26-page credit report used current snapshot
`nz-market-intelligence-2026-q4-2026-12-07`. Full evidence:
[`current-code source-to-report replay`](pilot/VERIFICATION-RESULTS-2026-12-07-current-code-source-to-report-r1.json).

All records were fictional, output files were owner-only, and no message,
payment, customer-data intake or deployment occurred. This does not establish
accuracy on unseen statements or independent owner/adviser acceptance.

## Verify staged repayments in the generated credit report — 7 December 2026

The production-mode owner journey now opens the generated bank credit paper
and checks its compiled schedule, including the separate Year 1 interest-only
coverage row, first amortising-year base case, repayment/deleveraging table,
NZ$83,333 annual principal and Year 3 row for a synthetic NZ$250,000 facility
over five years with two interest-only years. The invalid case where the
interest-only period equals the full term is rejected. The browser test passed
(**1**). The current full standalone suite passed **98/103**, with five
configuration-gated skips; the full backend suite passed **1,200 passed,
1 skipped**. Evidence:
[`credit repayment report output r2`](pilot/VERIFICATION-RESULTS-2026-12-07-credit-repayment-r2.json).

The five configuration-gated browser cases have now also passed against
this build in isolated settings, giving passing evidence for all 103 unique
browser cases. A separate local-development smoke test verified the owner
contact draft uses the supplied address and contains the scope-only warning;
no email app was opened or message sent. Evidence: [`current-build gated
paths`](pilot/VERIFICATION-RESULTS-2026-12-07-latest-build-gated-paths-r2.json).
All records were synthetic. Unseen-statement accuracy and independent
owner/adviser acceptance remain open.

## Synthetic source-to-report and scenario replay — 7 December 2026

The current app routes processed fictional FY2024–FY2026 accounts plus an
image-only FX schedule. All 84 expected source-period rows matched, six source
conflicts were resolved, FX effects reconciled, and historical cash-conversion
ratios remained period-aligned. Base and downside forecast balance sheets
balanced for the year ending 31 March 2027. The valuation (41 pages) and credit
paper (26 pages) passed content, HTML and PDF audits using snapshot
`nz-market-intelligence-2026-q4-2026-12-05`. The synthetic watermark and unpaid
release block were verified. Evidence:
[`source-to-report replay r1`](pilot/VERIFICATION-RESULTS-2026-12-07-source-to-report-r1.json).

Two isolated browser checks also passed for the local pilot enquiry link and
its desktop/mobile safety instructions. The supplied test contact remains in
ignored local settings only; no email was opened or sent. This synthetic case
does not validate unseen client statements or replace owner/adviser acceptance.

## Fix the reporting-currency caveat and refresh report samples — 7 December 2026

Visual review found the reporting-currency caveat had inherited a financial-
period heading in both report types. The caveat builder now keeps the currency
heading distinct, with a regression for valuation and credit. A fresh run
matched all 84 source-period rows, verified the three synthetic statement names
against the selected business, and passed the 41-page valuation and 26-page
credit report audits. New versioned PDFs were visually reviewed and linked from
the marketing pages; the 5 December versions remain unchanged. Evidence:
[`report caveat replay r1`](pilot/VERIFICATION-RESULTS-2026-12-07-report-caveat-r1.json) and
[`sample parity r1`](pilot/VERIFICATION-RESULTS-2026-12-07-sample-parity-r1.json).
The focused backend set passed 151 tests; the sample and closed-pilot route
checks passed twice in development and twice against the optimized production
build. The full backend suite passed 1,181 tests with one skip. Frontend build,
contact audit, typecheck and lint passed. Evidence:
[`sample browser checks r1`](pilot/VERIFICATION-RESULTS-2026-12-07-sample-browser-r1.json),
[`production sample browser r1`](pilot/VERIFICATION-RESULTS-2026-12-07-sample-production-browser-r1.json),
and [`full backend r1`](pilot/VERIFICATION-RESULTS-2026-12-07-full-backend-r1.json).

## Full route from an image-only three-statement PDF — 5 December 2026

A fictional three-page scanned statement was processed through upload, OCR,
source review, reconciliation, valuation generation and credit-paper
compilation. The deterministic extractor retained 27 canonical statement
rows for FY2025–FY2026. The source identified NZD; the whole-unit scale was
confirmed against this exact file. Eleven predeclared source values tied out.
The valuation (37 pages) and credit paper (22 pages) passed report-content,
HTML and PDF text checks; a valuation historical-P&L page and credit
cash-flow page were rendered and visually checked. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-05-scanned-three-statement-full-route-r1.json`.

The same run verified that an owner answer of “collision and panel repair”
selects the reviewed Business & Consumer Services proxy after the matcher
update. This is a broad published-industry proxy; the owner phrase does not
establish that the company is comparable to the regional cohort. All records
were synthetic and the temporary outputs were checked for owner-only file
permissions.

## Repeat scanned-FX statement-to-report replay — 5 December 2026

Three fictional statement PDFs, including an image-only cash-flow/FX schedule,
were processed through upload, extraction, source review, reconciliation,
scenario modeling, valuation and credit compilation. All **84/84** expected
source-period rows matched, six overlapping-source choices were resolved, and
FY2024–FY2026 exchange-rate effects reconciled. The 41-page valuation and
26-page credit reports passed content, HTML and PDF audits. Base and downside
selected balance sheets tied, release controls held, and the reports used
market snapshot `nz-market-intelligence-2026-q4-2026-11-29-r3`. The full
backend suite passed (**1,165 passed, 1 skipped**). Evidence:
[`production and financial replay r1`](pilot/VERIFICATION-RESULTS-2026-12-05-production-and-financial-replay-r1.json).

The current public sample copies were versioned and checked against this replay
in [`sample parity r1`](pilot/VERIFICATION-RESULTS-2026-12-05-sample-parity-r1.json).
This remains synthetic evidence; it does not prove accuracy on unseen customer
statements or replace independent owner/adviser review.

The previous synthetic source-to-report check (30 November 2026) is recorded in
[`docs/pilot/VERIFICATION-RESULTS-2026-11-30-source-to-report-r2.json`](pilot/VERIFICATION-RESULTS-2026-11-30-source-to-report-r2.json).

## Fresh scanned-statement-to-report replay — 30 November 2026

Two freshly generated fictional annual-account PDFs and an image-only FX
cash-flow statement went through the current upload, extraction, source review,
reconciliation, scenario, valuation and credit routes. All **84/84** expected
source-period rows matched; six overlapping-source choices were resolved; and
the scanned FX effects of NZ$1,250, NZ$1,000 and NZ$4,000 reconciled for
FY2024–FY2026. Historical cash-conversion ratios remained period-aligned. Both
base and downside selected balance sheets tied. The valuation PDF (41 pages)
and credit paper (26 pages) passed their content/HTML/PDF audits and used
`nz-market-intelligence-2026-q4-2026-11-29-r3`. Unpaid release and pre-release
download remained blocked, and the synthetic watermark was present.

The run exposed that the verifier's nested output inherited permissive file
modes even though its root directory was private. The verifier now applies
`umask 077` for the whole run. A fresh replay confirmed all 35 files are
`0600` and every nested directory is `0700`; the full backend suite passed
(**1,159 passed, 1 skipped**). Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-30-source-to-report-r2.json`.

All records were fictional; no external AI, payment, email or deployment was
used. This replay does not replace unseen-statement accuracy checks or
independent owner/adviser acceptance.

## Re-run source-confirmed signed statements through current report routes — 29 November 2026

Three signed annual statement PDFs for 2023–2025 were processed through the
current upload, extraction, review, reconciliation, valuation and bank-credit
routes. All five independent source tie-out checks passed. The source currency
was identified as NZD; whole-unit scale was applied only after matching each
exact PDF to its prior user-confirmed source review. Eighteen confirmed line
classifications were reused on repeat upload. The 37-page valuation and
23-page credit paper passed HTML and PDF audits and compiled the current market
snapshot. No public business link was supplied in this test, and neither
report retained company-background facts. Evidence without client identity or
amounts is in
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-source-confirmed-owner-statements-r1.json`;
private source/report files remain in the owner-only temporary evidence
directory.

Two setup attempts were correctly held before report generation: the older
spec lacked per-file unit confirmations, then lacked an explicit no-public-link
choice. The successful run used only exact-file prior confirmations and an
explicit test input that no public link was supplied. OpenAI and SMTP were
disabled. This verifies the specified source set and five tie-outs only; it
does not establish accuracy on other businesses or replace independent
owner/adviser review.

## Re-run scanned statement-to-report paths against the current workspace — 29 November 2026

The current verifier again processed two fictional annual accounts PDFs and an
image-only cash-flow PDF through the application's upload, extraction, source
review, reconciliation, scenario, valuation and credit routes. All **84/84**
expected statement-period rows matched; six conflicts were resolved; the FX
cash effects of NZ$1,250, NZ$1,000 and NZ$4,000 reconciled; and cash-conversion
ratios of 1.7094x, 1.3228x and 1.3625x were carried through period-aligned
credit reporting. Historical statements matched the valuation and credit
tables. The base and downside three-year scenarios both balanced. Valuation
(37 pages) and credit (23 pages) passed their content/HTML/PDF audits and
compiled snapshot `nz-market-intelligence-2026-q4-2026-11-29`. Review and
payment gates plus the synthetic watermark passed. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-fx-scanned-upload-to-report-r3.json`.

The generated scan had OCR confidence 0.70. These fixtures are fictional and
do not establish accuracy on real or unseen layouts or replace independent
owner/adviser acceptance. The full backend suite passed in the same workspace
(1,126 passed, 1 skipped); live provider, payment, email and deployment were
not used.

## Trace FX from statement-PDF upload into reports — 29 November 2026

Two generated fictional annual-statement PDFs now carry a separately reported
effect of exchange-rate changes on cash for FY2024–FY2026. The real application
upload and deterministic extraction path retained the line; financial review
used it only in the period-aligned cash-movement check; and the compiled credit
paper showed the amounts in its own FX column. All **84/84** expected
statement-period rows matched. FX effects of NZ$1,250, NZ$1,000 and NZ$4,000
reconciled for FY2024, FY2025 and FY2026. The valuation (37 pages) and credit
paper (23 pages) passed their artifact audits. Page 9 of the credit PDF was
visually reviewed after the cash-movement and cash-conversion/check tables were
split for readability. Base and downside projected balance sheets both tied.

The focused extraction/reconciliation/report suite passed (**199 tests**), as
did the full backend suite (**1,120 passed, 1 skipped**). The production
frontend build and private-contact artifact audit passed. The first replay
attempt exposed overlap in the generated test PDF's long source label, not a
product extraction defect; the fixture now fits long labels before amounts and
a parser regression guards that layout. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-fx-upload-to-report-r2.json`.

This tests text-layer synthetic PDFs, not scanned originals, unseen layouts or
independent adviser acceptance. No customer data, payment, external message or
deployment was involved.

## Preserve a separate FX effect in historical cash-flow reporting — 29 November 2026

Added `effect_of_exchange_rate_changes` to structured and rule-based extraction,
the source-line review categories, period/currency-aware cash-flow
reconciliation and the credit-paper historical cash-flow table. The optional
FX column is shown only when a source line is present. A regression confirms
that an FX line from a different period or currency is not added to the cash
movement check. A synthetic report-rendering regression shows the added column
in the credit-paper PDF. Focused tests passed and the complete backend suite
passed (**1,116 passed, 1 skipped**); frontend lint, typecheck and production
build also passed. The financial-review API suite passed (**111 passed**) with
the new source-row path. Verification details:
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-cash-flow-fx-effect-r1.json`.

This is component-level synthetic coverage rather than a full upload-to-report
replay with an FX-effect source statement. Owner/adviser acceptance remains
open.

## Demonstrate cash-flow and balance-sheet modeling without uploads — 29 November 2026

Added a public sample-guide walkthrough backed by the same deterministic
scenario engine used in the owner workflow. The fixed fictional FY2026 inputs
produce three-year cash-flow and selected balance-sheet schedules for the base
case and a predefined downside. All projected balance sheets balance; the
year-one base and downside closing cash is NZ$171,204 / NZ$148,636, with
coverage of 3.94x / 3.04x. Model periods, fixed assumptions and limitations are
shown. The public endpoint does not require sign-in, accept visitor-supplied
financial values or persist data. Backend and production-browser regressions
passed. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-public-sample-model-r1.json`.

This is a safe demonstration of the model, not an assessment of a visitor's
business or a substitute for source-statement review.

## Reverify statement-to-report and scenario compilation — 29 November 2026

A fresh fictional upload passed through the actual application routes. All
**81/81** expected statement-period rows matched; six overlaps were resolved;
balance-sheet and cash-flow checks passed; and the cash-generated intermediate
subtotal remained excluded from reported operating cash flow. Valuation (37
pages) and credit (23 pages) passed their artifact audits and carried the
current New Zealand market snapshot. Base and downside year-one balance sheets
both reconciled to zero, with closing cash of NZ$171,204 and NZ$148,636.
Report access remained blocked before release and without payment. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-current-workspace-regression-r1.json`.

Backend tests passed (**1,110 passed, 1 skipped**), frontend lint/typecheck
passed, and the standalone production browser suite passed (**87 passed, 4
configuration-gated skips**). All inputs were fictional. This does not verify
unseen statement layouts or replace independent owner/adviser acceptance.

## Verify downside sensitivity from uploaded statements — 29 November 2026

Extended `scripts/verify_pilot.py` so the fictional annual statements flow from
upload and extraction into both the current case and an explicitly stressed
cash-flow and selected balance-sheet scenario. All **81 expected statement
rows** matched; six source overlaps were resolved; and balance-sheet and cash-
flow reconciliations passed. Both scenarios used the extracted 31 March 2026
source cutoff and produced 31 March 2027–2029 labels. In Year 1, base closing
cash was NZ$171,204 and coverage 3.94x; reducing growth by 5 points and EBITDA
margin by 2 points while increasing interest by 2 points produced NZ$148,636
closing cash and 3.04x coverage. Both selected balance sheets reconciled to
zero: assets of NZ$807,564 in the base case and NZ$771,836 under stress. Debt
remained NZ$120,000 in both cases under the same repayment assumption.

Valuation (37 pages) passed content, HTML and PDF audits; credit (22 pages)
passed HTML and PDF audits. Pre-review download, unpaid release and the
synthetic watermark controls passed. Focused tests passed (**157 passed**) and
the full backend suite passed (**1,101 passed, 1 skipped**), with the existing
Starlette/httpx `TestClient` deprecation warning. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-downside-source-to-scenario-r1.json`.

This is synthetic fixture verification; the stress is an illustrative input,
not a lender recommendation or report conclusion. It does not establish
accuracy on unseen statements or replace independent owner/adviser acceptance.

## Compare cash, debt and coverage under an entered downside — 29 November 2026

The three-year scenario accepts optional owner-entered percentage-point
changes to revenue growth, EBITDA margin and interest rates. It reruns the
same calculation engine from the same starting statements, leaving other
assumptions fixed. The output compares closing cash, debt, net debt, cash
available for debt service and indicative coverage for each forecast year,
shows downside funding alerts and reports whether the selected balance-sheet
roll-forward remains available. It rejects changes outside model bounds and
does not feed the valuation or credit report.

For the synthetic owner journey, base Year 1 closing cash was NZ$180,280 and
modelled coverage was 2.37x. A user-entered 5-point growth reduction, 2-point
margin reduction and 2-point rate increase produced NZ$159,656 closing cash,
NZ$270,000 closing debt and 1.93x coverage. The comparison inputs and output
survived application reload. Focused backend checks passed (**142 passed**);
the scenario browser journey passed (**1 passed**); frontend TypeScript, ESLint
and the isolated production build/contact audit passed. Full backend results
were **1,101 passed, 1 skipped**, with the existing Starlette/httpx TestClient
deprecation warning. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-downside-sensitivity-r1.json`.

This verifies the calculation and persistence on a controlled fixture. The
stress amounts are illustrative owner inputs; they are not market or lender
recommendations. Independent owner/adviser acceptance remains open.

## Trace forecast year labels from extracted source periods — 28 November 2026

The fictional source-to-report replay now checks forecast dates from the actual
extracted annual statements. The 31 March 2026 P&L and matching balance sheet
produced 31 March 2027–2029 labels in both scenario schedules. The upload and
extraction routes matched **81/81 expected statement-period rows**, resolved
six overlaps, and reconciled balance-sheet and cash-flow checks. Year-one
projected assets equalled liabilities and equity at NZ$807,564. Valuation
(37 pages) and credit (22 pages) passed artifact audits; release controls and
the preview watermark also passed. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-forecast-periods-source-to-scenario-r1.json`.

All statement inputs were fictional and report generation used evidence mode.
No payment or external message was used. This does not establish accuracy on
unseen statement layouts or independent professional acceptance.

## Reverify tax-sign fidelity through statement-to-report paths — 28 November 2026

The first current-code replay exposed a stale synthetic expectation: its
explicit `Income tax expense` amounts were normalized negative, although the
statement prints positive amounts and the updated extraction path preserves
source signs. The verifier now checks the positive source values in financial
review and the negative deduction in the valuation P&L table separately. A new
fixture test confirms the generated PDF caption and amount.

The replay then matched all **81 expected statement-period rows** across
FY2024–FY2026, resolved six source conflicts, and passed the statement,
valuation, credit and scenario checks. Valuation (37 pages) passed content,
HTML and PDF audits; credit (22 pages) passed HTML and PDF audits. The year-one
scenario balance sheet tied at NZ$807,564, and the credit paper used NZ$155,000
FY2026 net operating cash flow rather than the pre-tax subtotal. Release gates
and the sample watermark passed. Backend tests passed (**1,095 passed, 1
skipped**). No provider, payment, or external message was used.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-11-28-tax-direction-source-to-report-r1.json`.
The run used entirely fictional records; it does not establish accuracy on
unseen statement layouts, live-provider quality, or independent professional
acceptance.

## Fresh synthetic source-to-report and scenario replay — 28 November 2026

The current application processed two fictional annual PDFs through upload,
extraction, source review, reconciliation, valuation, bank credit and the
interactive cash-flow/balance-sheet scenario. All **81 expected
statement-period rows** matched across FY2024–FY2026; six conflicts were
resolved and statement checks reconciled. The 37-page valuation passed content,
HTML and PDF audits, and the 22-page credit paper passed HTML and PDF audits.
The credit history used reported NZ$155,000 FY2026 net operating cash flow,
not the NZ$180,000 pre-tax subtotal. Year-one projected assets and liabilities
plus equity both equalled NZ$807,564, with a zero balance check.

Pre-release download and unpaid release were blocked, and the released
synthetic preview carried its watermark. No AI provider, real client data,
payment or external message was used. Evidence:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-28-fresh-synthetic-accounts-to-report-r2.json`](pilot/VERIFICATION-RESULTS-2026-11-28-fresh-synthetic-accounts-to-report-r2.json).
This verifies the current deterministic fixture path, not unseen layouts,
provider-backed report quality or professional approval.

## Re-run source-confirmed annual statements and accessibility checks — 28 November 2026

The current source-based verifier processed three signed annual statements
through upload, extraction, source review, classification, reconciliation and
both report routes. It extracted 30 rows per statement, retained NZD as
source-identified and whole-dollar scale as a per-file confirmed input, and
reused 18 confirmed classifications. Valuation (37 pages) and credit (23
pages) browser/PDF expectations passed. The freshly generated HTML reports
both passed axe at desktop and 390px with **zero violations**. No AI provider,
payment or email was used. Owner-only evidence is at
`/private/tmp/accountiq-wayne-market-readiness-20261128-a11y-r1/` (directory
`0700`; report files `0600`).

This revalidates the supplied statements and current compiler, not unseen
layouts or independent professional acceptance.

## Re-run synthetic statement-to-report verification after accessibility changes — 28 November 2026

The current application processed two fresh fictional annual statement PDFs
through upload, extraction, source review, reconciliation, valuation, credit
and the editable cash-flow/balance-sheet scenario. All **78 of 78** expected
statement-period rows matched and six conflicts were resolved. The valuation
report passed content, HTML and PDF audits at **37 pages**; the credit paper
passed HTML and PDF audits at **22 pages**. All statement checks reconciled;
the first projected balance sheet tied at NZ$807,564 with a zero balance
check. Review/release controls and the synthetic watermark passed. Payment,
SMTP and live AI calls were disabled; no message was sent. Private evidence is
at `/private/tmp/accountiq-pilot-verification-20261128-report-a11y-r1/`.

This verifies the fictional fixture and current report routes after renderer
changes. It does not test unseen layouts or constitute professional approval.

## Fresh synthetic end-to-end replay and PDF visual review — 27 November 2026

A fresh `scripts/verify_pilot.py` run used two fictional annual PDFs through the
real upload, extraction, reconciliation, valuation, bank credit, scenario,
release and download routes. It matched **78 of 78** expected unique
statement/period/key rows within one cent, resolved six conflicts and
reconciled all statement, balance-sheet and cash-flow checks. The 37-page
valuation passed content, HTML and PDF audits; the 22-page bank credit paper
passed HTML and PDF audits.

The modelled first-year balance sheet tied exactly: NZ$807,564 assets,
NZ$267,000 liabilities and NZ$540,564 equity. Closing cash was NZ$171,204 and
cash available for modelled debt service coverage was 3.9373x. The release gate
blocked unpaid and pre-review access and verified the synthetic watermark.
Eight representative pages across both PDFs were visually checked; tables,
page breaks, headings, footers and disclaimers showed no clipping or overlap.

Evidence is in
`/private/tmp/accountiq-pilot-verification-20261127-owner-market-readiness/`.
The directory is owner-only, payment and SMTP were disabled, and no AI provider
or external message was used. This verifies the fictional fixture, not unseen
statement layouts or independent professional acceptance.

## Keep generated credit-paper schedules deterministic — 27 November 2026

The report compiler previously relied on the text model to copy most
Python-computed credit tables verbatim but did not validate that every table
matched the calculations. It now recompiles each financial and facility table
from the deterministic schedule after narrative generation and checks the
final values before saving. Tests tamper with all mapped tables and verify the
tampered output is rejected and restored.

Focused report, reconciliation and viewer suites passed (**195 passed**); the
full backend suite passed (**1,044 passed, 1 skipped**). A fresh fictional
account replay generated both report types through the application, matched
78/78 extracted source rows, resolved six overlaps, and passed the 37-page
valuation and 22-page credit HTML/PDF audits. Evidence is in
`/private/tmp/accountiq-pilot-verification-20261127-r4/`. No client data,
provider, payment or external message was used.

## Reconcile the synthetic scenario fixture to gross working-capital balances — 27 November 2026

After the scenario began requiring gross working-capital components, the
end-to-end verifier still sent only the net amount. Its selected-balance-sheet
assertion was therefore testing a stale input contract. The fixture now derives
opening operating current assets excluding cash from trade debtors, inventory
and other current assets, and opening operating current liabilities from trade
creditors and other operating current liabilities. In the FY2026 fixture,
those are NZ$260,000 and NZ$140,000, respectively; their NZ$120,000 difference
matches the opening net working-capital amount. Separate forecast ratios are
derived from the same annual revenue.

The fresh replay completed both real application report routes with the two
fictional PDFs. All **78 of 78** source period/key rows matched, six overlaps
were resolved, statement checks reconciled and the valuation (37 pages) and
credit paper (22 pages) passed their artifact audits. The interactive scenario
now projects NZ$273,000 operating current assets, NZ$147,000 operating current
liabilities, NZ$267,000 total liabilities and NZ$807,564 total assets equal to
liabilities plus equity; the balance check is zero. Review/download controls
and the synthetic watermark passed. No real client data, live provider,
payment, external message or delivery was used.

Owner-only evidence is at
`/private/tmp/accountiq-pilot-verify-11MYku/run/`. This validates the revised
calculation and application paths on the synthetic fixture; it does not
validate unseen statement formats or establish professional approval.

## Protect real-account replay artifacts and revalidate annual statements — 27 November 2026

Review of the real-account verifier found it created extracted rows, intake,
report content and PDFs using ambient file permissions. It now applies a
restrictive umask for the entire run and creates its evidence directory with
mode `0700`. A regression confirms that the directory and files remain owner-
only (`0700` / `0600`) even when the caller starts with a permissive umask.
The focused verifier suite passed (**7 passed**).

A fresh upload-to-report run read three signed annual statement PDFs for
financial years ended 31 March 2023, 2024 and 2025. The statement notes
explicitly identify NZD and nearest-dollar presentation (2023 p.16, 2024 p.16,
2025 p.17). The first replay correctly withheld calculations pending unit
confirmation; the confirmed replay recorded those exact filename-scoped
source-page checks, extracted **158 financial-review rows**, found no
unresolved row conflicts, and reused **18** reviewed classifications. The
valuation report and credit paper each completed, passed the retained HTML
audit, and contained the expected source-tied phrases in their delivered PDFs.
Both PDFs were visually reviewed at the valuation bridge and credit ratio / debt
pages. The credit output keeps incomplete debt as a lower bound and does not
claim additional borrowing headroom. No client statement text was sent to an AI
provider; SMTP was disabled and no message was sent.

Owner-only evidence is in
`/private/tmp/accountiq-current-wayne-20261127-confirmed/`; the copied
confirmation spec is also owner-only. The replay output is a local evidence-mode
test, not a valuation opinion, lender decision or independent user study.

## Forecast schedule currency-format regression — 27 November 2026

Visual PDF inspection found raw decimal values in the mid-case cash-flow
schedule. `build_forecast_cash_flow_schedule` now uses the same whole-dollar
format as the rest of the valuation report. The regenerated page 29 shows
separated dollar amounts across revenue, EBITDA, tax, capex, working capital,
FCFF and discounted FCFF. The full backend suite passed (**1,030 passed, 1
skipped**); the four focused valuation, report validation, rendering and PDF
delivery suites passed (**202 passed**).

A fresh end-to-end synthetic replay at
`/private/tmp/accountiq-pilot-verification-20261127-finalformat/` re-extracted
78 unique source rows across FY2024–FY2026, passed statement and balance-sheet
checks, modelled cash flow and release controls, and generated valuation and
credit PDFs that passed artifact audits. No actual client files, provider,
payment or outbound email were used.

## Fresh exact synthetic statement-to-report replay — 27 November 2026

The current application was exercised through the real upload, extraction,
reconciliation, report generation, review/release and download routes using two
new fictional annual PDFs. The saved financial review contained **78 rows and
78 unique statement/period/key combinations** across P&L, balance sheet and
cash flow for FY2024–FY2026. Every combination matched the fixture exactly;
each monetary value matched within one cent. There were no duplicate, missing
or unexpected row keys, and both balance-sheet identities and component checks
passed.

The three-year interactive scenario also passed: year-one assets equalled
liabilities and equity exactly (zero balance check), with closing cash of
NZ$171,204 and cash available for modelled debt service coverage of 3.9373x.
The 37-page valuation and 22-page bank credit paper passed content, HTML and PDF
audits. Regular download before review, unpaid release and customer download
before release were blocked; the released synthetic preview watermark was
verified.

No provider, payment or external message was used. SMTP was unconfigured, so
the verifier's synthetic report-ready email attempt was suppressed. The
owner-only evidence directory is
`/private/tmp/accountiq-pilot-verification-20261127-finalcheck-private/` (mode
`0700`); generated operator credentials are mode `0600`. All inputs and outputs
are fictional. This confirms deterministic source-to-report behavior on these
fixtures, not extraction accuracy on unseen client formats or professional
approval.

## Fresh synthetic source-to-report replay and exact-row audit — 2026-11-27

The current application was exercised again using two newly generated,
entirely fictional annual statement PDFs and the real upload, extraction,
reconciliation, report-generation, release and download routes. The replay
extracted 78 unique period/key rows across P&L, balance sheet and cash flow;
every key matched the source fixture exactly, with no unexpected or missing
keys. Expected monetary values, balance-sheet identities, cash-flow checks,
historical metrics and the three-year scenario were also checked against the
synthetic statements and assumptions.

Both outputs were generated in evidence mode: the 37-page valuation report
passed content, HTML and PDF audits; the 22-page credit paper passed HTML and
PDF audits. The pilot release gate blocked unpaid release and customer
downloads before release; the synthetic release was watermarked and explicitly
recorded as a test. SMTP and live providers were disabled. No client files,
payments, or external messages were used.

The verifier now rejects unexpected or duplicate extracted period/key rows in
addition to checking for missing expected source rows. Its output directory is
created with owner-only permissions because it stores generated operator test
credentials. The replay evidence is under
`/private/tmp/accountiq-pilot-verification-20261127005443-private/`; its directory
mode was verified as `0700` and generated operator credentials as `0600`. This
supports synthetic path correctness, not OCR accuracy on unseen statements,
provider-backed quality, professional approval, or first-time-user suitability.

## Continuation-page period correction and current-code credit replay — 2026-11-27

The latest real annual-statement replay found two period-label defects in the
deterministic reader. A balance-sheet continuation page printed compact column
dates (`31MAR2025`, `31MAR2024`) that were previously reduced to year-only
labels. A P&L continuation page repeated the annual columns without repeating
the “For the year ended” heading. The parser now maps explicit compact dates to
exact balance-sheet dates and carries explicit annual P&L context only across
an immediately adjacent page with the same ordered period columns. It does not
infer a date from a year-only column. PDF-level and parser-level regressions
cover both cases.

The isolated no-provider run at
`/private/tmp/accountiq-towing-period-label-20261127-r1/output-r2/` passed. It
extracted 68 financial rows from the 20-page annual source, reused five reviewed
classifications, confirmed NZD and whole-dollar units, and passed three
balance-sheet tie-outs. The P&L bridge is now source-period matched through the
continuation page. It generated a 21-page bank credit paper; the HTML audit had
zero issues and PDF delivery returned 76,924 bytes.

The replay correctly keeps gross and net debt ratios unavailable: the uploaded
accounts identify non-current borrowing, but do not establish a complete
interest-bearing debt total/current maturity schedule.
No cash-flow statement was supplied, so historical operating cash flow and
cash conversion remain unavailable. The report now labels the calculated
figure as a gross screening debt ceiling before existing obligations, states
that it is not additional borrowing capacity or approval, and keeps additional
headroom separate. A fresh current-code replay passed explicit JSON, HTML and
PDF wording checks. This was a credit-only replay;
no valuation was generated using an unconfirmed debt balance. It used no public
website facts, AI provider, SMTP or external delivery.

The full backend suite passed (**1023 passed, 1 skipped**). The private-pilot
marketing browser suite passed (**7 passed, 1 skipped**) with the user-supplied
test enquiry email rendered as a `mailto:` link; no mail client was opened and
no email was sent. No deployment occurred.

## Current-code signed annual credit revalidation — 2026-11-27

A fresh isolated no-provider replay of the signed Towing And Recovery Limited
annual statements completed on the current code. The 20-page source produced 32
financial rows for FY2025 and FY2024; the source review identified NZD and
whole-dollar units, reused five reviewed classifications, and passed three
explicit balance-sheet tie-outs (FY2025 long-term debt and FY2025/FY2024 total
assets). The 22-page bank credit paper passed its HTML audit with zero issues,
and PDF delivery returned 77,521 bytes.

This was a credit-only replay. No public website facts were retrieved, SMTP was
disabled, and no external message or delivery occurred. The valuation route was
not exercised; the earlier annual-only replay still requires a complete,
confirmed interest-bearing debt balance before an equity bridge can be
calculated. The separate 31 March 2026 YTD profit-and-loss file remains blocked
until its currency scale is confirmed from that exact source. Evidence is in
`/private/tmp/accountiq-towing-annual-only-20261127-r2/`.

Focused owner-browser regressions passed (**2 passed**) for the missing-input
handoff: the valuation journey asks the owner to confirm debt and cash before
calculating equity value, and the financial review states that historical cash
generation cannot be modelled without an extracted cash-flow statement or
supported cash budget. These interface checks used synthetic fixtures; they do
not change the real-account replay result or resolve its missing inputs.
Separate credit-paper regressions passed (**2 passed**) for the same gap: the
historical cash-flow table is explicitly unavailable, and the repayment source
stays unconfirmed pending a supported cash budget.

## Annual PDF declaration and YTD scale gate — 2026-11-15

The original Towing source replay showed that the signed annual statements
declare New Zealand dollars and nearest-dollar rounding, but the PDF text layer
concatenates words. The deterministic detector now identifies that statement
as NZD / whole dollars. The separate scanned YTD profit-and-loss page has no
currency or scale declaration in its OCR text or rendered source page, so its
values remain gated pending a confirmation for that exact file. The
source-to-report verifier now records such confirmations only when explicitly
provided by filename and allowed by the extraction-review route; it refuses
overrides of source-identified values. The replay stops with the YTD scale
warning before tying out rows or compiling reports, which is the correct
behavior until the statement's units are confirmed. Evidence is in
`/private/tmp/accountiq-towing-ocr-market-20261115-r2/`. Focused tests passed
(**37 passed**), the full backend suite passed (**999 passed, 1 skipped**), and
the fictional end-to-end pilot replay passed.

A follow-up replay of the signed annual source alone completed the real-route
bank credit report: three financial-review tie-outs passed, five reviewed
classifications were reused, the delivered PDF had 22 pages and the HTML audit
had zero issues. The valuation route correctly requested a complete confirmed
debt balance before it would calculate equity value. This replay used no website
facts and is retained at
`/private/tmp/accountiq-towing-annual-only-20261115-r3/`.

## Do not call a break-even cash budget a surplus — 2026-11-15

A credit-paper replay with cash available for debt service exactly matching all
listed repayments produced a $0 cash surplus, but the recommendation called
that result “a surplus after the listed repayments.” The report now classifies
the result at the table's whole-dollar precision: a negative shortfall, no
cash cushion at zero, or a positive surplus. A no-cushion result replaces any
positive recommendation text and asks the reviewer to verify amounts and
timing.

The direct calculation/report-content regression passed in the adaptive-intake
suite (**27 passed**). The real owner credit-intake journey passed against the
standalone production build (**1 passed**) with the break-even case and
confirmed the report wording. The full backend suite passed (**985 passed, 1
skipped**). These are synthetic management answers, not lender evidence.

## Signed negative balance-sheet liabilities — 2026-11-15

A statement replay found that the balance-sheet identity check treated negative
liability balances as positive obligations without first normalizing their
credit-balance sign. A balanced statement with assets 120, liabilities -60 and
equity 60 was shown as unbalanced by 120, although current-liability component
reconciliation and the downstream debt/working-capital calculations already
used liability magnitudes.

The identity check now compares assets with the reported magnitude of total
liabilities and signed equity. It preserves every extracted source value and
adds an explicit presentation note in financial review when total liabilities
are negative. A wrong negative-liability magnitude still fails the identity
check. Regression coverage spans raw reconciliation, the financial-review API
and the owner browser table.

Verification: full backend suite **984 passed, 1 skipped**; focused
reconciliation and wizard API suites **141 passed**; frontend lint and
typecheck passed; full standalone production browser suite **63 passed, 1
skipped**, including mobile cases; production build completed. The test data is
synthetic. An existing Starlette/httpx deprecation warning remains.

## Turners statement-to-credit replay with maturity notes — 2026-11-15

The official Turners Automotive Group FY2026 annual report was uploaded through
the real application route and processed in no-provider evidence mode. The
100-page PDF completed extraction, financial review, credit-paper generation,
HTML rendering, and PDF delivery. The new Note 8.2 maturity split passed source
tie-outs for both periods: FY2026 current/non-current borrowings were NZD
$79.692m / $506.630m and FY2025 amounts were $16.343m / $429.716m. The separate
lease liabilities remained maturity-unspecified at $20.065m / $22.120m. Gross
debt therefore remains $606.387m / $468.179m, and the FY2026 balance-sheet / P&L
period alignment is reported as compatible.

The 20-page credit paper retained the debt caveat and audited historical cash
flow; the verification script checked its content, HTML and PDF text and
delivery. No AI provider or website facts were used. Evidence is retained under
`/private/tmp/turners-market-r11/`; the source is the public [Turners FY2026
Annual Report](https://www.turnersautogroup.co.nz/wp-content/uploads/2026/06/Turners-Annual-Report-2026_electronic.pdf).
This listed, diversified group is a parser/compilation fixture rather than an
SME borrower acceptance case. Full backend tests passed (**928 passed,
1 skipped**); owner/adviser browser tests passed (**55 passed, 1 skipped**) and
the closed-checkout journey passed separately (**1 passed**).

## Historical leverage and cash-conversion ratios in the credit paper — 2026-11-15

The Turners replay exposed a report-compilation gap: financial review derived
historical debt/EBITDA and operating-cash-flow/EBITDA indicators, but the credit
paper omitted them. A derived EBITDA row also arrived without currency metadata,
causing the shared model to withhold otherwise supportable ratios. The model now
infers that row's currency only from consistent, identified P&L currencies; the
credit-paper table reuses the period/currency-aware model and keeps mismatches
unavailable. Generated output is validated against the exact calculated table.

The 21-page evidence-mode credit paper now includes these source-period ratios:

| Indicator | FY2025 | FY2026 |
|---|---:|---:|
| Gross debt / EBITDA | 5.01x | 6.39x |
| Net debt / EBITDA | 4.78x | 6.18x |
| Operating cash flow / EBITDA | 0.36x | -0.79x |

The source periods are FY2025 and the year ended 31 March 2026, respectively.
The operating cash-flow ratio is labelled as a cash-conversion indicator, not
DSCR, free cash flow or cash available for debt service. The figures tie to the
financial-review model and were checked in report JSON, browser HTML and PDF.
The HTML audit passed with zero issues. The official source is the [Turners
FY2026 Annual Report](https://www.turnersautogroup.co.nz/wp-content/uploads/2026/06/Turners-Annual-Report-2026_electronic.pdf).
This listed diversified group remains a statement-reading and compilation
fixture, not an SME borrower acceptance case. Replay artifacts are retained
under `/private/tmp/turners-market-r13/`.

## Real-account period-label correction — 2026-11-14

A fresh evidence-mode replay of the original 2023–2025 signed statements
completed extraction, financial review, valuation and credit generation, HTML
and PDF delivery. It retained zero company-website facts because no public
sources were supplied. The versioned replay is in
`output/verification/20261114-wayne-period-label-fix-r3/`.

Continuation-page labels such as a year-only comparative had been combined
with the exact annual heading and appeared as “mixed source periods” in the
ratio table. The display path now parses the extractor's combined label and
collapses it only when the date-compatibility check passes. Different annual
end dates and annual/interim mixes remain warnings. Both valuation tables now
show the 31 March year ends for FY2023–FY2025. The FY2025 EBITDA bridge is
**NZD $407,518**; **$407,499** is absent. The balance sheet ties at **$1,383,690
assets = $1,101,599 liabilities + $282,091 equity**. Valuation and credit
reports are 37 and 20 pages; both HTML audits passed, and valuation PDF page 17
was visually checked. Focused checks passed (**164 passed**), and the full
backend suite passed (**913 passed, 1 skipped**).

The source pack contains no cash-flow statement periods, so historical cash
generation remains unavailable in the credit paper. The separate editable
three-year scenario now supports a selected balance-sheet roll-forward when
opening totals reconcile. It remains assumption-driven, holds other asset and
liability balances constant, does not feed either report, and is not a complete
set of prospective financial statements.

## Real-account extraction and credit follow-up — 2026-11-07

A fresh no-provider run used the original three signed annual statements for
Wayne Scott Panelbeaters & Spraypainters Limited. It completed extraction and
source review, generated valuation and credit reports through the application
routes, retrieved the browser HTML and PDFs, and re-uploaded the statements to
check reuse of reviewed classifications. Eighteen confirmed source
classifications were reused. The valuation was 36 pages and the credit paper
was 19 pages. Both rendered HTML audits passed with no issues. Machine evidence
is retained in
`output/verification/20261107-continuation-wayne-r6/`.

The FY2025 source review extracted values from the 2025 signed financial
statements, source document 3, pages 6-7 (period **FY2025**, unit **NZD**): PBT
**$288,028**, `Depreciation` **$119,481**, `Interest - IRD` finance cost **$19**,
and `Interest Received` **$10**. The valuation EBITDA bridge is now
**$407,518** (PBT + depreciation + finance cost - interest income). This
supersedes the **NZD $407,499** figure in the 2026-10-10 account run: the
former extractor did not recognize the $19 finance-cost line. This change is
source-specific and does not rewrite the older saved report.

The credit intake did not establish a source of repayment. The generated paper
now labels it **Not confirmed** and calls for a supported cash budget or
evidence of another source; it does not present operating cash flow as an
uploaded fact. The paper also states that facility DSCR is an EBITDA proxy,
not coverage of all borrower debt, and does not establish additional borrowing
headroom without reconciled existing debt. The three statements contain no
extracted cash-flow statement periods, so historical cash flow remains
unavailable. The run retained **zero website facts**, so it does not validate
website-background retrieval. Provider-backed output, lender acceptance and
independent first-time-user usability remain untested.

Verification: `tests/test_report_prompts.py` passed (**21 passed**), the full
backend suite passed (**808 passed, one skipped**), and the real-account
verifier completed with status `passed`, including the repeat-upload check.

## Latest original-account and beta-cohort revalidation — 2026-10-15

Fresh evidence-mode production-browser journeys used the original statements for
Towing And Recovery Limited. Demo, E2E and pilot modes were off; routes were not
mocked, the AI provider key was empty, and email delivery was disabled. The
browser uploaded the FY2025 signed statements (FY2024/FY2025 comparatives) and
the March 2026 P&L (FY2024-FY2026), confirmed five source classifications,
reconciled overlapping periods, generated both reports, reused the saved account
for the second report, and verified history, browser views and actual PDF
downloads. There were no browser page errors. The final evidence is in
`output/verification/20261015-browser-fulljourney/towing-beta-peer-research-final/`.

The generated 34-page valuation and 18-page credit paper passed their rendered
HTML and PDF quality audits with no issues. The valuation uses the supplied
Damodaran **total unlevered beta of 2.440310821**, not market beta or a listed-
company default: `totalbetaRest.xls`, regional Trucking, source date 2026-01-05,
`Industry Averages!F100`. The report lists the four matching `indname.xls`
members and links primary activity sources. Their descriptions reveal a mixed,
small cohort: Lindsay Australia, Mullen Group and TFI International are large
transport/logistics groups; Mobio's disclosed business is moving services, and
its You Move Me acquisition completed after the beta snapshot. This evidence
helps an adviser assess the fit; it does not prove regression membership or
weights, or that the cohort closely matches a towing operator. The report now
labels Trucking as a reviewer-selected broad proxy, separates it from the
General SME profile label, and filters each peer source to the valuation date.
Historical reports do not receive later-published peer evidence.

The valuation's normalized FY2026 EBITDA is **$886,245**. Midpoint adjusted DCF
enterprise value is **$1,668,955** and indicative equity value after the
**$1,514,775** net-debt bridge is **$154,180**. The report reverse-calculates
the DCF midpoint to **1.9x EBITDA** and displays the gap to its **4.25x** midpoint
multiple convention (**2.4x below**, or $2,097,587 of enterprise value). The
multiple range is explicitly an unsupported model convention in this run, not
transaction evidence; the gap is a review issue, not a reason to tune beta to a
desired multiple. The report also retains the supplied website's statements
with source URLs, while leaving private facts and operating assumptions for
client/adviser confirmation.

The companion credit paper tests a labelled **illustrative $500,000** facility.
It identifies at least **$1,582,742** of classified existing borrowings and
does not claim additional borrowing headroom; it is a screening draft, not a
confirmed facility request or committee-ready credit decision. The valuation
screen shows **19** unanswered information gaps, and the credit screen shows
**14**. The output is visible and reviewable but not ready for unsupervised
client delivery.

Cross-entity API verification in the same run generated valuation and credit
reports from original Wayne Scott and Barakat accounts, and the Barakat browser
journey separately verified the same two report types. Across the fresh runs,
both report types were produced for Wayne, Barakat and Towing; Barakat was
reproduced through both API and browser paths. Towing's first API valuation
attempt correctly stopped when only a generic “General SME” label was available;
the browser run proceeded only after an explicit reviewer selection. This is a
useful no-fallback boundary, and it also confirms that unseen activities still
need a documented review choice. The current peer-activity catalogue is curated
for reviewed members; automatic web research for every member in every industry
has not been implemented.

Verification after the beta disclosure and date-aware source changes: **279
focused backend tests passed**; final Towing valuation HTML/PDF audits and credit
HTML/PDF audits passed. The latest source and PDF pages for profile context,
beta cohort, and activity evidence were visually inspected. Frontend typecheck,
lint, production build and standalone preparation passed earlier on 2026-10-15.
This still does not test provider-backed AI output, production deployment,
independent first-time-user usability, professional sign-off or lender acceptance.

## Cross-entity verification — 2026-10-10

Fresh original-account runs in local evidence mode produced five reports across
three businesses: Towing And Recovery (credit), Wayne Scott Panelbeaters &
Spraypainters (valuation and credit), and Barakat Contractors (valuation and
credit). They used real uploaded statements with demo and E2E modes off. The Towing customer-browser
run used two original files, confirmed five source lines, generated and downloaded
the credit PDF, verified report history, and had no mocked routes or browser
errors. The API runs retained website source passages and provenance: five facts
for Towing and Barakat, and two per Wayne report. Repeat uploads reused 18 reviewed
Wayne classifications and six Barakat classifications. This reuses reviewed
account-to-category choices within customer context; it is not autonomous model
retraining, and unfamiliar statements can still require human review.

The Towing source review exposed a cascading conflict: selecting signed-account
interest figures changed derived EBITDA after the first conflict had been
resolved. The wizard now rechecks the review after each choice, keeps the user in
source review while new conflicts remain, and asks the user to resolve the newly
calculated difference. Its selected signed-account EBITDA is $1,282,609 for FY24,
$1,283,846 for FY25 and $886,245 for FY26. This replaces the earlier management
figures where a reconciled source bridge was selected. The regression suite and
browser path cover this second review round.

Wayne's valuation uses the supplied Damodaran regional total-unlevered-beta file:
Business & Consumer Services, `totalbetaRest.xls`, Industry Averages!F22, beta
2.882775. The report carries the listed industry constituents and source evidence,
uses an explicit all-equity operating return assumption when target financing is
unknown, and separately deducts net debt. Normalized EBITDA is $407,499; midpoint
enterprise value is $1,600,850 before the stated illiquidity adjustment and
$1,451,782 after it, or 3.93x and 3.56x normalized EBITDA. These are model outputs
with disclosed assumptions, not an independent market multiple opinion. The
report is 42 pages, compared with 29 pages in the Venture Build reference; the
extra source and assumption detail improves traceability but makes the report
longer to review.

Barakat's three-year credit report ties to the extracted statements and website
evidence. A separate valuation run now classifies its fencing installation
activity as Engineering/Construction and uses the supplied regional Damodaran
total unlevered beta of **3.785669** from `totalbetaRest.xls`, Industry
Averages!F38. Its companion `indname.xls` cohort contains 30 regional members;
the activity cross-check identifies SHAPE Australia and Bird Construction under
SIC 1540, while disclosing that these are broad construction proxies and the
cohort has no fencing specialist. The five retained company-website facts remain
source-linked and the adapted activity summary appears in the report.

The three original annual statements were extracted and reconciled, including
actual OCR for the scanned pages. FY26 normalized EBITDA is **$899,127**. The
midpoint DCF gives enterprise value of **$2,588,425** before, and **$2,353,642**
after, the explicit 9.07% illiquidity adjustment; the equity bridge deducts
$331,623 of net debt. The report also presents a **3.50x-5.00x** EV/EBITDA
cross-check, clearly labelled as a model convention because no independent
transaction multiples were retrieved. Its 43-page length is usable for traceable
review but too long to call a simple client-facing deliverable without further
editing. The saved report passed both the production browser-HTML and PDF quality
audits; the beta narrative and the full website activity context were visually
checked in the rendered PDF.

## Owner-remuneration and cached-website follow-up — 2026-10-10

A further report was generated through the actual application routes from the
three freshly ingested Barakat statements. The extractor now recognises
“Shareholder Employee Salaries” as the general owner_remuneration category.
The report shows $200,000 in FY23 and $360,000 in each of FY24–FY26 as source
detail already included in EBITDA. It does not assume a salary add-back. The
separately identified FY26 bridge now shows $6,609 of other income, owner pay of
($360,000), and EBITDA of $899,127; these rows tie without counting the owner
salary twice. The report's financial table was visually inspected.

The final valuation used totalbetaRest.xls Industry Averages!F38 and resolved
Engineering/Construction automatically from source-backed fencing activity. The
30-member cohort and the SHAPE Australia/Bird Construction cross-check remain
described as a broad proxy. No industry was supplied in the final intake.

The app could not fetch the website on the follow-up run. A new guarded cache
now reuses facts only from a completed report for the same user and company,
from the exact same website host, with source passages and retrieval timestamps
no more than 30 days old. It preserves the original timestamp and tells the
reader that the facts were reused. The final report retained all five
same-day-verified Barakat website facts and adapted them into the business
profile; fresh retrieval quality still needs checking across more sites and
environments.

The final report is 43 pages and passed browser-HTML and PDF artifact audits.
The mapped visual pack compares it with nine pages from the Venture Build
example. Full backend regression now passes **743 tests, 1 skipped**. Evidence
and output are under output/verification/20261010-readiness/barakat-valuation-owner-pay-r4/.

The 25-page Barakat credit draft still cannot determine additional borrowing
headroom without confirmed existing debt repayments and a cash budget.

The fresh credit outputs are 25 pages each; the Avon reference is 17 pages and
models a specific acquisition, funding structure and whole-facility debt service.
AccountIQ's current credit output is a useful source-linked screening draft, but
it has not reached the reference's transaction-specific credit analysis when
borrower debt, cash budget, security and proposed funding terms remain unknown.
The intake lets users mark facts unknown and keeps the resulting gaps visible;
that supports draft completion but does not make a report final or committee
ready. Report length and the amount of unknown information remain usability
points to validate with first-time users.

## Compact PDF renderer revalidation — 2026-10-15

The PDF renderer now lets short adjacent sections share a page while keeping room
for the next section heading. Re-rendering the saved, audited Barakat report content
reduced the valuation from 43 to **34 pages** and the credit paper from 25 to
**18 pages**. The text, calculations, sources and report sections came from the same
saved report JSON; this changed pagination, not the financial analysis. Both PDFs
passed their report-content audits with zero issues. The page-7 valuation conclusion,
the Damodaran beta evidence, the credit conditions and recommendation, and the report
end pages were visually inspected for clipping, overlap and heading placement.

The compact valuation is now five pages longer than the 29-page Venture Build example;
two pages document the private-company beta source and its regional constituents. The
credit paper is one page longer than the 17-page Avon example, while remaining a
screening draft where borrower terms are not confirmed. A refreshed nine-page
side-by-side valuation review is saved at
`output/html/barakat-venture-build-valuation-parity-review-compact-20261015.html`.
Machine evidence, hashes and audit results are in
`output/verification/20261015-compact-report-review/compact-render-review.json`.

The page-flow change is covered for valuation and credit PDFs. Focused rendering,
delivery and quality tests passed **198 tests**; the full backend suite after the
change passed **744 tests, 1 skipped**. Development and standalone-production browser
suites each passed **31 tests** before this renderer-only change. This improves report
length and confirms local rendering, but it does not establish first-time-user ease,
provider-backed AI quality, lender acceptance or market readiness.
No `OPENAI_API_KEY` was configured for this review, so provider-backed generation
was not run and these account statements were not sent to an AI provider.

The focused cascading-source browser case passed. The complete backend suite after
the latest owner-pay, website-evidence-cache and beta-report changes passed **743 tests, 1 skipped**;
frontend typecheck, lint and production build passed on the prior cross-entity
run. The final Barakat report was regenerated from saved real-account content
through the production HTML and PDF renderers; both artifact audits passed.
Machine-readable case evidence and local outputs are in
`output/verification/20261010-readiness/` and
`output/verification/20261010-real-towing-bridge-r2/api-network/`.

This establishes that the local evidence engine can ingest several distinct
multi-year account sets and produce reviewable first drafts with source and
website provenance. It does not establish provider-backed AI performance,
production deployment, payment/review operations, independent market usability,
or lender acceptance. New business activities still need reviewed beta mappings
or a clear industry-selection review; the app is not ready for unsupervised client
delivery.

## Current verification — 2026-09-13

The goal was explicitly recorded with the additional requirements for dynamic
classification learning and website-derived client background. The current
application passed a fresh original-file acceptance run in evidence mode, with
demo mode, E2E fixtures, provider calls and email disabled. All five supplied
source PDFs were uploaded and processed; Barakat's scanned pages used actual OCR.
The resulting four reports passed authenticated HTML/PDF delivery. Both valuations
have 37 pages and both credit papers have 23 pages.

Private outputs and machine-readable evidence:
`output/verification/20260913-accounts-goal/`. Each report retains content, research,
intake and selected source figures. The strengthened verifier now requires each
website fact to have a retrieved source passage, URL and timestamp and checks that
its adapted wording appears in the delivered PDF. Towing and Barakat each have
five retained background facts per report. The four background pages, covers and
representative financial, assumptions and source pages were visually inspected.
The material financial tables match the retained September 6 acceptance values.

Re-uploading the original statements reused five confirmed Towing classifications
and six Barakat source lines without re-entering the mappings. Separate regression
coverage uploads actual synthetic PDFs with previously unseen labels, changing
years from 2028 to 2031 and amounts from 140,000 to 225,000; it verifies allocation
of the new amounts after explicit confirmation. Learning is scoped to the user's
statement and accounting section. This is reviewed mapping reuse, not autonomous
model retraining or a guarantee that all unseen formats require no correction.

`scripts/verify_accounts_browser.mjs` exercised the production Next customer UI
against a separate real-ingestion backend: account registration, original Towing
PDF uploads, five classification confirmations, explicit comparative-source
choices, valuation intake, website input, generation and an actual PDF download.
A second upload reused all five mappings and completed the credit questionnaire,
website-backed report viewer and PDF download. No routes were mocked. Evidence:
`output/verification/20260913-accounts-browser/browser-verification.json`.

Fresh regression after the final pilot delivery fixes: **623 passed, 1 skipped**.
Frontend lint, typecheck and build passed; dev and standalone production Playwright
each passed **19 tests**. Frontend commands used identical source and lockfile in
a temporary dependency installation; the synced project dependency tree was not
used as evidence of a passing run. These deterministic browser regressions are
separate from the original-file browser acceptance above.

Website background appears in valuation Overview (page 8) and credit Borrower &
Sponsor Profile (page 7), with report-specific assessment considerations. Website
claims do not change financial calculations or establish contracted revenue,
ownership, security or a valuation premium. Missing or inaccessible website facts
remain explicitly unavailable. JavaScript-only or access-controlled sites and live
AI-provider generation remain outside the verified acceptance boundary.

The credit facility remains a labelled illustrative verification scenario. These
are completed local first-draft outputs, not professional client sign-off, lender
approval or proof of a deployed commercial service. The optional private pilot
adds a separate manual-review gate; see `docs/pilot/` for that workstream.

## Acceptance requirements and previous evidence

Completion requires evidence from original uploaded files, not sample financial
rows, seeded reports, mocked extraction, or `ACCOUNTIQ_E2E_MODE` / demo mode.

1. Register a regular user and upload the original files through `/wizard/upload`.
2. Wait for every selected file to finish actual extraction, including OCR.
3. Reconcile overlapping years. Tie material financial figures to source pages;
   explicitly resolve differences rather than silently choosing convenient values.
4. Complete the real intake. Label any verification-only lending scenario and
   unknown private facts explicitly; do not imply management confirmed them.
5. Generate both report types with the actual application engine and retain its
   mode, source documents, extracted rows, selected values and assumptions.
6. Retrieve readable browser and PDF outputs from the authenticated customer
   delivery routes. Inspect the rendered PDFs and verify source figures appear.
7. Verify the customer browser flow with real ingestion enabled and run relevant
   backend/frontend regression checks.

Inputs located on 2026-09-06: Barakat Contractors Limited financial statements
for 2024, 2025 and 2026; Towing And Recovery Limited signed 2025 financial
statements and the March 2026 P&L with 2024–2026 comparative columns.

The evidence engine is distinct from provider-backed AI generation. An output
from one engine does not establish that the other engine works. A successful
sample PDF, a passing unit suite, or a report marked `done` alone is insufficient.

Current status (2026-09-06): controlled local acceptance passed for the evidence
engine. No live test was requested from the user. Provider-backed AI generation,
commercial review/payment and production deployment are outside this result.

Verified artifacts are in the private, git-ignored directory
`output/verification/20260906-075354/`. `verification.json` retains original-file
hashes and all four completed reports; financial review JSON retains selected
source figures, conflicts and source choices. Both valuations have 36 pages;
both credit papers have 23. Rendered page contact sheets and detailed financial,
DCF and cover checks were inspected. The lending request in the credit examples
is an explicitly illustrative verification scenario; it is not a confirmed
client borrowing instruction.

Independent browser verification used the production Next build with real
FastAPI ingestion, authentication and generation, with demo/E2E mode disabled.
It covered original Towing uploads, source classification corrections, the
valuation questionnaire, HTML viewing and PDF download. A second upload by the
same user reused all five confirmed classifications and completed the credit
questionnaire and PDF download. Screenshots, browser-result JSON and actual
downloaded files are retained alongside the API acceptance artifacts.

Dynamic learning is confirmed mapping reuse, scoped to user, financial statement
and accounting section. A regression uploads actual generated test PDF bytes
with a previously unknown label in 2028, confirms its revenue classification,
then uploads different 2031 figures and verifies automatic allocation from the
new source amounts. These are explicitly synthetic regression inputs, separate
from the original-account acceptance cases. Unrelated provider extraction is
preserved on correction; ambiguous aggregate provenance requires reconciliation.

Key fixes include compact date/label handling, OCR watermark removal, separating
interest income from finance costs, deriving EBITDA consistently, retaining
source lines, handling account totals separately from components, and removing
sample-specific years and amounts from report quality gates. Public research
has a total time limit and reports unavailable sources without inventing facts.
Valuation intake validates the required research link before generation.
Reports are marked done and notified only after both delivery formats validate.

Regression: 598 backend tests passed, 1 skipped. Frontend type checking, lint
and production build passed using a matching temporary dependency installation
because synced workspace dependencies stalled on reads. Code fingerprints are
retained in `verified-code-sha256.json`.

Additional requirement confirmed by the user: these examples are regression
cases, not supported-format boundaries. The application must accept unfamiliar
financial statements, allocate financial lines appropriately, and reuse
confirmed mappings on later uploads. Unverified model/parser guesses must not
become trusted training examples. Preserve statement, period, source label,
and review provenance, and isolate customer-specific corrections.

The standalone production Playwright regression suite passed all 17 tests.
It uses deterministic E2E fixtures for regression coverage and is separate
from the two real-upload browser acceptance runs described above.

## Client website background — 2026-09-06

The website supplied in the intake now feeds a client-specific background into
the valuation Overview and credit Borrower & Sponsor Profile. The reader uses
main-page paragraphs, prioritises About and Services pages, excludes navigation,
testimonials and promotional claims, and adapts supported statements to report
voice. Each statement retains its original passage, source URL and retrieval
timestamp. The report separates published company claims from assessment
considerations; website descriptions do not change the financial calculations.
The collector also preserves redirect paths, fixing repeated redirects on
ordinary trailing-slash company pages.

Fresh authenticated uploads of all five original PDFs produced four completed
reports with live public website retrieval, in evidence mode with demo/E2E mode
disabled. Final wording and formatting were then regenerated by the real job
and delivery functions from those same ingested documents and stored intake.
Every financial table was checked unchanged. No website content or financial
rows were mocked for this acceptance run.

Final artifacts: `output/verification/20260906-website-background/`.
The valuations have 37 pages, with client background on page 8; the credit papers
have 23 pages, with borrower background on page 7. All four background pages
were rendered and visually inspected. `website-background-verification.json`
retains report content checks, source document IDs and financial-table comparison;
per-report research JSON retains source passages and provenance. The original
upload proof remains in `verification.json`; code fingerprints are retained too.
Credit facility inputs remain explicitly illustrative verification scenarios.

Towing's reports use its published family ownership, service fleet, 24/7 Auckland
coverage and dealership packages. Barakat's reports use its published fencing
activities, Auckland/Waikato/Bay of Plenty footprint, experience and workshop.
The extraction code contains no client-specific branches. An unrelated synthetic
food-manufacturing website also verifies varying activities, facilities and
history, alongside rejection of failed, third-party, promotional and conditional
claims. Regression: 605 backend tests passed, 1 skipped; the 12 focused background
and retrieval tests were rerun after final wording/formatting changes and passed.

This verifies readable public HTML/text websites in local evidence mode. Pages
requiring JavaScript, authentication or bot access can remain unavailable and
are reported as such. It does not establish live AI-provider or deployment
readiness; the existing provider research path was not changed in this slice.
Synced dependency reads initially stalled in the workspace virtual environment;
after those files became readable, the same live collector was successfully
verified in the application's own `venv` as well. No dependency versions changed.

## Financial source coherence and debt-bridge guard — 2026-10-15

Fresh evidence-mode replays of the original Wayne Scott Panelbeaters and Barakat
Contractors multi-year accounts generated both report types for each entity; the
separate Towing tax-bridge run also generated valuation and credit PDFs. Demo and
E2E modes were disabled. Repeated uploads reused 18 Wayne and six Barakat
reviewed account mappings without carrying old financial amounts into new files.

The stricter source review exposed a real Barakat FY2025 overlap: the FY2025
accounts report COGS of $4,732,818, while the 2026 comparative reports
$4,720,680. A 0.5% duplicate-row tolerance had treated the difference as agreed,
which left COGS from one file beside gross profit from another and broke the
reported bridge by $12,138. The source-row tolerance is now 0.1% (derived EBITDA
still has its separate 0.5% rounding tolerance). Financial review raised a COGS
conflict and the acceptance scenario selected the 2026 comparative, matching its
gross profit, PBT and net profit figures. The selected FY2025 P&L now reconciles:
$6,513,433 revenue less $4,720,680 COGS equals $1,792,753 gross profit; $964,330
PBT less $257,391 aggregate taxation adjustments equals $706,939 NPAT.

An independent check of all supported gross-profit and aggregate-tax/NPAT bridges
across Towing, Wayne and Barakat found differences no greater than $1; all three
financial reviews were ready, had no unresolved source conflicts, and reported no
balance-sheet equation issues. The current replay's detailed result is
`output/verification/20261015-strict-source-coherence-cash-confirmation/financial-bridge-audit.json`.
Fresh report PDFs are in
`output/verification/20261015-strict-source-coherence-cash-confirmation/`;
Towing's separate tax-bridge output is in `output/verification/20261015-towing-tax-bridge/`.

The valuation flow now asks users to confirm debt or cash when the latest balance
sheet lacks either classified line. Users enter the amount or explicitly enter $0
before the equity bridge can be generated; the API enforces the same rule. Tests
confirm that an older year's debt or cash does not satisfy the latest-period
check. The browser journey verifies both prompts, blank-answer blocks and the
explicit-zero paths. Barakat's valuation output also confirms the supplied
Damodaran total unlevered beta of 3.785669393 from `totalbetaRest.xls` cell
`Industry Averages!F38`; the market unlevered beta of 0.751520449 is explicitly
shown as not selected, alongside the `indname.xls` constituents.

Verification: 755 backend tests passed, one skipped; frontend typecheck and lint
passed; the targeted valuation bridge browser journey passed. The strict two-entity
run produced 34-page valuation and 18-page credit PDFs for each company, with 18
Wayne and six Barakat classifications reused on repeat uploads. Website
fact collection was disabled in these focused financial runs (website sourcing
has separate retained acceptance evidence above), and no live AI provider was
called. This is report-output evidence, not an independent valuation opinion,
first-time-user study, lender approval or production-readiness sign-off.

## Combined website-cache and source-date acceptance — 2026-10-15

A fresh isolated replay of the Towing account now exercises both report changes
together. The real FastAPI generation, HTML-view and PDF routes produced a
33-page valuation and a 19-page credit paper with demo, E2E and pilot modes off
and no AI-provider call. Because the website fetch returned no new facts, the
same-user, same-company cache supplied the five previously retrieved website
facts to each report. Both PDFs disclose the reuse and preserve the original
retrieval timestamp; every fact is present in the delivered PDF.

The valuation output dates its balance-sheet bridge to FY2025 and warns that it
is provisional beside FY2026 earnings (page 19). The credit paper dates each
balance-sheet line and flags FY2025 cash and debt beside FY2026 EBITDA (pages
10–11). The four-column table repeats its header on the continuation page and
was visually checked. All four HTML/PDF quality audits passed. Source tie-outs
confirm FY2026 revenue of $4,423,903 and EBITDA of $886,245, plus FY2025 cash of
$67,967 and debt of $1,582,742. Report output, retained evidence, tie-outs and
audits are in `output/verification/20261015-towing-combined-website-period/`.

This completes the combined local cache-and-date acceptance, but not market
readiness. Live provider-backed generation, independent user testing,
professional valuation review and lender acceptance are still unverified.

## Current synthetic owner, model, and report replay — 2026-11-27

The latest isolated verifier run processed two entirely fictional annual
statement PDFs through the current upload, extraction, review, model, report,
and release routes. The extracted P&L, balance-sheet, and cash-flow lines
matched all **78 of 78** expected statement/period/key rows within one cent.
Six cross-document conflicts were explicitly resolved by selecting the later
statement. Balance-sheet identities, current-asset and current-liability
components, and annual cash-flow movements reconciled.

The financial review model returned FY2026 net working capital of NZ$180,000,
gross debt of NZ$140,000, net debt of NZ$60,000, and operating-plus-investing
cash flow of NZ$105,000. The credit paper separately showed NZ$120,000 operating
working capital and NZ$480,000 NTOA, with the source period shown. The optional
three-year scenario balanced its first-year NZ$807,564 total assets to
NZ$807,564 liabilities plus equity, with NZ$171,204 closing cash and 3.9373x
cash available for modelled debt service.

The valuation report (37 pages) and bank credit paper (22 pages) passed the
current content, HTML, and PDF audits. The synthetic preview watermark was
present, report downloads remained blocked before review, and unpaid release
remained blocked. Evidence is in the owner-only folder
`/private/tmp/accountiq-pilot-verification-20261127-r3/`. No customer data,
provider, payment, external message, or deployment was used. This is synthetic
regression evidence, not an independent professional opinion or owner/adviser
usability study.

## Three-entity output and final artifact recheck — 2026-10-18

A fresh isolated evidence-mode acceptance used the original multi-year accounts
for Wayne Scott Panelbeaters, Barakat Contractors and Towing And Recovery. Demo,
E2E and pilot modes and commercial AI/email providers were disabled. The real
upload, extraction, source-review, report-generation, browser-view and PDF routes
produced both report types for all three businesses. Financial review found no
unresolved source conflicts; valuation and credit readiness both passed for each
entity. The exact source-file hashes, selected financial rows, intake answers,
research evidence and route outputs are retained in
`output/verification/20261018-current-three-entity/`.

The three valuation PDFs are 35–36 pages and the credit papers are 18 pages.
The valuation history covers FY2021–FY2025 for Wayne, FY2023–FY2026 for Barakat,
and FY2024–FY2026 for Towing. Repeat uploads reused 18, six and five reviewed
account mappings respectively. Website research retained two supported facts
for Wayne and five each for Barakat and Towing, with source URLs, passages and
retrieval dates; those facts appear in the delivered PDFs.

The private-company beta implementation used Damodaran total unlevered beta,
not the listed-company market beta: 2.882775 for Wayne (Business & Consumer
Services, `totalbetaRest.xls` F22), 3.785669 for Barakat (Engineering/Construction,
F38), and 2.440311 for Towing (Trucking, F100). Reports identify the related
`indname.xls` regional constituents and explain that the industry selection is
a broad risk proxy, not a close transaction-comparable set. The current midpoint
enterprise/equity indications are $1.601m/$0.995m for Wayne, $2.588m/$2.052m for
Barakat, and $1.846m/$0.299m for Towing. Towing's FY2026 earnings are bridged to
FY2025 balance-sheet cash and debt, which remain explicitly dated and provisional.
These figures are output checks, not independent valuation opinions.

All six saved outputs were rebuilt from the accepted report content, intake and
retained source evidence after correcting the New Zealand report date and the
page-7 equity range-chart label/note. All valuation-content checks and all six
HTML/PDF audits passed; all retained website facts remained in the PDFs. Covers
and page 7 of each valuation were rendered and visually inspected. The updated
page layout and audit results are in `artifact-audits.json`.

A duplicate run in the network-restricted environment encountered an unavailable
Wayne website lookup: the research record says its URL could not be resolved to a
public internet host and retained no facts. A later network-enabled replay
successfully retrieved two Wayne facts and generated both reports through the
current API routes. That replay then stopped during Barakat's FY2026 PDF ingestion
with a transient `(-2, '')` extraction error; the same original PDF extracts
successfully when checked on its own, and it passed in the complete run above.
Partial retry evidence is retained in
`output/verification/20261018-network-recheck-three-entity/`. These retries show
that website retrieval succeeds when network access is available, while the
acceptance replay remains sensitive to local network and PDF/OCR conditions.
Reports disclose when no website facts are available rather than inventing
company history. Evidence mode without an AI provider is the fully tested
configuration; provider-backed generation, first-time-user study, professional
valuation review and lender acceptance remain untested. The local evidence is
sufficient for internal report review, but does not by itself establish market
readiness.
