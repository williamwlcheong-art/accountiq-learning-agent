---
gsd_state_version: 1.0
milestone: v1.0
milestone_name: milestone
status: Private-pilot preparation; automated verification passes, market release gates remain open
stopped_at: Production and synthetic report checks pass; secure intake, independent acceptance and hosted-operation decisions remain
last_updated: "2026-12-16"
progress:
  total_phases: 9
  completed_phases: 5
  total_plans: 21
  completed_plans: 20
  percent: 95
---

# AccountIQ — Project State

## Current full browser and statement-ingestion gates — 2026-12-16

The full development and standalone production browser suites each passed
**119 tests with 9 configuration-gated skips and no failures**. Each skipped
path passed in an isolated configuration, including five real PDF/OCR-to-review
cases. Current passing coverage spans **128 unique browser cases**. The market
and sector suite passed **26**, and the full backend suite passed **1,470 with
1 skipped**. Frontend TypeScript and lint passed; standalone production contact
audits passed with no unapproved contact embedded.

A current fictional source-to-report replay matched 84 statement-period rows,
resolved six conflicts, reconciled the scanned FX schedule, and passed the
valuation and credit report audits. The reports used market snapshot
`nz-market-intelligence-2026-q4-2026-12-16`; their selected balance-sheet D&A
limitation was visually checked in both PDFs. The supplied enquiry contact
remains a local unsent draft only. No email, payment or deployment occurred.

This is automated and fictional-data evidence. Unseen-SME accuracy and
independent owner/adviser acceptance remain unverified; reviewer authority,
service/privacy terms, secure intake/delivery and hosted recovery remain open.
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-16-full-browser-readiness-r1.json`,
`docs/pilot/VERIFICATION-RESULTS-2026-12-16-current-source-to-report-r1.json`
and `docs/pilot/VERIFICATION-RESULTS-2026-12-16-current-backend-suite-r1.json`.

A public FY2026 annual-report replay found that intangible assets/goodwill and
biological assets were absent from the normalized balance sheet despite a
balanced headline identity. The reader now maps both rows; non-current asset
components reconcile for FY2025 and FY2026; the credit PDF displays the values
and component check. Historical cash-flow categories reconcile, while the
missing FY2024 opening cash, combined-payables and grouped lease/debt caveats
remain explicit. The full backend rerun passed **1,470 tests with 1 skipped**.
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-16-comvita-noncurrent-assets-r1.json`.

## Current integrated model and report regression — 2026-12-15

The current-code verifier processed fresh fictional FY2024–FY2026 PDFs and an
image-only FX schedule through upload, extraction, review, balance-sheet and
cash-flow analysis, scenario modeling, valuation and bank-credit compilation.
All 84 source-period rows tied; six P&L conflicts were resolved; statement and
FX checks reconciled; and both reports used the 15 December market snapshot.
An intentional NZ$3,000 opening difference remained visible as
`within_review_tolerance` in both scenario appendices. The 41-page valuation
and 26-page credit reports passed content/HTML/PDF audits and representative
visual review.

The integrated verifier now asserts that FY2025 reported EBITDA is retained
while its derived PBT bridge and three credit ratios remain withheld when the
year-only comparative label cannot be tied exactly to the other source dates.
Three browser checks passed for the sample model, editable owner model and
accessibility across 14 desktop/mobile page combinations. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-15-source-to-report-r1.json`.

## Current owner, adviser and report-flow regression — 2026-12-15

The full development and standalone production browser suites passed earlier
this checkpoint with **105 tests, 7 configuration-gated skips and no failures**
(112 discovered). Coverage includes statement review, source and unit
confirmation, balance-sheet and cash-flow scenarios, valuation/credit intake,
report viewing and the local sample-to-model flow. After the final period-copy
refinement, period and interim-P&L guidance passed two focused development
checks; EBITDA, period-match and interim-P&L guidance passed three checks
against a fresh optimized production build. Its contact-artifact audit passed
with public contact blank. Frontend lint and typecheck passed. The full backend
suite passed **1,298 tests with 1 skipped** before these frontend-only copy
changes. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-15-full-browser-regression-r1.json`
and `docs/pilot/VERIFICATION-RESULTS-2026-12-15-period-readiness-guidance-r1.json`.

The local usability banner now links directly to the fictional statement PDF
used in the extraction walkthrough. The attachment route is enabled only with
the dedicated sandbox, E2E, test-deployment, real-ingestion and registration
flags on a loopback host; in ordinary mode the link is absent and the route
returns 404. Focused browser checks passed in both configurations, and the
sandbox download matched the fixture bytes. A complete download-to-model
browser replay also passed OCR, scale confirmation and source-linked financial
analysis. The dedicated sandbox banner and signed-in owner pages also passed
the existing axe checks across 14 desktop/phone page combinations. The
supplied test email was checked only as an unsent `mailto:`
draft; no mail app was opened and no email was sent. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-15-sandbox-sample-download-r1.json`.

The local private-pilot enquiry contact was then checked with the supplied
test address in gitignored `web/.env.local`. Two focused Playwright checks
passed on a fresh isolated server, covering the homepage and proposal draft
links and proposal guidance at mobile and desktop widths. The optimized
production build and contact-artifact audit passed with public-contact
approval off; the local test address was absent from production artifacts. No
mailto link was activated, no mail app opened and no email was sent. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-15-enquiry-contact-r1.json`.

An official Turners Automotive Group FY2026 annual-report replay found and
fixed implicit non-current liability classification, missed lease-liability
maturities and narrow credit-report PDF columns. Thirteen selected statement
values tied to source, the balance sheet and operating/investing/financing
cash-flow identities reconciled, and the 23-page credit report passed content
and visual checks. The full backend suite passed **1,299 tests with 1 skipped**.
This single listed-company case does not establish unseen-SME accuracy.
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-15-turners-current-credit-replay-r1.json`.

The first replay's page-1 identity limitation is resolved in revision 2. A
fresh full-PDF replay matched Turners Automotive Group Limited from the first
consolidated statement on PDF page 45, while ignoring the name in the auditor
report on page 40. The owner review now links to the detected source page and
the new credit report carries no identity warning. The mismatch gate and
related-entity rejection remain in place. The current report was recompiled
through HTML/PDF; visual review of pages 1–3 passed. Focused backend checks
passed 40, the identity browser flow passed 1, lint/build/TypeScript passed,
and the full backend suite passed **1,303 tests with 1 skipped**. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-15-turners-current-credit-replay-r2.json`.

The sandbox banner now gives first-time testers the sequence directly:
download the fictional PDF, create a disposable account, then upload the file.
The wording, safety limits and links passed a focused browser check at 320px
and 390px.

The quarterly NZ market layer now points to immutable snapshot
`nz-market-intelligence-2026-q4-2026-12-15`. No numeric observation changed
from 14 December. Stats NZ's latest periods remain September 2026 BFD, June
2026 GDP, October 2026 migration/trade and September 2026 CPI/labour data; the
September-quarter GDP release is scheduled for 17 December and November goods
trade for 18 December. Education Counts has no final 2026 ECE structural
factsheets or publication date, so the 2025 census measures remain explicitly
stale. The HTML review was regenerated; focused market/sector tests passed 25,
and the full backend suite passed 1,297 with 1 skipped. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-15-market-snapshot-r1.json`.

The interactive local usability walkthrough is open with fictional statements;
participant feedback has not yet been captured. Unseen-SME accuracy, first-time
owner/adviser acceptance, reviewer authority, approved terms, privacy and
retention, secure record intake and delivery, and hosted recovery and
operations remain open. Public registration, customer uploads, checkout and
deployment remain closed.

## Current user-friendly regression — 2026-12-14

The latest development and standalone production browser suites each passed
104 tests with 7 configuration-gated skips (111 discovered); lint and
typecheck passed. The mobile login contrast check is now clean. Three
real-ingestion cases passed against the isolated production build, including a
valid scanned statement that stays behind scale confirmation before showing
source-linked ratios, balance-sheet and cash-flow metrics. Two local enquiry
draft checks passed with the supplied test address; no mail app opened and no
email was sent. Market/sector tests passed 25 and the full backend suite passed
1,297 with 1 skipped. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-14-status-recovery-r3.json`.

A fresh synthetic upload-to-report replay then matched all 84 expected rows,
resolved six conflicts and reconciled the scanned FY2024–FY2026 FX effects.
Both scenario reports were server-recomputed; valuation and credit outputs
passed content/HTML/PDF audits and representative visual review. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-14-source-to-report-r1.json`.

The current release is still private-pilot preparation. Synthetic browser
coverage does not establish unseen-SME accuracy or independent owner/adviser
acceptance; reviewer authority, service terms, privacy/retention, secure intake
and delivery, hosted backup and recovery remain open. Registration, customer
uploads, checkout and deployment remain closed.

## Current degraded-scan and regression verification — 2026-12-14

The isolated standalone-production browser replay for the fictional image-only
degraded scan passed (**1 test**). After scale confirmation, the page showed
the inconsistent FY2026 figures and reconciliation warning, requested clearer
or corrected pages, kept continuation disabled and withheld report choices.
Frontend lint and typecheck passed. The current full backend suite passed
**1,297 tests with 1 skipped**. The current development and
standalone-production browser suites each passed 104 tests with 6
configuration-gated skips (110 discovered); the optimized build and contact
audit passed. The real-ingestion path was run separately. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-14-status-recovery-r2.json` and
`docs/pilot/VERIFICATION-RESULTS-2026-12-14-status-recovery-r1.json`.

This closes the timeout for this single synthetic layout only. First-time
owner/adviser acceptance, unseen-SME accuracy, approved service and reviewer
terms, privacy and retention, secure intake/delivery, and hosted recovery and
operations remain open. Customer financial-record intake, checkout and public
registration remain closed.

## Current public-source statement replay — 2026-12-14

A replay of Comvita Limited's official FY2026 annual report found that wide two-page statement spreads could interleave columns and that the identity detector rejected a legitimate single-word legal name. Statement column splitting now preserves source PDF pages, and `COMVITA LIMITED` is recognized and matched from the cover. The report's period-alignment note now compares exact dates so the 30 June 2026 balance sheet and P&L are not flagged merely because their labels differ; a missing sector is clearly described as unconfirmed rather than classified as General SME. The upload-to-credit-paper replay extracted 36 canonical row types across FY2026/FY2025, reconciled P&L gross profit, balance-sheet equations and subtotals, and cash-flow activity totals. The 23-page credit PDF and HTML audit passed; visual review of pages 3, 11 and 13 found no clipping. Combined trade-and-other payables remain excluded from pure AP/working-capital/NTOA measures; pure trade creditors and FY2025 opening cash remain unavailable, visibly limiting readiness. Focused suites passed 124, 36, 64 and 10; full backend passed **1,297 tests with 1 skipped**. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-14-comvita-public-source-replay-r1.json`.

This is one listed-company source case with fictional facility assumptions. It does not establish unseen-SME accuracy, valuation report quality on client data or independent owner/adviser acceptance.

## Current owner-facing scenario guidance — 2026-12-14

Balance-sheet withholding previously showed the same generic instruction for different causes. The scenario UI now explains the actionable reason for each balance-sheet status, including source scale, reconciliation, missing gross working-capital figures, negative cash and numeric range; the downside summary also uses human-readable labels. A real extreme-input UI path confirmed income and cash-flow projections stay visible when only the selected balance sheet is withheld. Three focused browser regressions, frontend typecheck and lint passed. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-14-scenario-status-guidance-r1.json`.

## Current scenario-model numeric-range verification — 2026-12-14

A stress probe found finite inputs that overflowed opening or projected balance-sheet arithmetic, allowing `NaN` to bypass the tolerance check or `Infinity` to break response serialization. The scenario service now withholds an out-of-range balance sheet with an explicit status while retaining independently finite income and cash-flow projections. Its report appendix and API response have regressions. The focused scenario/report suite passed 376 tests; the overflow API regression passed; the full backend suite passed **1,289 tests with 1 skipped**. A 1,500-case randomized roll-forward audit and a synthetic valuation/credit report replay passed. Three targeted production browser checks passed for editable modeling, PBT-to-EBITDA and conflicting balance-sheet source values. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-14-scenario-numeric-range-r1.json`.

## Initial production acceptance gates — 2026-12-14

Frontend lint and typecheck passed. The development browser suite and isolated standalone production browser suite each passed **102 tests with 5 configuration-gated skips**. All five gated cases were then passed separately against the same production build, covering password reset, contact-enabled private-pilot routing, real extraction of the synthetic conflicting-P&L fixture and the closed-checkout path. This gives current-build pass evidence for **107 unique browser cases**. The unapproved supplied contact was absent from production build artifacts; contact-on verification used a reserved `.invalid` destination. No email was sent, payment processed or client data used. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-14-full-browser-r1.json`.

This verifies fixture-based UI and report flows only. Accuracy on unseen SME records, independent owner/adviser usability, approved service/reviewer/privacy terms, secure intake and delivery, and hosted recovery and operations remain open. Public registration, client uploads, checkout and deployment remain closed or unverified.

## Current market and report-path verification — 2026-12-14

The quarterly index selects immutable `sector_reports/quarterly/2026-q4-2026-12-14.json`. The official October 2026 provisional net-migration estimate is 22,501 for the year ended October, and the chart now uses the October release vintage, including the revised September-year value. The other latest official periods, all eight sector-scale entries, ECE structural lag warning, and broad Education and Training low-fit comparator are recorded with source dates, units, URLs and series identifiers. The sector review HTML was regenerated.

A fresh synthetic upload-to-report replay matched 84 statement rows, reconciled six source conflicts and scanned FX, and passed the 41-page valuation and 26-page credit report audits against the new market snapshot. The balance-sheet scenario residual and tolerance remained visible in both reports. Visual inspection found no clipping or overlap. The market/sector tests passed 25, sample archive tests passed 9, and the full backend suite passed 1,286 with 1 skipped. One existing Starlette/httpx deprecation warning remains. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-14-market-refresh-source-to-report-r1.json`.

These checks are synthetic; they do not prove accuracy on unseen customer statements or independent owner/adviser acceptance. Approved service terms, reviewer authority, privacy/retention, secure intake/delivery, hosted backup/recovery/operations, and independent acceptance remain open. Public registration, customer uploads, checkout and deployment remain closed or unverified.

## Current targeted workflow verification — 2026-12-14

The full backend suite passed **1,286 tests with 1 skipped**; frontend lint and
typecheck passed. Targeted standalone production browser checks passed for
account registration/session recovery, the fictional conflicting-P&L source
review, editable three-year cash-flow and selected balance-sheet modeling,
same-file PBT-to-EBITDA derivation, and both configured and contact-off private
pilot enquiry states. A loopback-only development auth rerun also passed.
The supplied address was used only to inspect the temporary local enquiry
draft; no email was opened or sent. The final local production build has public
contact approval off and passed the artifact audit. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-14-user-flow-r1.json`.

These checks use fictional data and do not establish unseen-SME accuracy or
independent owner/adviser acceptance. Four first-time owner/adviser sessions,
approved service/reviewer terms, privacy and retention, secure intake/delivery,
and hosted backup/recovery/operations remain open. Public registration,
customer uploads, checkout and production deployment remain closed or
unverified.

## Current private-pilot verification — 2026-12-09

The latest development and standalone production browser suites each passed
102 tests with 5 configuration-gated skips (107 discovered). All five gates
then passed against the current production build: password recovery, configured
contact layout, operator-only private-pilot sign-in, conflicting-P&L PDF
source review and closed checkout. The combined current-build evidence covers
all 107 unique browser cases. The production contact audit found no unapproved
address in build output. The local enquiry draft was tested with the
user-supplied address; no email was sent. The full backend suite passed 1,286
tests with 1 skipped. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-09-current-full-suite-r1.json`.
A fresh synthetic
source-to-report replay matched 84 statement rows, reconciled scanned FX,
passed valuation and credit HTML/PDF audits, and verified exact forecast
periods. Visual QA found and fixed truncation of long company names in repeated
PDF headers; the rendering suite passed 47 tests and a fresh replay passed both
PDF audits with the full name visible. The 9 December market and sector suite
passed 25 tests. Evidence: `docs/pilot/READINESS.md`.

An additional public-source AFT Pharmaceuticals FY2025 replay matched 47
statement rows and carried a note-based depreciation and amortisation schedule
into the credit paper as supplemental evidence. The explicit reconciliation
note supports NZ$2,669k for FY2025 and NZ$2,013k for FY2024, with original
captions, periods, and PDF page preserved; the paper states that these are not
P&L or cash-flow activity rows. HTML and 24-page PDF source audits passed. The
full backend suite now passes 1,284 tests with 1 skipped. No valuation paper
was produced for this listed issuer; this replay does not establish unseen-SME
accuracy or owner/adviser acceptance. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-09-aft-public-report-replay-r2.json`.

The quarterly index now selects immutable
`sector_reports/quarterly/2026-q4-2026-12-09-r5.json`. The 9 December OCR
raised to 3.0%; Stats NZ’s same-day admin population measure is explicitly not
official statistics and remains context-only. The official September ERP and
all eight audited September BFD turnover proxies remain properly identified.
The older morning and post-release snapshots remain immutable. The market and
sector suite passed 25 tests and the full backend suite passed 1,286 tests with
1 skipped. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-09-market-snapshot-r5.json`. The current release is still a closed, manually reviewed valuation
pilot; first-time owner/adviser sessions, unseen-statement acceptance, approved
terms/reviewer authority, privacy and retention, secure intake and hosted
recovery remain open. Evidence: `docs/pilot/READINESS.md`.

The homepage, pilot proposal and sample guide now state that no client-record
intake is currently approved. Visitors can make scope enquiries only; later
report steps are conditional on the secure channel and information-handling
terms being approved. Targeted marketing/pilot browser checks passed 11 tests
with 2 gated skips; frontend typecheck and lint passed. The latest full
development and standalone production Playwright suites each passed 101 tests
with 5 configuration-gated skips; all five production gates had passed
separately in the preceding isolated run. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-09-full-development-browser-r2.json`
and `docs/pilot/VERIFICATION-RESULTS-2026-12-09-full-production-browser-r2.json`.

## Current report narrative and sample refresh — 2026-12-08

The September-quarter BFD refresh is the current market baseline. A new
immutable r2 snapshot keeps all verified source values but shortens the report
economy narrative so it does not repeat the indicator-table figures. Fresh
synthetic source-to-report replay produced new 8 December valuation and credit
sample files through the application routes, with 84 expected financial rows
matched and both scenario statements balanced. Both reports use the indexed
current snapshot and passed content and PDF audits. Current route links now
point to the new files; previous dated samples remain unchanged. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-08-sample-parity-r1.json`.

The focused market, sector, pilot and sample-artifact suite passed 48 tests;
the full backend suite passed 1,247 tests with 1 skipped. Typecheck, lint,
isolated production build/contact audit and two production-browser sample-route
checks passed.

This does not establish unseen-SME accuracy or independent owner/adviser
acceptance. The public journey is still a closed, manually reviewed pilot;
legal, reviewer-authority, privacy, secure-intake, hosting and first-time-user
gates remain open.

## Audited statement parser replay — 2026-12-07

The Ryman Healthcare FY2025 audited statement replay found that a Note-column
reference could be parsed as inventory in a blank period and the explicitly
reported interest-bearing loans-and-borrowings line was unmapped. The parser
now preserves the missing inventory cell, maps the reported borrowing total,
and keeps non-interest-bearing occupancy advances outside debt. Its full 93-
page OCR ingestion replay matched selected FY2025, FY2024 restated and FY2023
restated values in `$000`; currency remains unknown. Focused financial parser,
reconciliation and valuation checks passed 292 tests; the full backend suite
passed 1,242 tests with 1 skipped. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-ryman-statement-parser-r2.json`.

## Audited P&L compilation review — 2026-12-08

The next Ryman source review found unmapped PBT/tax/NPAT captions, a broad
Total expenses row that could replace Operating expenses, a separately
reported fair-value movement that made automatic EBITDA derivation unsafe,
an explicit NZD presentation declaration in Note 1, and imputed-interest rows
whose caption, note reference and amount span multiple PDF text lines. Those
values now have source regressions; total expenses stay separate when both
subtotals are present, and fair-value/imputed-interest rows withhold derived
EBITDA pending review. Focused tests passed 293; the full backend suite passed
1,243 with 1 skipped. The current 93-page OCR replay matched the verified
official PDF hash and recovered the wrapped P&L values. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-08-ryman-statement-parser-r3.json`.

## Ryman credit maturity disclosure — 2026-12-08

The audited Ryman source replay ties the statement's operating, investing and
financing cash-flow lines to net cash movement, ties cash movement to successive
balance-sheet cash amounts, and ties equity plus liabilities to assets. The
balance sheet gives aggregate borrowings without current/non-current principal
amounts; the separate liquidity maturity schedule includes interest and other
liabilities, so it is not treated as principal. Credit readiness and the
compiled credit balance-sheet table now state that the maturity split was not
established and direct review to the notes and lender schedule. Focused tests
passed 3; full backend passed 1,245 with 1 skipped. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-08-ryman-credit-maturity-r1.json`.
This single listed-company case does not establish unseen-SME accuracy.

## Current frontend readiness — 2026-12-08

Frontend typecheck, lint, production build/contact-artifact audit, and the full
development and standalone production browser suites passed. Both browser
suites had 100 passes and 5 configuration-gated skips. The operator-only
private-pilot sign-in-to-proposal gate passed separately. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-08-current-frontend-readiness-r1.json`.
Automated synthetic coverage does not replace independent owner/adviser
acceptance. Public registration, uploads, checkout and hosted operations remain
closed or unverified.

## Valuation beta and scenario-model review — 2026-12-07

The current official Damodaran regional workbook matched all 96 rows in the
pinned JSON snapshot; its companion workbook matched all 4,278 regional
constituents by source row and eight fields, with no additions or omissions.
Both downloaded file hashes differ from their imported hashes; the original
XLS bytes are not retained, and no snapshot values were changed. Focused tests
passed: beta source/reporting 50, valuation rates and terminal cash flow 10,
financial metrics and scenarios 68. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-beta-model-review-r1.json`.

## Full standalone production browser suite — 2026-12-07

The fresh standalone build passed the contact audit. The default browser suite
passed 99 tests with 5 gated skips; all five passed in isolated runs against
the same build, covering password reset, pilot contact/sign-in, closed
checkout and real synthetic PDF ingestion. All 104 unique browser cases now
have passing current-build evidence. E2E databases were disposable and
cleaned. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-full-production-browser-r4.json`.

## Approved production pilot enquiry — 2026-12-07

An isolated production build with public-contact approval and a reserved
`.invalid` address passed its contact audit. The production pilot browser path
confirmed registration is hidden, operator-only sign-in links to the proposal,
and the prefilled scope enquiry warns against sending records or credentials.
No email was opened or sent. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-private-pilot-enquiry-prod-r1.json`.

## Production-mode build contact audit — 2026-12-07

The build auditor previously checked `.next` when E2E mode was false, even if
Next.js built into an explicit isolated directory. It now follows the explicit
directory. A new regression catches an unapproved contact in that build path;
the production-mode build and artifact audit passed, and a production browser
check confirmed no contact link on `/` or `/pilot`. Lint and typecheck passed.
Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-contact-audit-production-mode-r1.json`.

## Accessibility and financial regressions — 2026-12-07

Fresh isolated checks passed: 166 extraction/reconciliation/model tests; 11
accessibility and responsive browser tests, including axe across 14
page/viewport combinations; and the full backend suite (**1,234 passed, 1
skipped**). The browser run used dedicated loopback ports and a disposable E2E
database. Independent first-time owner/adviser acceptance and unseen-statement
accuracy remain unverified. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-current-ux-financial-regression-r1.json`.

## Repeat the current source-to-report audit — 2026-12-07

The isolated synthetic verifier passed on the current worktree: 84 expected
FY2024–FY2026 rows matched across the source PDFs, six source conflicts were
resolved, scanned FX reconciled, and both valuation/credit HTML/PDF audits
passed. Base and downside scenarios preserved the NZ$3,000 opening difference
as `within_review_tolerance`, with the difference and tolerance visible. The
valuation was 41 pages and credit paper 26 pages. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-current-code-source-to-report-r2.json`.
Visual review of valuation pages 40–41 and credit pages 25–26 found the
scenario tables and limitations readable with no clipping or overlap. All
inputs were fictional; independent acceptance and unseen-statement accuracy
remain unverified.

## Isolate production-like browser routes from dev output — 2026-12-07

The full development browser suite passed 99 tests with five gated skips. Four
applicable gates passed separately: password recovery with fake SMTP, private-
pilot sign-in with a reserved test address, real synthetic PDF ingestion, and
closed-checkout routing. The checkout test initially collided with a running
Next.js server because `ACCOUNTIQ_E2E_MODE=false` disabled the isolated output
directory. Next.js now uses the explicit `ACCOUNTIQ_E2E_DIST_DIR` regardless of
that route-mode flag. The gate passed on its isolated output without stopping
the existing dev server. Frontend typecheck, lint, production build and contact
artifact audit passed. The subsequent standalone production browser suite
passed 99 tests with five gated skips and no failures; its no-contact case
passed, and the test address was absent from production artifacts. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-development-browser-r1.json` and
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-standalone-production-current-r1.json`.
All five gated browser paths also passed against that same standalone build in
their required isolated configurations, covering 104 unique production cases.

## Hosted startup configuration preflight — 2026-12-07

The backend lifespan now validates production settings when
`ACCOUNTIQ_DEPLOYMENT_ENV=production`. It rejects a missing/placeholder signing
key, insecure cookies, a non-HTTPS/local/reserved app URL, non-operator pilot
mode, or enabled authentication bypass, demo/E2E mode, public registration,
checkout or legacy frontend. It also requires explicit absolute data and
SQLite paths outside the source tree, with the database beneath the data
directory. Local pilot and E2E launchers set explicit local and test modes. The
guard starts before database initialization and does not print secret values.

The full backend suite passed **1,230 passed, 1 skipped**; focused auth and
configuration tests passed **54**. Positive synthetic production startup and
negative cookie/storage-path checks passed. The current production browser
suite passed **98**, with five isolated gate tests also passing and the
no-contact production check passing in the default run: **103 unique browser
cases** have current-build evidence. The targeted credit-paper intake browser
test passed (**1**). Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-production-startup-preflight-r2.json`.

The storage paths must point to the intended persistent host volume; code
validation does not prove a mount is persistent. This does not establish a
hosted service, real DNS/TLS, storage encryption, monitoring, backup recovery,
legal/privacy approval, unseen-statement accuracy or independent
owner/adviser acceptance. Those remain open.

## Owner-confirmed workspace deletion — 2026-12-07

Added a workspace deletion action with exact-business-name confirmation,
signed-in ownership checks, a second ownership check under a SQLite writer
lock, path validation and a retained minimal erasure log. It refuses deletion
for active statement/report work, paid or released reports, unsafe files or
ambiguous shared label mappings. In the closed pilot, non-admin users remain
blocked. The UI states that backups and already downloaded/delivered copies are
not removed. Focused API (3), operator-utility (6), and production-browser (1)
checks passed; the current default browser suite passed 99 with five isolated
gates subsequently passing, covering 104 unique cases. The full backend suite
passed **1,234 passed, 1 skipped**; frontend typecheck, lint, production build
and contact-artifact audit passed. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-workspace-deletion-r1.json`.
Approved retention,
audit-log and backup-expiry periods remain open.

## Staged credit repayment model — 2026-12-07

A synthetic staged interest-only facility previously amortised from Year 1,
understating post-grace debt service and overstating debt capacity. The model
now keeps principal at zero during the stated whole-year interest-only period,
amortises over the remaining term, and calculates coverage capacity using the
first amortising year. Full-term interest-only facilities show the maturity
balloon explicitly and disclose that annual coverage excludes it. Owner intake
shows and validates the grace-period input; the report labels the schedule
without assuming principal-and-interest terms.

Focused calculation, semantic claim-mapping, intake-validation and report
viewer tests passed. The full backend suite passed **1,200 passed, 1 skipped**;
frontend lint and typecheck passed; the isolated production-mode credit intake
and report browser regression passed (**1**). Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-credit-repayment-r1.json`.
Inputs were fictional; unseen statement accuracy and independent
owner/adviser acceptance remain unverified.

## Current debt-component reconciliation — 2026-12-07

A synthetic FY2025 balance sheet showed NZ$120,000 reported total debt against
NZ$130,000 of current and non-current components. Although the NZ$10,000
variance was visible in reconciliation, valuation readiness, historical
leverage metrics and the credit paper still used the reported total. The shared
debt check now requires an owner-confirmed valuation override, withholds
conflicted historical debt/leverage metrics, and leaves credit debt/headroom
unresolved. Focused regressions passed (**385**); the backend suite passed
**1,192 passed, 1 skipped**; lint, typecheck and the isolated production build
passed. The production browser run immediately after this first debt-total fix
passed **97**, skipped five gated cases and had no failures. It predates the
subsequent alias fix. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-debt-component-confirmation-r1.json`.
The values were synthetic and do not establish performance on unseen
statements or independent owner/adviser acceptance.

## Current debt-alias aggregation gate — 2026-12-07

A follow-up synthetic case found that conflicting short-term debt aliases were
withheld but remaining long-term and maturity-unspecified balances were still
summed as a partial total. That allowed NZ$55,000 to reach valuation readiness
and the credit paper despite a visible NZ$25,000 alias disagreement. The shared
debt helper now withholds totals when any recognized debt alias group conflicts;
valuation requires an owner confirmation, and the credit paper withholds gross
debt, net debt, historical leverage and headroom. Direct report generation also
fails closed without a confirmed override or complete schedule. Focused suites
passed **456**, full backend passed **1,195 passed, 1 skipped**, frontend lint
and typecheck passed, and the owner-wizard regression passed (**1**). The
current isolated production build/contact audit passed; the full browser suite
passed **98/103** with five gated skips and no failures. All five gated paths
have now passed against the same current build in isolated configurations; all
103 unique cases have current-build passing evidence. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-debt-alias-conflict-aggregation-r1.json`.
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-latest-build-gated-paths-r1.json`.
All values were synthetic; unseen statements and independent acceptance remain
unverified.

## Current-code full statement-to-report replay — 2026-12-07

The isolated upload-to-report verifier was rerun after the debt reconciliation
fixes. It matched 84 expected rows, resolved six source overlaps, reconciled
the FY2024–FY2026 scanned FX effects, and compiled current-code valuation and
credit reports with server-recomputed base/downside appendices. The NZ$3,000
balance residual remained labelled within review tolerance with the correct
threshold in both reports; content/HTML/PDF audits passed and report release
controls held. Output permissions were 0700 for the directory and 0600 for all
35 files. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-current-code-source-to-report-r1.json`.
All inputs were fictional; independent acceptance and unseen statement
accuracy remain unverified.

## Current balance-sheet review and scenario tolerance handling — 2026-12-07

A synthetic review exposed a NZ$4,000 balance-sheet identity residual that was
inside the existing 0.5% tolerance but labelled balanced; at source review it
could also receive a ready status. The tolerance calculation was retained.
Exact identities remain balanced, while non-zero in-tolerance differences now
carry an explicit review status, residual, and tolerance through source review,
scenario screens, and the report appendix. The source review no longer shows a
ready status while that difference is present.

Focused backend regressions passed **287**; the full backend suite passed
**1,184 passed, 1 skipped**. Frontend typecheck and lint passed; both targeted
browser regressions passed; and an isolated production build passed its
unapproved-contact audit. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-balance-sheet-tolerance-r1.json`.
All values were synthetic. This does not prove performance on unseen statements
or independent business-owner/adviser acceptance.

The subsequent full synthetic PDF-to-report replay matched **84 of 84**
expected FY2024–FY2026 source rows, resolved six overlaps, reconciled the
image-only FX schedule, and passed 41-page valuation and 26-page credit content,
HTML and PDF audits. The scenario appendix's balance status, difference and
tolerance now match server projections by row label and render in HTML/PDF.
The first run stopped at a stale positional verifier assertion after new table
rows had been added; the verifier was corrected and the full replay passed.
Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-source-to-report-balance-appendix-r1.json`.

An in-tolerance report test then introduced a **NZ$3,000** difference only in
editable synthetic scenario equity against NZ$700,000 opening assets. Both base
and downside forecasts retained `within_review_tolerance`, NZ$3,000 residuals
and their respective NZ$4,037.82 / NZ$3,859.18 thresholds in the compiled
valuation HTML/PDF. The separate credit report also generated and passed its
artifact audits. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-source-to-report-balance-tolerance-r1.json`.

The verifier was hardened to assert the same status, difference and tolerance
rows in both valuation and credit scenario appendices and both HTML/PDF
outputs. The synthetic run passed; visual review of valuation page 40 and
credit pages 24–25 found the tables legible with no clipping. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-balance-tolerance-both-reports-r1.json`.

## Current quarterly market-intelligence snapshot — 2026-12-07

The index now points to immutable snapshot
`nz-market-intelligence-2026-q4-2026-12-07`. No numeric source releases had
arrived since 5 December, so the latest CPI/labour/population/migration, GDP,
OCR, goods trade, eight BFD proxies and 2025 ECE structural measures are carried
forward with source periods and publication metadata intact. September BFD is
scheduled for 8 December and flagged as stale at the snapshot cutoff; no final
2026 ECE structural factsheet or publication date is listed. The report-library
review HTML was regenerated. Focused tests passed 24; full backend tests passed
1,182 with one skip. The prior 5 December snapshot is byte-for-byte unchanged.
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-07-market-snapshot-r1.json`.

## Current statement-to-report production checks — 2026-12-07

The current standalone production browser suite passed **95 of 100 cases**;
five cases were configuration-gated and none failed. The separate real-PDF
conflict-review case passed (**1 test**) with isolated extraction enabled. It
showed the source file and competing profit-before-tax captions, blocked report
continuation, and preserved the owner's reclassification after refresh. The
focused financial metrics, reconciliation, scanned-statement OCR and credit
report calculation set passed **147 tests**. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-full-production-browser-r2.json`,
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-production-real-ingestion-conflict-r1.json`,
and `docs/pilot/READINESS.md`.

The release gates remain open for contracting and approved service terms,
reviewer authority, privacy and retention decisions, secure hosted intake and
delivery with backup recovery, and four independent owner/adviser acceptance
sessions. These are required before public customer access or real client
documents. No email, payment, deployment or customer upload occurred.

The latest contact-aware local marketing journey passed 9 cases with 2
configuration-gated skips. An isolated production build omitted the local
test-only contact, and the production no-contact browser test passed. The
operator-only pilot sign-in/enquiry route also passed with a reserved `.invalid`
test contact. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-marketing-contact-r2.json`.

## Latest browser and local-contact verification — 2026-12-05

The full isolated development browser suite passed **93/98 tests**, with five
configuration-gated skips and no failures. A separate focused browser run
passed both homepage/pilot enquiry-draft checks using the owner's supplied
address from ignored, owner-only local web settings. The address is not an
approved public contact; public approval is off and no email was opened or
sent. E2E ran on isolated ports and `.next-e2e`, leaving the existing preview
running. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-05-full-development-browser-r2.json`
and `docs/pilot/VERIFICATION-RESULTS-2026-12-05-local-enquiry-contact-r1.json`.
The live local preview returned HTTP 200 on the homepage and pilot proposal and
rendered the test enquiry draft at `http://127.0.0.1:3000`; no mail app opened.
See `docs/pilot/VERIFICATION-RESULTS-2026-12-05-local-preview-contact-r1.json`.
Independent owner/adviser acceptance and market-release gates remain open.

## Extend OCR and activity-selection coverage — 2026-12-05

A fully image-only synthetic three-statement PDF now passes the real upload,
source review, valuation and credit routes. Eleven expected source tie-outs
passed; valuation and credit reports generated and passed output checks. The
full backend suite passed 1,169 tests with 1 skipped; frontend typecheck and
lint passed. Activity matching now recognizes the owner-friendly phrase
“collision and panel repair” and the adaptive interview asks for a specific
business activity. The targeted browser rerun could not start because the
current Next.js development server holds the `.next` lock. After configuring
the E2E server to use a separate `.next-e2e` development output and port, the
targeted valuation interview browser test passed (1) without stopping the
preview. Independent owner/adviser sessions and the commercial, privacy and
hosted-service gates remain open.

## Improve sample-model failure recovery — 2026-12-05

When FastAPI was unavailable, the public sample guide showed its raw API 500
detail. The scenario component now presents a retryable, visitor-friendly
message while retaining access to the fictional sample PDFs. A regression
stubs a server error and confirms internal details are hidden. Development and
standalone-production sample-model browser runs each passed **2 tests**;
production build/contact audit, TypeScript and frontend lint passed. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-05-sample-model-error-r1.json`.

The local sample preview uses only fictional data. Independent owner/adviser
acceptance and market-release decisions remain open.

## Continue synthetic statement review and correct pilot scope — 2026-12-05

The three-page image-only fixture matched all 27 expected canonical rows and
its balance sheet and cash-flow checks reconciled. Unconfirmed scale still
blocks report calculations; the pilot shows only the operator-reviewed
valuation route. OCR currency-and-period headers are now filtered from
unmapped-line review, and report-readiness copy pauses until scale confirmation.
The focused parser tests passed (49); the full backend suite passed **1,169
tests with 1 skipped**, and frontend typecheck/lint plus the isolated browser
check passed. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-05-pilot-source-review-gate-r1.json`.

The replay found a remaining identity-control gap: the uploaded statement said
“Fictional Workshop Limited” while the wizard name was “Harbour Panel Repairs
Limited”; the app did not warn. No report was generated from that pair. Add
document-to-business identity confirmation before treating the workflow as
market-ready. The supplied enquiry email remains a local test contact only.

## Sanitize API errors shown in owner workflows — 2026-12-05

The browser API client now maps network failures and HTTP 5xx responses to
plain-language errors instead of exposing server details. It preserves 4xx
validation messages so owners can still act on statement-review guidance. The
API-client and sample-model development checks passed (3); the complete
standalone production browser suite passed 93 tests with 5 configuration-gated
skips. Production build/contact audit, TypeScript and lint passed. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-05-api-error-handling-r1.json`.

## Recheck statement modeling and report compilation — 2026-12-05

Focused scenario and financial reconciliation suites passed **99 tests**;
valuation and report-generation/quality/readiness/rendering/prompt suites passed
**437 tests**. The scenario suite includes randomized roll-forward invariants
and confirms unsafe selected balance sheets are withheld. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-05-model-and-report-regression-r1.json`.

## Continue private-pilot UX testing — 2026-12-05

An internal live-browser walkthrough covered the homepage, private-pilot
proposal, sample guide and interactive base/downside model. The local enquiry
links used the configured test contact and showed the no-records warning; no
email was sent. This is heuristic review, not independent owner/adviser
acceptance. Ready-to-send owner and adviser invitation drafts now accompany
`docs/pilot/FIRST-TIME-USER-SESSIONS.md`; all four independent sessions remain
open.

A fresh isolated source-to-report replay passed against market snapshot
`nz-market-intelligence-2026-q4-2026-12-05`: 84 expected source-period rows,
six resolved overlaps, scanned FY2024–FY2026 FX effects, valuation/credit
artifact audits and base/downside balance-sheet checks all passed. Focused
statement, valuation, credit and modeling regressions passed (570). The latest
full backend suite recorded on 5 December passed 1,165 tests with 1 skipped.
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-05-production-and-financial-replay-r2.json`.

The private pilot remains closed to public uploads and checkout. Reviewer
authority, service and privacy terms, approved secure intake, hosted storage,
backup/recovery, production operations and independent usability sessions
remain release gates.

Password recovery now has a distinct 44px link target and a route-level loading
state; its development and production browser checks pass with fake SMTP and
stubbed reset APIs. The closed-checkout owner path and conflicting-P&L PDF
source-review path also pass in isolated development runs. Frontend typecheck,
lint, production build and the private-contact artifact audit passed after the
change. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-05-auth-and-gated-browser-r1.json`.

The current standalone production browser rerun passed 91/96 cases with five
configuration-gated skips and no failures. Build, TypeScript and pilot-contact
artifact audit passed while the local test address was configured; it was not
embedded. The earlier full development browser suite passed 91/96 cases, with
five configuration-gated skips and no failures. A sandbox loopback `EPERM`
caused the earlier startup timeout; rerunning with local loopback access passed.
Three focused development checks passed for the local enquiry draft, responsive
instructions and pilot sign-in. No email was sent. E2E used temporary storage.
See `docs/pilot/VERIFICATION-RESULTS-2026-12-05-production-browser-r2.json` and
`docs/pilot/VERIFICATION-RESULTS-2026-12-05-development-browser-r1.json`.

## Refresh quarterly market intelligence and expose stale periods — 2026-12-05

Added immutable snapshot `sector_reports/quarterly/2026-q4-2026-12-05.json`
and updated the index. No new numeric observations were available since the
29 November snapshot, which remains byte-for-byte unchanged. The June 2026 BFD
series retains its prior source-verified 64 observations and is flagged as
two-quarter lagged until the 8 December release; Education Counts still lists
2025 ECE census factsheets as the latest structural measures, with the 2026
census week recorded as 22–28 June and no factsheet release date listed.

The stale-period warning was present in snapshot metadata but had not been
surfaced in report output. It now reaches the bounded AI context and a
deterministic availability table in valuation/credit HTML and PDF reports; the
sector-library review HTML also displays the source, retained period, next
release and warning. `scripts/generate_sector_research_review.py` regenerated
the review artifact. Focused market-intelligence/sector-library tests passed
(23); full backend suite passed (1,165 passed, 1 skipped). Typecheck and lint
passed earlier in this session. No scheduled release was overdue as at
5 December; the OCR, migration, GDP and trade release dates are recorded in
the snapshot.

The private pilot remains closed to registration, customer uploads and
checkout. Owner/adviser acceptance, reviewer authority, engagement and privacy
terms, approved secure intake, hosted storage, backup/recovery and production
operations remain open.

## Re-run production browser and statement-to-report checks — 2026-12-05

Standalone production build, contact-artifact audit, frontend typecheck/lint,
and all **96 unique browser cases** passed across the default and isolated
gated runs. Full backend suite: **1,164 passed, 1 skipped**. Fresh synthetic
statement replay matched 84 source-period rows, resolved six overlaps,
reconciled scanned FY2024–FY2026 FX movements, and generated valuation/credit
PDFs (41/26 pages) that passed artifact audits. Base and downside balance
sheets tied; manual review and unreleased-download gates held. The user-supplied
contact was used only in loopback runtime browser checks; no email, payment or
deployment occurred. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-05-production-and-financial-replay-r1.json`.

The software is not cleared for public commercial use. Independent
owner/adviser acceptance, approved secure intake, privacy/legal review,
reviewer/service-term decisions, persistent hosting, backups and operations
remain open.

## Verify repeated-page references through PDF ingestion — 2026-11-30

A two-page synthetic statement with identical text now retains source page 1
and page 2 through PDF ingestion, persistence and the authenticated owner
line-items API. Full backend suite: 1,160 passed, 1 skipped. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-30-source-page-provenance-r2.json`.

This does not replace owner/adviser acceptance on unseen statements.

## Re-run synthetic statements through valuation and credit — 2026-11-30

The current app processed fictional text PDFs plus a scanned cash-flow page
through upload, review, reconciliation, scenario modeling and both report
pipelines. All 84 expected source-period rows matched, six overlaps were
resolved, FY2024–FY2026 FX effects reconciled, and both projected balance
sheets tied. The 41-page valuation and 26-page credit paper passed artifact
audits. The run also exposed permissive nested temp-output modes; the verifier
now uses `umask 077`, confirmed across 35 files and every directory. Full
backend suite: 1,159 passed, 1 skipped. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-30-source-to-report-r2.json`.

Independent owner/adviser sessions, hosted storage, privacy/retention,
reviewer authority and service terms remain open.

## Preserve source-page references on repeated PDF pages — 2026-11-30

Source review assigned page 1 to both of two identical extracted-text PDF
pages because it searched for the first matching text. The extractor now uses
the actual page index, and parser plus owner-API regressions pass. The full
backend suite passed (1,158 passed, 1 skipped). Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-30-source-page-provenance-r1.json`.

Independent owner/adviser acceptance and hosted, privacy, reviewer-authority
and service-term gates remain open.

## Make frontend lint repeatable and recheck statement regressions — 2026-11-30

The root-wide ESLint scan produced no output after 180 seconds. The lint
script now targets every discovered frontend source, config and script file
(76 total); `npm run lint` and `npm run typecheck` both passed. Financial
extraction, source review, report readiness and reconciliation passed 126
focused tests; scanned OCR/layout passed 5. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-30-lint-and-financial-regression-r1.json`.

Independent owner/adviser acceptance, hosted persistent storage,
privacy/retention, reviewer authority and final service terms remain open.

## Withhold unusable extracted amounts and refresh production evidence — 2026-11-30

Credit readiness recognizes current/non-current borrowing aliases. Ingestion
now withholds non-finite or malformed provider amounts before persistence and
shows an owner warning with the source link. The full backend suite passed
(1,156 passed, 1 skipped); focused extraction/readiness checks passed (72).
The production build passed TypeScript and its private-contact artifact audit;
the browser suite passed (91 passed, 5 gated skips), including the new warning
screen regression. Three gated enquiry checks also passed. The supplied
address remains local-only; no email or deployment occurred. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-30-readiness-follow-up-r1.json`.

Market release is still blocked on independent owner/adviser acceptance,
privacy/retention and professional-review decisions, final service terms, and
a hosted backend with persistent storage and tested recovery. Frontend lint
now passes with explicit source coverage.

## Verify real-parser conflict review in the browser — 2026-11-30

Default E2E uploads use simulated figures; an opt-in local-ingestion test mode
now keeps synthetic PDFs on the deterministic parser and disables provider
extraction. The browser regression showed conflicting PBT amounts, blocked
continuation, resolved the alternate caption through source review and resumed
the wizard. Focused backend tests passed (79), frontend typecheck and lint
passed, and the full backend suite passed (1,153 passed, 1 skipped). Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-30-parser-to-browser-r1.json`.

## Revalidate the synthetic source-to-report path — 2026-11-30

The current backend extracted 84 source-period rows from two synthetic annual
account PDFs, resolved six overlaps, passed valuation and credit artifact
audits, and recalculated a base/downside scenario with balanced selected
balance sheets. The operating cash-flow statements reconciled for FY2024–FY2026.
This replay used no customer data, email, payment or deployment. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-30-source-to-report-r1.json`.

## Withhold modeled P&L aliases when captions conflict — 2026-11-30

Financial-statement reconciliation now verifies that alternative P&L captions
for revenue, EBIT, PBT and net profit agree before report preparation. When
they do not, the wizard displays the source lines, report preparation is
paused, and the affected EBITDA bridge is withheld. The full backend suite
passed (1,149 passed, 1 skipped); frontend typecheck and lint passed. Two
focused browser regressions passed for the warning panel and local enquiry
draft link. The production build and contact audit passed with the local test
address configured and confirmed absent from artifacts. The default browser
suite passed (91 passed, 4 configuration-gated skips), and all four gated
routes passed separately. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-30-pnl-alias-bridge-r1.json`.

## Withhold cash conversion for conflicting net-profit captions — 2026-11-30

Cash conversion now remains unavailable when net-profit aliases conflict on
value, currency or source period, and the credit-paper compiler preserves
that status rather than calculating from an arbitrary caption. Focused tests
passed (113); the full backend suite passed (1,145 passed, 1 skipped).
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-11-30-profit-alias-cash-conversion-r1.json`.

## Withhold cash movement checks for conflicting aliases and isolate test files — 2026-11-29

Cash-flow review now withholds the balance-sheet cash comparison when aliases
conflict on values, currency or reporting dates in either adjacent period. The
independent activity-total check remains available. Pytest now uses a private
temporary file store per process; the prior default could collide with PDFs in
the project data directory. The full backend suite passed (1,143 passed, 1
skipped); evidence: `docs/pilot/VERIFICATION-RESULTS-2026-11-29-cash-alias-test-isolation-r1.json`.

## Make public health reflect database readiness — 2026-11-29

The public health route now verifies that the existing SQLite store is
readable and has the expected users table, without disclosing its path or
creating a missing database. A missing/unusable store returns generic HTTP
503. Focused auth tests passed (24); the full backend suite passed (1,140
passed, 1 skipped) and frontend lint/typecheck passed. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-health-readiness-r1.json`.

## Verify isolated private-pilot backend startup — 2026-11-29

The private-pilot configuration initialized a fresh temporary SQLite store and
the in-process `/health` endpoint returned HTTP 200. Data directories were
`0700`, and the database was `0600`. A live loopback listener could not be
verified because this environment denied the port bind. Device encryption
status is also undetermined. No customer data, email, payment or deployment was
used. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-11-29-pilot-runtime-r1.json`.

## Re-run owner/adviser browser acceptance and backend suite — 2026-11-29

The current disposable development browser suite passed **90 cases with 4
configuration-gated skips** (**94 collected, no failures**). Each gated case
then passed in its isolated configuration. An isolated production build also
passed the contact-artifact audit and the test that omits an unapproved contact
from public pages. The local test enquiry address was not embedded in that
build, and no email, payment or customer data was used. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-owner-adviser-browser-r4.json`.

The full backend suite passed (**1,139 passed, 1 skipped**); frontend lint and
TypeScript checks passed. The synthetic statement-to-report replay passed for
84 source-period rows, valuation and credit artifacts, and server-recomputed
base/downside scenario appendices. Independent owner/adviser sessions and
privacy/legal, reviewer-authority, hosting, retention, backup and
production-operation decisions remain open; see `docs/pilot/READINESS.md`.
An additional synthetic image-only cash-flow statement also passed the OCR
foreign-exchange-line upload-to-report replay; this is a narrow generated-scan
check and does not establish accuracy on unseen statements. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-scenario-appendix-source-to-report-r9.json`.
The draft pilot page now distinguishes its valuation-only proposal from the
separately scoped credit-paper service. Development and production browser
checks, the production contact-artifact audit, lint and typecheck passed;
service scope and fees remain unapproved. See
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-pilot-scope-credit-r2.json`.

## Re-run the full production browser suite — 2026-11-29

The current standalone production build and contact-artifact audit passed. The
full desktop and mobile browser suite passed **90 cases with 4
configuration-gated skips** (**94 collected**, no failures), including the
balance-sheet alias-conflict warning, statement review, cash-flow and
balance-sheet scenarios, valuation/credit intake, report flows, accessibility
and responsive layouts. The run used an isolated temporary project, E2E
database and loopback ports; no customer data, email, payment or deployment was
used. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-owner-adviser-production-browser-r3.json`.
Independent owner/adviser sessions and legal/privacy, reviewer, hosting,
retention, backup and production-operation decisions remain open. See
`docs/pilot/READINESS.md`.

## Withhold conflicting balance-sheet aliases — 2026-11-29

Corrected a source-reconciliation flaw where selected financial metrics and
report snapshots could silently use one of two recognized balance-sheet
captions even when the values disagreed. Affected historical metrics are now
withheld with a `source_conflict` status and a review warning; valuation and
credit report details withhold the related balance-sheet rows. The owner UI
shows “Review source lines” and directs the user to check the original rows.
Focused financial-metrics, valuation and report-prompt tests passed (180); the
full backend suite passed (1,131 passed, 1 skipped); frontend lint/typecheck,
production build/contact audit and the isolated production browser regression
passed (1). Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-balance-sheet-alias-conflicts-r1.json`.
This remains source-review assistance, not proof that every extracted value is
correct. See `docs/pilot/READINESS.md`.

## Recheck first-visit marketing acceptance — 2026-11-29

The public marketing and responsive Playwright subset passed **14 tests** with
2 expected mode-gated skips against the existing local preview. It covered the
pilot enquiry and safety copy, proposed pricing, fictional samples, navigation,
keyboard use, and phone/tablet/desktop layouts. The enquiry test address is
configured only in ignored `web/.env.local` and is not recorded here. No email
was sent. This does not replace independent owner/adviser sessions or the
remaining privacy, legal, professional-review, hosting, retention and backup
gates. Quarterly market-intelligence and sector-library tests passed (23); the
full backend suite passed (1,126 passed, 1 skipped, 1 deprecation warning). See
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-public-marketing-local-r1.json`.

## Recheck customer-facing failure messages — 2026-11-29

Verified reviewed registration/company 500 handlers return generic responses
and report-worker failures persist a customer-safe status message. Focused
tests passed (48 account/company/auth cases; 1 report-worker failure case).
The current codebase concerns file now records this audit. See
`docs/pilot/READINESS.md`.

## Remove numbered E2E databases from the Git index — 2026-11-29

Removed 13 ignored `accountiq_e2e` SQLite snapshots from the Git index while
preserving each local file. The removals are staged only; no commit, push,
deletion or history rewrite occurred. Existing remote history, if any, is not
rewritten. See `docs/pilot/READINESS.md`.

## Keep the forecast margin aligned with edited starting figures — 2026-11-29

Added a “Copy margin from current base figures” action to the scenario form.
This recalculates EBITDA ÷ revenue after an owner edits either starting amount,
then updates the separate projected EBITDA-margin assumption. The production
browser regression passed (1); the full backend suite passed (1,126 passed, 1
skipped); frontend lint/typecheck and optimized build/contact audit passed.
See `docs/pilot/VERIFICATION-RESULTS-2026-11-29-scenario-margin-copy-r1.json`.

## Render pilot contact from production runtime configuration — 2026-11-29

Production browser testing found the homepage and `/pilot` were statically
rendered, preventing an approved runtime enquiry address from appearing. Both
pages now render per request. The fake `.invalid` pilot contact test passes,
the unapproved-contact production test passes, and the production marketing /
scenario selection passed 11 tests with 2 mode-gated skips. The full standalone
production browser suite passed 89 tests with 4 gated skips and no failures.
Build artifact audit, lint, typecheck and production build passed. The E2E
runner uses a temporary database/PDF directory outside the repo; Playwright
global teardown removes generated files, verified after the suite. No message
or deployment occurred. See
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-pilot-contact-runtime-r1.json`.

## Name missing same-date scenario inputs — 2026-11-29

The scenario form now identifies same-date balance-sheet fields that were not
prefilled, including operating working-capital components left blank when
source captions are broad. An E2E regression checks that those source values
are not guessed. Both the new caption-warning regression and the existing
three-year scenario browser test passed against the standalone production
build with a dedicated temporary database. The public marketing suite passed 9
checks with 2 mode-gated skips, and the standalone production test confirmed an
unapproved enquiry address is omitted. The local test address was checked in
the link only; no email was opened or sent, and it was not embedded in
production artifacts. Frontend lint, typecheck,
production build, contact-artifact audit and `git diff --check` passed. See
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-scenario-prefill-ui-r1.json` and
`docs/pilot/READINESS.md`.

## Re-run source-confirmed owner statements — 2026-11-29

Three signed FY2023–FY2025 statement PDFs passed current upload, extraction,
source review, reconciliation and valuation/credit report routes. Five source
tie-outs passed, 18 confirmed mappings were reused, and the HTML/PDF audits
passed for both reports. NZD was identified; whole-unit scale was reused only
after exact source hashes matched prior user-confirmed reviews. OpenAI and
SMTP were disabled, and no public link was supplied in the test. The run
validates this source set only, not general accuracy or professional approval.
See `docs/accounts-to-report-acceptance.md`.

## Protect local test and review artifacts — 2026-11-29

`.gitignore` now excludes local SQLite databases/WALs and temporary PDF review
outputs; reusable reference JSON templates stay visible. Existing local files
were preserved. Thirteen non-empty `accountiq_e2e` snapshots were removed from
the Git index in the current workspace and remain ignored local files. The
removals are staged only; no commit, push or history rewrite occurred. Existing
remote history, if any, is unaffected and should be assessed before sharing the
repository. See `docs/pilot/READINESS.md`.

## Re-run the scanned statement-to-report workflow — 2026-11-29

The current synthetic replay again matched all 84 expected statement-period
rows from two annual accounts PDFs and an OCR-only cash-flow PDF. FX cash
effects, historical cash-flow reconciliation, period-aligned cash conversion,
valuation/credit output tables, and three-year base/downside balance-sheet
scenarios were verified. The 37-page valuation and 23-page credit paper passed
artifact audits. Full backend pytest passed (1,126 passed, 1 skipped); frontend
lint/typecheck/build and contact artifact audit passed. OCR confidence was 0.70
on a generated fictional scan; unseen/real statement accuracy and independent
acceptance remain open. See `docs/accounts-to-report-acceptance.md`.

## Keep pilot settings inside the pilot runtime — 2026-11-29

Pilot-mode Settings is read-only in the UI; the API rejects mutation requests
with HTTP 409, preventing pilot-entered keys or demo mode from being persisted
to the project `.env`. Admin settings tests passed (25), the full backend suite
passed (1,126 passed, 1 skipped), and frontend lint, typecheck, production
build and contact-artifact audit passed. Browser e2e was not rerun because the
environment has denied localhost binds in earlier attempts. See
`docs/pilot/READINESS.md`.

## Verify concurrent same-name uploads — 2026-11-29

Added a concurrent admin-upload regression: two synthetic PDFs with the same
filename, uploaded to the same company at once, receive distinct document IDs
and versioned paths while preserving both source byte sequences. The focused
upload/isolation suite passed (18); the full backend suite passed (1,125
passed, 1 skipped); `git diff --check` passed. The test does not establish
hosted-storage durability or high-volume concurrency. See
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-concurrent-admin-upload-source-versions-r1.json`.

## Preserve source versions in admin uploads — 2026-11-29

Found and fixed a source-integrity flaw in `/documents/upload`: a revised
same-name PDF could overwrite an earlier extracted source before its document
insert hit the unique filepath constraint. Company-name extraction now uses a
per-upload temporary directory; final uploads use versioned names and
exclusive-create writes. The response returns the selected company name.
Regression coverage proved both original and revised bytes remain available.
Focused upload/isolation tests passed (17); full backend pytest passed (1,124
passed, 1 skipped); `git diff --check` passed. See
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-preserve-admin-upload-source-versions-r1.json`.

## Re-run the scanned statement-to-report replay — 2026-11-29

The current end-to-end synthetic replay again matched 84/84 statement-period
rows across two annual accounts and an image-only cash-flow PDF. FY2024–FY2026
FX cash effects and cash-conversion ratios reconciled, both valuation and bank
credit HTML/PDF report pipelines passed their artifact audits, and base and
downside balance-sheet projections balanced. Full backend pytest passed
(1,123 passed, 1 skipped); lint and typecheck passed. OCR confidence was 0.70
on generated fictional data, with source-line review and explicit currency
confirmation. A focused browser rerun was blocked before assertions because
the execution environment denied a localhost port bind. See
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-fx-scanned-upload-to-report-r2.json`.

## Explain horizontal scrolling in sample-model tables — 2026-11-29

Visual review found that visitors could not tell the nine-column sample
forecast table had hidden columns. Added visible scroll/swipe instructions,
associated them with the focusable cash-flow and balance-sheet regions, and
verified ArrowRight navigation. The focused scenario test passed against both
the current dev preview and standalone production build; production test
included model assertions, mobile overflow and axe scan. Frontend lint,
typecheck, optimized build and contact audit passed. Full 88-case browser
baseline was run before this UI-only addition. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-sample-table-scroll-r1.json`.

## Re-run production owner/adviser browser acceptance — 2026-11-29

The latest standalone production browser suite passed 88 cases, skipped four
configuration-gated cases and had no failures. Lint, TypeScript, production
build and pilot-contact artifact audit passed. Browser coverage included
multi-client adviser workspaces, owner uploads and source review, financial
scenarios, valuation/credit workflows, report access and review, accessibility
and mobile layouts. The four skipped cases have separate passing evidence in
the isolated production-gated run, covering all 92 unique browser cases. Test
services and synthetic data were isolated under loopback and `/private/tmp`;
no email or payment was sent and nothing was deployed. Independent owner/
adviser sessions and hosted-pilot operations/legal gates remain open. See
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-owner-adviser-production-browser-r2.json`.

## Carry scanned cash flow through valuation and credit reports — 2026-11-29

The generated image-only FX statement now passes through the actual upload,
OCR, review, reconciliation, forecast and report routes. All 84 expected
statement-period rows matched; FY2024–FY2026 FX effects reconciled; cash
conversion ratios were 1.71x, 1.32x and 1.36x; and both forecast balance-sheet
scenarios balanced. Fixed a credit-paper schema error caused by currency
confirmation caveats and aligned annual cash conversion when a comparative
column gives only its year. Valuation and credit HTML/PDF audits passed; credit
PDF page 9 was visually reviewed. Focused tests passed (171); full backend
pytest passed (1,123 passed, 1 skipped). OCR confidence was 0.70 on this
generated scan and currency required explicit confirmation. Real/unseen OCR,
independent owner/adviser acceptance and hosted-pilot launch gates remain open.
See `docs/pilot/VERIFICATION-RESULTS-2026-11-29-fx-scanned-upload-to-report-r1.json`.

## Trace the FX cash effect through uploaded statement PDFs — 2026-11-29

The private-pilot verifier now uploads two generated annual statement PDFs
through the real app routes and matches **84/84** statement-period rows,
including FX effects of NZ$1,250, NZ$1,000 and NZ$4,000 across FY2024–FY2026.
All cash-flow checks reconcile; valuation and credit HTML/PDF audits pass;
base and downside forecast balance sheets tie. The 23-page credit PDF's cash
flow page was visually reviewed after fixing the dense layout. Focused tests
passed (**199**); the backend suite passed (**1,120 passed, 1 skipped**). The
production frontend build and unapproved-contact artifact audit passed. The
PDFs are synthetic and text-layer based; scanned OCR and independent
owner/adviser acceptance remain open. See
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-fx-upload-to-report-r2.json`.

## Keep exchange-rate cash effects in the historical cash-flow check — 2026-11-29

Added the separately reported exchange-rate effect on cash to extraction,
source-line review, reconciliation and the historical credit-paper table. The
cash check adds it only when its period and currency align with the other lines;
the optional column is absent when the source does not provide it. Focused
financial tests passed, including the owner financial-review API suite (**111
passed**); the PDF was visually reviewed; full backend pytest passed (**1,116
passed, 1 skipped**); frontend lint, typecheck and production build passed. See
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-cash-flow-fx-effect-r1.json`.
The regressions are synthetic and component-level. Independent owner/adviser
acceptance and hosted-pilot operational, privacy, legal and professional gates
remain open.

## Add a fictional cash-flow and balance-sheet model walkthrough — 2026-11-29

The public sample guide now compares fixed fictional base and downside
scenarios produced by the existing model engine. The no-auth endpoint accepts
no visitor assumptions and persists no data. All three forecast balance sheets
balance; the 2027 base/downside closing cash is NZ$171,204 / NZ$148,636 and
coverage is 3.94x / 3.04x. Backend API test, full suite (1,111 passed, 1
skipped), frontend lint/typecheck, production build, targeted accessibility /
mobile / keyboard checks and full production browser suite (88 passed, 4
configuration-gated skips) passed. See
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-public-sample-model-r1.json`.

## Reverify the current workspace end to end — 2026-11-29

The current fictional source-to-report replay matched 81/81 statement rows,
passed balance-sheet/cash-flow and valuation/credit artifact checks, and
balanced both base and downside scenario schedules. The current market snapshot
reached both reports. The backend suite passed (1,110 passed, 1 skipped),
frontend lint/typecheck passed, and standalone production browser tests passed
(87 passed, 4 configuration-gated skips). See
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-current-workspace-regression-r1.json`.

## Audit the compiled report's market table precision — 2026-11-29

The synthetic upload-to-report verifier now checks that both valuation and
credit compile the indexed market snapshot and every macro table row with the
source value and period. The replay matched 81 expected statement rows,
reconciled the historical financials and cash flow, and passed both report
artifact audits plus base/downside balance-sheet scenarios. It exposed OCR
displayed at 2.8% although the source and narrative say 2.75%; percentage
formatting now preserves source precision, and a report regression requires
2.75% / 28 October 2026. Focused market-intelligence tests passed (23). See
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-report-market-snapshot-pipeline-r1.json`.

## Refresh the quarterly NZ market-intelligence snapshot — 2026-11-29

Added immutable snapshot `nz-market-intelligence-2026-q4-2026-11-29` and
updated the current pointer. Macro and eight sector-scale numeric values were
rechecked without change; source periods and the scheduled release warnings
remain explicit. Added the November-updated Education Counts prior-participation
workbook as separate context while retaining the latest 2025 ECE Census for
provider structure. The sector-library review HTML was regenerated. Focused
tests passed (23) and the full backend suite passed (1,110 passed, 1 skipped).
See `sector_reports/quarterly/README.md` and the current snapshot.

## Verify the private-pilot operator screen — 2026-11-29

The operator UI now has a distinct hold-reason field and warns that a hold
blocks future downloads but cannot recall a delivered file or an in-flight
download. A synthetic browser path passed in development and against the
production build, covering payment evidence, all review checks, release,
manual-delivery recording and hold. Pilot backend tests passed (27); ESLint,
TypeScript and the production contact-artifact audit passed. The report API was
mocked in the browser test; server-side policy remains covered separately.
No external message, payment, delivery or deployment occurred. See
`docs/pilot/READINESS.md` and its operator UI verification record. Owner/adviser
acceptance and private-pilot operational approvals remain open.

## Stress-test the financial scenario at supported input limits — 2026-11-29

Added a seeded 250-case financial-scenario regression spanning documented
growth, margin, depreciation, tax, capex, working-capital, interest, debt
repayment and distribution limits. Cash, net cash movement and debt
roll-forwards held at output precision; available selected balance sheets
balanced, while negative-cash/fixed-asset cases withheld the schedule. The
scenario/API suites passed 145 tests and the full backend suite passed 1,110
tests with one skip and the existing Starlette/httpx deprecation warning.
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-11-29-scenario-boundary-stress-r1.json`.
This remains synthetic model testing; independent owner/adviser sessions and
hosted-pilot gates remain open.

## Exercise all production browser configurations — 2026-11-29

The default production Playwright suite passed 86 cases with four conditional
skips. Each skipped route was then run separately and passed: password
recovery, pilot sign-in/enquiry, closed checkout, and enquiry layout. Combined
coverage is all 90 unique browser cases. The final local production build was
restored without public contact and its artifact audit passed. Reserved
`example.invalid` addresses and loopback-only email settings were used in the
gated runs; payment credentials were absent. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-production-gated-paths-r1.json`.
Independent owner/adviser sessions and hosted-pilot approval gates remain
open.

## Verify the standalone production browser suite — 2026-11-29

The production build, contact-artifact audit, TypeScript, ESLint and
`git diff --check` passed. The full production Playwright suite completed with
86 passed and 4 configuration-gated skips. It exercised public marketing,
owner/adviser workspaces, the source-linked financial review and gross-profit
arithmetic gate, financial analysis and scenarios, valuation/credit, report
access, accessibility and mobile layouts. Two development test selectors that
assumed a positional table order were updated to target the reported-figures
table by its accessible caption; both affected journeys passed on focused
rerun. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-11-29-production-browser-regression-r1.json`.
Independent owner/adviser acceptance and the hosted-pilot approval gates
remain open.

## Verify degraded OCR safeguards in the actual owner report flow — 2026-11-29

Uploaded the synthetic blurred scan through the authenticated owner route,
used local OCR and extraction, confirmed its source currency/unit, reviewed
the extracted figures, and attempted both report submissions. The material
revenue/COGS/gross-profit mismatch was shown for source review, both report
types remained blocked, and the test database contained no created report
rows. A separate clean fictional replay matched 81 statement rows and passed
the source reconciliations, base/downside scenario balance checks, and report
artifact audits. The complete backend suite passed (1,109 passed, 1 skipped);
typecheck, lint, production build and the contact-artifact audit passed.
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-11-29-pnl-arithmetic-guard-r2.json`.
This does not replace unseen-layout accuracy, independent owner/adviser
acceptance or the hosted-pilot approval gates.

## Verify downside modeling from uploaded financial statements — 2026-11-29

The source-to-report verifier now sends a 5-point revenue-growth reduction,
2-point EBITDA-margin reduction and 2-point interest-rate increase through
the optional downside sensitivity after the synthetic accounts pass upload,
extraction and source reconciliation. All 81 expected rows matched, six
source overlaps were resolved and both scenario balance sheets balanced in
each of three forecast periods. Year-one closing cash was NZ$171,204 in the
base case and NZ$148,636 under stress; interest-bearing debt was NZ$120,000
in both cases. Forecast dates matched the 31 March 2026 source statements.
Valuation and credit report audits and release controls passed. Focused tests:
157 passed. Full backend suite: 1,101 passed, 1 skipped, one existing
Starlette/httpx TestClient deprecation warning. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-29-downside-source-to-scenario-r1.json`.
Only fictional evidence-mode data was used. Professional review, unseen-layout
accuracy and private-pilot operational approvals remain open.

## Add an owner-entered downside sensitivity to the cash-flow model — 2026-11-29

The optional three-year owner scenario can now compare its current case with a
downside sensitivity from explicit changes to revenue growth, EBITDA margin
and interest rate. Both cases use the same deterministic calculations; the
comparison exposes cash, debt, net debt, debt-service capacity, funding alerts
and selected balance-sheet status. The saved comparison restores with the
application, while older scenario draft versions remain supported. Focused
backend tests passed (142), the owner browser regression passed (1), and
frontend TypeScript, ESLint and isolated production build/contact audit passed.
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-11-29-downside-sensitivity-r1.json`.
The full backend suite passed (1,101 passed, 1 skipped) with the existing
Starlette/httpx TestClient deprecation warning. Independent owner/adviser
acceptance and hosted-pilot approvals remain open.

## Verify fictional pilot backup recovery — 2026-11-28

The encrypted backup of the synthetic upload-to-report store restored to a
separate machine path. All 19 SQLite table counts and integrity checks
matched; both source-document paths were rebased; and five PDF/export hashes
matched. The focused verifier/scenario/operator tests passed (48), as did the
market-intelligence/sector-library tests (23). Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-synthetic-backup-restore-r1.json`.
This does not approve external backup storage, key custody or a live recovery
rehearsal with pilot data.

## Trace forecast periods from extracted annual statements — 2026-11-28

The source-to-report verifier now asserts matching projected dates in both
scenario schedules. Two fictional annual PDFs passed the real upload and
extraction routes; 81 expected rows matched, six conflicts were resolved,
statements reconciled, and both schedules labeled the 31 March 2026 source as
forecast years 2027–2029. Year-one assets and liabilities/equity both equalled
NZ$807,564. Valuation (37 pages) and credit (22 pages) artifact audits passed.
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-11-28-forecast-periods-source-to-scenario-r1.json`.

The records are synthetic. Independent owner/adviser sessions, secure intake,
retention and backup approvals, professional review and hosted operation remain
open.

## Use source-supported forecast period labels — 2026-11-28

The scenario now uses projected calendar year ends when an exact annual source
cutoff is available, relative forecast-year labels when it is not, and valid
February dates for leap-day cutoffs. Backend scenario checks (29), frontend
typecheck/lint/build, pilot-contact artifact audit and the complete backend
suite (1,097 passed, 1 skipped) passed. The scenario and all 10 responsive
marketing checks passed in the isolated Webpack browser run. The current
production browser suite passed **85 tests with 4 configuration-gated skips**.
Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-forecast-period-labels-r1.json`.
Independent owner/adviser acceptance and hosted-pilot gates remain open.

## Verify the fictional full pilot path — 2026-11-28

The full isolated pilot verifier matched 81 expected financial values from
uploaded synthetic accounts, reconciled six source conflicts and statement
checks, and verified the historical and three-year financial models. Valuation
and credit HTML/PDF artifacts passed their audits. Registration, watermark and
release/download gates were exercised in the disposable database. No real
customer records, external AI, payment, email or deployment were used. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-full-pilot-r1.json`. Independent
owner/adviser sessions, browser E2E, hosted security, privacy/legal and backup
gates remain open. Full backend suite at that point: 1,096 passed, 1 skipped,
1 existing Starlette/httpx deprecation warning. The latest full run passed
1,097 tests, skipped 1, and emitted the same warning.

## Clarify credit-paper research wording — 2026-11-28

Replaced the vague “Public client context” label with “Business and sector
context” across intake, report status, report selection and HTML/PDF covers.
Regenerated the fictional credit-paper HTML/PDF. The focused report/viewer/PDF
checks passed (96); report-quality tests also passed (156). Typecheck, lint,
production build and pilot-contact audit passed. This does not replace
independent owner/adviser feedback.

## Warn on total debt without a maturity split — 2026-11-28

The financial scenario now flags a single reported total-debt row when current
and non-current maturities are not both available. The owner-flow regression
uses that source shape. Scenario tests passed (28), and frontend typecheck,
lint and production build/contact audit passed. Playwright could not bind its
isolated backend port in this environment, so the browser regression remains
unverified. The latest scenario regression suite now passes 29 tests.
Independent owner/adviser testing and market-release gates remain open.

## Verify actual OCR extraction on a scanned synthetic set — 2026-11-28

The image-only three-page scan passed through local Tesseract and the
rule-based statement extractor. All 27 P&L, balance-sheet and cash-flow rows
matched the source for FY2025–FY2026. The parser now recognizes the explicit
“NZ dollars” declaration as NZD, while keeping unstated amount scale unknown.
The pre-tax cash-generated subtotal remains unmapped. The fixture and tests
are preserved; OCR/layout checks passed (3), parser/extraction checks passed
(66), the scan-to-model assertion passed again (1), and the full backend suite
passed (1,096 passed, 1 skipped). Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-synthetic-scan-ocr-r1.json`.
The extracted rows also fed the historical model without warnings, yielding
FY2026 net debt of NZ$60,000 and operating cash flow of NZ$155,000. This one
clean scan is not proof across unseen or degraded documents.

## Reissue sample PDFs after visual quality review — 2026-11-28

The valuation sample had raw decimal forecast figures and the credit cover's
debt-capacity note was clipped. The renderer now lays cover notes out inside
bounded paragraphs and rejects content that cannot fit. Both static samples
were regenerated from a fresh fictional source-to-report replay; prior files
are preserved as dated archives. Rendered page 1 of the credit PDF and page 29
of the valuation PDF look correct. The replay matched 81 rows, reconciled
balance-sheet/cash-flow checks, passed both report audits and tied the year-one
forecast balance sheet at NZ$807,564. Focused PDF checks: 50 passed. Full
backend suite: 1,095 passed, 1 skipped. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-sample-pdf-rendering-r1.json`.
The local enquiry test contact matches the supplied address on the homepage
and `/pilot`; safety text is visible and the mail app was not opened. TypeScript
and ESLint pass. The focused Playwright run could not bind its backend test
port, so automated browser assertions remain open. No email was sent.
Independent owner/adviser acceptance and all market-release approvals remain
open.

## Review sample-guide readability on narrow phones — 2026-11-28

The sample guide was visually inspected at 320×844 and 390×844. Its fictional
notice and sample links remained readable and neither page had horizontal
overflow. At 320px, both wide financial tables remain inside caption-named,
keyboard-focusable horizontal-scroll regions. The direct local browser loaded;
the CLI request and Playwright rerun were unavailable in this pass. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-sample-guide-mobile-r1.json`.
The PDF viewer and independent owner/adviser comprehension remain unverified.

## Keep pilot enquiry safety guidance visible on narrow phones — 2026-11-28

The pilot offer now puts the fee hypothesis and scope enquiry before detailed
fee bands and outstanding approval conditions. At local 320×844 and 390×844
viewports, the enquiry action and full instruction not to email statements or
credentials fit on the first screen, with no horizontal overflow. Frontend
lint/typecheck, isolated production build and contact-artifact audit passed;
Playwright remains unrun in this pass. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-pilot-mobile-safe-enquiry-r1.json`.
No message, upload, deployment or commit occurred. Independent owner/adviser
acceptance and market-release approvals remain open.

## Full backend suite remains green — 2026-11-28

Reran `venv/bin/python -m pytest tests -q`: **1,095 passed, 1 skipped, 0
failed** in 299.51 seconds. One existing Starlette/httpx TestClient
deprecation warning remains. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-full-backend-suite-r1.json`.
This backend result does not verify production browser rendering or replace
owner/adviser acceptance.

## Recheck the visitor path and published sample values — 2026-11-28

The mobile menu exposed its links, navigated to proposed Pricing and closed;
the home footer reached the sample guide. The 37-page valuation and 22-page
credit sample PDFs parse, and selected guide values appear in their respective
files. The in-app browser's PDF canvas was blank, so PDF viewer rendering still
needs a normal production-browser check. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-visitor-journey-r1.json`.
No enquiry draft was activated, and no message, upload or deployment occurred.
The private-pilot business and hosted-service approvals remain open.

## Clarify first-screen enquiry and safe contact — 2026-11-28

The homepage now makes clear that a scope enquiry needs no documents and that
statements or credentials must not be emailed. The closed-pilot status and
separate credit-paper agreement are visible beside the first-screen enquiry.
Direct local browser measurements confirm the action fits at desktop, tablet
and phone sizes. Frontend lint/typecheck, an isolated production build with
local environment files excluded, the contact-artifact audit and `git diff
--check` passed. The Playwright regression remains pending due earlier
loopback/MachPort restrictions. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-first-screen-enquiry-r3.json`.
The address was used only as a local test destination; no email or deployment
occurred. Owner/adviser usability and commercial, professional, privacy,
hosting and backup approvals remain open.

## Verify the homepage action across screen sizes — 2026-11-28

Direct local-browser measurements show the full enquiry action and closed-pilot
status disclosure within the first screen at 1280×720, 1024×768 and 390×844.
Frontend lint/typecheck and an isolated production build with the contact audit
passed. The automated Playwright regression remains unexecuted because the
environment blocked loopback binding and Chromium launch. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-first-screen-enquiry-r2.json`.
Independent usability and owner-approval gates remain open.

## Bring the pilot enquiry into the first screen — 2026-11-28

Homepage hero spacing now fits the private-pilot enquiry action and closed-pilot
disclosure in a local 1280×720 browser. Frontend lint, typecheck, isolated
production build and contact artifact audit passed. The new tablet/phone
Playwright regression is not yet verified because this environment blocked a
loopback test-server bind and Chromium launch. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-first-screen-enquiry-r1.json`.
Independent usability sessions and all owner approval gates remain open.

## Recheck financial modeling through both report routes — 2026-11-28

The fresh synthetic statement replay matched all **81 expected rows**, resolved
six overlaps and reconciled balance-sheet/cash-flow checks. The 37-page
valuation and 22-page credit paper passed their artifact audits. Historical
credit cash flow used net operating cash flow, not the pre-tax subtotal; the
three-year model's year-one balance sheet tied with zero difference. The four
focused financial suites passed (**111 passed**). Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-financial-model-source-to-report-r1.json`.
This does not replace unseen-layout validation, independent owner/adviser
sessions or hosted-pilot decisions.

## Put the pilot enquiry first on the homepage — 2026-11-28

When an enquiry contact is configured, the homepage's primary hero button now
opens the private-pilot scope discussion; with no contact it still leads to the
report list. The production contact remains hidden until explicitly approved.
Build, artifact audit, lint, typecheck and the two focused production browser
checks passed. A visual check confirmed the local development link; no email
was sent. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-11-28-production-enquiry-path-r1.json`.
Independent owner/adviser sessions and hosted-pilot decisions remain open.

## Keep the test enquiry address out of production — 2026-11-28

The pilot contact action is intended to let a prospective owner or adviser ask
about the operator-run private valuation pilot. The supplied address is for
local testing only: production hides the action unless a contact is explicitly
approved for public display, and the build scans server, static and standalone
artifacts for unapproved configured addresses. The production build and audit
passed; no address was recorded or found in the build artifacts.

The production browser suite passed **83 tests with 4 conditional skips**;
frontend lint and typecheck passed. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-production-contact-gate-r1.json`.
No message was sent. Independent owner/adviser acceptance, hosted security and
backup decisions, professional review and commercial approval remain open.

## Reverify source tax signs through full report compilation — 2026-11-28

The synthetic source-to-report verifier had expected expense-normalized tax
values after ingestion was changed to preserve source signs. The fixture now
checks the source's positive expense amount in financial review and the
valuation P&L deduction separately. Current replay matched **81 statement-
period rows**, reconciled six source overlaps, statement checks and both report
routes, and balanced the year-one scenario. The pilot fixture suite passed (**15
passed**) and the full backend suite passed (**1,095 passed, 1 skipped**). See
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-tax-direction-source-to-report-r1.json`.
Independent user acceptance and hosted-pilot approvals remain open.

## Preserve tax direction through earnings compilation — 2026-11-28

A parser-to-valuation probe found positive generic tax values were normalized
as expenses before the source caption could establish whether they were tax
benefits. The pipeline now preserves tax signs, the provider instructions retain
the original direction and label, and the valuation P&L table shows explicit
benefits positively, uses period-specific labels and withholds ambiguous
values. The focused six-suite run passed (**255 tests**) and the full backend suite passed (**1,094 passed,
1 skipped**). Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-11-28-tax-direction-r1.json`.
All fixtures were synthetic.

## Keep local demo API reloads inside backend source — 2026-11-28

The demo backend launcher now limits Uvicorn WatchFiles to `backend/`, so
changes under the virtualenv cannot repeatedly restart the API. Shell syntax
and diff checks passed; startup reported only the backend directory as watched.
The isolated smoke server could not bind a loopback port in this restricted
execution environment, so its health endpoint was not verified. The already
running local process needs one restart to use the updated launcher.

## Prepare a private-pilot privacy statement for review — 2026-11-28

Created an internal privacy statement draft for the current local,
operator-run valuation pilot. It explains the existing information flows and
clearly leaves the responsible entity, contact, provider locations, security,
retention and backup details open for owner/legal review. Official OPC and
New Zealand Legislation references were checked. The draft is not approved or
published and does not authorize intake. See `docs/pilot/PRIVACY-NOTICE-DRAFT.md`.

## Replay current source-to-report and modeling paths — 2026-11-28

Two fabricated annual accounts passed the current upload, extraction, source
review, reconciliation, valuation and credit routes. All **81 expected rows**
matched, six overlaps were resolved, liability maturity was preserved, and
cash-flow subtotals did not replace reported operating cash flow. Valuation
(37 pages) passed content/HTML/PDF audits; credit (22 pages) passed HTML/PDF
audits. The year-one balance sheet tied at NZ$807,564 with zero difference.
The backend suite passed (**1,086 passed, 1 skipped**). Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-fresh-synthetic-accounts-to-report-r3.json`.
The fixture contained no real client data; independent owner/adviser and hosted
pilot checks remain open.

## Exercise configuration-gated production flows — 2026-11-28

The full current production browser run passed 83 cases; its three default
skips were then run individually in opt-in configurations and also passed.
Together all **86 unique browser cases** passed, including fake-SMTP password
recovery, private-pilot sign-in and the closed-checkout route with payment
credentials absent. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-production-gated-paths-r1.json`.
No message was sent. Independent owner/adviser usability and hosted-pilot
gates remain open.

## Full production suite on the current marketing revision — 2026-11-28

The current standalone build and full production-browser suite passed: **83
passed, 3 configuration-gated skips** across desktop and mobile. The run
includes the homepage's scope-first wording, operator-labeled sign-in, financial
source traceability and models, report intake/viewing and release controls,
accessibility and responsive layouts. The configured enquiry link passed; no
email was sent. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-production-browser-regression-r2.json`.
Independent owner/adviser acceptance and hosted-pilot gates remain open.

## Clarify the closed-pilot homepage actions — 2026-11-28

Visual review caught homepage wording that suggested visitors prepare
statements even though uploads are closed, and generic sign-in labels that
didn't identify operator access. The call to action now says no records are
needed for an initial scope discussion, and header, closing and footer links
identify operator sign-in. The isolated production build and targeted browser
checks passed (**16 passed, 2 conditional skips**); lint and typecheck passed.
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-11-28-scope-first-copy-r1.json`.
No email was sent. Independent user acceptance and hosted-pilot gates remain
open.

## Production-mode browser regression — 2026-11-28

The optimized standalone Next.js build passed, followed by **83 passing tests
and 3 configuration-gated skips** across desktop and mobile. The production
suite rechecked the marketing/enquiry flow, financial review, source links,
balance-sheet/cash-flow modeling, valuation and credit intake, report access
controls, accessibility and mobile layouts. The configured enquiry link passed
without sending an email. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-production-browser-regression-r1.json`.
The skipped email-recovery, pilot-mode and checkout-disabled routes need opt-in
test configuration; independent user acceptance and hosted-pilot gates remain
open.

## Full owner/adviser browser regression — 2026-11-28

The isolated frontend suite passed **83 tests with 3 conditional skips** on
desktop and mobile. It exercised marketing and pilot enquiry, workspaces,
financial extraction/review, source-linked metrics, balance-sheet/cash-flow
scenarios, valuation and credit flow, report access controls, accessibility
and responsive layouts. The enquiry link used the configured test address;
no email was sent. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-full-browser-regression-r1.json`.
Password recovery, pilot sign-in routing and the checkout-disabled entry route
were skipped by configuration.
Independent user acceptance and hosted-pilot gates remain open.

## Trace historical analysis results to source pages — 2026-11-28

Owners can now expand the selected source lines behind historical working
capital, debt and cash-flow calculations and open each source at its statement
page. The UI follows the same preferred aliases as the model; if a conflict
choice changes before reconciliation, it hides those links until the model is
rechecked. Source-link and stale-link browser regressions passed (**2 passed**),
and frontend lint/typecheck passed. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-financial-metric-source-traceability-r1.json`.
No financial values or formulas changed. Independent owner/adviser sessions
and hosted-pilot approvals remain open.

## Clarify source-choice refresh in financial review — 2026-11-28

Changing a conflicting source dropdown immediately changed the selected source,
but calculated ratios stayed on the last checked source set until Continue
reran reconciliation. The review now says that explicitly and explains that
the calculation refreshes before the owner can proceed. Existing safeguards
still return the owner to review if the new selection reveals a related
conflict. Both targeted Playwright paths passed (**2 passed**), and frontend
lint/typecheck passed. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-11-28-review-source-choice-clarity-r1.json`.
No calculation logic changed; independent owner/adviser sessions and
hosted-pilot approvals remain open.

## Revalidate source-to-report, credit and scenario calculations — 2026-11-28

A fresh evidence-mode run processed two fictional annual statements through
extraction, source review, reconciliation, valuation, credit and the three-year
cash-flow/balance-sheet scenario. All 81 expected period/key rows matched,
six overlaps were resolved, and the statement checks reconciled. Both reports
passed artifact audits; the credit paper used the explicit NZ$155,000 FY2026
net operating cash flow. The year-one projected balance sheet tied at
NZ$807,564 with zero difference. Release controls blocked unpaid and
pre-review access and the synthetic watermark was present. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-fresh-synthetic-accounts-to-report-r2.json`.
The focused NZ market-library tests passed (**23 passed**), the full backend
suite passed (**1,086 passed, 1 skipped**), and frontend ESLint/TypeScript
checks passed. No live AI, real client records, payment or external message
was used. This does not replace independent owner/adviser testing or
hosted-pilot approval.

## Keep ambiguous provider mappings for review — 2026-11-28

The provider-backed confirmed-mapping safeguard now has explicit mismatch
and ambiguity regressions. A prior owner choice is applied only when statement,
section, caption, period/date and amount identify one matching deterministic
source line. Conflicting sections or mismatched amounts do not trigger silent
reclassification. Extraction-review tests passed (**23 passed**), the full
backend suite passed (**1,086 passed, 1 skipped**), and `git diff --check`
passed. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-11-28-provider-confirmed-mappings-r2.json`.
Fictional statements and mocked provider responses only; independent owner /
adviser sessions and hosted-pilot approvals remain open.

## Enforce owner-confirmed mappings on provider-backed uploads — 2026-11-28

A later provider response could reclassify a customer-confirmed source line or
count a line the owner had marked as supporting. Ingestion now checks provider
rows against deterministic source lines, including statement section, caption,
period and amount, before applying the saved owner choice. A synthetic
integration confirmed a custom revenue label moved from provider `other_income`
to `revenue`, the ignored duplicate was removed, and FY2029 financial review
contained NZ$1,100,000 revenue, NZ$220,000 EBITDA and no unresolved source-line
conflict. The extraction-review suite passed (**22 passed**), the full backend
suite passed (**1,085 passed, 1 skipped**), and `git diff --check` passed.
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-11-28-provider-confirmed-mappings-r1.json`.
All source figures were synthetic; hosted-pilot and independent-user gates
remain open.

## Make provider cash-flow conflict recovery discoverable — 2026-11-28

The API's safety response required owners to review every contributing source
line, but classified lines were hidden by default. The extraction-review panel
now reveals them automatically after this specific response while preserving
the owner's choices. A browser regression verified the owner could mark the
NZ$200,000 intermediate subtotal as supporting and retry with the NZ$130,000
final total (**1 passed**). Frontend ESLint, TypeScript, isolated Next.js
production build and `git diff --check` passed. The full isolated development
browser suite passed (**81 passed, 4 conditional skips**) across marketing,
accessibility, sign-in, owner/adviser workflows, statement review, modelling,
reports and mobile layouts. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-cash-flow-review-recovery-r1.json`.
This test used synthetic data; independent owner/adviser sessions and
hosted-pilot approvals remain open.

## Block partial provider cash-flow remaps — 2026-11-28

A provider-classified source line that the local text reader could not
reproduce could be lost when another line in the same category was manually
reclassified. Provider rows are now matched by statement, section and
normalized caption; the API blocks the correction until all contributing
source lines are classified together. Regression coverage confirms a rejected
correction leaves the NZ$200,000 source value and confirmed-mapping table
unchanged, while marking the subtotal ignored and assigning the NZ$130,000
final operating-cash total succeeds. The extraction-review suite passed (**21
passed**), full backend tests passed (**1,084 passed, 1 skipped**), and
`git diff --check` passed. Existing Starlette/httpx deprecation warning remains.
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-11-28-provider-cash-flow-safeguard-r1.json`.

## Respect liability maturity context in statement extraction — 2026-11-28

Synthetic balance-sheet cases exposed generic provisions, accruals, employee
entitlements, deferred revenue, contract liabilities and other liabilities as
labels whose maturity depends on the statement section. The rule reader now
uses explicit current/non-current liability headings and leaves unsectioned
generic lines unmapped for review. Explicit current/non-current captions map
directly. The provider extraction prompt follows the same rule. Focused tests
passed (**62 passed**); the full backend suite passed (**1,080 passed, 1
skipped**) with one existing Starlette/httpx deprecation warning. These
regressions use synthetic statements.

## Verify liability maturity through compiled reports — 2026-11-28

The isolated evidence-mode verifier uploaded fictional statements containing
current provisions and contract liabilities plus non-current provisions. All
81 expected statement-period rows matched across three years; six overlapping
period conflicts were resolved. FY2026 grouped other current liabilities were
NZ$40,000 and other non-current liabilities NZ$20,000. The valuation summary
preserved both balances; the credit paper showed NZ$120,000 operating working
capital. Both generated report artifacts passed their audits, and the selected
year-one balance sheet balanced at NZ$807,564. The backend suite passed
(**1,080 passed, 1 skipped**) before this verifier-fixture-only extension; the
verifier itself passed afterward. No real records or external messages were
used. Detailed summary: `docs/pilot/VERIFICATION-RESULTS-2026-11-28-liability-r1.json`.

## Keep cash-generated subtotals out of operating cash flow — 2026-11-28

A synthetic cash-flow statement exposed “Cash generated from operations” being
treated as final operating cash flow. It is now left unmapped as an intermediate
subtotal; only an explicit net operating cash-flow line populates the model.
This avoids using a pre-tax figure as operating cash flow in the credit paper.
Focused extractor/prompt tests passed (**64 passed**), the full backend suite
passed (**1,082 passed, 1 skipped**) with the existing deprecation warning, and
the expanded synthetic upload-to-report verifier passed across 81
statement-period rows. The generated FY2026 credit table used NZ$155,000 net
operating cash flow and not the NZ$180,000 subtotal. No real data or external
messages were used. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-11-28-cash-flow-r1.json`.

## Make cash-flow reclassification available to owners — 2026-11-28

Source review previously exposed manual categories only for P&L and balance
sheets. It now includes all cash-flow categories; confirmed corrections update
the extracted statement rows. The UI explains that “Cash generated from
operations” may be an intermediate subtotal and opens review for that item.
The extraction-review API suite passed (**20 passed**), the full backend suite
passed (**1,083 passed, 1 skipped**), frontend lint/typecheck and a disposable
Next production build passed, and the targeted browser review passed (**1
passed**). Verification data is fictional. Details:
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-cash-flow-review-r1.json`.

## Preserve asset liquidity context in statement extraction — 2026-11-28

A synthetic balance-sheet probe showed generic “Other assets” classified as
current assets even under a non-current-assets section. The reader now uses
explicit statement context for generic other assets, prepayments, other
receivables, accrued income, contract assets and investments; without that
context, it leaves them unmapped for review. Explicit current/non-current
account captions remain mapped. The AI extraction prompt follows the same
rule. This protects current-asset reconciliation and working-capital inputs
from inferred liquidity. Focused tests passed (**58 passed**); the full backend
suite passed (**1,076 passed, 1 skipped**) with one existing Starlette/httpx
deprecation warning.

## Correct SME drawings and director-fee extraction — 2026-11-28

A synthetic P&L probe exposed that owner drawings and director fees shared the
`operating_expenses` total key. A line appearing after the subtotal could
replace the reported total and flow into the compiled valuation P&L. Owner
drawings now remain unmapped for human review; director fees are retained as
other operating expense detail. The provider extraction prompt prohibits
counting owner drawings as P&L costs and distinguishes fee detail from totals.
Tests assert the line mappings and final compiled P&L table. Focused extraction
and compiler tests passed (**55 passed**); the full backend suite passed (**1,072
passed, 1 skipped**) with one existing Starlette/httpx deprecation warning.
Independent first-time user sessions and hosted/commercial pilot approvals
remain open.

## Recheck the complete local owner/adviser journey — 2026-11-28

The current workspace passed the full backend suite (**1,070 passed, 1
skipped**), frontend ESLint and TypeScript checks, and the complete
development-browser suite (**80 passed, 4 conditional skips**) using a
disposable frontend/backend and synthetic database. Coverage included owner
and adviser workspaces, admin controls, pilot/marketing pages, statement source
review, currencies and units, balance-sheet and cash-flow modeling, valuation
and credit journeys, generated-report viewing and mobile layouts. The restored
source-choice regression passed within the full suite. The browser services,
test database and uploads were isolated under `/private/tmp` and stopped after
the run. The existing local pilot server was not changed.

The standalone production build also compiled successfully from the isolated
copy. The restored-source regression passed against the production build (**1
passed**), confirming that the fix is present outside development mode.

This verifies local synthetic journeys. It does not replace first-time
owner/adviser sessions or authorize intake of client records. Approved service
and privacy terms, hosted security, off-device backup and recovery approval
remain open.

## Re-run parser-fixed statements through valuation and credit reports — 2026-11-28

After fixing date-heading false positives and common “service receipts” and
“operating expenses” labels, a fresh isolated verifier processed two synthetic
statement packs through extraction, source reconciliation, financial scenario,
valuation and credit generation. All 78 expected statement-period rows
matched, six overlapping-year conflicts were resolved, and historical checks
reconciled. Valuation (37 pages) and credit (22 pages) content/HTML/PDF audits
passed. The year-one scenario balance sheet tied at NZ$807,564 with NZ$171,204
closing cash and 3.9373x modeled cash-available debt service coverage. The
separate mobile review stopped before report generation. Focused tests passed
(**41 passed**) and the full backend suite passed (**1,070 passed, 1
skipped**). No provider, payment, SMTP or real client data was used; no email
was sent. Commercial and hosted-pilot gates remain open. Details:
`docs/pilot/VERIFICATION-RESULTS-2026-11-28-parser-r1.json`.

## Re-run fictional annual accounts through the live mobile review — 2026-11-28

The local evidence-mode upload found a year-end heading offered as an account
line and two common P&L labels left unmapped. The extractor now omits year-end
headings and maps service receipts and operating expenses. A regression covers
the P&L, balance sheet and cash-flow statements. On mobile, the source review
showed the required scale confirmation, then the historical balance-sheet and
cash-flow model, and it held conflicting overlapping-year figures for source
selection. No report was generated; the test used fictional accounts in an
isolated temporary store with payments, SMTP and provider extraction disabled.
Focused extraction/upload tests passed (**41 passed**) and the full backend
suite passed (**1,070 passed, 1 skipped**). One existing Starlette/httpx
deprecation warning remains. Independent owner/adviser sessions and hosted
pilot approvals are still open.

## Confirm current hosting state — 2026-11-28

A read-only Netlify inventory found no AccountIQ project, and the repository
has no deployment manifest or hosted-backend configuration. No hosted URL was
available from the project state to test. Browser checks use a local standalone-production build;
the pilot backend is loopback-only and customer intake is closed. Hosting,
data-processing, access-control, and off-device recovery decisions remain
before real customer use.

## Fix accessibility findings across public and owner-entry pages — 2026-11-28

An axe scan found two serious accessibility issues: the sample guide's
horizontally scrolling tables lacked keyboard focus, and wizard navigation
links had only **3.02:1** contrast on the dark header. Added caption-named,
keyboard-focusable sample-table regions with visible focus outlines and changed
wizard links to high-contrast underlined text with visible focus. Added a
persistent axe-core Playwright test for the homepage, pilot offer, sample guide,
login, account, workspace and wizard at desktop and phone widths. Accessibility
and responsive production tests passed (**9 passed**); all fourteen scans had
**0 violations** for WCAG 2.0/2.1/2.2 A/AA and best-practice rules. Lint,
typecheck and production build passed. A dedicated wizard-link contrast check
also passed (**1 passed**). This is not a full WCAG audit or
assistive-technology test.

Extended axe to generated valuation and credit reports. The valuation scan
found invalid description-list notes in 17 panels, mobile report tables without
keyboard focus, low-contrast labels over blue revenue bars and inline source
links without underlines. Notes now use valid `dd` elements; wide report,
method-selection and cover-snapshot tables now have labelled,
keyboard-focusable scroll areas with visible focus. Bar values use a white
contrast chip and report links are underlined at rest. Both reports regenerated
from source-confirmed annual statements passed axe at desktop and 390px with
zero violations; the credit viewer also passed the mobile page-overflow check.
Report viewer/rendering/quality tests passed (**241 passed**); frontend lint
and typecheck passed; and the full standalone-production browser suite passed
with both report scans (**79 passed, 4 conditional skips**). Automated coverage
remains scoped, not a full WCAG audit.

## Revalidate source-confirmed annual statements and report accessibility — 2026-11-28

The current source-based verifier processed three signed annual statements,
extracted 30 rows per file, kept NZD source-identified and whole-dollar scale
confirmed per file, and reused 18 confirmed classifications. Valuation (37
pages) and credit (23 pages) HTML/PDF expectations passed. The freshly generated
HTML reports both passed axe at desktop and 390px with zero violations. No live
AI provider, payment, or email was used. Owner-only evidence is under
`/private/tmp/accountiq-wayne-market-readiness-20261128-a11y-r1/` (directory
0700; report files 0600).

## Verify the complete synthetic report chain after reader fixes — 2026-11-28

Re-ran the isolated statement-to-report verifier against the changed renderer:
two fictional annual PDFs, **78/78** expected statement-period rows, six
resolved conflicts, reconciled statement checks, and passing valuation (37-page)
and credit (22-page) HTML/PDF audits. The first-year projected balance sheet
ties at NZ$807,564 with a zero balance check. Payment and SMTP were disabled;
no message was sent. ESLint and TypeScript checks passed. Owner-only evidence
is under `/private/tmp/accountiq-pilot-verification-20261128-report-a11y-r1/`.

## Recheck the synthetic statement-to-report chain — 2026-11-28

A fresh `scripts/verify_pilot.py` run processed two fictional annual-account
PDFs through extraction, source-line verification, reconciliation, financial
analysis, three-year cash-flow and selected balance-sheet modeling, valuation
and credit generation, release controls, and HTML/PDF rendering. Expected
statement rows matched, all balance-sheet and cash-flow checks passed, and six
source conflicts were resolved. The year-one projected balance sheet balanced
at NZ$807,564; closing cash was NZ$171,204; modeled cash-available debt-service
coverage was 3.9373x. Valuation content/HTML/PDF and credit HTML/PDF audits
passed. No payment or email was sent. Synthetic evidence and its test operator
credential are stored under `/private/tmp/accountiq-pilot-verification-20261128-market-readiness/`
with directory/file modes 0700/0600.

## Revalidate the full standalone production journey — 2026-11-28

Frontend lint, TypeScript checks, and production build passed. The complete
standalone-production browser suite passed (**79 passed, 4 conditional skips**)
with synthetic data. It covered owner/adviser workspaces, client separation,
source-line review, currency/unit safeguards, financial scenario modelling,
valuation and credit intake, report viewing, access controls, public samples,
and mobile layouts, including the new axe and contrast checks. All fourteen
axe route/viewport scans had zero violations. The build had
`NEXT_PUBLIC_PILOT_ENQUIRY_EMAIL` blank; scans of `.next/server`,
`.next/standalone`, and `.next/static` found no local test contact.

A separate pilot-mode production build used the supplied local test address;
focused marketing/pilot checks passed (**11 passed, 1 expected role-specific
skip**), including the exact email-draft target and phone/desktop layout. No
mail app opened and no message was sent. The workspace was rebuilt with the
public contact blank afterward, and a fresh scan found no address in the three
production output directories.
Independent owner/adviser sessions and hosted-pilot approval remain open.

## Restore encrypted backups at a replacement location — 2026-11-28

Made encrypted pilot backups portable across a replacement data root. Restore
keeps the database's nested relative path, verifies each stored source document
maps to an archived PDF, rewrites `documents.filepath` only after authenticating
and hashing the archive, and removes the backup manifest from the restored live
store. Backup creation now refuses missing or external document references.
The focused operator suite passed (**12 passed**) and the full backend suite
passed (**1,069 passed, 1 skipped**), with the existing Starlette/httpx warning.
Legacy plaintext backups without source-path metadata still require their
original location. Approved off-device storage, retention, and a recovery drill
remain open; no customer records or external storage were used.

## Add authenticated encrypted local backup and guarded restore — 2026-11-28

Replaced new plaintext backup creation with a single-file Scrypt/AES-256-GCM
archive. The SQLite online snapshot, source PDFs, report exports, erasure log
and authenticated hash manifest are encrypted together. Restore authenticates
the archive before extraction, checks hashes and SQLite integrity, rejects
unsafe paths and symlinks, and requires the original data path to be empty.
The operator CLI now accepts and consistently uses the launcher's optional
nested database path for account setup, erasure, backup and restore; restore
rejects mismatches against the authenticated path.
Legacy plaintext backup directories remain restorable for migration, including
older manifests without source-path metadata after explicit operator target
confirmation. Focused
operator verification passed (**11 passed**), including round-trip, wrong
passphrase, tamper rejection without partial files, permissions and legacy
restore. Off-device storage approval, schedule, expiry, and an independent
recovery test remain open; no client data or external backup provider was used.
The full backend suite passed (**1,068 passed, 1 skipped**) with the existing
Starlette/httpx deprecation warning.

## Re-run production acceptance, model-to-report and narrative-source checks — 2026-11-28

Fixed two credit-report defects exposed by the full browser suite: the
deterministic 20% EBITDA downside stress was rejected as an unsupported
percentage, and report compilation replaced management's detailed funds flow
with a facility-only schedule. The validator now accepts the downside
percentage only when a complete cash budget reproduces it; the management
funds-flow table is checked against intake and retained beside the compiled
facility schedule. The failing adaptive-credit browser case now passes in both
development and standalone production.

At that browser acceptance checkpoint, backend pytest reported **1,056 passed,
1 skipped**; development browser
suite **75 passed, 4 skipped**; standalone-production browser suite **75
passed, 4 skipped**; lint, typecheck and production build passed. The
production E2E build ran from an isolated copy with the local enquiry address
unset; scanning the built `.next` tree found no copy of the test address. The
workspace production output was rebuilt with that public setting empty; stale
`.next/dev` cache files from an earlier local run were removed and a scan found
no contact anywhere in the resulting `.next` tree. The ignored `.env.local`
test setting remains for local enquiry-link checks. The synthetic
source-to-report verifier matched all 78 expected rows, reconciled
balance-sheet and cash-flow statements, balanced its year-one projected
balance sheet and passed both report audits.

The focused public marketing and private-pilot Chromium suites also passed
(**11 passed, 1 expected pilot-mode skip**) using a fresh temporary E2E database
and frontend port 3001 after the default-port readiness check timed out. The
configured local enquiry link and mobile/desktop warning layout passed; no
message was sent. See `docs/usability-acceptance.md` and
`docs/pilot/READINESS.md` for scope and remaining user-session gates.

The owner-wizard model subset then passed **10 additional browser tests** on a
fresh temporary database, covering linked cash, debt and balance-sheet outputs,
same-file EBITDA bridges and source-mismatch withholding. These runs used
synthetic fixtures and did not receive customer records.

The collapsed scenario control was clarified to tell owners that it models
income, cash flow and selected balance-sheet outputs. The nine owner-model
browser cases passed after the copy change; a mobile browser test also expanded
the model at phone width with no horizontal overflow. Frontend lint and
typecheck passed. This improves discoverability but does not replace the
planned independent owner/adviser comprehension sessions.

The standalone production build and full browser suite passed in an isolated
copy with the local test contact excluded (**75 passed, 4 conditional skips**).
A separate pilot-mode production build with the supplied local test contact
passed all **10** marketing/pilot checks, including closed registration,
pilot proposal routing and the exact email-draft destination. No message was
sent; both temporary production runs used synthetic E2E data.

A fresh full-route synthetic verifier again matched all **78** statement rows,
resolved six conflicts, reconciled the statements and generated valuation and
credit reports with passing content, HTML and PDF audits. The year-one balance
sheet balanced at NZ$807,564. I rendered credit-paper pages 10–12 and confirmed
the new historical-DSCR status row fits and reads clearly on page 11. Evidence
is in the owner-only `/private/tmp/accountiq-pilot-verification-20261128-full-replay-r2/` folder; it contains generated test credentials and must stay private.

Testing a scanned three-statement pack exposed a missed “Current portion of
long term debt” synonym: the value stayed unmapped and left a NZ$20,000 current-
liability check difference. The rule extractor now maps that label to
short-term debt. The OCR ingestion regression and rule-extractor suites passed
(**34 passed**), followed by a full backend run (**1,066 passed, 1 skipped**).
The regression now also sends reconciled rows into the deterministic credit
compiler and checks NZ$20,000 short-term debt, NZ$100,000 long-term debt and
NZ$120,000 total gross debt with the source date. The focused ingestion and
credit-prompt suites passed (**55 passed**).
A new full-route replay at `/private/tmp/accountiq-pilot-verification-20261128-full-replay-r3/`
passed again with 78/78 rows and all report audits clear.

A new adversarial regression found that a sentence with two monetary amounts
and one statement metric validated only the nearest amount. Credit narrative
validation now maps each monetary claim to its nearest labelled statement line
and explicit annual period. The same check covers historical valuation
financial-performance, ratio and balance-sheet commentary, keeps normalised
EBITDA separate from reported EBITDA, and excludes forward DCF claims. These
checks apply to named metrics with explicit annual periods in selected report
sections. Also removed a misleading “Historical DSCR by year” prompt series
that compared historical EBITDA with the current proposed facility's debt
service. The prompt marks historical DSCR unavailable without supported
historical cash available and scheduled principal/interest, and numeric
historical-DSCR claims are rejected. The proposed-facility figure is labelled
an EBITDA debt-service proxy. The current full backend suite is **1,066
passed, 1 skipped**. A fresh fictional source-to-report replay at
`/private/tmp/accountiq-pilot-verification-20261128-credit-coverage-labels`
matched all 78 statement rows, reconciled source statements, balanced the
year-one forecast balance sheet, and passed valuation and credit artifact
audits.

The quarterly index continues to point at immutable snapshot
`nz-market-intelligence-2026-q4-2026-11-27-r2`; no newer scheduled source
release was due on 28 November. Regenerated the sector-review HTML and passed
the market-intelligence and sector-library tests (**23 passed**).

Independent owner/adviser sessions, privacy/legal decisions, approved terms,
retention, encrypted backups, provider review and hosted-pilot operation
remain open. No client records, messages, deployment or commit were involved.

## Prepare an owner privacy and data-handling decision sheet — 2026-11-27

Documented the private pilot's current local storage, evidence-mode website
retrieval, default local extraction, explicit OpenAI extraction opt-in,
restrictive permissions, unencrypted-backup limitation, company-erasure
boundaries and test-only public contact setting in
`docs/pilot/PRIVACY-DECISION-SHEET.md`. The draft links official OPC guidance
for IPP 3, new IPP 3A (effective 1 May 2026), IPP 5, IPP 9, IPP 12,
third-party providers and breach handling. It sets no retention period and is
not a publication-ready privacy statement. Owner decisions, professional
privacy/legal review, encrypted backup, retention and hosted security remain
open. Documentation-only change; no tests run.

## Verify private-pilot enquiry and company erasure scope — 2026-11-27

The provided local pilot contact is present only in ignored `web/.env.local`.
A focused Chromium check verified that the homepage and pilot offer render the
configured email-draft link and safety instructions; it did not open an email
app or send a message. This is local test configuration, not a production
deployment. An isolated private-pilot browser run passed (**11 passed, 1
expected skip**), including the sample PDFs, qualified offer, closed intake and
checkout, and pilot-mode sign-in route.

The current signed annual-account replay could not calculate equity value
because total interest-bearing debt was incomplete and had no extracted cash-
flow statement periods. Focused owner-browser checks passed (**2 passed**): the
debt flow asks the owner to confirm debt and cash before calculating equity,
while the financial review says historical cash generation is unavailable and
requests a cash-flow statement or supported budget. These browser checks used
fixtures; they do not add a valuation result to the annual-account replay.
Two credit-paper regressions also confirm historical cash-flow analysis remains
unavailable and the repayment source stays unconfirmed until a supported cash
budget is provided.

An earlier same-day verification JSON reported outdated test totals and scenario
balances. It was preserved unchanged; revision 2 now points to the current
owner-only synthetic run and was checked against its saved verification artifact.

The company-erasure audit found that same-user confirmed mappings could be
deleted by matching a target company's label even when the mapping's source
document belonged to another retained company. Erasure now counts and deletes
only mappings explicitly sourced from the target company's documents. A
regression verifies the other company's mapping survives. Mappings without
source-document provenance are counted in preview when their statement and
label match; erasure stops until the operator explicitly chooses their
disposition. The `--delete-unlinked-mappings` opt-in is counted in the audit
log and leaves other companies' financial records untouched. The operator
suite passed (**9 passed**) and the full backend suite passed (**1,052 passed,
1 skipped**) with one existing Starlette/httpx deprecation warning.

Independent owner/adviser sessions, approved retention and encrypted backup
arrangements, professional review authority, service/legal terms and secure
hosted-pilot operation remain open.

## Clarify fictional sample wording and recheck the marketing journey — 2026-11-27

The homepage hero link said “See a real report format” while the destination
contains fictional businesses and invented figures. It now says “See a sample
report format,” and a browser regression confirms the link reaches the sample
section and the fictional-data disclosure is visible. The isolated standalone
production build succeeded. Desktop marketing and responsive checks passed
(**12 passed, 1 pilot-mode-only skip**); the dedicated mobile project passed
(**3 passed**). Frontend lint and typecheck passed. The configured local enquiry
link was verified without opening a mail app or sending a message.

This copy correction reduces the chance that prospective owners or advisers
mistake a demonstration for client work. It does not validate actual user
comprehension; the planned owner/adviser sessions and hosted-pilot approvals
remain open.

## Re-run statement-to-report chain and inspect generated PDFs — 2026-11-27

A fresh run of `scripts/verify_pilot.py` used two fictional annual PDFs through
the real upload, extraction, statement review, reconciliation, model,
valuation, credit, release and download routes. All **78/78** expected unique
statement/period/key rows matched to the fixture within one cent; six conflicts
were resolved and all statement, cash-flow and balance-sheet checks reconciled.
The 37-page valuation passed content, HTML and PDF audits; the 22-page credit
paper passed HTML and PDF audits. The selected year-one scenario tied
NZ$807,564 of assets to NZ$267,000 liabilities plus NZ$540,564 equity, with
NZ$171,204 closing cash and 3.9373x modelled cash-available debt-service
coverage. Unpaid and pre-review access stayed blocked and the synthetic release
watermark was verified.

Eight representative pages across the two generated PDFs were rendered and
visually checked for clipping, overlap, table legibility, headings and footer
placement; no layout defect was found. Evidence is owner-only under
`/private/tmp/accountiq-pilot-verification-20261127-owner-market-readiness/`.
Provider, SMTP, payment and external messages were disabled. This confirms the
synthetic path only; unseen statement formats, independent owner/adviser
comprehension and professional review remain unverified.

## Recheck owner modeling and report flows in development and production — 2026-11-27

The financial scenario UI and source-matching guards passed 10 focused browser
cases. The full owner wizard and report-viewer set passed (**43 passed, 1
intentional skip**), and backend financial-scenario / financial-metrics tests
passed (**52 passed**). Frontend typecheck and lint passed. An in-workspace
production build stalled in the synced `.next` packaging tree, so it was stopped
and successfully rebuilt from an isolated `/private/tmp` source copy without
the ignored local enquiry setting. The standalone production scenario and
report-viewer checks passed (**2 passed**), and a scan confirmed the local test
email is absent from production server and static output.

These automated checks cover statement source alignment, period/currency
warnings, conflict withholding, saved scenarios, balance-sheet/cash-flow
roll-forwards and report access. No new product defect surfaced in these paths.
They do not replace the planned owner/adviser sessions or professional review;
provider-backed generation, hosted controls and commercial approvals remain
open.

## Bind selected credit narrative labels to computed metrics — 2026-11-27

The credit narrative validator now binds selected named claims (including
requested facility, gross debt ceiling, DSCR, interest cover, security value,
and debt service) to their corresponding deterministic values and scenario.
Regressions reject an invented amount/rate, cash-flow sign reversal, and
supported values attached to the wrong tested label, while accepting a
correctly labeled rate-stress case. The focused report/viewer/rendering suite
passed (**238 passed**) and the full backend suite passed (**1,050 passed, 1
skipped**). A synthetic upload-to-PDF replay passed with 78/78 source rows
matched and valuation/credit artifact audits clear; evidence is at
`/private/tmp/accountiq-pilot-verification-20261127-credit-case-audit/`.

Semantic binding covers selected labels and is not a complete audit of all
possible prose or claims; human review remains required. The customer failure
message preserves saved inputs and explains what to review without exposing
internal section names.

## Keep generated credit-paper tables tied to Python calculations — 2026-11-27

An audit found that several credit-paper tables were instructed to copy
Python-calculated figures but were not compared against them before saving.
The report compiler now writes the deterministic schedules into the generated
report and validates their exact values, including historical cash flow,
leverage ratios, debt reconciliation, and debt capacity. Tampering regressions
cover every calculated credit-paper table. Focused suites passed (**195
passed**); the full backend suite passed (**1,044 passed, 1 skipped**).

A fresh isolated fictional-PDF replay again matched **78/78** source rows,
reconciled six conflicts and statement checks, and passed valuation/credit HTML
and PDF audits. The 37-page valuation and 22-page credit paper were generated;
the selected scenario balance sheet tied at NZ$807,564. No provider, payment,
client data or external message was used. First-time-user comprehension,
professional/lender review, approved terms and hosted operation remain open.

## Surface reported debt-component variances in credit papers — 2026-11-27

The statement-review layer now checks a reported total-debt figure against
current and non-current components when the source date and currency match.
Material differences appear as a review variance in the compiled credit-paper
balance-sheet table. Comparisons are withheld with a reason when periods or
currencies do not match. Regression coverage verifies calculation, withholding,
and report compilation. Focused suites passed (**112 passed**) and the full
backend suite passed (**1,043 passed, 1 skipped**).

The broader synthetic upload-to-report and browser checks remain as documented
below. Independent owner/adviser review, reviewer authority, approved terms,
hosted security, retention/deletion and backup remain open before real pilot
work; no hosted deployment has been verified.

## Rerun statement models, report routes, and pilot journeys — 2026-11-27

The current synthetic verifier passed through the real upload, statement
review, financial model, valuation and credit generation, and operator release
routes. All **78/78** expected source rows matched within one cent, six
conflicts were resolved, statement and cash-flow checks reconciled, and the
three-year scenario balanced year one at NZ$807,564 with zero difference. The
37-page valuation and 22-page credit paper passed content, HTML, and PDF
audits. The exact credit-pilot calculation outputs matched their FY2026 source
balances. Browser tests passed for the regular-access marketing/pilot journey
(**16 passed, 1 expected skip**) and private-pilot mode (**4 passed**). The
email test used the supplied local target without opening a mail client or
sending a message. See `docs/accounts-to-report-acceptance.md` and
`docs/pilot/READINESS.md`.

No launch claim is made: independent owner/adviser testing, provider-backed
operation, hosted security, reviewer authority, approved terms, retention, and
backup remain open.

## Reconcile credit working capital and refresh official market context — 2026-11-27

The credit paper now withholds operating working capital and NTOA when
identified current-asset or current-liability components exceed (or otherwise
fail to reconcile with) their reported aggregate by more than 1%. The report
table carries a concise reconciliation warning; tests verify the compiled
paper does not retain unsupported values. Report-prompt/reconciliation tests
passed (**84**); quarterly market intelligence and sector library tests passed
(**23**); the full backend suite passed (**1,039 passed, 1 skipped**).

The quarterly index now points to immutable snapshot
`nz-market-intelligence-2026-q4-2026-11-27-r2`. Stats NZ LCI annual wage growth
(2.1% to September 2026) and its nine-quarter history were added for payroll
stress context. Existing macro sources and all eight sector-scale entries were
rechecked; the previous snapshot remains intact. September 2026 BFD is due 8
December, and 2026 ECE factsheets remain unavailable. The sector research
review HTML was regenerated.

Commercial release is still not approved. Independent owner/adviser feedback,
reviewer authority, approved service terms, secure hosted intake/storage,
retention/deletion, encrypted off-device backup, and production operation
remain unresolved.

## Withhold selected balances for an unfunded cash shortfall — 2026-11-27

A stress case with NZ$280,000 negative closing cash still produced a
mathematically balanced selected balance sheet by treating negative cash as an
asset. The scenario now withholds the balance-sheet schedule when any year has
negative closing cash, while retaining the income/cash-flow forecast and the
explicit funding alert. Verification passed: 28 scenario tests, 137
scenario/wizard endpoint tests, full backend **1,035 passed / 1 skipped**,
focused development and standalone-production browser runs, TypeScript and
ESLint. See `docs/financial-modeling.md` and `docs/pilot/READINESS.md`.

## Reconcile gross operating working capital in scenario balances — 2026-11-27

The optional three-year scenario previously used changes in net operating
working capital as gross asset movements and kept gross operating current
liabilities fixed. It now validates opening operating current assets and
liabilities against net working capital, accepts separate forecast ratios,
reconciles their movements to the cash-flow assumption, and withholds only the
selected balance-sheet projection when these inputs do not reconcile. Gross
balances and net working capital are displayed separately. Scenario / wizard
tests passed (**136**), full backend passed (**1,034 passed, 1 skipped**), full
development browser suite passed (**75 passed, 3 intentional skips**), and full
standalone production browser suite passed (**74 passed, 4 intentional skips**).
The configured private-pilot enquiry checks passed in development. The fresh
synthetic upload-to-report verifier now supplies gross working-capital
components from statement values; it matched 78/78 rows, passed valuation and
credit audits, and balanced the revised scenario at NZ$807,564. See
`docs/financial-modeling.md`, `docs/accounts-to-report-acceptance.md` and
`docs/pilot/READINESS.md`.

## Refresh the quarterly New Zealand intelligence index — 2026-11-27

`sector_reports/quarterly/index.json` now points to the immutable
`nz-market-intelligence-2026-q4-2026-11-27` snapshot. The primary-source check
found no newer numeric observation or revision than the 26 November snapshot;
the new version records its 27 November source check without changing the
prior files. Latest references are CPI and unemployment through September,
GDP through June, migration through September, population at 30 September,
trade through October, BFD through June, and the 2025 ECE census. The next BFD
release is scheduled for 8 December; 2026 ECE structural factsheets remain
unavailable. The sector research review HTML was regenerated. Focused market
and sector-library tests passed (**21 passed**); the full backend suite passed
(**1,032 passed, 1 skipped**). See the snapshot's source periods and release
warnings for details.

## Restrict private-pilot files and backups — 2026-11-27

The loopback pilot launcher now uses `umask 077`, restricts the pilot data
directory and database parent to owner-only access, and refuses database paths
outside the data store or a symlinked database file. The offline operator tool
uses the same umask and sets completed backup directories to `0700` and files
to `0600`. The backup/launcher tests ran under a permissive umask and passed;
the pilot-operator suite passed (**7 passed**), including a rejection check for
symlinked database paths. The full backend suite passed (**1,032 passed, 1
skipped**) with one existing Starlette/httpx deprecation warning. This is local
file-access hardening, not encryption or hosted-storage validation. See
`docs/pilot/OPERATOR-RUNBOOK.md` and `docs/pilot/READINESS.md`.

## Lock down real-account replay evidence and revalidate signed statements — 2026-11-27

The actual-account acceptance script now creates owner-only evidence directories
and files using a restrictive umask. A regression passed under a permissive
caller umask. A fresh run processed three signed Wayne Scott annual statement
PDFs for years ended 31 March 2023–2025. It correctly blocked on unidentified
units until visual source review confirmed NZD and nearest-dollar presentation
on each exact statement. The rerun completed with 158 financial-review rows, no
unresolved conflicts, 18 reused mappings and passing valuation/credit reports.
Visual checks confirmed the valuation bridge and the credit report's incomplete-
debt and no-headroom qualifications. Evidence is owner-only in
`/private/tmp/accountiq-current-wayne-20261127-confirmed/`. No provider, SMTP,
outbound message or deployment was used. See
`docs/accounts-to-report-acceptance.md` and `docs/pilot/READINESS.md`.

## Polish and verify forecast schedule currency display — 2026-11-27

The valuation PDF's mid-case forecast schedule previously rendered raw numeric
values with decimal places. The report-ready schedule now uses the same
whole-dollar currency formatting as the surrounding valuation tables. Visual
review of regenerated page 29 confirmed the corrected presentation. A fresh
fictional upload-to-report run again matched 78/78 expected statement rows,
passed reconciliation and scenario checks, and produced audited valuation and
credit PDFs. The complete backend suite passed (**1,030 passed, 1 skipped**);
focused valuation/report/PDF tests passed (**202 passed**). See
`docs/accounts-to-report-acceptance.md` and `docs/pilot/READINESS.md`.

## Reverify statement reading, modelling and report release — 2026-11-27

A fresh `scripts/verify_pilot.py` run used two fictional PDFs through the actual
upload, extraction, reconciliation, report, release and download routes. All 78
statement/period/key rows across FY2024–FY2026 matched the fixture within one
cent, with 78 unique keys and no duplicates. Balance-sheet identities and
component checks passed. The modelled year-one balance sheet tied to zero, with
NZ$171,204 projected closing cash and 3.9373x cash available for modelled debt
service. The 37-page valuation and 22-page credit paper passed their content,
HTML and PDF audits. Pre-release access stayed blocked; the synthetic
watermark was verified. Evidence is stored in the owner-only directory
`/private/tmp/accountiq-pilot-verification-20261127-finalcheck-private/`.
SMTP was unavailable and no external message was sent. See
`docs/accounts-to-report-acceptance.md` and `docs/pilot/READINESS.md`.

## Complete the full financial-product browser retest — 2026-11-27

The full production E2E run revealed two test gaps: the optional-email test
timed out before checking that the link was absent, and the admin-settings test
expected pilot-local extraction while the ordinary E2E backend was in provider
mode. The marketing test now counts the link first; E2E pilot and extraction
opt-in settings are explicit; and the admin assertion matches the selected
mode.

Verification passed: backend **1,030 passed, 1 skipped** (one existing
Starlette/httpx deprecation warning); ESLint and TypeScript; full development
browser suite **74 passed, 4 intentional skips**; and full standalone
production build/browser suite **74 passed, 4 intentional skips**. The
production build ran in an isolated temporary AccountIQ copy because the
synced-workspace `.next` directory contained duplicate generated paths and
stalled the Next build. The copy omitted ignored local contact settings. Two
focused tests also verified the exact test mailto target and the CTA note below
the button at 390px and 1,280px. No email or deployment occurred. See
`docs/pilot/READINESS.md` and `docs/usability-acceptance.md`.

## Fix private-pilot enquiry layout — 2026-11-27

Separated the optional mailto call-to-action from its safety note after a
visual review found overlap risk. The focused Playwright regression confirms
the note stays beneath the link at 390px and 1,280px widths, and a second test
checks the configured mailto target (**2 passed**). The supplied test contact
remains only in ignored `web/.env.local`; it was not clicked and no email was
sent. The final production build was made without that contact and its public
bundles were checked. No deployment occurred. See `docs/pilot/READINESS.md` and
`docs/usability-acceptance.md`.

## Add account recovery and isolate backend test databases — 2026-11-27

Added a password-recovery journey with generic account-independent responses,
one-hour single-use tokens stored as hashes, a request cooldown, and session
revocation after a password change. The option appears only when SMTP and a
safe app URL are configured. Browser coverage checks both recovery screens and
the token handoff without sending email.

A full-suite failure traced to test modules importing `conftest` a second time,
which silently replaced the database-module path while the app retained its
original test database. Tests now use the app database path directly and alias
the loaded conftest to prevent duplicate initialization. Test auth, pilot,
registration and E2E gates are explicit so local developer settings cannot
change API test identity.

Verification passed: focused auth/admin/extraction/payment/pilot suites (**93
passed**), full backend suite (**1,028 passed, 1 skipped**), ESLint, TypeScript,
production build, and standalone-production browser checks for password
recovery, the private-pilot enquiry link and report viewing (**3 passed**). The
complete standalone-production browser suite then passed (**75 passed, 2
intentional skips**), and the private-pilot sign-in route passed separately
(**1 passed**). The E2E backend now overrides inherited SMTP settings with a
loopback-only sink for the recovery check and disables them for normal runs.
The enquiry target matched the supplied local test contact in ignored
`web/.env.local`; it was not clicked and no email was sent. No deployment
occurred. Secure hosted intake, retention and backup, independent owner/adviser
sessions, professional review authority and commercial terms remain open. See
`docs/pilot/READINESS.md`.

## Clarify net operating working capital in scenario results — 2026-11-27

The selected balance-sheet table previously showed operating working capital
beside cash and fixed assets without explaining that it is a net balance of
operating current assets less operating current liabilities. The output now
calls it net operating working capital and tells users not to add it to total
assets as another gross asset line. The method note now matches the screen.
Frontend lint, typecheck and production build passed; the production browser
scenario journey passed (**1 passed**) with fictional data and an isolated
temporary database. See `docs/financial-modeling.md` and
`docs/pilot/READINESS.md`.

## Prepare first-time owner/adviser usability sessions — 2026-11-27

Added a facilitator protocol and anonymous observation sheet for four proposed
first-time sessions, split between business owners and advisers. Tasks check
the private pilot journey, proposed price and timing, synthetic sample status,
valuation interpretation, credit limits and safe next steps. The rubric defines
material and critical misunderstandings and requires retesting after fixes.

This is a test plan only. No participants were contacted and no independent
usability findings exist yet. The sessions use fictional public samples; private
pilot approvals for professional review, terms and secure hosted data handling
remain open. See `docs/pilot/FIRST-TIME-USER-SESSIONS.md` and
`docs/pilot/READINESS.md`.

## Reject impossible combined opening cash and fixed assets — 2026-11-27

A focused scenario replay found an opening balance sheet that balanced in total
but claimed cash of NZ$400,000 and net fixed assets of NZ$680,000 against only
NZ$1,000,000 total assets. Both components individually fit under total assets,
so the selected balance-sheet model accepted an impossible component mix. The
gate now checks their combined amount against total assets within the existing
0.5% tolerance, while retaining the income and cash-flow projections. A
backend regression locks in this case, and a browser regression checks that the
income/cash-flow result remains available while the selected balance-sheet
roll-forward is withheld with an explanation. The focused scenario and wizard
endpoint suites passed (**133 passed**); the full backend suite passed (**1,023
passed, 1 skipped**); ESLint and TypeScript passed; and the production build
completed. The browser regression passed in development and standalone
production (**1 passed each**). Both browser runs used isolated fictional data
under `/private/tmp`. See `docs/financial-modeling.md` and
`docs/pilot/READINESS.md`.

## Publish a sample-reading guide and align preview figures — 2026-11-27

Comparing the homepage preview and sample guide with the actual valuation PDF
found two mismatches. The preview showed a NZ$1.65m–NZ$2.29m DCF equity range,
while the linked report shows NZ$689,978–NZ$796,654. The guide also used stale
FY2025 revenue, EBITDA and net-profit figures. Corrected both to the audited
sample and moved the fictional report figures into a shared JSON source used by
the homepage preview and public `/sample-guide` page. The page is linked from
the homepage and private-pilot proposal and explains the valuation bridge,
credit ceiling, debt-schedule caveat, cash-flow history and review steps.

Added regression checks comparing the shared figures to the public PDFs and the
sample-reading guide. Focused sample tests passed (**4 passed**); production
build and ESLint passed. The complete production browser suite passed (**74
passed, 2 intentional closed-access skips**). The private-pilot production
run passed (**15 passed, 1 intentional skip**) across desktop and mobile.
No customer data or external service was used.

## Align credit sample reading guide with screening-only report language — 2026-11-27

Review of the customer-facing sample materials found that the 22-page credit
PDF used the corrected “gross screening debt ceiling before existing
obligations” label, while its reading guide still described a “supportable
amount.” Updated the guide to explain that the ceiling is not additional
borrowing capacity, credit approval or lender commitment, and that incomplete
debt schedules leave incremental headroom unestablished. Added assertions that
keep the guide aligned with the public PDF. Focused sample artifact and
generator checks passed (**4 passed**).

## Reverify complete owner/adviser journey and closed-pilot mode — 2026-11-27

The standalone production browser suite passed **72 tests with 2 intentional
closed-access skips** across desktop and mobile. Coverage included new-account
and adviser workspaces, multi-business separation, statement source review,
valuation and credit intake, editable cash-flow and balance-sheet scenarios,
report review, upload limits, retry behavior, disclosures, and mobile layouts.
The production build completed successfully.

A separate production run with private-pilot mode enabled passed **9 marketing
and pilot tests**. It confirmed that registration stays closed, owners are
routed to the pilot proposal, the configured test email is rendered as an
enquiry link, the offer remains draft-only, and public sample PDFs are served.
The ordinary-user authorization case is intentionally skipped in this mode
because registration is closed; that same case passed in the regular-access
production suite. The full pilot-mode browser run therefore reported one
intentional skip instead of timing out while trying to register a test user.

The full backend suite was rerun against the current checkout: **1023 passed,
1 skipped**, with the existing Starlette/httpx test-client deprecation warning.
Production lint passed as well.

Both runs used isolated `/private/tmp` databases and synthetic data. The email
was only placed in the local production build for the link assertion; no email,
payment, customer statement, provider call or deployment occurred. These
results improve local journey confidence but do not close professional review,
contracting, secure hosted intake/retention/backup or independent owner/adviser
feedback gates. See `docs/pilot/READINESS.md`.

## Clarify credit debt ceilings and refresh customer-facing sample — 2026-11-27

Credit reports previously called an indicative gross debt ceiling “supportable
debt,” which could be mistaken for available new borrowing. The executive
summary, recommendation, capacity tables, prompts and report-quality checks now
call it a gross screening debt ceiling before existing obligations; they state
that it is not incremental capacity or a credit approval, and keep additional
headroom separate. A fresh annual-account credit replay passed the explicit
content, HTML and PDF wording checks while continuing to withhold debt ratios
and headroom where the source debt schedule is incomplete.

Regenerated the fictional public credit sample from the synthetic application
routes. The PDF is now 22 pages, includes the new limit/headroom wording and
passes the artifact checks; the marketing page count and reading guide now
match. The full backend suite passed (**1023 passed, 1 skipped**), focused
credit-report tests passed (**288**), public/deterministic sample tests passed
(**4**), and the production build, lint and all eight production marketing tests
passed. The pilot-mode sign-in → offer → enquiry journey used the local test
contact; no email was sent and no deployment occurred. Current evidence is in
`docs/pilot/VERIFICATION-RESULTS-2026-11-27.json`.

## Fix annual statement continuation periods and revalidate the pilot enquiry — 2026-11-27

A real annual-statement replay exposed missing source dates on a balance-sheet
continuation page and year-only P&L labels on a continuation page. The
deterministic parser now recognizes compact balance-sheet column dates such as
`31MAR2025`, and carries an explicit annual period to the immediately adjacent
page only when both pages have the same ordered period columns. New PDF and
parser regressions cover both cases.

The current-code no-provider credit replay passed: 68 extracted financial rows,
five reviewed classifications reused, three balance-sheet tie-outs, a 21-page
credit report, and zero HTML audit issues. FY2025 P&L rows on both pages now
read “For the year ended 31 March 2025”; balance-sheet rows on the continuation
page read “As at 31 March 2025.” The model correctly leaves gross/net debt ratios
unavailable because current borrowing completeness is not established, and
reports no historical cash-flow periods because none were supplied. The credit
paper describes its calculated figure as gross screening capacity before existing
obligations and does not claim additional debt headroom. No valuation report was
generated from incomplete debt information.

The full backend suite passed (**1023 passed, 1 skipped**; existing
Starlette/httpx deprecation warning). The marketing browser suite passed (**7
passed, 1 skipped**) with the supplied email in the local `mailto` link; no
email was sent. No deployment or external delivery occurred. Evidence:
`/private/tmp/accountiq-towing-period-label-20261127-r1/output-r2/`.

## Replay synthetic statement-to-report journey and refresh NZ market snapshot — 2026-11-27

A fresh fictional two-PDF replay passed through upload, extraction, reconciliation,
financial modelling, valuation and credit routes. Both files extracted 23 rows,
six overlaps were resolved, statement values and identities checked, and the
generated 37-page valuation and 22-page credit artifacts passed content, HTML and
PDF audits with zero issues. The illustrative year-one model tied assets of
NZ$800,564 to NZ$260,000 liabilities and NZ$540,564 equity; its balance check was
zero. No customer records, external communication, payment or deployment were
involved. Evidence: `/private/tmp/accountiq-pilot-market-20261127-r5/`.

Created immutable snapshot `nz-market-intelligence-2026-q4-2026-11-27` after
checking current Stats NZ, RBNZ and Education Counts sources. No newer numeric
release or revision was available than the 26 November snapshot, so all eight
sector-scale entries and macro values retain their source periods and publication
dates; the next review is 8 December, when September-quarter BFD is scheduled.
The prior snapshot remains unchanged. Regenerated the sector-research review
HTML. Focused market-intelligence and sector-library tests passed (**21 passed**);
the full backend suite passed (**1021 passed, 1 skipped**) with the existing
Starlette/httpx deprecation warning.

## Require matching annual cut-offs for EBITDA review bridges — 2026-11-27

The report-input reconciliation no longer offers a calculated EBITDA choice
when its PBT, interest, depreciation, optional interest income or reported
EBITDA lines have different annual cut-offs under the same fiscal-year key.
The exact source period is preserved if the calculated bridge is selected.
The historical model explains the withheld bridge/cross-check and names the
conflicting cut-offs in the warning shown in the financial snapshot. Pure
reconciliation, the financial-review endpoint and focused browser warning
regressions pass. ESLint/typecheck pass; the full backend suite passed **1021
tests with 1 skip**.

## Recheck private pilot journey and scenario output — 2026-11-27

The PBT-derived EBITDA prefill now has a focused browser check through the
resulting cash-flow scenario, passing in development and a fresh standalone
production build. The configured local enquiry link also passed in both
environments. No email was sent or deployment made; the test address remains
in ignored local configuration.

## Improve scenario EBITDA starting values — 2026-11-27

The optional three-year scenario now pre-fills EBITDA from a complete
source-matched annual P&L bridge when no EBITDA line is reported. It supports
EBIT + depreciation and amortisation, or PBT + depreciation and amortisation +
finance costs - reported interest income. The UI labels the derived bridge and
keeps the prefill blank if required lines do not match source file, currency or
period. This value is only a scenario starting input and does not alter report
compilation. ESLint, TypeScript, six targeted development journeys and four
standalone-production journeys passed.

## Enforce statement upload limits and improve test reliability — 2026-11-27

The wizard validates up to eight files at 25 MB each and 100 MB total. The
operator route shares the per-file limit. App middleware rejects upload request
bodies over 101 MiB by declared length or streamed byte count before multipart
parsing; the browser and later backend checks enforce file and aggregate caps.
Configure a hosting/reverse-proxy body cap to reject large transfers earlier.

Focused backend upload/admin/isolation checks passed (**134 tests across two
runs**), and four request-body guard tests passed for both upload routes. The
full backend suite passed (**1014 passed, 1 skipped**); frontend lint, typecheck and
production build passed. Both normal multi-file and oversized-file journeys
passed against the standalone production app. The full standalone production
browser suite passed **69 tests with 2 intentional skips out of 71**. The shared
browser helper now waits for the login page to hydrate before toggling
registration. Test files were synthetic; no customer file or external service
was used.

After the middleware change, the complete synthetic statement-to-report replay
passed in `/private/tmp/accountiq-market-readiness-20261127-r2`: both fictional
PDFs extracted 23 rows, six overlaps were resolved, valuation/credit reports
passed all artifact audits, and the projected year-one balance sheet tied to
zero.

The private pilot remains closed pending approved contracting and review
authority, engagement terms, secure intake/retention/backup, hosted operation
and independent owner/adviser feedback. This is one clean full production E2E
run after previous intermittent timeouts; repeated-run stability remains
unverified. See `docs/pilot/READINESS.md`.

## Reverify backend and synthetic statement-to-report routes — 2026-11-27

The full backend suite passed (**1007 passed, 1 skipped**) in 203.40 seconds;
the existing Starlette/httpx test-client deprecation remains. A new isolated
replay in `/private/tmp/accountiq-market-readiness-20261127-r1` processed two
fictional statement PDFs through upload, extraction, reconciliation and report
routes. It verified all financial rows, resolved six overlaps, checked the
balance-sheet/cash-flow identities, generated 37-page valuation and 22-page
credit reports, and passed all five artifact audits with zero issues. Release
and download gates held, the operator preview was watermarked, and the
illustrative year-one balance sheet tied to zero.

This does not establish provider-backed report quality, professional approval,
hosted operation or independent first-time owner/adviser usability. The pilot
remains private pending owner-approved commercial and information-handling
decisions. See `docs/pilot/READINESS.md`.

## Fix production authentication navigation and retest pilot enquiry — 2026-11-27

A production-browser run showed that the account API returned success and set a
session, but an immediate `router.refresh()` after `router.replace()` cancelled
the `/workspace` transition. Removed the redundant refresh. Added coverage for
the pilot guest sign-in → proposal → enquiry path. Production build, lint and
typecheck pass. Three focused account/registration/enquiry tests passed, the
pilot-mode production test passed, and five cases that failed under full-suite
load passed in isolated fresh-store reruns.

The full production suite remains intermittently unstable: the clean run passed
66/70 with two skipped and two timeout failures; both failed cases passed
alone. A preceding full run also showed a transient browser-launch timeout and
backend connection reset. No clean full-suite pass is claimed. The enquiry
address remains in ignored local test configuration only; no email was sent or
deployment made. See `docs/pilot/READINESS.md` for the test detail and remaining
commercial, hosting and independent-usability gaps.

## Continue owner/adviser pilot usability work — 2026-11-26

The signed-in non-operator access-closed screens at `/workspace` and `/wizard`
now link to the private pilot proposal instead of leaving users at a dead end.
A production-route check with a temporary local pilot API stub verified both
pages and confirmed that customer uploads stay unavailable. The owner-supplied
enquiry address remains in ignored local configuration for testing only; no
email was sent and no deployment was made.

Verification: production build, TypeScript and ESLint passed; the full
production browser suite passed (**68 passed, 1 skipped**), including adviser
multi-business use, owner statement review, scenario modeling, report intake,
review gates and mobile layouts. The separate marketing/pilot run passed **9
tests**. The latest backend suite passed **1007 passed, 1 skipped** before this
frontend-only update. Public service, commercial and professional approval,
secure intake/retention decisions, hosted operation and independent first-time
owner/adviser review remain open. See `docs/pilot/READINESS.md`.

## Refresh Q4 NZ market intelligence with October releases — 2026-11-26

Created immutable snapshot `nz-market-intelligence-2026-q4-2026-11-26` and
updated the quarterly index. The 30 September provisional population is
5,372,400 (published 17 November); the October goods-trade balance is
-NZ$2,771.697m (published 19 November), and annual imports for the year ended
October are NZ$93.710bn. The chart includes 13 months and records the
independent NZ$1 component-rounding difference. The prior 15 November snapshot
is unchanged.

All eight sector-scale entries were checked on 26 November; the latest BFD is
still June 2026 and September BFD is scheduled for 8 December. ECE retains
2025 structural counts because 2026 factsheets are not listed as published;
the broad Education and Training turnover remains labelled a low-fit
comparator. The review HTML was regenerated. Focused market/sector tests passed
(21); full backend tests passed (**1003 passed, 1 skipped**). Compact prompt
serialization keeps source-aware context inside the existing size bound. See
`docs/pilot/READINESS.md` and `docs/pilot/IMPLEMENTATION-LOG.md`.

An isolated post-refresh pilot replay in
`/private/tmp/accountiq-market-snapshot-20261126-r4` confirmed both generated
reports used this snapshot and displayed the 30 September population and
October trade periods. It tied 78 fictional statement values, resolved six
overlaps, verified identities/scenario roll-forward, and passed five content,
HTML and PDF audits across valuation and credit. It generated a 37-page
valuation and 22-page credit paper without client data or external delivery.

## Audit both rendered report types in the synthetic pilot replay — 2026-11-26

The private-pilot verifier now saves and audits the credit-paper HTML returned
by the actual report route. It also checks the valuation report content/HTML/PDF
and credit HTML/PDF before passing. A fresh isolated run tied 78 expected
statement values, checked balance-sheet and cash-flow reconciliations, verified
the selected-balance scenario and release gates, generated 37-page valuation
and 21-page credit reports, and passed all five audits with zero issues. The
full backend suite passed (**1003 passed, 1 skipped**); frontend lint and
typecheck passed. No client data or live payments were used. See
`docs/pilot/READINESS.md` and `docs/pilot/IMPLEMENTATION-LOG.md`.

## Prepare the selected private pilot route — 2026-11-15

The next release route is a private, manually reviewed valuation pilot. The
marketing homepage and FAQ now describe operator-arranged secure intake,
source checking and human review; they keep registration, customer uploads and
checkout closed and identify credit-paper work as separately scoped. A public
enquiry email remains unset until approved. Focused marketing checks passed
(7); full development and standalone-production browser suites passed (68
each, 1 skipped); frontend lint, typecheck and production build passed. The
preceding operator-tool verification passed the full backend suite (1003
passed, 1 skipped). Terms, intake/delivery channel, reviewer authority and
independent owner/adviser usability remain before real pilot work.

## Add guarded company erasure to the local pilot workflow — 2026-11-15

The pilot operator tool now previews company-scoped erasure by default and
requires an exact company ID plus a controlled reason before applying it. It
checks source-file paths and report links, stages files for rollback if the
database transaction fails, removes company reports and records, prunes
unshared extracted-label patterns, and retains a minimal erasure audit record.
New learned label patterns carry source-document provenance so one company's
contribution can be removed while a label used by another company remains.
The runbook documents that retention periods still require owner approval and
that backups, delivered files and forensic media sanitisation are outside this
tool's scope.

Operator tests passed (**6 passed**); the full backend suite passed (**1003
passed, 1 skipped**). The existing Starlette/httpx deprecation warning remains.
No real client data was erased.

## Distinguish missing from incomplete debt in valuation intake — 2026-11-15

An annual-statement replay identified a long-term borrowing line but could not
establish the complete interest-bearing debt total. The valuation gate was
correct; its user message was inaccurate because it said no debt line had been
identified. The readiness panel and valuation intake now distinguish no
classified debt from partial borrowing information and direct the user to the
full debt schedule. Zero must be explicitly verified.

Frontend lint, TypeScript and production build passed. Both targeted browser
journeys passed; the full development and standalone production browser suites
each passed (**67 passed, 1 skipped**). The closed-checkout test remains the
intentional skip. The full backend suite remains at **999 passed, 1 skipped**;
this change only touched frontend copy, types and browser acceptance coverage.

## Read compacted PDF currency and scale declarations — 2026-11-15

An original statement replay showed that the annual accounts' explicit NZD and
nearest-dollar declaration was missed because its PDF text layer concatenates
words. The extractor now recognizes that narrow wording as NZD / whole dollars.
The separate scanned YTD page has no currency or scale declaration, so the
existing owner-confirmation gate correctly withholds its values. The source
verifier supports explicit file-keyed confirmations after source review and
reports unresolved unit evidence before trying row tie-outs.

Focused extraction and verifier tests passed (**37 passed**); the full backend
suite passed (**999 passed, 1 skipped**). The synthetic end-to-end pilot replay
passed again in `/private/tmp/accountiq-pilot-market-20261115-r6`, tying 78
statement rows and generating valuation and credit reports. The original
Towing replay remains stopped at the YTD scale gate in
`/private/tmp/accountiq-towing-ocr-market-20261115-r2/`. Commercial pilot
readiness remains open pending source-specific confirmation where required,
approved terms and intake, professional review, and independent usability
validation.

A separate verified-source replay used only the signed annual statements and
successfully generated the 22-page bank credit paper; HTML and PDF delivery
passed and the HTML audit had zero issues. It tied three financial-review
values, reused five reviewed mappings and retained FY2024-FY2025 periods. The
valuation route requested a complete source-backed debt confirmation before
calculating equity value. Evidence is in
`/private/tmp/accountiq-towing-annual-only-20261115-r3/`.

## Withhold undated balance-sheet lines from exact-date calculations — 2026-11-15

A period-matching audit found that lines labelled only “FY2025” were being
combined with balance-sheet lines that carried an exact date. Dated snapshots
now use only lines with that exact date; ratios with incomplete date evidence
are withheld, and valuation intake asks for explicit debt confirmation when
the latest snapshot cannot support the debt bridge. DCF working capital also
requires a confirmed revenue cutoff; its existing zero-ratio fallback is
disclosed when that match is unavailable. Annual continuation labels remain
usable for display without weakening calculation checks.

Focused reconciliation, financial-metrics, valuation, credit-prompt and wizard
tests passed (**296 passed**); the full backend suite passed (**995 passed, 1
skipped**) after both changes. `git diff --check` passed. The existing
Starlette/httpx deprecation warning remains.

## Linked financial scenario and current private-pilot verification — 2026-11-15

The wizard's optional three-year model now presents an indicative income
statement, operating/investing/financing cash flows, cash/debt roll-forwards,
and a selected balance-sheet schedule when the opening totals reconcile and
fit their source components. The selected schedule carries cash, operating
working capital, net fixed assets, total liabilities and equity; other asset
and liability balances are held constant. It remains separate from report
compilation and is not a complete set of prospective financial statements.

Verification: scenario suite **24 passed**; full backend **990 passed, 1
skipped**; frontend lint, typecheck and production build passed; full dev and
standalone-production browser suites each **66 passed, 1 skipped**. The current
synthetic pilot verifier at `/private/tmp/accountiq-pilot-market-20261115-r4`
read two fictional statements, tied 78 expected rows, generated the 37-page
valuation and 21-page credit paper, exercised the review/payment gates, and
reconciled all three selected balance-sheet projection years. One existing
Starlette/httpx deprecation warning remains. Provider-backed output, hosted
service, independent first-time-user testing, commercial terms, approved
intake/delivery, professional approval and lender acceptance remain open.
Three source-ambiguity regressions are included in the full development and
production browser suites: duplicate same-date assets and conflicting aliases
for cash/receivables are withheld and named; latest annual revenue/EBITDA
conflicts are withheld; and revenue/EBITDA from separate uploaded files are not
combined. A focused four-case scenario rerun passed in both browser modes (**4
passed each**), including restoration of saved version-1 inputs and withholding
of incomplete legacy results.

See `docs/financial-modeling.md`, `docs/usability-acceptance.md` and
`docs/pilot/READINESS.md`.

## Label break-even cash coverage correctly — 2026-11-15

The credit-paper summary no longer calls a zero displayed cash surplus a
surplus. It distinguishes a repayment shortfall, no cash cushion at the
coverage table's whole-dollar precision, and a positive cash surplus. A
break-even case replaces positive recommendation text and requests review of
amounts and timing.

The adaptive-intake suite passed (**27 passed**), the full backend suite passed
(**985 passed, 1 skipped**), frontend lint and typecheck passed, and the
standalone production credit-intake journey passed (**1 passed**) with a
synthetic break-even budget.

## Handle signed credit-balance liabilities — 2026-11-15

The balance-sheet identity check previously reported a false imbalance when a
statement retained liabilities as negative credit balances. It now compares
assets with the reported liability magnitude and signed equity, preserves the
source amounts, and carries an explicit sign-presentation note into the owner
financial review. A deliberately wrong liability magnitude remains flagged.

The focused reconciliation and wizard API suites passed (**141 passed**), and
the full backend suite passed (**984 passed, 1 skipped**). Frontend lint and
typecheck passed. The full standalone production browser suite passed (**63
passed, 1 skipped**) after a production build, including mobile checks. These
regressions use synthetic rows; private pilot source values still require
human review against the original accounts.

## Label the EBITDA interest-cover proxy accurately — 2026-11-15

The proposed-facility schedule calculated EBITDA divided by cash interest but
called it “ICR.” The Reserve Bank of New Zealand defines the interest-cover
ratio as EBIT divided by interest payments. AccountIQ's calculation is retained
as an explicitly named EBITDA interest-cover screening proxy because it uses
EBITDA and proposed-facility interest only; the report now tells the reviewer to
confirm the lender's contractual definition and EBITDA adjustments. The credit
intake, generated paper, covenant table, cover basis and sample HTML/PDF use the
same wording.

Focused report-prompt, report-viewer, report-quality and sample-generator tests
passed (**237 passed**); the full backend suite passed (**966 passed, 1
skipped**). Frontend lint and typecheck passed. Full development and standalone
production browser suites each passed (**61 passed, 1 skipped**), and the
production build and sample HTML/PDF audits passed. The skipped browser case is
the closed-checkout route. This improves metric labeling; a lender still needs
to agree the contractual covenant definition before reliance.

## Preserve tax-benefit direction in earnings bridge — 2026-11-15

An extraction replay showed that, when PBT was absent, an explicitly labelled
tax benefit was being added to net profit like a tax expense. In the synthetic
example ($110,000 net profit including a $10,000 benefit, $10,000 depreciation,
no interest), EBITDA had been overstated at $130,000 rather than $110,000.
The bridge now requires source direction when net profit is the starting point:
it subtracts explicit benefits, adds explicit expenses, and withholds a generic
positive tax amount or an explicitly mixed expense/benefit label. Negative
signed tax amounts are treated as expenses. The raw statement label is carried
from `financial_rows.source_text` through
reconciliation into financial review, valuation readiness, and report inputs.

The full backend suite passed (**965 passed, 1 skipped**); focused financial,
reconciliation, valuation, prompt and wizard suites passed (**278 passed**).
After both backend and owner-facing changes, the complete development and
standalone production browser suites each passed (**61 passed, 1 skipped**).
Frontend lint, typecheck and production build passed. One existing
Starlette/httpx deprecation warning remains.
This guards recognized tax wording; generic positive amounts and ambiguous
aggregate tax adjustments still need source direction or human accounting review.

## Require verified statement scale before analysis — 2026-11-15

Financial extraction no longer silently treats an unidentified unit as whole
currency units. The review screen shows scale provenance, lets the owner confirm
whole/thousands/millions after checking the original statement, and blocks
calculations and report generation while scale is unidentified or conflicting.
Mixed source scales cannot be resolved with a single confirmation. Existing
records without explicit source evidence are marked unverified without changing
their stored amounts.

The full backend suite passed (**959 passed, 1 skipped**); frontend lint passed;
and full development and standalone-production browser suites each passed
(**61 passed, 1 skipped**). The frontend typecheck and production build had
already passed after the application code changes; the later edit changed only
an E2E assertion. This check validates the review/gating path, not the scale
accuracy of all OCR or provider extraction.

## Verify source-unit normalization in the owner financial review — 2026-11-15

Added an integration regression that stores a complete example statement in
thousands and sends it through `/wizard/financial-review`. The returned rows
are normalized to whole currency units before liquidity ratios, working
capital, cash-flow conversion, and activity-to-cash reconciliation are shown.
The check also carries adjacent-year cash balances to validate the historical
cash movement tie-out.

The focused wizard endpoint suite passed (**96 passed**); the full backend
suite passed (**953 passed, 1 skipped**, one existing Starlette deprecation
warning). This verifies deterministic scaling after extraction; it does not
establish that unseen OCR or provider extraction always identifies the source
unit correctly.
The matching financial-review browser flow also passed against the standalone
production build (**1 focused test passed**). It verifies the owner sees the
unit explanation in the built app; this is not an OCR-accuracy claim.

## Refresh Q4 market snapshot with September migration — 2026-11-15

Created immutable snapshot `nz-market-intelligence-2026-q4-2026-11-15` and
pointed the quarterly index to it. Stats NZ's 12 November release updates
provisional year-ended net migration to 22,611 people (headline 22,600; 95%
model interval ±1,500) and the chart-ready rolling series to September 2026.
Population still uses the 30 June estimate pending the 17 November national
estimate update. October trade and September-quarter Business Financial Data
are also pending their scheduled releases. Education Counts still lists the
2025 ECE factsheets as latest, with no 2026 publication date listed. The eight
sector-scale entries and their industry-boundary caveats carry forward from
the prior snapshot.

The focused market-intelligence and sector-library tests passed (**21
passed**); the full backend suite at that refresh passed (**952 passed, 1 skipped**). The
sector-library review HTML was regenerated, and JSON/index checks confirmed the
new current snapshot and all eight sector entries. Previous snapshot files were
left unchanged.

## Explain currency-basis blocks in historical analysis — 2026-11-15

Historical balance-sheet and cash-flow calculations now return explicit
`currency_mismatch` or `currency_unidentified` statuses when source amounts
cannot safely be combined. The owner-facing table labels the withheld measure
and the warning panel identifies the affected inputs. No conversion or
cross-currency calculation is performed.

The financial-metrics suite passed (**20 passed**); the full backend suite
passed (**952 passed, 1 skipped**); frontend lint, typecheck and production
build passed. The focused warning-flow browser case passed in development and
standalone production (**1 passed each**). The full browser suites were last
run before this focused regression was added. All test data used isolated local
stores; public signup and checkout remain closed.

## Scenario currency follows the statement basis — 2026-11-15

The scenario form no longer lets users change a free-text currency code next to
prefilled statement amounts, which could relabel values without conversion. It
uses the currency from matched P&L and balance-sheet rows; unknown currency
remains unlabelled. Currency confirmation belongs in statement review, where
the source can be checked, and the scenario does not convert values.

Frontend lint, typecheck and production build passed. Identified- and
unidentified-currency model flows each passed in development and standalone
production (**2 browser cases in each run**). This is local pilot preparation;
public signup and checkout remain closed.

## Forecast scenario period alignment guard — 2026-11-15

The three-year scenario now blocks recognized interim P&L periods and rejects
different explicit P&L end dates and opening balance-sheet dates. It also
rejects different identified fiscal years when exact dates are not present.
Vague labels keep the result available with a clear warning to verify full-year
coverage and the balance-sheet cutoff in the original statements. The owner UI
explains the matching-period requirement.

Focused scenario calculations passed (**20 passed**); full backend tests passed
(**951 passed, 1 skipped**); lint, typecheck and production build passed. Full
development and standalone production browser suites each passed (**58 passed,
1 skipped**), including stale-date rejection and corrected rerun. All browser
data used temporary storage and alternate loopback ports. This remains local
pilot preparation; public signup and checkout remain closed.

## Explicit currency provenance for statement reports — 2026-11-15

Financial-statement currency is now determined from explicit source evidence,
not inferred from locale, a bare `$`, or an FX-rate note. Unknown and mixed
currency statements block valuation and credit readiness until an owner reviews
the original statement; only an unidentified file can be explicitly confirmed
as NZD. Source conflicts and identified non-NZD files stay blocked. Saved rows
without historical currency evidence are marked `legacy_unverified` while
their monetary values remain unchanged. Reports disclose owner-confirmed NZD,
and calculations no longer silently rely on the old NZD default.

The focused extraction/reconciliation/review/API suite passed (**171 passed**).
The full backend suite passed (**946 passed, 1 skipped**); frontend lint,
typecheck and production build passed; full development and production browser
suites passed (**58 passed, 1 skipped each**). `verify_pilot.py` passed with
two synthetic statements that explicitly identify NZD. These local tests do
not authorize hosted launch or professional report approval; public signup and
checkout remain closed.

## Forecast leverage and interest-cover indicators — 2026-11-15

The owner's editable three-year scenario now shows closing gross debt / EBITDA,
closing net debt / EBITDA, EBIT / modelled interest, and cash available /
modelled debt service. Leverage is N/M for zero or negative EBITDA; interest
cover is N/M when interest is zero. The UI groups forecast cash flow, cash/debt
roll-forward, and coverage/leverage results, and labels the ratios as model
indicators rather than covenants. A saved result missing the new indicators is
withheld until recalculated while its editable assumptions remain available.

The full backend suite passed (**939 passed, 1 skipped**); frontend lint and
typecheck passed; the Webpack production build passed. The focused scenario test
suite passed (**15 passed**), and its full owner browser journey passed against
development and standalone production (**1 passed each**), including the
zero-EBITDA and stale-saved-result cases. E2E data was isolated under
`/private/tmp`; no pilot or production service was changed.

## Private pilot verification refresh — 2026-11-15

The private pilot verifier was rerun from two newly generated fictional annual
statement PDFs in a disposable store under `/private/tmp`. Both years extracted,
six reconciliation conflicts were explicitly resolved, and the application
generated a 37-page valuation report. Regular downloads and release remained
blocked before payment evidence, the operator preview watermark appeared on
every page, and the released synthetic PDF contained no preview watermark. The
only waiver and delivery record were explicitly labelled synthetic; no client,
payment or external message was involved.

Current local verification: the full backend suite passed (**937 passed, 1
skipped**); frontend lint and typecheck passed; the Webpack production build
passed; development and production browser suites each passed (**57 passed, 1
skipped**); and the closed-checkout production journey passed separately (**1
passed**). Browser stores and the fresh pilot verification were isolated under
`/private/tmp`. The skip is the checkout journey that is run separately. These
checks still do not establish production hosting, live payment fulfilment,
provider-backed report quality, independent first-time-user usability,
professional approval or lender acceptance.

The documented operator setup was also exercised against an isolated temporary
store: account creation, private backend startup, health check, login and access
to the admin review queue all succeeded. A focused regression now verifies that
the setup command creates an admin in the selected pilot store and refuses a
duplicate without changing the original password. The complete backend suite
now passes (**937 passed, 1 skipped**); the focused operator setup/backup tests
pass (**2 passed**). The financial scenario suite passes (**13 passed**), now
including per-year cash, debt and debt-service roll-forward reconciliation.
The credit paper now includes source-period historical gross/net debt leverage
and operating cash-flow conversion. A 100-page audited annual-report replay
showed the calculations in its JSON, HTML and PDF; statement-date and currency
mismatches remain withheld. The full backend suite passes (**937 passed, 1
skipped**).
An additional browser smoke run with `COOKIE_SECURE=true` logged in over the
loopback URL, retained the Secure session cookie, and opened `/admin/pilot`.

The Next development and standalone production servers now bind to
`127.0.0.1` by default. `lsof` confirmed the development and production
listeners on `127.0.0.1:13004` and `127.0.0.1:13006`; both were stopped after
verification. The private pilot runbook includes loopback and alternate-port
commands. The review pack identifies the remaining owner decisions: pricing,
GST, contracting entity, reviewer authority, engagement terms, secure
intake/delivery and backup arrangements. Applications and checkout remain
closed.

## Source review unit disclosure and current production checks — 2026-11-15

The document-classification screen now labels source-line amounts with each
file's recorded currency and unit and asks the user to check the linked original
page before confirming a category. This reduces scale ambiguity for statements
presented in thousands or millions while preserving source values for comparison.
The extraction-review API tests passed (**11 passed**), including unidentified
currency/unit handling. The complete backend suite passed (**930 passed, 1
skipped**), frontend lint and typecheck passed, the standalone production build
passed, and the full production browser suite passed (**57 passed, 1 skipped**).
The closed-checkout pilot case passed separately (**1 passed**). The production
start command now respects an inherited `PORT`, allowing the suite to use an
alternate local port.

The older cross-entity specification omitted the explicit valuation bridge
fields now required by readiness. A follow-up used historical debt, cash,
valuation-date and beta-industry choices from a successful run against the
exact same source PDF hashes. Those choices tie to the prior reviewed rows and
serve as regression inputs only, not fresh client confirmations. Website and
market research were disabled to focus the run on the statement path.

Two valuation drafts and three credit papers were generated and audited through
the current application path. The beta source, scenario rates, DCF
enterprise-to-equity bridge and marketability discount tied to the calculation
outputs. A third case showed the FY2026 P&L / FY2025 balance-sheet mismatch in
its warnings. One valuation remained correctly blocked because no supported
EBITDA bridge could be built from the extracted lines; its credit paper showed
EBITDA, leverage and coverage as unavailable. The source's “Net Profit Before
Depreciation” subtotal is now captured separately as “Reported profit before
depreciation (not EBITDA)” and remains outside the valuation EBITDA calculation.
The readiness message explains why and lists valid earnings bridges. The
affected extraction, ingestion, financial-metric, valuation, line-review and
readiness tests passed (**153 passed**, one Starlette deprecation warning).
The post-change real-file replay captured the subtotal in four annual periods,
derived no EBITDA, preserved the valuation gate and produced an audited credit
PDF with EBITDA and coverage unavailable. None of the three accounts included
a cash-flow statement. The
verifier stops at the first readiness failure, so the additional credit papers
and third valuation were run separately; no all-three valuation pass is
claimed. See
`docs/usability-acceptance.md` and `docs/pilot/READINESS.md` for the scope and
limits of this replay.

## Borrowings-note extraction and credit-paper integration — 2026-11-15

Deterministic extraction now uses a numbered borrowings note to classify
current and non-current debt only when both components reconcile to the note
total and that total uniquely ties to one balance-sheet debt line. It retains
separate lease debt as maturity-unspecified and declines to split ambiguous,
non-reconciling, already-classified, or mismatched-period amounts. Split rows
inherit the tied balance-sheet line's period label so unrelated date disclosures
on the note page do not create a false mixed-period warning.

Replay against Turners Automotive Group's FY2026 annual report found current
borrowings of NZD $79.692m / $16.343m, non-current borrowings of $506.630m /
$429.716m, and separate lease liabilities of $20.065m / $22.120m. The credit
paper calculation retains gross debt of $606.387m / $468.179m and reports the
FY2026 balance-sheet and P&L periods as aligned. This listed multi-segment
report is an extraction and compilation stress test, not an SME borrower case.

The real application-route replay passed with the official annual-report PDF:
upload, 100-page extraction, financial review, credit-paper generation, HTML and
PDF delivery. The 20-page credit paper shows the verified maturity split and
residual lease debt; source cash-flow totals passed the same-period checks. The
owner/adviser Playwright suite passed in development and standalone production
(**55 passed, 1 skipped each**); the closed-checkout route passed separately
against both builds (**1 passed each**), using isolated test storage under
`/private/tmp`.

The full backend suite passed (**928 passed, 1 skipped**); parser, valuation and
credit-paper integration tests passed (**146 passed**). Frontend lint and
typecheck passed. A bare `next build` using Turbopack did not complete in the
shared workspace, so `web/package.json` now selects Next.js's documented
Webpack build option. The standard `npm run test:e2e:prod` command passed with
the new script. These local checks do not establish provider-backed quality, first-time-user
acceptance, lender acceptance, or deployed-service readiness.

## Qualify valuation method promise and refresh product regression — 2026-11-14

The signed-in report picker described the valuation as based on “industry
benchmarks,” which overstated what the current report always has: the multiple
cross-check can rely on model assumptions where independent comparable-market
evidence is unavailable. The description now says the report shows its
assumptions and limitations, and a browser regression protects that wording.

Current-worktree verification: backend **921 passed, 1 skipped**; frontend
lint, typecheck, and production build passed. Full development and standalone
production Playwright each passed (**55 passed, 1 skipped**); the skipped
closed-checkout route passed separately against production (**1 passed**).
The focused copy regression passed. All browser data was isolated under
`/private/tmp`. This remains local synthetic verification; it does not prove
first-time owner/adviser usability or commercial/production readiness.

## Full owner/adviser browser regression — 2026-11-14

The full Playwright suite passed against development and standalone production
(**55 passed, 1 skipped in each run**). The skip is the closed-checkout journey;
it passed separately against production (**1 passed**) with checkout closed
and test-only registration enabled. Coverage includes owner/adviser workspaces,
client switching, statement upload and reuse, financial review, cash-flow
scenario persistence, valuation and credit intake, report viewing, payment and
review states, status recovery, keyboard navigation, and mobile layouts. Runs
used isolated databases/uploads under `/private/tmp`. These synthetic local
journeys do not verify deployed hosting, real provider-backed generation,
independent owner/adviser usability, or lender acceptance.

## Show closing working capital in the scenario — 2026-11-14

The three-year scenario already rolled operating working capital forward in
its cash-flow calculation, but displayed only the annual change. It now shows
the closing operating working-capital balance for each forecast year and
explains that the balance feeds the next year's cash-flow change. The result
validator also accepts the added stored amount. Older saved calculations keep
their inputs and show a clear prompt to rerun because they lack the new output.
Calculation and browser regressions cover the first and second forecast-year
balances and older saved results. This remains a selected-balance-sheet
screening model, not a full three-statement forecast. Verification: full backend
suite **913 passed, 1 skipped**; scenario calculation tests **12 passed**;
focused production Playwright scenario **1 passed**; frontend lint, typecheck,
production build, and `git diff --check` passed.

## Debt-and-cash readiness copy — 2026-11-14

The report-readiness panel said “One confirmation needed” when both debt and
cash required confirmation. It now uses the count-neutral label “Balance
confirmation needed”; the heading and details identify the specific balance
or balances. The debt/cash intake regression asserts this two-balance case.

Focused Chromium E2E passed in development and standalone production (**1
passed each**). Frontend lint, typecheck and production build passed. The
production test used the standalone asset-preparation command and isolated
E2E database/uploads under `/private/tmp`.

## Private-pilot verification refresh — 2026-11-14

The current private-pilot verifier was out of date: it tried to create its test
operator through public registration, which is intentionally closed, and its
synthetic valuation lacked explicit current cash/debt confirmation and
activity-specific beta evidence. The verifier now creates only an isolated
fictional operator in its own test database, uses the normal login route, keeps
registration closed, supplies the synthetic statement's latest cash/debt, and
describes a specific fictional collision-repair activity for the reviewed beta
mapping. Its local TestClient disables Secure cookies only inside that
isolated process.

The fresh verifier passed in evidence mode with demo/E2E off. It extracted two
synthetic PDFs, resolved six conflicts, generated a 37-page valuation, blocked
regular downloads before review and release without a recorded payment/waiver,
verified the unreleased watermark on every operator-preview page, and produced
the released synthetic PDF. No live payment or external message occurred.
Evidence is in `output/verification/20261114-pilot-market-readiness-retest-r7/`.
The generated report's structured-content, HTML and PDF audits all passed
(21 sections, zero source-support issues), and the cover, financial/ratio and
closing pages were visually reviewed. Focused auth, pilot, operator and
private-beta tests passed (**77 passed**).
This verifies the private manual-review path with fictional input, not
professional approval, client usefulness, a real payment, or market readiness.

## Annual statement-period display and real-account replay — 2026-11-14

The 2023–2025 signed-account replay showed one annual P&L split across pages
could be labelled “mixed source periods”: the first page had a full year-end
heading while continuation lines retained only the year, and a combined
extractor label was then carried into the ratio table. Display logic now
unpacks that retained label and collapses it only when the source-period check
confirms compatible dates. Different year ends and annual/interim mixes remain
flagged.

The fresh evidence-mode run generated a 37-page valuation and 20-page credit
paper. The financial-performance and ratio tables now display the explicit
31 March year ends for FY2023–FY2025; the valuation HTML/PDF shows the corrected
FY2025 EBITDA of $407,518 and not the stale $407,499. Both HTML artifact audits
passed, and the updated historical statement/ratio page was visually inspected.
The statements contain no cash-flow statement periods, so historical cash flow
remains unavailable in the credit paper. AccountIQ's editable three-year
cash-flow scenario is still an assumption-driven screening model separate from
valuation and credit compilation, not a substitute for missing historical cash
flows or a full three-statement forecast.

Verification: valuation, financial-metric and report-validation tests passed
(**164 passed**); the full backend suite passed (**913 passed, 1 skipped**);
the fresh application-route replay passed for extraction, review, valuation,
credit, browser HTML and PDFs. Evidence is retained in
`output/verification/20261114-wayne-period-label-fix-r3/`. This run checks these
statements and deterministic report compilation; unseen account formats,
provider-backed output, first-time-user feedback, and lender acceptance remain
open.

## Financial source-page navigation — 2026-11-14

Financial review values now link to the matching PDF page only when statement,
source label, and period evidence identify it safely. Duplicate source labels
can be resolved by a unique exact amount match; otherwise the link opens the
document without a page fragment. Spreadsheet and Word extraction positions
are not treated as PDF page numbers. Reclassification preserves PDF provenance.

Focused ingestion, reconciliation, and wizard endpoint tests passed (**127
passed**); the full backend suite passed after the PDF-only guard (**909
passed, 1 skipped**). Full development and standalone-production browser
suites passed after the guard (**55 passed, 1 skipped each**); the closed-
checkout route also passed separately in both modes (**1 passed each**). The
production run rebuilt the app. E2E data stayed under `/private/tmp`. These
checks use synthetic journeys and do not replace first-time customer feedback
or deployed-service validation.

## Report-status recovery after a service error — 2026-11-14

A failed report-status request previously left the owner seeing a normal
preparation state with no explanation or way to refresh it. The status page now
starts with a truthful checking state, explains a temporary status outage,
confirms the application remains saved, continues automatic polling, and offers
a manual status check. The notice also appears while a generated report waits
for professional review.

Verification: the focused outage/recovery browser regression passed (**1
passed**); full development and standalone-production browser suites each
passed (**55 passed, 1 skipped**). Frontend lint, typecheck, production build
and `git diff --check` passed. Browser data used isolated temporary storage.

## Saved cash-flow scenario — 2026-11-14

The three-year scenario now saves its inputs and latest calculated case in the
owner's private, resumable application draft. On restore, AccountIQ compares the
saved statement-basis signature with the currently inferred P&L and balance
sheet basis. A mismatch shows a warning and leaves the saved assumptions and
results unapplied. Editing an assumption clears the prior calculated result
until the owner runs the model again. The scenario remains separate from
valuation and credit report compilation.

Verification: draft ownership and scenario backend checks **106 passed**; full
backend suite **908 passed, 1 skipped**; scenario persistence and mismatch
browser regression passed; full development browser suite **55 passed, 1
skipped**; full standalone-production browser suite **55 passed, 1 skipped**.
Frontend lint, typecheck, production build, and `git diff --check` passed. This
verifies draft round-trip and basis handling, not the model's accuracy on
unseen businesses.

## Evidence mode without public business links — 2026-11-14

In the no-provider evidence flow, owners can supply a public business link or
explicitly confirm none is available. Evidence mode still blocks an empty,
unacknowledged source scope and does not perform open-web discovery. If no
link is supplied, the finished valuation or credit paper states that company
background was not independently researched and limits it to statements and
owner answers. A replay of an original three-statement pack completed both
report types, browser and PDF output, and reused 48 confirmed classifications;
neither paper retained company background facts.

Verification: evidence research and wizard endpoint tests **102 passed**; full
backend **908 passed, 1 skipped**; full development and standalone-production
Playwright suites each **54 passed, 1 skipped**; frontend lint, typecheck and
production build passed. The replay and browser data were isolated under
`/private/tmp`. This evidence is limited to the source-scope flow and these
statements, not general SME extraction accuracy.

## Owner/adviser browser revalidation — 2026-11-14

Current frontend checks passed on isolated local data: lint, typecheck, and a
production build; the full development E2E suite (**54 passed, 1 skipped**);
and the full standalone-production E2E suite (**54 passed, 1 skipped**). The
separate closed-checkout route passed in both development and production (**1
passed each**). Coverage exercises the owner/adviser workspace, multiple
businesses, upload/reuse, extraction and reconciliation warnings, valuation and
credit intake, report viewing, marketing pages, keyboard navigation, and small
screen layouts. The single skip in each default suite is the closed-checkout
case, which was run explicitly in both environments.

These are local automated checks with synthetic accounts. They do not replace
first-time-owner/adviser sessions, provider-backed report runs, or production
service validation; those remain product-readiness evidence gaps.

## Financial statement extraction stress test — 2026-11-14

A source-backed PDF replay found three metadata/layout failures in deterministic
extraction: a $M chart could override statement units in $'000, older years in
the report could override the financial statement period list, and a statement
page with a conflicting stale PDF text layer was not sent through OCR. Unit
detection now prefers an explicit rounding declaration and statement headers;
period metadata follows extracted rows; and conflicting statement-year headers
trigger page-level OCR replacement. Regression coverage includes the unit and
period collision and OCR fallback.

The replay used Turners Auto Group's annual report for the year ended
31 March 2026, published 25 June 2026 ([official PDF](https://www.turnersautogroup.co.nz/wp-content/uploads/2026/06/Turners-Annual-Report-2026_electronic.pdf); [official reports page](https://www.turnersautogroup.co.nz/annual-interim-reports/)).
AccountIQ extracted NZD thousands for FY2026 and FY2025, including P&L, balance
sheet, and cash-flow rows. Both years passed the balance-sheet equation and
cash-flow movement tie-out. This listed multi-segment report is a layout and
calculation stress test, not evidence of broad SME statement accuracy.
Focused parser/ingestion tests: **23 passed**. Full backend suite: **906 passed,
1 skipped**.

## Cash-flow scenario shortfall warnings — 2026-11-14

The owner-entered three-year scenario now raises year-specific alerts when
modelled cash available for debt service is below entered interest and
principal, or when projected closing cash falls below zero. No-shortfall cases
also state that a screening result does not confirm ability to meet actual
obligations. Backend calculations and the browser flow cover both cases; the
model remains a separate screening scenario and does not feed reports. The
inputs and latest result are now saved with the private application draft and
are restored only when the inferred statement basis still matches.
Verification: scenario/backend endpoint checks **14 passed**; full backend
suite **904 passed, 1 skipped**; focused browser scenario **1 passed**; frontend
lint, typecheck and production build passed.

## Closed-access next step — 2026-11-14

When checkout is disabled, the signed-in wizard now links owners directly to the
private pilot proposal, where they can inspect the agreed-by-arrangement scope
and fictional sample. Proposed pricing remains separately available. Added a
dedicated Playwright regression for this route, runnable with checkout disabled
and test registration explicitly enabled. Checkout and public registration
defaults remain closed.

## Idempotent statement uploads and real report replay — 2026-11-14

Statement uploads now use a SHA-256 content key so an identical file reuses its
document and extracted rows. Different bytes with the same filename receive a
new versioned display name and a separate content-addressed source path. Failed
or abandoned pending extractions can be retried without retaining partial
rows. Regression coverage includes identical uploads, revised same-name files,
and retry after a failed extraction. A partial unique index and insert-race
recovery protect simultaneous identical submissions. The upload response now
identifies records reused from earlier uploads, and the wizard tells the owner
which saved statement was reused before they review extracted figures.

An isolated local replay of original business statements passed extraction,
source tie-outs, valuation and credit generation, browser rendering, and PDF
delivery. Re-uploading the same files reused five confirmed classification
lines. A separate three-business replay passed all expected financial tie-outs
and generated credit papers for each case; repeat uploads reused 29 confirmed
classification lines across the three packs. Those packs had no extracted
cash-flow statement rows, and valuation was not run for them because no
reviewed industry selections were supplied. No website facts were retained in
these runs, so website-background evidence was not asserted. The replay checker
now decodes HTML entities and supports PDF-specific phrases where text
extraction interleaves multi-column table cells; visual inspection confirmed
the explanatory peer-activity text is intact in the valuation PDF.

Balance-sheet and historical cash-flow indicators remain period matched, and
the wizard has an editable three-year cash-flow scenario with explicit opening
balance and operating assumptions. The scenario is separate from report
compilation. The replay statement set does not include a complete cash-flow
statement, so historical cash-flow extraction has not yet been validated on a
real business pack; synthetic text-PDF and OCR-PDF regressions remain the
available cash-flow integration evidence.

Verification: upload endpoint tests passed (**10 passed**); full backend suite
passed (**902 passed, one skipped**); frontend lint, typecheck and production
build passed; full browser suites passed (**53 development and 53 standalone
production**), including the duplicate-upload notice. Python compile checks and
`git diff --check` passed. The worktree still has separate production and
commercial launch gates.

## Owner/adviser workspace navigation and report status — 2026-11-08

The workspace now provides a visible **My reports** link to the account's full
report history. Unfinished reports use owner-facing status wording and link back
to the report status page, where payment or retry actions are available. The
browser regression follows the report-history link and checks the 320px layout.

Current verification: backend **898 passed, 1 skipped**; frontend lint,
typecheck and production build passed. Full development and standalone-
production browser suites each passed **51 tests** before these workspace
changes. The account/workspace suite passed **7 tests** in both modes afterward;
the report-history click-through passed in both modes, and the 320px
payment-status case passed in production. These are synthetic local checks, not
independent owner/adviser usability evidence. Registration and checkout remain
closed by default, and production hosting, pricing/terms approval, secure
intake, and reviewer operations remain launch gates.

## Exact-date report aggregation and NZ market snapshot — 2026-11-08

Valuation and credit could still combine balance-sheet lines that had different
exact dates but normalized to the same fiscal-year key. Both report paths now
use one latest exact-date snapshot, leave older or unmatched lines unavailable,
and carry the date-mismatch warning into readiness and report tables. Tests cover
the valuation summary/readiness path and compiled credit debt calculations.

The immutable quarterly layer now points to
`nz-market-intelligence-2026-q4-2026-11-08-r3`. The migration chart uses the
revised Stats NZ monthly rolling estimates through August 2026, including June
and July, and the layer includes a goods-trade indicator and 12-month actual
series through September. All eight BFD turnover proxies were checked against
the official June 2026 CSV; the ECE entry remains based on exact 2025 census
structural counts, with the Education and Training comparator marked low fit.
Previous snapshots were left intact. The sector review HTML was regenerated.

Verification: market-intelligence and sector-library tests passed (**21
passed**); full backend suite passed (**898 passed, one skipped**); `git diff
--check` passed. The run uses official data available as at 8 November 2026.
September migration (12 November), the national population estimate (17
November), October merchandise trade (19 November), September BFD (8 December)
and September GDP (17 December) were scheduled but not yet due. No 2026 ECE
census factsheets or next publication date were available.

## Account and workspace navigation/date consistency — 2026-11-08

The regular user's account-page brand link now returns to the owner/adviser
workspace instead of starting the report wizard. The duplicate workspace link
is removed from that header. Member-since and report dates use an explicit
New Zealand medium date format and Pacific/Auckland timezone.

The business workspace now formats its SQLite UTC timestamps with the same
explicit timezone, so statement, report and saved-application dates do not shift
when an adviser opens the account from another timezone. The browser regression
runs in America/Los_Angeles and verifies all three dates still show the
New Zealand calendar day.

Verification: the account browser regression passed in dev and
standalone-production (**one passed in each**); ESLint, typecheck, production
build and standalone preparation passed. This was a focused account-page check,
not a complete repeat of the browser suite. The workspace timezone regression
also passed in dev and standalone production (**one passed in each**).

## Editable financial scenario model — 2026-11-08

The wizard's financial review includes a three-year cash-flow scenario. At its
initial implementation it was unsaved; the 14 November update now saves the
inputs and latest result with the private application draft. It pre-fills
annual revenue and EBITDA only when the source period and
currency match. Cash, debt and operating working capital are prefilled only
from same-date, same-currency balance-sheet rows; missing balances stay blank
for owner entry. The optional scenario form is collapsed by default so the
financial review leads with reported history. Growth, margin, depreciation, cash tax, capital spending,
working capital, interest and principal assumptions are visible and editable.

The scenario projects cash flow before capital expenditure, cash available for
debt service, modelled interest and principal, closing cash and debt, and net
debt. It does not feed valuation or credit report compilation. The screen labels
it as a simplified scenario, not a full three-statement forecast, covenant test
or credit decision; assumptions and omitted items remain disclosed.
Verification: the full backend suite passed (**893 passed, one skipped**), two
full dev and standalone-production browser suites passed (**50 each**) before
the disclosure refinement. After that change, two focused scenario regressions
passed in dev and standalone production (**2 each**). Frontend lint, typecheck,
updated production build and `git diff --check` passed. This adds a scenario
tool for user testing; it does not establish accuracy on unseen customer
financial statements.

## Scanned cash-flow integration coverage — 2026-11-08

The upload integration now uses an actual generated text PDF instead of mocked
page text for the annual P&L, quarterly cash-flow and balance-sheet period case.
A second image-only cash-flow PDF runs through Tesseract, database persistence,
period-aware reconciliation, financial metrics and the historical credit-paper
table. It verifies four statement lines and their arithmetic; it does not replace
validation against an actual customer's complete cash-flow statement. Focused
tests pass (**181 passed**) and the full backend suite passes (**881 passed, one
skipped**). See `docs/usability-acceptance.md` for the precise evidence boundary.

## Public pilot enquiry route — 2026-11-08

The marketing homepage and draft pilot page now expose an optional email enquiry
link when the build has an approved `NEXT_PUBLIC_PILOT_ENQUIRY_EMAIL` value. The
link opens the visitor's mail app, sends nothing automatically and warns against
sending financial statements or credentials. No public address is configured in
the example environment, and checkout and public registration remain closed.
Focused browser checks cover a configured test address, an invalid address and a
blank address. See `docs/pilot/READINESS.md` for current verification and the
remaining owner decisions. Production browser testing also confirms the
configured link on the marketing pages and checks responsive layouts across
phone, tablet and desktop widths.

## Interim P&L readiness guard — 2026-11-08

Explicit quarterly, monthly and year-to-date P&L rows are excluded from the
annual valuation base and annual credit trend/debt-service readiness. Report
compilation also removes these rows from annual schedules and calculations,
while preserving them in the upload review. Source labels remain attached to
compiled financial inputs, the credit cash-flow table and prompt caveats. When
interim results are the only P&L evidence, both report types stay blocked until
annual P&L figures are supplied; when annual results are present, readiness
uses those and warns that the interim figures were not annualized. The warning
is exposed in the existing financial-review/readiness panel and report prompt.
Exact descriptive source periods remain visible in generated schedules, and
credit alignment checks no longer call distinct source dates aligned only
because they normalize to the same fiscal year.

Verification: focused reconciliation, valuation readiness, credit readiness,
report compilation and wizard-endpoint tests passed (**224 passed**); the full
backend suite at that point passed (**865 passed, one skipped**); the focused
production wizard browser suite passed (**20 passed**). Date-only P&L periods
now stay out of annual readiness and model calculations until the owner
confirms the exact source label covers a full financial year. The confirmation
is rechecked against the selected statements at report submission, retained in
the saved draft, and disclosed as an owner attestation because the label itself
does not establish duration. The current full backend suite passes (**867
passed, one skipped**), and the production browser suite passes (**46 passed**).
Unseen statement extraction remains an open quality area.

## Cash-flow period alignment — 2026-11-08

The cross-statement cash-flow check now compares an annual net cash movement
only with balance-sheet cash from the adjacent prior financial year. It uses
the original source period to distinguish annual statements from explicit
quarterly/monthly labels. If the opening balance is absent, or the cash flow is
not explicitly annual, AccountIQ skips the comparison and shows the missing
period or exact source label. Interim source labels remain visible in the
financial-review tables; annual labels retain their normalized fiscal-year
display. The independent operating, investing and financing activity-total
check remains available.

Verification: full backend suite passed (**865 passed, one skipped**); the full
standalone production browser suite passed (**44 passed**). The browser case
checks original quarterly-period labels in source figures, calculated metrics,
and cash-flow tables. Frontend lint, typecheck, production build and
`git diff --check` passed. Non-annual or otherwise unparseable cash-flow
periods are left un-compared and explicitly warned.

## Credit balance-sheet sign and public sample — 2026-11-07

Credit-paper calculations and compiled evidence-mode report content preserve
negative shareholders' equity as a deficit. The balance-sheet strength table
now includes the reported totals for assets, liabilities and equity plus gross
interest-bearing debt and net debt/net cash, all with their source period. A
regression checks both deterministic figures and compiled report rows.

The synthetic credit-paper PDF was regenerated as a versioned artifact and
published as a public static sample on the marketing page with fictional-data
and screening-only limitations. Its public copy matches the versioned artifact
byte for byte and the rendered sample was visually reviewed.

Verification: the full backend suite passed (**847 passed, one skipped**), the
production browser suite passed (**43 passed**), and frontend lint, TypeScript
typecheck and production build passed. These local checks do not establish
unseen-statement extraction accuracy, independent usability, professional
approval or lender acceptance. Public registration and checkout remain closed.

## Closed-by-default valuation payment and review path — 2026-11-07

Valuation Checkout is implemented but remains closed unless the operator sets
the enable flag, Stripe API/webhook secrets, approved integer NZD cents price,
public app URL and versioned public terms URL. The website and backend both
fail closed for ordinary users when checkout is not configured; direct report
generation remains an operator/test path. Only valuation uses paid checkout.

Signed webhook handling checks event signature, Checkout Session ownership,
report metadata, amount, currency and Stripe test/live mode. Unpaid sessions do
not generate reports. Paid valuation reports enter the existing human-review
gate, which blocks HTML/PDF delivery until explicit operator release. E2E uses a
zero-price synthetic payment and does not call Stripe.

Verification: **821 backend tests passed, one skipped**; **42 development
Playwright tests passed** against temporary database/data paths on alternate
local ports; TypeScript and ESLint passed. The Stripe SDK client and webhook
constructors were mocked in tests; Stripe API connectivity and live charges were
not exercised. Price, GST and engagement terms remain unapproved, so checkout is
still closed.

## Closed account creation and purchase-state clarity — 2026-11-07

With checkout and public customer intake closed, new users previously could still
create accounts, land in an empty workspace and then be blocked from starting a
report. Public registration now defaults off behind
`ACCOUNTIQ_SELF_REGISTRATION_ENABLED`; the login page explains the access boundary,
and the registration API rejects direct requests while it is off. Isolated E2E
and the explicit local demo launcher retain registration for testing.

The account report list now receives the latest owned purchase state and labels
awaiting payment, payment failure, professional review, ready and report failure
in customer language. The marketing page no longer calls the proposed service
"affordable" without a substantiated like-for-like comparison.

Verification: **824 backend tests passed, one skipped**; the production browser
suite passed **42 tests**; frontend typecheck, ESLint and production build passed.
A production browser smoke with registration disabled confirmed the create-account
control is hidden, sign-in remains available, the access message is shown, and a
direct API registration attempt returns 403. A synthetic account-history run
showed all five payment/review/report states correctly. Checkout and customer
registration remain closed unless access is explicitly configured.

## Agreed-access disclosure in report selection — 2026-11-07

The public offer says reports are available by prior agreement, checkout is
closed, and any human review depends on the agreed scope. The authenticated
wizard incorrectly labelled valuation and credit reports "Self-serve now".
Both choices now say "By arrangement"; an accessible note explains the current
access and pricing boundary and links to proposed pricing in a new tab so an
unfinished application remains open. The wizard now checks backend checkout
configuration: with the offer closed, ordinary users see access information
before uploading any statements. Direct calls to the report-generation API are
also denied to ordinary users while checkout is closed.

Verification: the focused desktop/mobile browser checks passed (**3 passed**),
the full development browser suite passed (**41 passed**) and the full
standalone-production browser suite passed (**41 passed**). TypeScript,
ESLint and the production build passed. E2E used separate local ports and
temporary databases/files in `/private/tmp`. This resolves the copy mismatch and
prevents an unpriced report from starting through the UI or API. It does not
establish independent usability, professional review quality or launch approval.

## Real-account statement and credit-output follow-up — 2026-11-07

A fresh no-provider replay of Wayne Scott Panelbeaters' three signed annual
statements completed through report generation, HTML viewing, PDF delivery and
repeat-upload mapping reuse. Source review extracted FY2025 PBT of NZD $288,028,
`Depreciation` of NZD $119,481, `Interest - IRD` finance cost of NZD $19, and
`Interest Received` of NZD $10. Normalized EBITDA is now NZD $407,518; this
supersedes the earlier $407,499 report figure, which omitted the $19 finance
cost. IRD and bank-overdraft interest labels are recognized as finance costs,
and explicit finance-cost totals take precedence over component rows to avoid
double counting.

When the credit intake has no repayment-source answer, the paper now says
**Not confirmed** and asks for a supported cash budget or evidence for another
source. An explicit management answer is attributed and must be verified. The
same wording is covered through the compiled evidence-mode report content. The
fresh valuation and credit reports were 36 and 19 pages; their rendered HTML
audits passed with no issues, and 18 reviewed classifications were reused on
repeat upload. Website retrieval retained no facts in this run, and the
statements supplied no cash-flow statement periods, so neither website context
nor historical cash-flow analysis is claimed. Evidence is in
`output/verification/20261107-continuation-wayne-r6/`.

Verification: focused repayment-source tests passed (**21 passed**); the full
backend suite passed (**808 passed, 1 skipped**, one Starlette/httpx deprecation
warning). The 7 November production browser suite passed **41 tests**; frontend
typecheck, lint and production build passed. The verifier used the actual
application routes with provider calls and email disabled. This is not
provider-backed generation, independent usability evidence, professional
sign-off or lender acceptance.

## Credit balance-sheet snapshot alignment — 2026-11-07

Credit calculations previously used the latest extracted value per line even
when the values came from different balance-sheet dates. Net debt, operating
working capital, NTOA and borrowing-base support now use one latest dated
snapshot; older rows are not carried into combined measures. Same-date missing
inputs remain unavailable. A regression covers the mixed-period case.

The retained signed-account replay completed valuation and credit HTML/PDF
delivery and reused 18 confirmed classifications. The FY2025 credit balance
sheet reported NZD $234,089 cash, $289,530 receivables, $5,000 stock, $583,672
fixed assets, $325,259 payables and $738,313 short-term debt. Derived screening
measures were $(3,605) operating working capital, $580,067 NTOA and a $511,484
borrowing-base proxy. Credit coverage remains proposed-facility-only; no
cash-flow statement was supplied, so historic cash-flow analysis stays
unavailable. Website retrieval retained no facts in the restricted run.

The verifier now checks expected and forbidden case text in report content,
HTML and PDF. Focused report/credit tests passed (84); full backend passed (846,
1 skipped). Professional sign-off, provider-backed quality and lender
acceptance remain open.

## Production owner/adviser journey regression — 2026-11-07

The current production build passed its browser suite (**43 passed**) against
disposable backend data under `/private/tmp`. Coverage included first-account
onboarding, owner and adviser workspaces, switching businesses without losing
answers, saved-statement reuse, mobile navigation and overflow, report access
disclosure, extraction/reconciliation warnings, adaptive valuation and credit
intake, report viewer safety, and operator review/release states. The current
backend suite passed (**846 passed, 1 skipped**); ESLint, TypeScript typecheck
and the production build passed.

Typecheck initially encountered byte-identical conflict copies in ignored
`.next/types` output. `tsconfig.json` now excludes only Next-generated conflict
copies ending in ` 2.ts`; canonical generated types remain included. Typecheck
passed with those duplicates deliberately reintroduced, and the production
build passed with the updated configuration. This is a local generated-artifact
issue, not an application-source failure. The checks do not verify an
internet-hosted deployment, live checkout, provider-backed quality, independent
first-time-user usability or professional/lender acceptance.

## Deterministic cash-flow statement extraction — 2026-11-07

The no-provider extraction path now recognizes cash-flow statement headings and
common operating, investing, financing, and net cash movement labels. Extracted
cash-flow rows retain their period, source label, statement type, and signs and
are persisted for downstream cash-flow review and modelling. Added parser and
no-key ingestion regressions so both statement values and outflow signs are
checked end to end.

Verification: focused extraction, ingestion, reconciliation and wizard cash-flow
checks passed (**33 passed**); the full backend suite passed (**803 passed, one
skipped**). Quarterly market-intelligence and sector-library tests passed
(**18 passed**), the review HTML was regenerated, and `git diff --check` passed.

## DCF reinvestment input and depreciation disclosure — 2026-11-07

When the selected valuation base period has no reported depreciation or
amortisation, valuation readiness now flags annual maintenance capex as a
required model input. The owner must give an amount and cite supporting
information; an explicitly supported $0 remains valid. Queue and background
generation both enforce the requirement. Where depreciation is unavailable but
capex is supported, the DCF uses no depreciation tax shield and labels that
assumption in both the DCF and assumption-source tables. An explicit reported
zero remains distinguishable from a missing line.

Verification: **802 backend tests passed, one skipped**; the targeted valuation,
interview and wizard regression set passed (**183 passed**). The adaptive
valuation and credit browser journeys passed (**2 passed**) against isolated
temporary storage on alternate ports. TypeScript typecheck and production build
passed. ESLint stalled without output for more than 30 seconds in both the
synchronized workspace and a temporary source copy; no lint result is claimed.
Independent owner/adviser usability and OCR accuracy on unseen statements remain
unverified.

## Valuation model period and balance-sheet coherence — 2026-11-07

Valuation readiness now chooses the latest period with both revenue and EBITDA.
It blocks generation when the selected statements have no matching period and
warns when newer extracted figures do not align. DCF growth history stops at the
model base period, which is printed in the DCF table.

Balance-sheet modelling now uses one latest-date snapshot. Missing newer lines
stay unavailable instead of being carried from an older period. The DCF debt and
cash bridge uses that same snapshot; debt must be a stated total or include both
current and non-current components, otherwise the owner must confirm it. The
working-capital ratio is calculated only where same-period revenue is available,
and the DCF identifies its source period.

Verification: focused valuation, report, and wizard tests passed (**232 passed**);
the full backend suite passed (**796 passed, one skipped**). The production browser
suite passed (**41 passed**), including period-mismatch readiness, admin sign-in,
owner/adviser workspace, valuation, credit and mobile journeys. Frontend typecheck,
production build, ESLint against an isolated source copy, and `git diff --check`
passed. Independent owner/adviser usability and OCR accuracy on unseen financial
statements remain unverified.

## EBITDA bridge requires complete same-period inputs — 2026-11-07

The shared EBITDA derivation previously treated absent tax, interest or depreciation
lines as zero. A net-profit-only source could therefore produce an understated EBITDA
figure and feed it into both valuation and credit schedules. The bridge now prefers
reported EBITDA; calculated EBITDA requires same-period depreciation and finance-cost
inputs, plus tax when starting from net profit. Valuation readiness blocks a DCF when
the selected accounts do not support an EBITDA basis. Credit schedules preserve missing
EBITDA as unavailable and withhold an overall capacity result that depends on it.

Verification: the regression reproduced the prior false $115,000 EBITDA from $100,000
net profit, $10,000 depreciation and $5,000 interest with no tax input. Focused backend
tests passed (**183 passed**); the full backend suite passed (**786 passed, one skipped**).
The production browser suite passed (**40 passed**), including the owner-facing message.
Frontend typecheck, production build and ESLint in an isolated copy passed. OCR accuracy
on unseen customer statements and independent owner/adviser usability remain unverified.

## Owner/adviser business workspace — 2026-11-07

Regular users now land on an account-scoped businesses-and-clients workspace.
It groups statements and latest-report status, distinguishes ready, processing
and failed uploads, and offers direct actions to reuse completed statements,
add statements for a named business, or open its latest report. The API scopes
both the workspace summary and saved-statement list to the authenticated user;
cross-user business lookups return not found. Selecting another business does
not replace an unfinished report application.

This supports an individual adviser account managing several client businesses;
it does not add shared client access or adviser teams. Verification: the full
backend suite passed with 780 passed and one skipped; the production browser suite
passed 39 tests, including owner onboarding, adviser workspace, report reuse,
valuation, credit, security, sample PDF and mobile checks. Frontend typecheck,
production build and ESLint against an isolated source copy passed. The 5 focused
workspace browser cases passed after the final file-status wording change and include
a 390px horizontal-overflow check.
Independent adviser usability and live paid delivery remain unverified.

## Financial statement review warning clarity — 2026-11-07

The credit paper now carries a deterministic historical cash-flow table with source
periods, cash conversion and reconciliation variances; report validation rejects
changed figures. The owner-facing wizard no longer labels missing cash-flow lines as
reconciled.

Review now labels an extracted cash-flow statement incomplete whenever activity lines
are missing or reconciliation warnings remain. The owner-facing wizard lists both
missing lines and calculation issues, and does not claim cash-flow reconciliation in
those cases. Report preparation remains available with the gaps disclosed. Tests after
the 7 November follow-up: 777 backend passed, one skipped; frontend typecheck and
production build passed; the production-mode browser suite passed 35 tests. ESLint
passed against matching source and lockfile in `/private/tmp`; the workspace copy
stalled while loading typescript-eslint from its synchronized dependency tree.
Balance-sheet review now treats missing
core classifications, current asset/liability component mismatches, and unclassified
lines as incomplete; reported zero balances still receive component checks. The report
picker shows warnings and accounting identity issues. Valuation ratio analysis now includes period-matched current
and quick ratios plus total liabilities / equity; missing inputs remain unavailable,
and leverage is N/M when equity is non-positive. Negative equity retains its sign in
the balance-sheet summary, and revenue growth is not calculated across missing years.
Independent first-time-user testing, provider-backed output, professional review and
lender acceptance remain open. See
`docs/usability-acceptance.md`.

## Original-account report and beta cohort revalidation — 2026-10-15

Fresh no-mock production-browser runs from Towing And Recovery's two original
multi-year files produced both a 34-page valuation and 18-page credit paper.
The beta uses the supplied total unlevered value 2.440310821 from Trucking
`Industry Averages!F100`, with all four `indname.xls` members and cited,
valuation-date-filtered activity research. The selection is explicitly a
reviewer-chosen broad proxy; Mobio's moving-services activity is a visible
comparability caveat. The report reconciles the 1.9x DCF-implied multiple to the
4.25x multiple-model convention and shows the gap without tuning beta to fit it.
Both final HTML/PDF artifacts passed quality audits; 279 focused backend tests
passed. API runs also generated both report types from the original Wayne and
Barakat files. Towing's first generic-industry attempt was correctly blocked and
only continued after an explicit review selection.

The outputs are evidence-mode first drafts with no AI provider call. This does
not prove independent first-time-user ease, current peer classification for all
industries, provider-backed report quality, professional sign-off, lender
acceptance or production readiness. Credit facility terms remain illustrative;
the credit retains 14 unanswered information gaps and the valuation retains 19.
See
`docs/accounts-to-report-acceptance.md` and
`docs/private-company-beta.md`.

## Financial source coherence and debt-bridge confirmation — 2026-10-15

The fresh Wayne and Barakat evidence-mode replays generated both report types
from their original multi-year accounts, with 18 and six reviewed mappings
reused on repeated uploads. Towing's separate tax-bridge replay also passed. An
independent arithmetic audit found supported gross-profit and aggregate-tax/NPAT
bridges within $1 and no balance-sheet identity issues across the three entities.

The review caught a $12,138 COGS difference between Barakat's FY2025 accounts and
FY2026 comparative. The former 0.5% source tolerance hid this overlap even though
selected FY2025 profit rows came from the comparative. Source-row tolerance is
now 0.1%, with the existing 0.5% retained for the derived EBITDA comparison. The
conflict is shown for review and the acceptance scenario selected the FY2026
comparative, which restores the gross-profit bridge. The evidence and independent
audit are under `output/verification/20261015-strict-source-coherence-cash-confirmation/`.

Valuation generation now requires the user to confirm debt or cash when the
latest reviewed balance sheet lacks either classified line. An explicit zero is
accepted; missing balances no longer silently become zero in the equity bridge.
Regressions confirm that older balances cannot satisfy the latest-period check.
The backend suite passed 755 tests with one skipped, frontend typecheck/lint
passed, and the targeted wizard browser journey passed. The Barakat report used
total unlevered beta 3.785669393 from the supplied `totalbetaRest.xls` cell
Industry Averages!F38 and listed the `indname.xls` constituents. These focused
runs disabled website fact collection; retained website-background acceptance
is recorded in `docs/accounts-to-report-acceptance.md`. Provider-backed report
quality, first-time-user testing, professional sign-off and lender acceptance
remain open.

## Pricing benchmark — 2026-10-15

Current proposed valuation tiers of NZ$1,995 / NZ$2,995 / from NZ$3,995 are
11.2%–11.9% below Bizval NZ's published turnover bands. The scope is not
equivalent: AccountIQ proposes a reviewed indicative report, not an independent
Chartered Accountant valuation opinion. The NZ$1,495 credit-paper price remains
provisional because no like-for-like public per-report fee was verified. No
checkout or live payment is enabled. See
`docs/market-pricing-benchmark-2026-10-15.md`.

## Cross-entity report acceptance — 2026-10-10

Fresh original-file local runs completed five reports across Towing And Recovery,
Wayne Scott Panelbeaters & Spraypainters, and Barakat Contractors. Real browser
verification confirmed a no-mock Towing upload-to-credit-PDF journey. Wayne's
valuation uses the supplied Damodaran private-company total beta (2.882775) and
reused 18 reviewed mappings; Barakat credit reused six. This is reviewed mapping
reuse, not autonomous model retraining. The cascading financial
source review now rechecks derived conflicts after each selection, and its UI
regression passes. Barakat valuation now maps fencing installation to
Engineering/Construction and uses regional total unlevered beta 3.785669 from
`totalbetaRest.xls` Industry Averages!F38; its source cohort and broad-proxy
limitations appear in a fresh 43-page report. FY26 normalized EBITDA is $899,127;
the DCF midpoint is $2,588,425 before and $2,353,642 after a separate 9.07%
illiquidity adjustment. Its 3.50x-5.00x multiples cross-check is explicitly a
model convention without retrieved transaction evidence. Browser HTML and PDF
audits passed on the final render. Full backend verification: 737 passed, 1 skipped.
The generated reports remain local
evidence-mode drafts; provider-backed AI, production service, and independent
client/lender readiness are unverified. See `docs/accounts-to-report-acceptance.md`
and private evidence under `output/verification/20261010-readiness/`.

## Owner-pay allocation and website evidence reuse — 2026-10-10

The Barakat statement line “Shareholder Employee Salaries” is now allocated to
the general owner_remuneration category and displayed in the multi-year P&L as
source detail already included in EBITDA. The bridge separates those salaries
from other income, so FY26 shows ($360,000) owner pay, $6,609 other income and
$899,127 EBITDA without double counting. No automatic add-back is assumed.

Evidence-mode report generation can reuse recent company website passages from
a completed report for the same user, company and website host when fresh
retrieval fails. Reuse is limited to 30 days, requires cited source passages and
timestamps, preserves the original retrieval time, and is disclosed in the
report. A fresh Barakat report used this path and automatically classified the
fencing activity as Engineering/Construction from the retained source text;
the intake did not provide an industry. The 43-page browser/PDF output and the
Venture Build visual comparison passed. Backend suite: 743 passed, 1 skipped.

Fresh public-site retrieval was unavailable in this follow-up run, so the final
report's five website facts were reused from the verified same-day retrieval.
First-time-user usability, provider-backed AI, reliable fresh retrieval across
sites, production deployment, credit completeness and lender acceptance remain
open.

## Guided intake expectations — 2026-10-10

Made the two-stage question flow clear before users enter it: the first answers establish
context, then report-specific follow-ups check facts the accounts and website cannot
establish. Both valuation and credit screens now explain that tailored step and that
unknown answers remain visible as information gaps. Interview progress counts answered
and explicitly unknown responses as recorded, while still reporting unknowns separately.
Users can mark unanswered items in a section unknown in one action; completed answers are
preserved, and incomplete funding/debt schedules stay out of calculations.

Verification: 95 focused backend tests passed; frontend typecheck and lint passed. The
valuation intake/report browser journey, credit research-screen copy, and adaptive
unknown-response progress browser check passed. This work is one acceptance criterion
within the existing active end-to-end readiness goal; market readiness and real-account
valuation comparison work remain open.

## Adaptive management interview — 2026-10-03

Implemented the user's explicit goal of fuller, conditional questions for both valuation
and credit reports. The wizard now reuses the accounts and approved website context,
asks about current trading, continuity, customer concentration, premises and material
risks, and adds purpose-specific questions. Answers save in the existing private draft;
unknown is distinct from zero and remains visible in the report.

Valuation captures date, scope/interest, forecast support, supported maintenance capex
and balance changes. Credit captures a reconciled funding plan, retained/refinanced
debts and a dated 12-month cash budget. Deterministic cash coverage includes listed
retained and proposed repayments. Missing inputs suppress that calculation; a cash
shortfall prevents a positive recommendation. Reports distinguish management answers
captured from evidence verified and never confer automatic client/lender readiness.

Real-account browser acceptance reused the three previously ingested files, five years
and 18 reviewed mappings; both report types produced browser and PDF outputs with
private unknowns preserved. Separate labelled synthetic cases prove complete debt/cash
answers and a supported capex override flow through calculations. See
`docs/adaptive-report-intake.md` and the private verification artifacts under
`output/verification/20261003-adaptive-intake/` for checks and boundaries.

The local preview on port 3000 uses the updated production frontend and evidence-mode
backend. The live external AI provider and independent first-time-user usability are
not established by this acceptance. Source documents, assumptions and professional
review remain prerequisites for reliance.

## Information sufficiency and failure recovery — 2026-10-03

The user asked whether both report journeys are easy and collect enough information for
credible client reports. The real-account evidence proves draft production and delivery;
it does not prove unconditional client readiness, first-time-user usability, or live
external AI-provider generation. Case-specific follow-ups and an evidence-completeness
review remain necessary, particularly full borrower debt/cash-flow evidence for credit
and source-confirmed assumptions for valuation. See `docs/usability-acceptance.md` for
the explicit boundaries and the superseded valuation acceptance record.

Fixed a valuation recovery dead end: expose the safe failure reason and allow reviewing
saved details with the existing accounts. Source conflicts are rechecked and answers
are retained. Removed promises that five answers always suffice. Typecheck, lint and
production build passed; all 11 wizard browser cases passed across the run and targeted
rerun after a test-selector correction. The new recovery test confirms industry changes
survive refresh and resubmit with the same source IDs.

## Private-company beta correction — 2026-10-02

The previous valuation acceptance verified delivery and financial tie-outs but missed a beta-1 fallback. That valuation result is superseded. All non-demo valuations now resolve Damodaran total unlevered beta from the supplied, versioned Australia/NZ/Canada workbook and retain source-cell/hash evidence and industry constituents. Business & Consumer Services uses 2.882775046714589 from Industry Averages!F22; collision-repair mapping is supported by AMA and Boyd activity evidence. Unsupported classifications require review, with an optional published-industry selector available in the wizard.

The app now discloses an all-equity operating valuation when target market-value financing inputs are absent, preserves actual net debt in the equity bridge, and supports explicit beta relevering/weighted WACC arithmetic in the calculation helper. Terminal working capital is recalculated at terminal growth. Other market and reinvestment assumptions remain disclosed model inputs in evidence mode.

The full backend suite passed 696 tests with one skipped; the subsequent report-label checks passed 184 tests. Frontend typecheck, lint and production build passed. The real uploaded-accounts report completed through the browser, including PDF download and history, with no route mocks. The reusable private-beta skill is installed. See `docs/private-company-beta.md` and the private source/arithmetic/PDF proof under `output/verification/20261002-private-beta/`.

## Real-account usability acceptance — 2026-10-02

Completed the user journey against a fresh OneDrive holdout: three scanned annual
statements, 70 pages and five financial years. Repaired OCR percentage/year-column
alignment, retained confirmed account mappings, added source-linked financial review,
private server-side draft recovery, report history, immediate downloads, mobile table
containment and a second-report action that reuses owned accounts.

The website reader now handles global theme classes and explicit service lists, retaining
source text and URLs for adapted client background. Credit screening now distinguishes
proposed-facility EBITDA coverage from whole-borrower repayment capacity. Existing or
unknown borrowings prevent an unsupported additional-headroom conclusion.

Accepted local outputs: valuation report 5 (36 pages) and credit paper 6 (23 pages),
generated from actual uploaded accounts and live public client pages with demo/E2E modes
off. Source financial tie-outs, website provenance, browser journeys and key PDF pages
passed review. Management unknowns remain unknown; credit terms are labelled test
assumptions. No paid transaction database or independent professional opinion is claimed.

Validation: 638 backend tests passed, one skipped; typecheck, lint and production build
passed. All 28 browser regression cases passed across the final run and targeted reruns
of a reused-admin setup conflict and local timeout. The real-file browser acceptance
passed both reports. See `docs/usability-acceptance.md` and private evidence under
`output/verification/20261002-ux-audit/`. No production deployment or payment activation.


## Pricing repositioned against Bizval NZ — 2026-10-02

The user rejected the entry-level draft prices and requested a modest discount to
comparable valuation providers, specifically Bizval. Current primary-source research
is retained in `docs/website/proposed-pricing.json`, including lower-priced software
and service alternatives rather than implying AccountIQ is cheapest in the market.

Proposed valuation service fees now exclude GST where applicable: NZ$1,995 below
NZ$2m turnover, NZ$2,995 at NZ$2m–$10m, and from NZ$3,995 above NZ$10m subject to
scope. These are approximately 11–12% below Bizval's published matching bands.
The credit-paper fee is provisionally NZ$1,495 excluding GST, a commercial hypothesis
with no verified like-for-like public competitor price. The old NZ$495 pilot default
is retired; the pilot now follows the same valuation bands.

The higher-priced proposal includes a human check of financial inputs and assumptions
plus one findings discussion. This is proposed engagement scope, not a claim that a
qualified independent opinion is already delivered or that reviewer capacity has been
appointed. Final reviewer, scope, tax and timing still require agreement. No new credit
review/release workflow, payment feature or public deployment was added.

Website and pilot pages share pricing constants. Existing pricing/browser assertions
were updated; lint, typecheck and production build passed, as did all 9 relevant
marketing, mobile and pilot-offer browser checks. Screenshots at 320, 390, 768 and
1440 pixels showed no horizontal overflow. The local production preview was restarted.
Evidence: `output/verification/20261002-pricing/`. The earlier prices below are history.

## Public website and proposed pricing — 2026-10-01

The public root page now explains indicative business valuations and credit papers,
uploaded financial statements, client-website background, supporting public sources,
source limitations and the four-step report workflow. It includes keyboard-operable
report previews, mobile navigation, FAQs and the existing fictional 36-page PDF sample.
The protected `/workspace` route retains admin/customer routing after authentication.

Proposed launch pricing is NZ$295 for a valuation first draft and NZ$395 for a credit
paper first draft. Scope and exclusions, pending GST treatment and closed checkout
are explicit. These are hypotheses, not a live offer. The separately scoped NZ$495
reviewed valuation pilot remains distinct. Research and scope rationale are saved in
`docs/website/proposed-pricing.json`; there is no claim that paid transaction datasets
are integrated or that model assumptions are retrieved market evidence.

Fresh checks: lint, TypeScript and production build passed. Full development and
standalone-production Playwright suites each passed 27 tests, including existing
authentication, admin, uploads, valuation and credit-paper journeys. Test data was
isolated under `/private/tmp`; 63 frontend files were hash-matched to the tested copy.
Production screenshots were inspected at desktop, tablet and phone sizes; no page
errors or horizontal overflow were observed at 320, 390, 768 and 1440 pixels. The
original workspace production homepage and sample PDF also returned HTTP 200 with
the backend offline. Evidence is in `output/verification/20261001-website/`.

This completes the local website implementation. It does not publish the site,
open checkout, confirm commercial terms or change the earlier report-verification
scope. The historical backend result below was not rerun for this frontend change.

## Current verification and private pilot — 2026-09-13

Fresh original-account acceptance generated four readable website-backed reports
from the supplied Barakat and Towing multi-year PDFs: two valuations and two credit
papers. Both production customer browser journeys also completed actual uploads,
classification review and downloads. Reviewed mappings were reused on re-upload;
unfamiliar labels and new years/amounts remain covered by actual-PDF regressions.
See `docs/accounts-to-report-acceptance.md` for private evidence paths and limits.

The separate operator-run valuation pilot now has a draft offer, persistent review
and payment-evidence gate, watermarked operator preview, version-bound release,
manual delivery record, audit history and stopped-store backup tool. A concurrent
report change cannot replace approved download content. Pilot registration is
closed, intake is operator-only and no pilot ready emails are sent. Real customer
accounts remain private; the public sample is entirely fictional.

Current backend regression: 623 passed, 1 skipped. Frontend lint, typecheck and
build passed; dev and production Playwright each passed 19 tests. Fictional pilot
ingestion-to-release and backup integrity checks passed. The dated operating record
is `docs/pilot/IMPLEMENTATION-LOG.md`; owner actions are in `docs/pilot/READINESS.md`.
No public deployment, live charge, outreach, commercial approval or professional
client report approval is established by these software checks. The older launch
gap lists below are historical: the optional local review gate is now implemented,
while hosted paid delivery and business approvals remain separate work.

## Current verification — 2026-09-06

The real-account ingestion-to-report goal is verified locally in evidence mode.
Original Barakat and Towing multi-year PDFs produced four completed browser/PDF
reports, and both customer browser flows completed real downloads. Confirmed
account classifications are now reused on later uploads within the same user's
statement/section context. Unknown labels remain reviewable. This supersedes
older demo-only verification notes below; it does not establish live AI-provider
readiness or completion of payment, review and production launch work.

See `docs/accounts-to-report-acceptance.md` for acceptance scope, private artifact
locations, source provenance, learning checks and current regressions.

Client website background is now verified in both report types. The public-page
reader extracts business paragraphs and relevant About/Services pages, adapts
supported facts with source provenance, and adds report-specific assessment
considerations. A trailing-slash redirect bug was fixed. Fresh original-account
uploads and live Towing/Barakat website retrieval produced all four reports;
final PDFs were visually checked and financial tables remained unchanged.
Artifacts: `output/verification/20260906-website-background/`. Backend regression:
605 passed, 1 skipped. This remains local evidence-mode acceptance.

## Project Reference

See: .planning/PROJECT.md (updated 2026-07-05)

**Core value:** Upload financials, answer a few questions, receive a first-draft professional financial report in minutes.
**Current focus:** Valuation-first report experience and paid Valuation Advisory MVP feature slices.

## Roadmap Status

| Phase | Name | Status |
|-------|------|--------|
| 1 | Security & Auth Foundation | ✅ Complete (2026-05-06) |
| 2 | Multi-User Data Isolation | ✅ Complete |
| 3 | Business Profile Intake | ✅ Complete (2026-05-12) |
| 3.5 | Admin Gate + User Wizard Shell | ✅ Complete (2026-05-13) |
| 4 | Extraction Quality | ✅ Complete |
| 5 | Report Generation Engine | ✅ Implemented; review launch gaps |
| 6 | Payment Integration | ⬜ Not started |
| 7 | PDF Rendering & Delivery | 🟡 Valuation browser/PDF report pack implemented in active worktree; production delivery flow still pending |

## Active Phase

**Paid Valuation Advisory MVP** - valuation-first implementation in progress in the active worktree.

The primary UI now lives in `web/` as a Next.js App Router app. FastAPI remains the backend of record. The old `frontend/index.html` app is a disabled-by-default legacy fallback.

The implementation plan lives at `docs/superpowers/plans/2026-07-01-paid-valuation-mvp.md`. The current valuation-report specification lives at `docs/valuation-report-input-spec.md`.

Active worktree progress:

- Valuation Advisory is the only active self-serve report journey; other report families remain visible as coming-soon options rather than routing users into unrelated questionnaires.
- Current statement QA preserves owner-confirmed reporting scale through source-line remapping and keeps combined trade-and-other receivable/payable captions separate from pure AR/AP and collateral/working-capital calculations. The expanded synthetic verifier checks balance-sheet and cash-flow calculations and compiles a credit paper in a disposable evidence-mode database; the private-pilot offer remains valuation-only. See `docs/pilot/READINESS.md`.
- The wizard waits for extraction, then asks five required private valuation answers with progressive disclosure, a live required-answer checklist, optional public-source hints, optional private context, optional expert overrides, and a separate earnings-adjustment review.
- Local no-key demo mode is explicit via `ACCOUNTIQ_DEMO_MODE=true` or `scripts/start-demo-backend.sh`; live mode without a real Anthropic key fails before a report is queued instead of silently producing simulated work.
- The valuation report pack now includes a professional browser report and PDF artifact with cover, contents, formal report-letter/basis-of-preparation front matter, default AccountIQ valuation-team prepared-by identity, numbered sections, valuation snapshot, DCF/WACC/multiples/sensitivity content, source trail, management-input trail, demo labelling, and artifact audits.
- The browser report view is now treated as a first-class review surface for the valuation pack, not a temporary fallback; the route/OpenAPI description and regression coverage use this framing.
- Deterministic sample artifacts can be generated with `scripts/generate_sample_valuation_html.py` and `scripts/generate_sample_valuation_pdf.py`; the generators now run structured-content audits before rendering and rendered HTML/PDF audits after writing, while `scripts/audit_valuation_report.py` remains the explicit audit tool for saved artifacts and live-smoke outputs.
- Goal completion audit is captured in `docs/valuation-report-goal-audit.md`; structural example parity is captured in `docs/valuation-example-parity-checklist.md`; the current rendered AccountIQ visual review pack is generated at `output/html/valuation-visual-parity-review.html`, can accept original-report page images through `--reference-manifest`, and can generate a fill-in reference manifest template; completion is not yet claimed because mapped original-PDF side-by-side review and live provider-backed smoke evidence remain open.

Launch/commercial gaps still open:

- Stripe payment gate.
- Purchase history/account surfaces.
- Production legal/trust pages and public acquisition/pricing surface.
- Live checkout, production deployment hardening and end-to-end paid delivery flow.

Latest verified checks:

- Backend pytest from merged refactor baseline: 116 passed, 1 skipped, 1 xpassed
- Valuation report rendering/quality/PDF focused suite: 219 passed
- Report prompt/generation validation suite: 60 passed
- Local demo/admin/wizard focused suite: 72 passed, 1 warning
- Latest focused browser/PDF delivery checks: `tests/test_report_viewer.py` 34 passed; `tests/test_pdf_delivery.py` 6 passed
- Generated deterministic sample valuation artifacts: `output/html/accountiq-demo-sample-indicative-valuation.html` and `output/pdf/accountiq-demo-sample-indicative-valuation.pdf`
- Artifact audits passed for the generated sample browser report and 29-page PDF; PDF audit confirmed 29/29 demo-labelled pages and no non-public source URLs
- Visual PDF preview rendered key pages under `tmp/pdfs/valuation-preview/` covering cover, contents, report-letter/basis front matter, DCF, sensitivity, specific risks, sources, disclaimer, general principles and glossary
- Current flow/static checks: `tests/test_wizard_endpoints.py` 53 passed, 1 Starlette warning; `npm run typecheck`; `npm run lint`; `npm run build`
- Current valuation wizard browser flow: `PLAYWRIGHT_BASE_URL=http://localhost:3001 PLAYWRIGHT_FRONTEND_URL=http://localhost:3001 PLAYWRIGHT_FRONTEND_COMMAND='npx next dev --port 3001' npx playwright test e2e/wizard.spec.ts --project=chromium` 4 passed
- Current full frontend E2E flow: `PLAYWRIGHT_BASE_URL=http://localhost:3001 PLAYWRIGHT_FRONTEND_URL=http://localhost:3001 PLAYWRIGHT_FRONTEND_COMMAND='npx next dev --port 3001' npm run test:e2e` 12 passed
- Playwright config now supports alternate frontend URLs via `PLAYWRIGHT_BASE_URL` / `PLAYWRIGHT_FRONTEND_URL`, so focused E2E can run without taking over a user's active `localhost:3000` session
- Goal audit artifact added: `docs/valuation-report-goal-audit.md`; example parity checklist added: `docs/valuation-example-parity-checklist.md`; visual parity review pack generated at `output/html/valuation-visual-parity-review.html`; fresh artifact audits passed for the deterministic demo HTML and 29-page PDF.
- Visual preview/pack focused verification: `venv/bin/python -m pytest tests/test_pdf_preview_renderer.py -q --tb=short` 11 passed; generated pack has 20 images, 22 links and no missing image references, and reference PDF/page map plus reference image-manifest template generation are covered.
- Latest sample-generator/report-quality gate: `tests/test_report_rendering.py tests/test_report_viewer.py tests/test_report_quality.py tests/test_sample_html_generator.py tests/test_sample_pdf_generator.py` 219 passed; deterministic HTML/PDF sample generation reran successfully with built-in structured and rendered artifact audits.
- Dev Playwright baseline: 10 passed
- Standalone production Playwright baseline: 10 passed
- Focused valuation wizard Playwright execution was rerun on alternate port 3001 while the user's active localhost app remained on port 3000.
- 2026-11-15 verification after statement-scale and combined-caption corrections: backend 976 passed, 1 skipped; development and standalone production Playwright each 61 passed, 1 skipped; lint/typecheck passed; expanded `scripts/verify_pilot.py` completed with six overlaps resolved, a 37-page valuation through the pilot release gate, and a 21-page evidence-mode credit paper outside pilot mode. Synthetic balance-sheet and cash-flow model figures reconciled. Current marketing PDFs are these two route-generated reports; their artifact checks passed and the focused production marketing suite passed 6/6.
- 2026-11-15 source-line conflict audit: materially different extractions of the same canonical line/year within one uploaded file are now withheld from analysis and block interview/report generation. The owner workflow highlights the source lines and prevents continuation until reclassification or clearer statements. Focused reconciliation/wizard tests passed (138); supporting-line reclassification regression passed (1); full backend passed (981 passed, 1 skipped); lint/typecheck and focused development/production browser checks passed (1 each); production build succeeded. See `docs/usability-acceptance.md` and `docs/pilot/READINESS.md`.
- 2026-11-15 balance-sheet sign audit: a negative credit-balance liability presentation no longer causes a false identity mismatch; the owner review shows how the liability magnitude was used, while the source amount remains signed. Wrong-magnitude controls remained red. Backend suite 984 passed, 1 skipped; full production browser suite 63 passed, 1 skipped; lint/typecheck and production build passed. See `docs/accounts-to-report-acceptance.md` and `docs/pilot/READINESS.md`.
- 2026-11-15 credit cash-budget audit: a zero whole-dollar surplus is now described as no cash cushion and replaces a positive recommendation. Backend suite 985 passed, 1 skipped; focused adaptive suite 27 passed; targeted standalone production credit journey passed; lint/typecheck passed. See `docs/accounts-to-report-acceptance.md` and `docs/pilot/READINESS.md`.
- 2026-11-27 private-pilot data-flow gate: financial statement extraction now stays local even when an OpenAI key is configured; provider extraction requires an explicit operator-only opt-in. The admin Settings page discloses the active path. Synthetic upload regression passed with a fake key and a provider-call sentinel; full backend suite 1,029 passed, 1 skipped; frontend lint/typecheck/build and pilot launcher syntax passed. A focused Playwright run was blocked because the sandbox denied loopback binds on ports 8765 and 8766; API settings and ingestion regressions passed. See `docs/pilot/OPERATOR-RUNBOOK.md` and `docs/pilot/READINESS.md`.
- 2026-11-27 scenario model audit: added 40 reproducible assumption combinations that require the selected balance-sheet roll-forward to reconcile assets to liabilities and equity within one cent; all pass, as did a separate 500-case local synthetic probe. Full backend suite now 1,030 passed, 1 skipped. The scenario remains illustrative and does not feed report conclusions. See `docs/financial-modeling.md` and `docs/pilot/READINESS.md`.
- 2026-11-27 end-to-end statement-to-report replay: regenerated two fictional PDFs and verified all 78 period/key rows exactly, no extras/duplicates, statement reconciliations, valuation and credit HTML/PDF audits, release gates and the scenario model. `scripts/verify_pilot.py` now enforces exact extracted-key sets and creates owner-only output directories for generated credentials. Fresh run passed; evidence is listed in `docs/accounts-to-report-acceptance.md`.
- 2026-11-28 private-pilot CTA, historical DSCR disclosure and credit coverage verification: two focused Playwright checks passed using the user's local test email; no email was sent. Production build, lint and typecheck passed with the public enquiry setting blank; 2,219 server/standalone production artifacts contained no test address. The focused dev run recreated an ignored `.next/dev` cache that contains the address. A fresh generated credit PDF had lacked an explicit historical DSCR status despite prompt safeguards; the deterministic historical-ratio table now states “Not available / Not calculated” with the missing historical inputs and separates the proposed-facility proxy. Sample HTML/PDF were regenerated. Full backend suite passed (1,065 passed, 1 skipped); the fresh synthetic 78-row statement-to-report replay and HTML/PDF audits passed. Owner/adviser acceptance sessions, approved public contact configuration, legal/service terms, secure hosted intake/storage and professional review remain open. See `docs/pilot/READINESS.md`.
- 2026-11-29 FX cash-flow statement-PDF replay: the full private-pilot verifier now carries a separately reported FX cash effect through generated PDFs, actual upload, deterministic extraction, financial review/reconciliation, scenario modeling, valuation and credit report generation. All 84 expected statement-period rows matched, the FY2024–FY2026 FX effects reconciled, and both reports passed HTML/PDF audits; page 9 of the 23-page credit paper was visually reviewed. The initial failure came from the synthetic fixture printing its long caption over the amount; the fixture now fits long labels and a PDF text-extraction test guards it. Focused extraction/reconciliation/report tests passed (199); backend suite passed (1,120 passed, 1 skipped); production build/contact artifact audit passed with no unapproved address embedded. No customer data, payment, email, deployment or commit. Scanned-PDF OCR and independent owner/adviser acceptance remain open. See `docs/pilot/VERIFICATION-RESULTS-2026-11-29-fx-upload-to-report-r2.json`.

External parity review follow-up (2026-07-01):

- Fixed customer parity blockers: repeat upload resets the file input, valuation risk ratings are required, failed-report retry restarts polling, authenticated `/login` redirects to the correct app surface, and direct FastAPI report-viewer back links point at `APP_BASE_URL/wizard`.
- Fixed admin parity blockers: restored the Business Profile editor in the Next companies screen (sector, description, management team CRUD, EBITDA adjustment CRUD, completion badge, EBITDA bridge) and prevented Settings from overwriting the configured Claude model before async settings load completes.
- Expanded E2E coverage: admin profile completion is now covered; customer wizard covers repeat upload and valuation-specific intake.
- Remaining non-blocking admin polish gaps: Documents page still lacks the legacy company filter, narrative summary/logs actions, and FY/page/OCR metadata columns; Financials still lacks status-aware empty states for processing/failed documents; global admin nav does not yet surface the API-key warning outside Settings; admin upload does not display the backend-resolved `company_name` after auto-resolution.

Commercialization review (2026-07-01):

- Strongest wedge: launch a focused **Indicative SME Valuation + Exit Readiness Report** for NZ/AU owners and advisors, not all five report types at once.
- Best initial motion: productized service with automation underneath; manually review the first 20-50 paid reports before fully self-serve delivery.
- Highest launch gaps: Stripe payment gate, purchase history, admin review-before-release queue, production legal/trust pages, public acquisition/pricing surface, and full production delivery hardening. The professional valuation browser/PDF artifact and quality gates are now present in the active worktree but still need final review before release.
- Pricing hypothesis: free extraction/readiness teaser, $495 launch self-serve valuation moving toward $795-$995, $1,500-$2,500 advisor-reviewed valuation, and partner/broker bundles after pilot validation.

## Decision Log

| Date | Decision | Rationale |
|------|----------|-----------|
| 2026-05-04 | Pay-per-report, single flat price | Matches infrequent, high-value use case |
| 2026-05-04 | Email notification when report ready | User doesn't wait on screen; better UX for 30-60s jobs |
| 2026-05-04 | Existing data kept as shared demo | Avoid data loss; useful for testing |
| 2026-05-04 | Extend existing stack (no rewrite) | Avoid migration cost; existing extraction already works |
| 2026-05-04 | First-draft quality bar | Makes accuracy achievable; professionals add value |
| 2026-05-06 | Phase 1 complete — auth wall, CORS, XSS, path-traversal all hardened | All 6 success criteria verified; 4 code review criticals documented for gap closure |
| 2026-05-07 | Phase 2 planned — 3 plans in 3 waves covering AUTH-07 and DATA-01 | DB migration → route filtering → integration tests; verification passed (0 blockers) |
| 2026-05-13 | Phase 3.5 complete — admin/wizard split, OWNER_EMAIL gate, require_admin on all 25 routes | AUTH-09 + UX-01 delivered; 49 tests passing; drag-and-drop added post-checkpoint |
| 2026-07-01 | Migrated primary frontend to Next.js App Router | Replaces single-file vanilla UI while preserving FastAPI uploads, extraction, reports, auth cookies, and SQLite writes |
| 2026-07-01 | Added deterministic Playwright E2E in dev and standalone modes | Validates auth, wizard, admin workflows, upload/report generation, report viewer escaping, and responsive smoke checks |
| 2026-07-01 | Narrow launch strategy to valuation wedge first | Paid launch should prove trust and willingness-to-pay with one high-value report before broadening to all five report families |
| 2026-07-05 | Make local demo mode explicit rather than automatic | Allows no-key valuation-flow testing while preventing production from silently delivering simulated research or valuation figures |
| 2026-07-05 | Treat the browser report as a first-class valuation-pack review surface | The user experience needs browser review plus PDF delivery to feel like a professional report pack, not a temporary HTML fallback |

---
## Session Continuity

Last session: 2026-12-05
Stopped at: Added immutable versioned synthetic sample reports from the fresh statement-to-report replay and updated the live homepage, private-pilot proposal, sample guide and internal review pack. Current sample outputs are a 41-page valuation (basis date 2026-11-28) and a 26-page credit paper (prepared 2026-12-05). Credit FY2026 cash movements retain a separate +NZ$4,000 FX line, ($94,000) financing flow and NZ$15,000 net movement. The local guide's base/downside model was manually switched and all six displayed annual balance-sheet checks were zero. Earlier public PDFs remain unchanged. Backend pytest passed (1,165 passed, 1 skipped); focused sample artifact tests passed (3); production marketing/pilot/responsive browser checks passed (21, 2 gated skips); build/contact artifact audit, typecheck, lint and diff check passed. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-05-sample-parity-r1.json` and `docs/pilot/VERIFICATION-RESULTS-2026-12-05-production-and-financial-replay-r1.json`. The loopback-only standalone preview at `http://127.0.0.1:3020` uses the supplied test contact at runtime only; no email was opened or sent. No customer records, payment, commit, push or deployment occurred. The private pilot remains closed to registration, uploads and checkout. Independent owner/adviser acceptance, approved reviewer authority and service terms, privacy/legal decisions, secure hosted intake/storage, retention/deletion, backup custody and production operations remain open.
Continuation: current pilot status is now at the top of `AGENTS.md`; source-to-report and usability logs point to the December 5 replay; and `docs/pilot/READINESS.md` puts the six outstanding release gates in one table. The full standalone browser run passed 91/96 default cases; five gated cases then passed separately, covering all 96 unique current-worktree cases. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-05-full-production-browser-r1.json`. The closed-checkout gate first ran with registration disabled, then passed with registration enabled only in the isolated test database. Waiting for the owner to identify an approved business-controlled intake/delivery channel before any real records are accepted.

Previous session: 2026-11-30
Stopped at: The standalone production browser suite passed 91 cases with 5 configuration-gated skips; each gated case passed in an isolated configuration, giving passing evidence for all 96 unique cases. A fresh synthetic statement-to-report replay matched all 84 source-period rows, verified consistent debt bridge amounts/signs in three report tables and reviewed PDF pages 19/29; scenario appendices and valuation/credit artifacts passed their audits. Evidence is in `docs/pilot/VERIFICATION-RESULTS-2026-11-30-valuation-bridge-replay-r1.json`. Backend pytest passed (1,164 passed, 1 skipped), frontend build/typecheck/lint passed. The public marketing and responsive specs passed (19 passed, 2 configuration skips; ten desktop/mobile responsive checks passed); the no-contact hero now points visitors to report options. The prepared private-pilot email draft includes optional scope prompts; the visible homepage, FAQ, process, proposal and sample-guide warnings also name client information. Focused production checks passed without a contact (2 tests) and with a reserved `.invalid` recipient (3 tests, including sign-in to proposal); a separate sample-guide and PDF check passed (1 test). Builds and contact audits, frontend typecheck, lint and diff check passed. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-11-30-marketing-responsive-r1.json`, `docs/pilot/VERIFICATION-RESULTS-2026-11-30-marketing-cta-r1.json` and `docs/pilot/VERIFICATION-RESULTS-2026-11-30-pilot-enquiry-template-r1.json`. The loopback-only standalone preview is available at `http://127.0.0.1:3020` with the user's test contact supplied at runtime; no email app was opened and no message was sent. The supplied contact is absent from production server, standalone and static output. No payment, client intake, commit, push or deployment occurred. Independent owner/adviser sessions, approved service terms and reviewer authority, privacy decisions, secure hosted intake/storage, retention/deletion, backup custody and production operations remain open. The local development-server route still stalls; the standalone production preview and browser suite work.
Resume files:

- docs/pilot/READINESS.md
- docs/pilot/IMPLEMENTATION-LOG.md
- docs/valuation-report-input-spec.md
- docs/valuation-report-goal-audit.md
- docs/superpowers/plans/2026-07-01-paid-valuation-mvp.md

---
*Initialized: 2026-05-04 | Next.js refactor merged: 2026-07-01 | Paid valuation plan merged: 2026-07-02 | Valuation report pack WIP: 2026-07-05*

Continuation — 2026-12-06: The synthetic statement/business name mismatch now blocks intake and report generation until the owner confirms a same-business legal or trading name difference. Parent, subsidiary, group and predecessor/successor accounts cannot use this confirmation. Unreadable entity names are called out in the wizard and disclosed in report financial limitations; confirmed name differences disclose that AccountIQ has not verified the relationship. Failed-report retry now removes the stale server-only warning before validating owner answers, then recomputes the disclosure from the selected sources. Focused identity/extraction/degraded-scan checks passed (35), report-intake and retry handoff regressions passed, and the full backend suite passed (1,178 passed, 1 skipped). Frontend typecheck and lint passed. The targeted Playwright mismatch-confirmation case passed (1) using an isolated Next.js output directory and loopback ports. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-06-document-identity-gate-r1.json`. Private-pilot commercial and hosting gates remain open.

Continuation — 2026-12-07: Added `cache: "no-store"` to authenticated browser API reads after the credit interview showed a completed report could remain displayed as building. Fixed the standalone test launcher so production Playwright actually serves `ACCOUNTIQ_E2E_DIST_DIR`; the earlier wrong-build run is not counted as final evidence. Restored the lint-clean hydration snapshot hook, then passed its focused production regression on the final build. The full production suite passed 95/100 with five gated skips; full backend passed 1,179 with one skip; focused finance/report regressions passed 239. Build/contact audit, typecheck and lint passed. Keyboard focus outlines were clarified for mobile sample tables. See `docs/pilot/VERIFICATION-RESULTS-2026-12-07-market-readiness-r1.json` and `docs/pilot/READINESS.md`. No customer data, email, payment, commit, push or deployment occurred; private-pilot launch gates remain open.

Continuation — 2026-12-07: Replayed fictional FY2024–FY2026 accounts and an image-only cash-flow FX schedule through upload, source review, reconciliation, financial modeling, valuation and credit routes. All 84 expected source-period rows matched; six source conflicts were resolved; FX effects reconciled; base/downside balance sheets tied; both report artifact audits passed; unpaid release remained blocked. Added sanitized evidence at `docs/pilot/VERIFICATION-RESULTS-2026-12-07-source-to-report-r1.json`. The supplied contact was verified only in ignored local settings; two isolated Playwright checks passed for the homepage/proposal enquiry links and desktop/mobile safety copy. An existing Next.js development lock required a separate output directory; no existing process was stopped. No email, client records, payment, commit, push or deployment occurred.

Continuation — 2026-12-07: Visual review of the current valuation and credit PDFs found a malformed combined warning: “Financial period limitation: Reporting currency limitation”. The report caveat builder now preserves the currency heading in valuation and credit. The verifier's fictional statements now include a matching legal name, and the replay asserts all three source documents match the selected business. Fresh reports matched 84 source-period rows, balanced both scenario sheets and passed content/HTML/PDF audits. New dated PDFs were visually inspected and linked from the homepage, pilot proposal and guide; December 5 versions remain unchanged. Focused backend tests passed (151); two sample-route Playwright checks passed; build/contact audit, typecheck and lint passed. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-07-report-caveat-r1.json`, `docs/pilot/VERIFICATION-RESULTS-2026-12-07-sample-parity-r1.json` and `docs/pilot/VERIFICATION-RESULTS-2026-12-07-sample-browser-r1.json`. No customer data, email, payment, commit, push or deployment occurred.

Continuation — 2026-12-07: Re-ran the full backend suite after the caveat and sample-link changes: 1,181 passed, 1 skipped, with the existing Starlette/httpx deprecation warning. The sample and closed-pilot browser checks passed in both development (2) and optimized production (2); production build/contact audit, lint and typecheck passed. Added separate immutable evidence records for the full backend and production browser checks. The private pilot remains closed and independent owner/adviser sessions plus legal, privacy, secure intake and hosted-operation decisions remain open.

Continuation — 2026-12-07: Re-ran backend pytest on the current worktree; after fixing a stale verifier test-double signature, 1,184 tests passed and 1 was skipped. Frontend typecheck/lint passed. The full isolated production browser suite passed 96 of 101 cases with five environment-gated skips; it caught an outdated balance-sheet warning assertion, which was updated to the current user-facing copy after confirming the exact missing line and NZ$25,000 residual remained visible. The focused browser regression then passed. Both production E2E commands now set E2E mode during build and run. A separately gated sign-in-to-enquiry route passed with a reserved `.invalid` contact. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-07-full-production-browser-r3.json`. All data was synthetic; no email, payment, client record, deployment, commit or push occurred. Owner/adviser sessions and commercial/privacy/hosting gates remain open.

Continuation — 2026-12-07: Closed all five configuration gates from the default production browser suite in isolated runs: password recovery with stubbed endpoints and unreachable fake SMTP; desktop/mobile enquiry guidance with a reserved `.invalid` contact; private-pilot sign-in/proposal; closed-checkout navigation with registration limited to the generated test database; and conflicting-P&L review via the synthetic PDF fixture. Combined with the 96 default passes, this gives passing evidence for all 101 unique browser cases. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-07-all-production-browser-cases-r1.json`. No email, payment, customer data, commit, push or deployment occurred.

Continuation — 2026-12-07: Re-ran the pilot operator backup/restore tests on the current worktree: 12 passed. The suite checks encrypted WAL-backed backup/restore at a replacement location, DB/file integrity and path rebasing, restrictive modes, and rejection of wrong passphrases, tampering and unsafe document paths. This is local synthetic coverage; an approved off-device destination, retention/expiry policy, provider/device encryption and hosted restore drill remain unverified. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-07-local-backup-restore-r1.json`.

Continuation — 2026-12-07: A public NZX Annual Report 2025 stress test exposed a material parser error: the Note 8 restatement table was read as the P&L and the group balance sheet was missed. The parser now recognizes scoped statement headings, prioritizes group pages, excludes restatement schedules, preserves the 1 January 2024 opening balance as a distinct period, and maps EBITDA with its footnote marker. The corrected public-source replay matched the annual report P&L, balance sheet and cash flow values in NZD thousands; the history model orders the opening snapshot before year-end balances. Focused finance tests passed (156), full backend passed (1,237 passed, 1 skipped), frontend typecheck and lint passed. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-07-nzx-statement-parser-r1.json`. This does not validate unseen SME statements; independent owner/adviser acceptance and the existing commercial, privacy, security and hosting gates remain open. No email, customer record, payment, deployment, commit or push occurred.

Continuation — 2026-12-08: Full production browser suite passed against the 8 December sample build: 100 passed, 5 expected configuration-gated skips, no failures. A separate loopback-only development E2E run used the owner-supplied email only to verify the prepared pilot enquiry draft and safety instructions (2 passed); no email app was opened and nothing was sent. The test address was not added to source or evidence. The contact is in ignored `web/.env.local` for local development only; a separate browser regression confirmed the app loads it with the shell variable unset (1 passed). The production contact approval gate remains off. Isolated E2E build output and temporary tsconfig entries were removed; typecheck and diff check passed. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-08-browser-and-contact-r1.json`. Independent owner/adviser sessions, unseen-statement validation, service/legal/privacy decisions and hosted operations remain open. No customer data, payment, deployment, commit or push occurred.

Continuation — 2026-12-08: Fresh current-build synthetic upload-to-report replay passed against snapshot `nz-market-intelligence-2026-q4-2026-12-08-r2`. It matched 84 expected FY2024–FY2026 rows, resolved six conflicts, reconciled scanned FX, server-recomputed base/downside scenarios, and passed valuation and credit artifact audits (41 and 26 pages). A deliberate NZ$3,000 scenario balance difference remained visibly labelled within its review tolerance; unpaid release and pre-release download stayed blocked. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-08-active-goal-source-to-report-r1.json`. Inputs were fictional; unseen-statement accuracy and independent owner/adviser acceptance remain unverified. No email, customer data, payment, deployment, commit or push occurred.

Continuation — 2026-12-08: Visual review of the fresh scenario appendices found a repeated general limitation and crowded measure/value columns. The report now shows the limitation once while retaining model-specific warnings; PDF table widths give sensitivity labels more room. New immutable 8 December r2 valuation and credit samples are linked on the homepage, `/pilot`, and `/sample-guide`; r1 remains unchanged. Focused tests passed 160; full backend passed 1,249 with 1 skipped; frontend typecheck/lint passed; the updated isolated production build/contact audit passed; full production browser passed 100 with 5 expected gated skips. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-08-sample-parity-r2.json`. No customer data, email, payment, deployment, commit or push occurred.

Continuation — 2026-12-09: A full upload-to-credit-paper replay on AFT Pharmaceuticals' official FY2025 annual report matched all 47 specified FY2025/FY2024 income, balance-sheet and cash-flow row values within NZ$1. It exposed a report-year column reversal, comprehensive-income/NPAT alias risk, missing cash-flow captions, right-of-use assets incorrectly merged with owned fixed assets, and a missed singular current related-party loan. The reader and report tables now preserve the statement periods, classify the loan into current debt, and show right-of-use assets outside owned fixed assets, NTOA and collateral proxies. The generated 23-page credit PDF passed HTML audit and PDF text checks; combined trade-and-other captions remained excluded from working-capital and collateral calculations. Valuation was not run because the source review did not establish a valuation-ready EBITDA basis. Focused backend suites passed 346 and the full backend suite passed 1,275 with 1 skipped. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-09-aft-public-report-replay-r1.json`. This one listed-company source does not prove unseen-SME accuracy. No customer data, email, payment, deployment, commit or push occurred.

Continuation — 2026-12-18: The selected balance-sheet scenario now shows other assets and liabilities held constant in the UI, report appendix and linked workbook. Opening categories that exceed their totals are withheld even when the balance-sheet identity is within tolerance. Focused financial tests passed 114, market/sector tests passed 27 and the full backend passed 1,575 with 2 skipped. Typecheck, lint, build and contact audit passed. The final production browser run passed 144 with one case passing on retry and 11 configuration-gated skips. The seven earlier failures passed in isolation. Evidence is in `docs/pilot/VERIFICATION-RESULTS-2026-12-18-balance-residuals-r1.json`. The loopback-only fictional-data preview is available at http://127.0.0.1:58942 while its process runs. The supplied test contact was verified in unsent local enquiry links. Independent acceptance, unseen-SME validation, secure intake and hosted operations remain open.

Continuation — 2026-12-18: Report readiness and generation now pause for failed balance-sheet identities and cash-flow activity totals. The review screen guides users to the source pages and corrected statements. Missing-line and cash-perimeter cautions remain visible for review. The full backend passed 1,577 with 2 skipped, and the full production browser suite passed 146 with 11 configuration-gated skips. Typecheck, lint and build/contact audit passed. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-statement-arithmetic-gate-r1.json`. The updated fictional-data preview is at http://127.0.0.1:58952 while its process runs. Independent acceptance and secure hosted operations remain open.

Continuation — 2026-12-18: Scenario prefilled inputs and source-derived ratios now expose their contributing statement lines and page links. Editing a value shows its difference from the source prefill. Focused source-link and derived-EBITDA checks passed; the full production browser suite passed 146 with 11 gated skips. Typecheck, lint, build and contact audit passed. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-scenario-field-sources-r1.json`. The current loopback preview is http://127.0.0.1:58962. Source matching does not establish correctness on unseen SME statements or independent user acceptance.

Continuation — 2026-12-18: Valuation no longer treats missing operating working-capital lines as zero. Partial detail is checked against current totals and withheld when unresolved. The intake opens the working-capital review when a source ratio cannot be established, showing the 0% forecast fallback and adviser option. The full backend passed 1,587 with 2 skipped and the production browser suite passed 146 with 11 gated skips. Typecheck, lint, build and contact audit passed. Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-working-capital-completeness-r1.json`. Current fictional-data preview: http://127.0.0.1:58966. Independent acceptance and secure hosted operations remain open.
