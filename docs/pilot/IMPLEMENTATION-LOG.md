# AccountIQ private pilot implementation log

## Improve the scenario appendix and refresh the current sample PDFs — 2026-12-08 revision 2

Rendered scenario appendices repeated a general scope limitation and placed
long measure labels too close to their comparison values. The report appendix
now emits that limitation once while keeping the separate unaudited-input
caveat and specific model warnings. The shared PDF renderer gives measure
labels more room in the optional downside sensitivity table. Focused model,
rendering and sample-artifact checks passed (**160 tests**); the full backend
passed (**1,249 passed, 1 skipped**), and the updated production browser suite
passed (**100 passed, 5 expected gated skips**). New immutable revision 2
valuation and credit PDFs are linked on the homepage, pilot page and sample
guide; revision 1 is unchanged. Evidence:
[`sample parity r2`](VERIFICATION-RESULTS-2026-12-08-sample-parity-r2.json).

These artifacts use fictional statements. Independent owner/adviser sessions,
unseen-statement validation and the commercial, privacy and hosted-operation
gates remain open. No client record, email, payment, deployment, commit or push
was involved.

## Fix report caveat wording and refresh public samples — 2026-12-07

Visual inspection of the valuation and credit PDFs found that the
reporting-currency caveat had been given a financial-period heading. The
deterministic report builder now preserves the currency label in both report
types. A fresh fictional-PDF replay matched 84/84 expected source-period rows,
confirmed the three statement names against the selected business, balanced
base and downside forecasts, and passed the report content, HTML and PDF audits.

New 7 December versioned samples replace the older files on the homepage, pilot
proposal and sample guide; the 5 December PDFs are unchanged. Covers, financial
history/cash-flow pages and final model pages were rendered and visually
reviewed. The focused backend set passed **151 tests**; two sample-route browser
checks passed in development and two passed against the optimized production
build. The full backend suite passed **1,181 tests, with 1 skipped**. Frontend
build/contact audit, typecheck and lint passed.
Evidence: [`report caveat replay r1`](VERIFICATION-RESULTS-2026-12-07-report-caveat-r1.json),
[`sample parity r1`](VERIFICATION-RESULTS-2026-12-07-sample-parity-r1.json), and
[`sample browser checks r1`](VERIFICATION-RESULTS-2026-12-07-sample-browser-r1.json),
[`production sample browser r1`](VERIFICATION-RESULTS-2026-12-07-sample-production-browser-r1.json),
and [`full backend r1`](VERIFICATION-RESULTS-2026-12-07-full-backend-r1.json).

No client records, email, payment, commit, push or deployment occurred.

## Version and verify current public sample reports — 2026-12-05

Added dated, immutable synthetic report samples from the latest fictional
statement-to-report replay. The current valuation sample is 41 pages; the
credit sample is 26 pages and shows FY2026 financing cash flow of ($94,000)
separately from the positive $4,000 FX effect and $15,000 net movement. The
valuation basis date remains 28 November; the credit report was prepared on
5 December. The sample guide's base/downside model was also opened in the local
preview; the cash-flow and coverage outputs changed with the selected case and
all six displayed balance-sheet checks remained at zero. Earlier unversioned
samples remain unchanged as historical files.

Updated the homepage, private-pilot proposal, sample guide and internal review
pack to link to the new versioned files. The public guide now presents the FX
line separately and names both report dates. Report pages, synthetic
watermarks, scenario pages and archive parity were checked. Backend sample
artifacts passed (3 tests), the full suite passed (1,165 passed, 1 skipped),
and the focused standalone production browser suite passed (21 passed, 2
configuration-gated skips). Build, contact artifact audit, typecheck and lint
passed. Evidence:
[`versioned sample parity r1`](VERIFICATION-RESULTS-2026-12-05-sample-parity-r1.json).

No customer statements, payment or outbound email were used; no deployment,
commit or push occurred. This remains synthetic test evidence, not user
acceptance or approval to open the pilot or publish legal/commercial terms.

## Re-run market-facing checks and the full synthetic report path — 2026-12-05

The clean-contact standalone production build passed its artifact audit. The
default production browser run passed 91 of 96 collected cases; all five
configuration-gated cases passed separately. The configured contact, enquiry
layout and pilot sign-in path also passed in a local-only runtime check. No
message was sent. Typecheck and lint passed.

The backend suite passed **1,164 tests, 1 skipped**. A fresh fictional-PDF
replay matched 84 expected source-period rows, resolved six overlaps, recognized
the scanned cash-flow FX lines, and generated a 41-page valuation and 26-page
credit paper with passing artifact audits. Base/downside balance sheets
reconciled, manual release controls held, and both reports used the indexed
2026-11-29 NZ market snapshot. Evidence:
`VERIFICATION-RESULTS-2026-12-05-production-and-financial-replay-r1.json`.

This is synthetic verification, not customer acceptance or professional
approval. Secure intake, privacy/legal decisions, reviewer authority, service
terms, hosted storage, backup and operational controls remain open; no client
records were accepted and nothing was deployed.

## Re-run the complete backend suite — 2026-11-30

The current backend suite passed **1,164 tests, with 1 skipped and no
failures** in 119.62 seconds. The existing Starlette/httpx `TestClient`
deprecation warning remains. Evidence:
`VERIFICATION-RESULTS-2026-11-30-full-backend-suite-r1.json`.

This covers automated backend regressions only. It does not establish accuracy
on unseen statements or replace independent owner/adviser acceptance.

## Make the private-pilot enquiry easier and safer to start — 2026-11-30

The configured homepage and pilot-proposal enquiry links now open a draft with
optional role, broad business-size and preferred-discussion-time prompts. The
draft explicitly tells prospective owners and advisers not to attach
statements, client information or account credentials, and says secure intake
and engagement terms must be agreed separately. Blank-contact behavior is
unchanged. The same client-information warning is now visible in the homepage
hero, FAQ, process steps, pilot proposal and sample guide.

The focused standalone-production browser checks passed without a contact
(**2 passed**) and with a reserved `.invalid` destination (**3 passed**),
including the sign-in-to-proposal route. The sample-guide safety-copy and PDF
link test passed separately (**1 passed**). All production builds and
contact-artifact audits passed; frontend typecheck, lint and `git diff --check`
passed. Neither test opened an email app or sent a message.
Evidence: `VERIFICATION-RESULTS-2026-11-30-pilot-enquiry-template-r1.json`.

## Complete configuration-gated production browser coverage — 2026-11-30

The standalone production suite passed 91 cases with five configuration-gated
skips. Separate local runs passed all five gates, covering password recovery,
the owner enquiry path, private-pilot sign-in, closed checkout, and actual
fictional-PDF conflict extraction through to the owner review screen. The
aggregate current-worktree coverage is **96/96 unique browser cases**. No email
was sent and no payment or deployment occurred. Evidence:
`VERIFICATION-RESULTS-2026-11-30-production-browser-gates-r1.json`.

The backend suite passed 1,164 tests with one skip; frontend build, contact
artifact audit and lint passed. Independent owner/adviser acceptance and
hosted-pilot, privacy, reviewer-authority and service-term gates remain open.

## Trace parser conflicts through the owner browser flow — 2026-11-30

Default browser E2E mode substitutes simulated financial rows for uploads. An
opt-in test path now runs the real local parser against a synthetic PDF while
explicitly disabling provider extraction. The browser displays both conflicting
PBT amounts, blocks continuation, lets the owner mark one caption as supporting
information and then allows the checked figures to continue. The browser case
passed (**1 passed**); focused backend tests passed (**79 passed**); typecheck
and lint passed; the full backend suite passed (**1,153 passed, 1 skipped**).
Evidence: `VERIFICATION-RESULTS-2026-11-30-parser-to-browser-r1.json`.

## Preserve conflicting P&L captions through PDF ingestion — 2026-11-30

A replay found that the local parser kept both source captions in review data
but persisted only one canonical value. The deterministic parser now persists
each differing non-aggregated alias as a separate source row, allowing the
existing reconciliation gate to withhold it. Synthetic PDF ingestion and owner
resolution through the source-review flow passed (**78 focused tests**); the
full backend suite passed (**1,152 passed, 1 skipped**). Evidence:
`VERIFICATION-RESULTS-2026-11-30-pnl-parser-alias-conflict-r1.json`.

## Replay current statements through valuation, credit and scenarios — 2026-11-30

The disposable private-pilot verifier uploaded two fictional annual-account
PDFs, checked **84 source-period rows**, resolved six overlap choices and
reconciled all three annual cash-flow statements. Valuation and credit reports
generated and passed their HTML/PDF audits; the server recalculated the
base/downside appendix, and both selected balance sheets balanced. Download
and unpaid release stayed blocked before operator review. No customer data,
external message, payment or deployment was used. Evidence:
`VERIFICATION-RESULTS-2026-11-30-source-to-report-r1.json`.

## Block earnings bridges on competing P&L captions — 2026-11-30

Reconciliation now checks whether revenue, EBIT, profit-before-tax and
net-profit captions that the models treat as alternatives agree on value,
currency and source reporting period. Conflicts appear with their source rows
in the financial-review wizard; reports remain paused, and EBITDA derivation
does not choose an arbitrary alias. Focused reconciliation, metrics and report
gating tests passed (**208 passed**); the full backend suite passed (**1,149
passed, 1 skipped**); frontend lint, typecheck and the production build passed.
The production browser suite passed **91 cases with 4 configuration-gated
skips**; all four gated routes passed separately, covering all **95 unique
cases**. The focused development browser checks also passed (**2 passed**).
Evidence:
`VERIFICATION-RESULTS-2026-11-30-pnl-alias-bridge-r1.json`.

The production contact audit ran with the local test address configured and
confirmed that address was absent from build artifacts. The local pilot enquiry
destination remains in ignored local settings for draft-link testing; no email
was opened or sent.

## Withhold cash conversion for conflicting net-profit captions — 2026-11-30

Cash-flow review could calculate operating cash conversion from whichever
recognized net-profit caption was selected last. It now verifies matching
values, currency and reporting period across net-profit aliases; a conflict
withholds the ratio and is preserved in the credit-paper table as unavailable.
The focused reconciliation/report-prompt tests passed (113), and the full
backend suite passed (1,145 passed, 1 skipped). Evidence:
`VERIFICATION-RESULTS-2026-11-30-profit-alias-cash-conversion-r1.json`.

## Withhold cash checks for conflicting aliases and isolate pytest file storage — 2026-11-29

The cash-flow review could report its balance-sheet cash comparison after
selecting one of several conflicting recognized cash aliases. It now withholds
that comparison with a review warning for conflicting values, currencies or
dates in either adjacent balance-sheet period. Cash-flow category totals still
receive their independent check. A failing repeated upload test also exposed
that pytest used the project PDF store while its database was temporary. Each
pytest process now has its own temporary data directory, preserving project
files and avoiding cross-run filename collisions. The full backend suite
passed (1,143 passed, 1 skipped); evidence:
`VERIFICATION-RESULTS-2026-11-29-cash-alias-test-isolation-r1.json`.

## Make the public health check reflect database readiness — 2026-11-29

`/health` no longer returns the server's SQLite path or reports healthy when
the database is absent. It now opens the existing store read-only, checks for
the expected schema table, returns generic status and uses HTTP 503 for an
unavailable store without creating it. The focused auth tests passed (24), the
full backend suite passed (1,140 passed, 1 skipped), and frontend lint and
typecheck passed. Evidence:
`VERIFICATION-RESULTS-2026-11-29-health-readiness-r1.json`.

## Check isolated private-pilot backend startup — 2026-11-29

The pilot app initialized a fresh temporary store and its in-process health
route returned HTTP 200. The SQLite data directories were `0700` and the DB
was `0600`. This used a test-only signing key and no customer data. The
environment denied a `127.0.0.1` bind, so a live network/browser connection
was not verified. Device encryption status could not be determined with
`fdesetup status`. Evidence:
`VERIFICATION-RESULTS-2026-11-29-pilot-runtime-r1.json`.

## Pass all configuration-gated production browser cases — 2026-11-29

Ran the five routes skipped by the default standalone production suite in
isolated configurations. Password recovery passed with a fake loopback SMTP
sink and browser-stubbed reset APIs; contact omission passed on both public
pages; pilot enquiry instructions passed at desktop and phone widths; private
pilot sign-in reached the proposal using a reserved `.invalid` address; and
closed checkout remained closed with synthetic registration enabled only in
the isolated test database. These add five passes to the default suite's 89,
covering all 94 unique production browser cases with no failures. No email or
payment was sent. The result is recorded separately; the default suite's five
skips remain in its original record.

The user's enquiry email is configured only in ignored local settings to test
the mail-draft link; it was excluded from the disposable production build and
was not used to send a message. Evidence:
`VERIFICATION-RESULTS-2026-11-29-scenario-appendix-source-to-report-r7.json`.
Commercial launch, client intake and independent owner/adviser acceptance
remain unapproved.

## Verify the full suite against the standalone production build — 2026-11-29

The disposable standalone Next.js production build passed, including its
TypeScript build check and pilot-contact artifact audit with local environment
files excluded. The full production Playwright suite passed **89 cases with 5
configuration-gated skips** (**94 collected, no failures**). The new scenario
appendix journey passed in production alongside accessibility, owner/adviser
workspaces, statement review, report access, credit/valuation intake and phone
layouts. Tests used synthetic data, isolated storage and temporary loopback
ports; no email or payment was used.

Password recovery, pilot enquiry instructions, contact omission, private-pilot
sign-in and closed checkout remain gated in this default run; they need
separate configuration. No live contact, client intake or public launch is
approved. Evidence:
`VERIFICATION-RESULTS-2026-11-29-scenario-appendix-source-to-report-r6.json`.

## Run the complete development browser suite — 2026-11-29

The current development UI passed **89 Playwright cases with 5
configuration-gated skips** (**94 collected, no failures**). Coverage included
owner/adviser workspaces, statement upload and source review, historical
financial analysis, the editable cash-flow and balance-sheet scenario,
valuation/credit intake, report access/review, accessibility, marketing and
mobile layouts. The run used a disposable frontend copy, Webpack, isolated
synthetic storage and temporary loopback ports; no customer data, email or
payment was involved.

The five skipped cases are password recovery, enquiry instructions, unapproved
production contact omission, private-pilot sign-in and closed checkout; they
need separate configuration. The full standalone production browser suite has
not been rerun after the scenario appendix UI change. Evidence:
`VERIFICATION-RESULTS-2026-11-29-scenario-appendix-source-to-report-r5.json`.
Independent owner/adviser acceptance and commercial, privacy, professional and
hosted-operation gates remain open.

## Pass the financial-scenario owner workflow in Playwright — 2026-11-29

The targeted Chromium browser test passed (**1 passed**). It exercised the
owner's editable three-year income, cash-flow and balance-sheet scenario,
base/downside outputs, appendix opt-in, stale-input reset and saved-state
restoration. The test ran against a disposable frontend copy using Webpack,
fresh synthetic backend storage and temporary loopback ports; it did not
interfere with the existing development server or local pilot data.

The earlier default sandbox attempt remains recorded as blocked before app
startup. The isolated run completed the same test successfully. The full
browser suite after the appendix UI change remains outstanding; independent
owner/adviser acceptance is also still required. Evidence:
`VERIFICATION-RESULTS-2026-11-29-scenario-appendix-source-to-report-r4.json`.
No email, customer data, payment, external delivery, commit, push or deployment
was used.

## Record the scenario browser-test environment limitation — 2026-11-29

Attempted the existing Playwright financial-scenario browser journey on fresh
isolated loopback ports. The sandbox denied the backend bind before application
startup, so no browser assertions ran. This is an environment block, not a
passing browser result or an application defect. The full backend suite and
actual synthetic API-to-valuation/credit-report replay remain passed. Rerun the
browser journey where isolated loopback servers are permitted.

Evidence: `VERIFICATION-RESULTS-2026-11-29-scenario-appendix-source-to-report-r3.json`.
No customer data or email was used.

## Verify the scenario appendix for both report types — 2026-11-29

Extended the isolated synthetic replay to include the scenario appendix in the
bank-credit paper as well as the valuation paper. The credit report worker
recalculated the submitted assumptions, kept private inputs out of report
context, and rendered the appendix in its HTML and PDF. Both report artifact
audits passed; the valuation PDF was 41 pages and the credit PDF 26 pages. The
replay matched all 84 expected statement-period rows, reconciled the selected
base/downside balance sheets, and left unpaid-release and pre-review download
controls in place.

The earlier revision 1 evidence note misstated the expected row count as 81;
the verifier output recorded 84. Revision 2 corrects the count and adds credit
appendix coverage while retaining revision 1 unchanged. Full backend tests
passed (1,139 passed, 1 skipped), and the local pilot-contact artifact audit
passed. Evidence:
`VERIFICATION-RESULTS-2026-11-29-scenario-appendix-source-to-report-r2.json`.

All statements and assumptions were fictional. No message, payment, external
delivery, commit, push or deployment occurred. Browser verification of the
appendix UI and independent owner/adviser acceptance remain open.

## Verify the opt-in scenario appendix in compiled reports — 2026-11-29

Completed an isolated fictional upload-to-report replay for the financial
scenario appendix. The client payload contains inputs only; the worker
recalculates it, renders the appendix in the valuation HTML/PDF and removes the
private payload from report context. Base and downside cash-flow and selected
balance-sheet outputs were checked against the model, while the separate bank
credit paper was checked through its own HTML/PDF audits and historical
statement reconciliations.

The replay exposed a stale report-quality allowlist that rejected the known
optional appendix as an unexpected top-level section. The quality audit now
allows only that optional section, validates its table structure, keeps the 21
core valuation sections required, and rejects malformed or unknown additions.
The synthetic replay passed: 81 expected statement rows matched, the valuation
output was 41 pages, the credit paper was 23 pages, and base/downside year-one
balance sheets reconciled. The focused quality/scenario/report tests passed
(307); the full backend suite passed (1,139 passed, 1 skipped). Evidence:
`VERIFICATION-RESULTS-2026-11-29-scenario-appendix-source-to-report-r1.json`.

The local enquiry address remains in ignored local configuration for testing;
the build-artifact contact audit passed and no message was sent. All source
statements and assumptions were synthetic. No client records, payment, external
delivery, commit, push or deployment were used. The scenario browser journey and
independent owner/adviser acceptance remain unverified in this change; commercial
pilot gates remain open.

Correction recorded 29 November 2026: the verifier output for this run showed
84 expected statement-period rows; the first prose/evidence draft stated 81.
Revision 2 records the verified count and adds the credit-paper appendix route.

## Verify current market data in compiled valuation and credit reports — 2026-11-29

Extended the synthetic upload-to-report verifier to assert that valuation and
credit outputs carry the current quarterly snapshot, exact macro table values
and source periods, source table and charts. The actual FastAPI route replay
matched all 81 expected financial statement rows, reconciled the source balance
sheets and cash-flow checks, and passed valuation content/HTML/PDF and credit
HTML/PDF audits. Base and downside year-one selected balance sheets reconciled
to NZ$807,564 and NZ$771,836 of assets; closing cash was NZ$171,204 and
NZ$148,636.

This found that report formatting rounded the source OCR of 2.75% to 2.8%.
Percentage formatting now retains the source's decimal precision, with a
regression asserting 2.75% and its exact 28 October 2026 period. The focused
market-intelligence/sector-library tests passed (23). Evidence:
`VERIFICATION-RESULTS-2026-11-29-report-market-snapshot-pipeline-r1.json`.
Only synthetic data and local evidence mode were used; no payment, message,
delivery or deployment occurred.

## Refresh the quarterly New Zealand market-intelligence snapshot — 2026-11-29

Created `nz-market-intelligence-2026-q4-2026-11-29.json` as a new immutable
snapshot and moved the current index pointer. Primary-source dates and exact
periods are carried forward; no new macro or sector-scale numeric observations
were identified since the 27 November review. The new Education Counts
year-ended September 2026 prior-participation workbook is recorded separately
from the 2025 ECE Census structural service, attendance, staffing and occupancy
measures. Broad Education and Training turnover remains a low-fit comparator.
All eight sector-scale entries retain their turnover/scale proxy labels,
source series, chart history, boundary notes and inter-industry-sales caveats.

The sector research review HTML was regenerated. Focused market-intelligence
and sector-library tests passed (23); the full backend suite passed (1,110
passed, 1 skipped), with the existing Starlette/httpx `TestClient`
deprecation warning. The next review is scheduled for the 8 December BFD
release; upcoming migration, OCR, GDP and merchandise-trade releases are
retained explicitly in the snapshot.

## Verify operator review, release, manual delivery and hold in the browser — 2026-11-29

Added a synthetic Playwright journey through the current pilot review screen.
It confirms release stays disabled until payment evidence and all five review
checks are recorded, then exercises release, manual-delivery recording and a
subsequent hold. The hold action now asks for its own reason instead of reusing
the reviewer conclusion, action confirmations name the completed action, and
the screen explains which downloads a hold can block. The focused browser
journey passed in development and production (one pass each); the pilot backend
regressions passed (27), and lint, TypeScript, production build and the
unapproved-contact artifact audit passed.

The browser's report endpoints are synthetic route mocks; policy enforcement
remains covered by backend tests. The local enquiry email was not sent or
embedded in the production output. No payment, delivery or deployment occurred.
See `VERIFICATION-RESULTS-2026-11-29-operator-review-ui-r1.json`.

## Stress-test the cash-flow and balance-sheet scenario boundaries — 2026-11-29

Added a deterministic, seeded regression with **250** combinations spanning
the scenario's accepted limits: revenue growth from -100% to 200%, EBITDA
margin from -200% to 200%, depreciation and capex up to 200% of revenue, tax
and interest rates up to 100%, working capital from -200% to 200% of revenue,
principal repayments up to 150% of opening debt, and owner distributions up
to NZ$500,000.

Every case checked closing cash, net cash movement and debt roll-forward
identities at the model's two-decimal output precision. When the selected
balance sheet was available, all three forecast years balanced within the
documented 0.5% rounding tolerance. Where projected cash or fixed assets fell
below zero, the selected balance-sheet schedule was withheld. The test asserts
that its 250 cases exercise all three outcomes: ready, withheld for negative
closing cash, and withheld for fixed assets below zero. The scenario
suite passed (**34 passed**), scenario plus wizard API suites passed (**145
passed**), and the full backend suite passed (**1,110 passed, 1 skipped**)
with the existing Starlette/httpx `TestClient` deprecation warning.

Evidence: `VERIFICATION-RESULTS-2026-11-29-scenario-boundary-stress-r1.json`.
This is synthetic model testing; it does not establish accuracy on unseen
statements or professional/owner acceptance.

## Exercise every configuration-gated production browser route — 2026-11-29

Followed the full production browser run by exercising each of its four
conditional skips separately. Password recovery passed using an unreachable
loopback SMTP sink and browser-stubbed request/confirmation endpoints. The
private-pilot sign-in route and enquiry layout passed on a local build using
only a reserved `example.invalid` contact. The closed-checkout route passed
with synthetic registration, payment enablement off and Stripe credentials
removed. No external email or payment was sent.

Together with the **86 passing cases** from the default production suite, the
four additional checks cover all **90 unique browser cases**. The final local
production build was restored with public contact disabled, and its artifact
audit passed. The `/pilot` offer is statically rendered, so a public contact
must be provided at build time; setting it only at server startup does not
change the generated page.

Evidence: `VERIFICATION-RESULTS-2026-11-29-production-gated-paths-r1.json`.
This does not replace independent owner/adviser sessions or approve secure
hosting, privacy/legal, professional, backup or commercial launch gates.

## Verify the full standalone production browser journey — 2026-11-29

The first development browser run found two stale test selectors after the
income-statement arithmetic table was added ahead of the reported-figures
table. The failure screenshots showed the source link and data were present;
the tests had selected the first table by position. Updated both assertions to
locate the reported-figures table by its accessible caption. The two focused
development journeys then passed (**2 passed**).

The standalone production build and pilot-contact artifact audit passed. The
full production browser suite passed (**86 passed, 4 configuration-gated
skips**) across owner/adviser workspaces, financial statement review, OCR
arithmetic checks, scenario modeling, valuation/credit intake, reports,
accessibility and mobile layouts. The unapproved production contact remained
hidden; the local-development enquiry test used the supplied address only as
a draft destination. TypeScript, ESLint and `git diff --check` passed.

Evidence: `VERIFICATION-RESULTS-2026-11-29-production-browser-regression-r1.json`.
The initial development suite is recorded transparently as **84 passed, 2
stale-selector failures, 4 skipped**; the two affected cases passed after the
selector repair. Four configuration-gated production flows were skipped.
Automated synthetic-data testing is not independent owner/adviser acceptance.

## Trace degraded OCR through owner review and report submission — 2026-11-29

Added a regression that uploads the blurred synthetic statement through the
owner's actual upload route, runs local Tesseract OCR and rule-based
extraction, confirms currency and unit in the owner flow, reads the financial
review API, and attempts both report types. OCR read FY2026 revenue as NZ$440
while cost of sales and reported gross profit were NZ$720,000. The review
identified the arithmetic mismatch, marked both reports not ready, and each
submission returned 422 before any report row was created. The focused
integration test passed (**1 passed**).

A clean fictional upload-to-report replay also passed: **81/81** expected
statement rows matched, six overlapping-source conflicts were resolved,
balance-sheet and cash-flow checks reconciled, and the base/downside scenarios
and valuation/credit artifacts passed. The complete backend suite passed
(**1,109 passed, 1 skipped**) with the existing Starlette/httpx `TestClient`
deprecation warning. Frontend typecheck, ESLint and optimized production build
passed. The build's contact audit confirmed that the ignored local test
address was not embedded without production approval. The homepage and pilot
offer use it only as a local `mailto:` draft destination; no email app was
opened and no message was sent.

Evidence: `VERIFICATION-RESULTS-2026-11-29-pnl-arithmetic-guard-r2.json`.
These checks use synthetic data and do not establish accuracy on unseen
statements or replace independent owner/adviser acceptance. Hosted operation,
privacy/legal, professional, backup and commercial approval gates remain open.

## Exercise downside sensitivity from uploaded statements — 2026-11-29

Extended `scripts/verify_pilot.py` to pass explicit downside changes through
the authenticated scenario endpoint after real synthetic PDF upload,
extraction and source review. The replay matched 81 statement-period rows,
resolved six overlaps and reconciled source statements. It checked both
three-year schedules used the source-derived 31 March 2027–2029 labels and
that every selected balance-sheet period remained balanced under base and
downside assumptions. Year-one downside closing cash was NZ$148,636 and
coverage was 3.0397x, compared with NZ$171,204 and 3.9373x in the base case.
The valuation and credit HTML/PDF artifacts and release controls passed.

The focused backend command passed 157 tests and the complete suite passed
1,101 tests with one skip; the only warning is the existing
Starlette/httpx `TestClient` deprecation. Evidence:
`VERIFICATION-RESULTS-2026-11-29-downside-source-to-scenario-r1.json`.
The replay uses fictional records in evidence mode and does not establish
accuracy on unseen statement layouts or independent professional acceptance.

## Verify encrypted backup and restore of the fictional pilot store — 2026-11-28

Created an authenticated encrypted backup of the complete synthetic
upload-to-report store and restored it to a separate machine path. SQLite
integrity passed and row counts matched across all **19 tables**; both source
document paths were rebased, and hashes matched for all **5 PDF/export files**.
The backup contained six hashed entries and had file mode `0600`. Temporary
restore data was removed after verification. Evidence:
`VERIFICATION-RESULTS-2026-11-28-synthetic-backup-restore-r1.json`.
The focused account-to-report verifier, scenario and operator backup suites
passed (**48 tests**).

This does not approve an external backup destination or passphrase custody and
does not replace a live recovery rehearsal with owner-approved pilot data.

## Verify forecast dates through uploaded statements — 2026-11-28

Extended the full fictional upload-to-report verifier to assert the exact
forecast period labels from extracted source dates in both the cash-flow and
selected balance-sheet schedules. The actual upload/extraction routes matched
all **81 expected statement-period rows**, resolved six source overlaps and
reconciled statement checks. Both schedules labeled the 2026 source cutoff as
forecast years ending in 2027–2029. The first-year balance sheet tied at
NZ$807,564. Valuation (37 pages) and credit (22 pages) passed artifact audits;
pre-review downloads and unpaid release stayed blocked, and the preview
watermark was present.

Evidence:
`VERIFICATION-RESULTS-2026-11-28-forecast-periods-source-to-scenario-r1.json`.
The run used synthetic PDFs and evidence-mode generation; SMTP was disabled.
Generated operator credentials were removed after verification.

## Label projected years from a confirmed reporting cutoff — 2026-11-28

Scenario results now show the projected calendar year-end when the source P&L
contains an explicit annual cutoff. Unconfirmed periods such as `FY2025` keep
relative `Forecast year 1/2/3` labels; a 29 February source cutoff rolls to the
last valid February day. Updated the income, cash-flow, debt, selected
balance-sheet and indicator table headings, and added backend and owner-flow
browser regressions.

Scenario tests passed (**29**), the full backend suite passed (**1,097 passed,
1 skipped**), and frontend typecheck, ESLint and production build passed. The
production build's pilot-contact artifact audit passed. The focused scenario
browser regression passed (**1**). The full development browser suite had
**83 passed, 4 conditional skips**; two responsive checks initially failed
because their selector also matched FAQ text. After scoping the selector to the
hero section, all **10 desktop/mobile marketing-responsive checks passed**.
The current isolated production browser suite then passed (**85 passed, 4
configuration-gated skips**) and its contact audit confirmed that no
unapproved address was embedded. Evidence:
`VERIFICATION-RESULTS-2026-11-28-forecast-period-labels-r1.json`. No customer
data or outbound email was used; the enquiry link used the supplied address
only in local development. No payment or deployment occurred.

## Verify the fictional upload-to-report path end to end — 2026-11-28

The isolated evidence-mode verifier extracted and checked 81 expected source
values from two fictional account PDFs, resolved six source conflicts, and
reconciled balance-sheet and cash-flow checks. The historical metrics and
three-year cash-flow/selected balance-sheet scenario tied to expected results;
the first-year balance sheet balanced to zero. The 37-page valuation and
22-page credit HTML/PDF reports passed their artifact audits. Registration,
watermark, download and release controls were exercised in the isolated test
database. No client data, external AI, live payment, email or deployment was
used. Evidence is sanitized at
`VERIFICATION-RESULTS-2026-11-28-full-pilot-r1.json`; temporary owner-only
artifacts are outside the repository. The full backend suite passed (**1,096
passed, 1 skipped**) in 176.06 seconds; its only warning is the existing
Starlette/httpx `TestClient` deprecation.

## Clarify credit-paper research wording — 2026-11-28

Changed “Public client context” to “Business and sector context” in intake,
status, report selection and the credit report cover; the report says public
research is used where available. Regenerated the synthetic report HTML and
PDF. Focused report/viewer/PDF/sample checks passed (**96**); report-quality
tests also passed (**156**). Frontend typecheck, ESLint, production build and
the pilot-contact artifact audit passed.

## Flag total debt without a current/non-current split — 2026-11-28

The scenario now warns when a reported total-debt figure has no complete
current/non-current split, including when it comes from a `total_debt` row.
This prompts users to check the borrowing notes before assuming principal
repayment. The existing scenario browser regression now covers that source
shape. Backend scenario tests passed (**28**); frontend typecheck, ESLint,
production build and pilot-contact artifact audit passed. Playwright could not
start its isolated backend because local binding on `127.0.0.1:8876` was denied;
the browser assertion remains unverified.

## Verify OCR currency detection on a synthetic scanned statement — 2026-11-28

The actual OCR path extracted a clean three-page scanned P&L, balance sheet and
cash-flow statement. It matched 27 canonical rows across FY2025–FY2026 and 54
period values. The printed wording “NZ dollars” had previously left currency
unidentified, so the source currency detector now maps that explicit wording to
NZD while leaving the unstated whole/thousands scale unconfirmed. The
pre-tax cash-generated subtotal stays unmapped; the reported net operating
cash-flow line is retained. A reusable fictional image-only scan fixture now
guards this path.

The extracted rows also fed the balance-sheet/cash-flow model with no warnings:
FY2026 net debt NZ$60,000, operating cash flow NZ$155,000 and
operating-plus-investing cash flow NZ$105,000. Investing cash flow was not
called free cash flow.

OCR/layout tests passed (**3**), parser/extraction tests passed (**66**), the
scan-to-model assertion passed again (**1**), and the full backend suite passed
(**1,096 passed, 1 skipped**). Evidence:
`VERIFICATION-RESULTS-2026-11-28-synthetic-scan-ocr-r1.json`. Tesseract ran
locally; no client documents, external AI, email, payment or deployment were
used. The clean scan does not establish accuracy on degraded or unseen layouts.

## Fix and reissue the synthetic report sample PDFs — 2026-11-28

Found stale raw-decimal forecast amounts in the valuation sample and a clipped
credit report-basis note. Cover notes now use bounded paragraphs with an
explicit fit check. Re-generated the 37-page valuation and 22-page credit
sample PDFs from the synthetic end-to-end replay and preserved the previous
files as dated archives. Rendered page review confirms the credit note stays
inside its column and the valuation forecast shows formatted currency.

The replay matched all 81 expected statement rows, resolved six conflicts,
reconciled statements and passed the valuation/credit artifact audits. The
year-one projected balance sheet ties at NZ$807,564. Focused PDF suites passed
(50); the full backend suite passed (1,095 passed, 1 skipped). The configured
enquiry contact matches the supplied local test address on the homepage and
`/pilot`; both pages show the warning against emailing statements or
credentials. The mail app was not opened. TypeScript and ESLint checks passed.
The focused Playwright process could not bind its local backend port, so those
automated browser assertions remain outstanding. Evidence:
`VERIFICATION-RESULTS-2026-11-28-sample-pdf-rendering-r1.json`. No email,
deployment or commit occurred; independent owner/adviser usability sessions
remain outstanding.

## Inspect the sample guide at 320px and 390px — 2026-11-28

The guide's title, fictional-only notice, sample links and summary remain
readable on both phone widths, with no document-width overflow. At 320px, the
wide financial-history and cash-flow tables are confined to separately named
horizontal-scroll regions with keyboard tab stops. The CLI test could not
connect to the local server, so this was a direct-browser inspection; the
Playwright keyboard-focus regression was not rerun. No PDF was opened and no
contact link was activated. Evidence:
`VERIFICATION-RESULTS-2026-11-28-sample-guide-mobile-r1.json`.

## Keep the pilot enquiry and safety guidance on narrow phone screens — 2026-11-28

Moved the detailed fee bands and approval conditions below the fee hypothesis,
scope enquiry and safety guidance. Direct local-browser measurements at
320×844 and 390×844 put the full enquiry action and note against emailing
statements or credentials within the first screen, with no horizontal
overflow. Frontend lint/typecheck, isolated production build without local
environment files and the unapproved-contact artifact audit passed. The
Playwright regression remains unrun. No email was opened or sent, and no
deployment or commit occurred. Evidence:
`VERIFICATION-RESULTS-2026-11-28-pilot-mobile-safe-enquiry-r1.json`.

## Rerun the complete backend regression suite — 2026-11-28

`venv/bin/python -m pytest tests -q` completed with **1,095 passed, 1 skipped**
and no failures in 299.51 seconds. The one warning is the existing
Starlette/httpx TestClient deprecation. Evidence:
`VERIFICATION-RESULTS-2026-11-28-full-backend-suite-r1.json`.
This verifies backend tests only; it does not replace a browser regression or
independent owner/adviser acceptance.

## Verify owner/adviser visitor navigation and sample artifacts — 2026-11-28

In the local page, the footer opened the sample-report guide and the guide's
fictional-data warning, valuation and credit interpretation sections appeared.
At a 390×844 viewport the Menu control opened and exposed the site navigation;
choosing Pricing reached its section and closed the menu. The valuation and
credit sample PDFs parse as 37-page and 22-page PDF 1.4 files. A one-off
text-extraction check found all 17 selected valuation-guide values and all 11
selected credit-guide values in the corresponding PDFs.

The in-app PDF canvas rendered blank, so viewer rendering is still unverified;
the text and format checks confirm the source files are intact but do not prove
the browser viewer. The local mailto link was inspected without activation.
No message, upload, deployment or commit occurred. Evidence:
`VERIFICATION-RESULTS-2026-11-28-visitor-journey-r1.json`.

## Make the scope enquiry and email-safety guidance explicit — 2026-11-28

The homepage now says that an initial enquiry needs no documents and warns
visitors not to email statements or credentials. It also explains that account
registration, uploads and checkout are closed, the present valuation service
is by arrangement, and credit papers require separate agreement. The layout
was checked in the local browser at 1280×720, 1024×768 and 390×844; the full
enquiry action stayed visible. At phone size, the sample link also remained
inside the first screen with about 12 px of bottom space. The browser viewport
was restored afterward.

Frontend lint, typecheck, `git diff --check`, an isolated production build
without local environment files, and its private-contact artifact audit passed.
The added Playwright assertions were not run: prior attempts were blocked by
loopback binding and Chromium MachPort restrictions. No email was sent and no
deployment or commit occurred. Evidence:
`VERIFICATION-RESULTS-2026-11-28-first-screen-enquiry-r3.json`.

## Bring the pilot enquiry into the first screen — 2026-11-28

Reduced homepage hero spacing and heading size after observing that the
private-pilot action was below the first desktop viewport. A direct browser
measurement at 1280×720 shows the full action and the pilot-status disclosure
within view. Lint, typecheck, isolated production build and the unapproved
contact artifact audit passed. Automated laptop/tablet/phone assertions are
pending because the environment denied a fresh loopback bind and blocked the
Playwright Chromium process. Evidence:
`VERIFICATION-RESULTS-2026-11-28-first-screen-enquiry-r1.json`.

## Measure the enquiry action at three viewport sizes — 2026-11-28

Direct local-browser measurements show the full enquiry button and pilot-status
disclosure fit without scrolling at 1280×720, 1024×768 and 390×844. The
phone layout was visually checked and the responsive Playwright regression
remains pending because the local test-server port could not bind and Chromium
launch was restricted. The viewport was reset to its original size. Evidence:
`VERIFICATION-RESULTS-2026-11-28-first-screen-enquiry-r2.json`.

## Recheck financial modeling through both report routes — 2026-11-28

A fresh deterministic synthetic replay matched 81 expected statement-period
rows across two annual account packs, resolved six overlaps and reconciled
balance-sheet and cash-flow checks. Historical credit cash flow used the
reported NZ$155,000 FY2026 net operating amount rather than the NZ$180,000
pre-tax subtotal. The 37-page valuation and 22-page credit paper passed their
artifact audits. The year-one projected balance sheet tied at NZ$807,564 with a
zero difference. Four focused financial suites passed (**111 passed**).
Evidence: `VERIFICATION-RESULTS-2026-11-28-financial-model-source-to-report-r1.json`.
The fixtures are fictional and do not establish accuracy on unseen statement
layouts or independent owner/adviser acceptance.

Authoritative project record. Requested by William through task
01a0970d-c25e-79d0-824a-41a40ce6ca6a on 2026-09-13. Central conversation outputs
are convenient copies only. No public launch, live charge, prospect contact or
client professional approval is authorised by this implementation request.

## Map privacy and data-handling owner decisions — 2026-11-27

Added `PRIVACY-DECISION-SHEET.md` as a clearly marked working draft. Checked
the current pilot launcher, local database schema, evidence research and
operator backup/erasure procedures before documenting stored data, default
extraction behavior, the opt-in OpenAI path, website retrieval, local access
controls and their limits. The local email setting is recorded only as a
test-only public field; the address itself is not copied into the document.

Official Office of the Privacy Commissioner guidance is linked for IPP 3,
IPP 3A, IPP 5, IPP 9, IPP 12, third-party processing and breach response. The
sheet notes that IPP 3A took effect on 1 May 2026 and may be relevant where
client records include information about people other than the person supplying
them. It leaves legal applicability and any exception for professional review.
No retention period is invented. The sheet is linked from the pilot README and
READINESS.md. Documentation-only change; tests were not run.

## Verify pilot contact and company erasure scope — 2026-11-27

The earlier `VERIFICATION-RESULTS-2026-11-27.json` remains unchanged as a prior
same-day snapshot; it contains outdated test totals and scenario inputs. The
current, synthetic-only summary is preserved as
`VERIFICATION-RESULTS-2026-11-27-r2.json`.

The provided test email is configured in ignored `web/.env.local`. The focused
Chromium check verified the homepage and pilot offer render the configured
email-draft link with safe-enquiry instructions; it did not open an email app
or send a message. This local test setting was not published. The isolated
private-pilot browser run passed (**11 passed, 1 expected skip**) across the
offer, sample PDFs, closed intake and checkout, enquiry destination and
pilot-mode sign-in route.

The signed annual-account replay still has no extracted cash-flow period and
an incomplete total-debt schedule, so it produced a credit report but not a
valuation. Two focused owner-browser checks passed: missing debt requires
explicit debt/cash confirmation before equity value is calculated, and the
financial review asks for a cash-flow statement or supported budget instead
of implying a historical cash-generation result. These checks used synthetic
fixtures and do not resolve the real-account limitations.
Two focused credit-paper tests also passed. They verify the generated report
marks historical cash flow unavailable and does not infer a repayment source
without a supported cash budget.

Erasure review found that a confirmed mapping with a source document from a
second company owned by the same user could be deleted when the first company
had the same statement label. The operator now removes only mappings whose
`source_document_id` belongs to the erased company. The added regression
preserves the other company's mapping. Legacy mappings without source-document
provenance are counted in preview when their statement and label match, and
erasure stops until the operator explicitly chooses their disposition. The
`--delete-unlinked-mappings` opt-in is included in the audit counts and does not
remove another company's statements or reports. Operator tests passed (**9
passed**); the complete backend suite passed (**1,052 passed, 1 skipped**) with
one existing Starlette/httpx deprecation warning.

Independent user sessions, approved retention and encrypted backup terms,
professional review authority, legal/service terms and secure hosted-pilot
operation remain required before inviting pilot clients.

## Clarify that the public report example is fictional — 2026-11-27

The homepage hero called the link target a “real report format,” while the
destination displays synthetic businesses and figures. The label now says
“See a sample report format.” A browser regression verifies the destination
and the fictional-sample disclosure together.

The isolated standalone production build succeeded. Desktop marketing and
responsive tests passed (**12 passed, 1 pilot-mode-only skip**) and the
dedicated mobile browser project passed (**3 passed**). Typecheck and lint
passed. The local enquiry address was checked in the rendered `mailto:` link;
the test did not open an email app or send a message. The temporary production
build was used only for local tests and is not a public deployment.

This corrects a wording ambiguity; first-time owner/adviser comprehension is
still untested.

## Re-run the fictional statement-to-report path and review PDFs — 2026-11-27

The current application completed a fresh synthetic run using two fabricated
annual account PDFs. All **78/78** expected unique source period/key rows
matched within one cent, six overlaps were resolved, and balance-sheet,
component and cash-flow checks reconciled. Both report routes completed: the
37-page valuation passed content/HTML/PDF audits and the 22-page credit paper
passed HTML/PDF audits. The year-one scenario balanced NZ$807,564 assets to
NZ$267,000 liabilities plus NZ$540,564 equity; closing cash was NZ$171,204 and
modelled cash-available debt-service coverage was 3.9373x.

Pre-review and unpaid access remained blocked; the synthetic release watermark
was verified. Eight rendered pages across the two PDFs (covers, valuation
earnings bridge and DCF, credit debt-service and balance-sheet tables, and
disclaimers) were visually inspected without a clipping or overlap defect.
Owner-only evidence is under
`/private/tmp/accountiq-pilot-verification-20261127-owner-market-readiness/`.
Provider, SMTP, payment and external messages were disabled. The verifier
regression suite passed (**7 passed**).

This is synthetic route and artifact verification, not independent review of
unseen statement layouts or user comprehension.

## Recheck owner financial modeling in dev and standalone production — 2026-11-27

The financial-scenario and financial-metrics backend suites passed (**52
passed**); frontend `npm run typecheck` and `npm run lint` passed. The focused
scenario browser set passed (**10 passed**), followed by the full owner wizard
and report-viewer set (**43 passed, 1 intentional skip**). Coverage included
the three-year cash-flow and selected balance-sheet model, same-file EBITDA
bridges, mixed/missing currencies, reporting-date mismatch, duplicate or
conflicting source rows, stale saved results, valuation/credit intake and
report viewing.

The in-workspace Next build did not complete in the synced `.next` tree. After
stopping that build, a clean web-source copy under `/private/tmp` built
successfully with no `.env.local` and a blank enquiry setting. Standalone
production scenario and report-viewer checks passed (**2 passed**). A scan of
the generated server and static assets confirmed that the local test enquiry
address was not included. All E2E databases and uploads were isolated under
`/private/tmp`; no customer data, external message, payment or deployment was
used.

No calculation or journey defect surfaced in these checks. Automated runs do
not establish first-time owner/adviser comprehension, professional acceptance,
provider-backed generation or hosted production readiness.

## Bind named credit narrative claims to their calculated measures — 2026-11-27

A controlled probe showed that a generated credit-paper narrative could claim
an unsupported facility amount and interest rate and still pass validation
because only the calculation tables were tied to Python outputs. Credit
validation now checks explicit currency amounts, percentages and coverage
multiples against compiled schedules, source statement values, supplied intake
details and retained research. Selected named claims are also bound to their
exact calculation and scenario, including requested facility, gross debt
ceiling, headroom, DSCR, interest cover, security value and debt service.
Regression cases reject an invented amount/rate, a cash-flow sign reversal, a
requested facility mislabeled as the debt ceiling, and interest cover
mislabeled as DSCR. A correctly labeled rate-stress case passes. Supported
research figures remain permitted, including structured quarterly market
evidence. The customer-facing failure message preserves saved uploads and
answers and explains what to review without exposing internal section names.

The focused report, viewer, rendering and reconciliation suites passed (**238
passed**). The full backend suite passed (**1,050 passed, 1 skipped**) with the
existing Starlette/httpx deprecation warning. The latest isolated
upload-to-report replay passed with **78/78** source rows matched, all statement
and cash-flow checks reconciled, both valuation and credit HTML/PDF audits
passed, and the year-one scenario balance sheet tied to zero. Evidence is under
`/private/tmp/accountiq-pilot-verification-20261127-credit-case-audit/`.

Selected labels are checked against their exact metrics, but the validator is
not a complete semantic audit: unrecognized or more complex prose can still
attach a supported number to the wrong description. Human review and
owner/adviser acceptance remain required before relying on either report.

## Verify pilot enquiry and debt-check PDF — 2026-11-27

The supplied test enquiry address is held only in ignored `web/.env.local` and
the local Next.js environment. Focused Playwright checks confirmed the exact
rendered `mailto:` target and that the safety instructions stay below the link
at mobile and desktop widths (**2 passed**). The tests did not open a mail app
or send a message. A PDF regression now verifies a material reported-debt vs
maturity-components variance survives into extracted report text; the focused
rendering test passed (**1 passed**). The E2E backend database and uploads were
isolated under `/private/tmp`. No application code, external service or client
data was involved.

## Keep generated credit schedules tied to Python calculations — 2026-11-27

The credit report prompt instructed the model to copy many deterministic
calculation tables verbatim, but final validation only enforced this for cash
flow and historical leverage tables. A model could therefore change a
Python-built balance-sheet, facility, sensitivity, covenant, condition or debt
capacity figure and still pass report validation.

The report compiler now replaces every calculated credit-paper table with its
Python-built schedule after narrative generation and validates the resulting
headers and rows against those schedules before saving. Narrative generation
is retained; the financial tables are compiled deterministically. Regression
coverage alters every mapped table, verifies validation rejects the changed
version, then confirms the compiler restores the exact Python output.

Focused report, reconciliation and viewer suites passed (**195 passed**); the
full backend suite passed (**1,044 passed, 1 skipped**) with the existing
Starlette/httpx deprecation warning. A fresh isolated replay using two
fictional PDFs matched **78/78** source rows, resolved six overlaps, and passed
valuation and credit content, HTML and PDF audits (37-page valuation,
22-page credit paper). The selected year-one balance sheet tied at NZ$807,564
with zero difference. The replay used no live provider, payment, client data
or external message. Evidence is owner-only at
`/private/tmp/accountiq-pilot-verification-20261127-r4/`.

## Reverify account reading, models, report compilation, and pilot pages — 2026-11-27

A fresh synthetic upload replay used two fictional annual accounts PDFs through
the application's actual upload and report routes. It matched **78 of 78**
source statement rows within one cent, reconciled six review conflicts and all
balance-sheet/cash-flow checks, and produced a three-year scenario with a
balanced year-one balance sheet (NZ$807,564 assets and NZ$807,564 liabilities
plus equity). The valuation report (37 pages) and credit paper (22 pages)
passed structured-content, HTML and PDF quality audits. The credit table's
NZ$120,000 operating working capital and NZ$480,000 NTOA match the synthetic
FY2026 source balances.

The regular-access marketing and pilot browser run passed (**16 passed, 1
expected pilot-mode skip**); the dedicated pilot-mode browser run passed (**4
passed**) including the exact locally configured enquiry target. The test
process needed the email variable passed explicitly because Next.js loads
`.env.local` independently of Playwright's process environment. The corrected
run opened no mail client and sent no message. Synthetic artifacts are isolated
in `/private/tmp/accountiq-pilot-verification-20261127-r3/`. No payment, client
data or deployment was involved. These local checks do not replace independent
owner/adviser sessions or hosted-operation approval. Frontend TypeScript and
ESLint checks also passed.

## Reconcile credit working capital to reported balance-sheet totals — 2026-11-27

Review found that component-derived credit working capital could survive a
material mismatch: if current-liability components exceeded the reported
aggregate, an inferred residual was clamped to zero and then used in operating
working capital and NTOA. The same issue applied to current-asset components
that exceeded the reported total. The credit calculation now checks the
identified current assets and liabilities against their reported totals using
the project's 1% reconciliation tolerance. A material mismatch withholds both
operating working capital and NTOA and adds an explicit reconciliation note to
the balance-sheet table. Report-compilation tests confirm that the warning and
unavailable figures reach the compiled bank credit paper.

Report-prompt and financial-reconciliation tests passed (**84 passed**); the
quarterly market-intelligence and sector-library suites passed (**23 passed**);
the full backend suite passed (**1,039 passed, 1 skipped**) with the existing
Starlette/httpx deprecation warning.

## Publish the audited quarterly NZ market-intelligence revision — 2026-11-27

Created `sector_reports/quarterly/2026-q4-2026-11-27-r2.json` and moved the
index to that immutable version, retaining the earlier snapshots. Rechecked
official source periods and release timing, all eight sector-scale entries,
ECE census structural measures and the BFD series calculations. Added the
2.1% annual all-sector Labour Cost Index measure and a nine-quarter wage
history to the macro table, economy narrative, valuation and credit context,
and chart-ready series. The generated sector research review was refreshed.

Source periods remain CPI September 2026 quarter; GDP June 2026 quarter;
unemployment and LCI September 2026 quarter; population as at 30 September;
provisional migration year ended September; OCR decision 28 October; goods
trade October; June 2026 BFD; and the 2025 ECE census week. BFD September is
scheduled for 8 December; the 2026 ECE factsheets and release date are
unavailable. Market-intelligence and sector-library suites passed (**23
passed**). Full backend suite passed (**1,039 passed, 1 skipped**).

## Withhold a balance sheet for an unfunded negative-cash case — 2026-11-27

Stress testing found a case where cash finished the first year at negative
NZ$280,000 after low EBITDA, high capital expenditure and a NZ$300,000 principal
repayment. The cash-flow model correctly warned about the deficit, but the
selected balance sheet still showed “balanced” because negative cash was
treated as an asset. That arithmetic implicitly funded the deficit as an
unmodelled overdraft.

When a selected balance-sheet scenario has negative closing cash in any of the
three years, AccountIQ now withholds the entire selected balance-sheet schedule
and explains that overdrafts and new borrowing are not modelled. Income and
cash-flow projections and the shortfall alert remain visible. A deterministic
test confirms this guard even when the old totals would tie algebraically.

Verification: **28** scenario tests, **137** scenario/wizard endpoint tests,
full backend **1,035 passed / 1 skipped**, focused development and
standalone-production browser scenarios (**1 pass each**), TypeScript and
ESLint. No client data, payment, external message or deployment was involved.

## Roll forward gross working-capital assets and liabilities — 2026-11-27

Review of the optional selected balance-sheet scenario found that it applied
the net operating working-capital movement to total assets while keeping gross
operating current liabilities unchanged. This can preserve the balance-sheet
identity while misclassifying both sides. The scenario now accepts opening
gross operating current assets (excluding cash) and operating current
liabilities, checks their difference against net working capital, and requires
separate forecast ratios for both. It checks the gross changes against the net
working-capital cash-flow movement before showing selected balance-sheet
projections. When the components are missing or inconsistent it still shows
the income and cash-flow projections, but withholds the selected balance sheet.
The owner table now shows both gross balances and labels net working capital as
a memo amount. Saved scenario results that predate the new components are
flagged incomplete so the owner can rerun them.

Verification: **27** deterministic scenario tests, **136** scenario and wizard
endpoint tests, **1,034 passed / 1 skipped** in the full backend suite, TypeScript
and ESLint, focused owner-browser scenario checks in development and standalone
production (**1 pass each**), full development E2E (**75 passed, 3 intentional
skips**) with the local test contact, and full standalone-production E2E (**74
passed, 4 intentional skips**) from a build without ignored `.env.local`. The
enquiry/desktop-mobile checks separately passed (**2 passed**). The production
build passed from an isolated source copy because file tracing stalled in the
synced workspace's nested generated `.next` tree. No external service, payment,
deployment or client data was involved.

The fresh synthetic statement-to-report verifier also now supplies gross
operating working-capital components from its uploaded balance-sheet fixture.
It passed with **78/78** source rows matched, both reports audited and the
projected balance sheet tying at NZ$807,564. Evidence is in
`/private/tmp/accountiq-pilot-verify-11MYku/run/`.

## Add account recovery and fix isolated test database ownership — 2026-11-27

Added a password-recovery request and confirmation flow. It returns a generic
response for known and unknown accounts, stores a SHA-256 token digest, applies
a one-hour expiry and five-minute cooldown, consumes a token once, and bumps
the user's session version so existing sessions are rejected. The recovery
link is shown only when email delivery and a safe application URL are
configured; the token is placed in the URL fragment and cleared on submission.

The full regression run first showed failures across document, payment, pilot
and report routes. A focused reproduction found that tests imported
`conftest` under a second module name during auth tests, opening a second
temporary SQLite database while the FastAPI app still referenced the first.
The auth tests now open the app's configured test database, the loaded conftest
is reused for helper imports, and test auth/pilot/E2E gates are explicit.

Verification: focused auth/admin/extraction/payment/pilot tests **93 passed**;
full backend **1,028 passed, 1 skipped**; ESLint and TypeScript passed; the
standalone production build passed; and focused production-browser recovery,
enquiry and report checks passed (**3 passed**). The complete production browser
suite passed (**75 passed, 2 intentional skips**) after the E2E mail isolation
change; a separate private-pilot sign-in route passed (**1 passed**).

The E2E launcher now clears inherited SMTP settings, using an unreachable
loopback-only sink for the recovery UI check and disabling SMTP otherwise. The
local enquiry check matched the supplied contact from ignored `web/.env.local`;
it did not activate the `mailto:` link and no email was sent. Password-reset
browser requests were intercepted and backend email delivery was mocked.
Synthetic report-ready email attempts were refused by the local sink. The only
backend warning is the existing Starlette/httpx test-client deprecation. No
client data, real SMTP, payment or deployment was involved. Public launch gates
remain open.

## Prefill scenario EBITDA from a source-matched earnings bridge — 2026-11-27

The optional scenario previously prefilled EBITDA only when the annual P&L
contained an explicit EBITDA row. It now also derives the starting amount from
same-file annual inputs using EBIT plus depreciation and amortisation, or PBT
plus depreciation and amortisation plus finance costs less reported interest
income. The form labels which bridge it used and asks the owner to check the
source lines. It leaves the amount blank when a required line is missing,
conflicting, or in another source file, period or currency. This only improves
the editable scenario prefill; it does not add a derived value to report
compilation.

ESLint and TypeScript passed. Six focused development Playwright journeys
passed, covering both derivations, cross-file withholding, saved-result
restoration, explicit EBITDA source mismatch and balance-date mismatch. Four
focused journeys also passed against the standalone production build. The tests
used fictional statement rows; no provider, client data, external message,
payment, deployment, commit or push was involved.

## Make statement upload limits visible and enforceable — 2026-11-27

Added aligned file-size limits to the owner wizard and operator upload flow:
eight files per wizard submission, 25 MB per file and 100 MB total. The browser
validates extension, count, per-file size and aggregate size; server checks are
independent and run before company/document records or extraction are created.
ASGI middleware also enforces a 101 MiB request-body cap from declared length or
streamed bytes before multipart parsing. Oversized uploads return HTTP 413 with
a next step. The operator upload route uses the same per-file cap.

Focused backend upload/admin/isolation tests passed (**134 tests across two
runs**); four declared-length and chunked-body guard cases passed across both
upload routes. The full backend suite passed (**1014 passed, 1 skipped**).
ESLint, TypeScript and the
production build passed. The complete standalone production browser suite
passed **69 tests with 2 intentional skips out of 71**. After adding the body
guard, normal multi-file upload and oversized-file rejection passed in the
standalone production app (**2 passed**). Test helpers wait for the login page
to hydrate before switching to account registration.

The synthetic statement-to-report verifier then passed at
`/private/tmp/accountiq-market-readiness-20261127-r2`: two fictional account
PDFs produced 23 rows each, six source overlaps were resolved, and the app
generated a 37-page valuation and 22-page credit paper. All five report
artifact audits passed; both balance-sheet/cash-flow checks and the first-year
illustrative scenario balance passed. The verifier used no client data,
provider, payment or external message.

The app-level body cap bounds multipart parsing; configure a request-body limit
at the hosting or reverse-proxy layer to reject large transfers earlier.
Hosted intake, retention and backup are still unverified. All upload test
inputs were synthetic. No deploy, payment, external message or customer-data
processing occurred.

## Production login and pilot enquiry follow-up — 2026-11-27

Production-browser replay exposed a race in the authentication success handler:
it called `router.replace("/workspace")` and immediately `router.refresh()`,
which aborted the workspace route request after the API had already created the
account and session. Removed the redundant refresh. Added a regression for the
operator-only sign-in → pilot proposal → enquiry draft journey. The mailto
browser assertion reads the rendered link so it works when Next loaded ignored
`.env.local` but Playwright itself did not inherit that variable.

Production build, TypeScript and ESLint passed. Targeted account/registration/
enquiry tests passed (**3**); the pilot-mode production browser test passed
(**1**); the mailto harness passed with the local address present only in the
Next build (**1**); the five cases that failed in two full-suite runs each passed in
isolated fresh-store reruns. The clean full run remains unstable (**66 passed,
2 skipped, 2 timeout failures out of 70**); a prior run also hit a Chromium
startup timeout and backend connection reset. The full suite has not yet had a
clean pass after this fix.

The test enquiry address remained in ignored local configuration and test
environment only. The suite inspected the `mailto:` target; it sent no email.
No deployment, customer data, provider, payment or external delivery was used.
Commercial and professional pilot approvals remain unresolved.

## Backend and complete report-route replay — 2026-11-27

The current backend suite passed (**1007 passed, 1 skipped**) in 203.40 seconds;
the existing Starlette/httpx test-client deprecation remains. A fresh synthetic
replay passed at `/private/tmp/accountiq-market-readiness-20261127-r1`: two
fictional account PDFs yielded 23 rows each, six overlaps were resolved, and
the source P&L, balance-sheet and cash-flow checks reconciled. The app generated
a 37-page valuation and 22-page bank credit paper; all five content/HTML/PDF
audits passed with zero issues. Release/download gates and watermark checks
passed, as did the first-year illustrative balance-sheet roll-forward with a
zero balance check.

The replay used no real client data, live AI provider, payment or external
delivery. It does not establish professional approval, production hosting or
first-time user acceptance.

## Owner/adviser access retest — 2026-11-26

The private-pilot pages shown to a signed-in non-operator at `/workspace` and
`/wizard` previously ended at an access-closed message without a next step. Both
now link to the pilot proposal. A test-only local API stub returned an
authenticated non-operator and pilot mode; production browser checks confirmed
both links, the destination enquiry CTA and that no customer upload form appears.
The owner-supplied enquiry address was configured only in ignored local
`web/.env.local` for testing. It was not committed or deployed; no email was
sent.

The production build, TypeScript and full ESLint passed. The full production
browser suite passed (**68 passed, 1 skipped**); the skip is the intentionally
closed checkout case. A focused marketing/pilot run passed **9 tests**. Backend
tests were not rerun for this frontend-only update; the latest backend suite
passed **1007 passed, 1 skipped** immediately beforehand. The pilot is still
not open for public self-service. Commercial and professional approvals,
secure intake/retention/backup setup, hosted operation and independent
first-time-user feedback remain open.

## Refresh the Q4 NZ market-intelligence snapshot — 2026-11-26

Created `nz-market-intelligence-2026-q4-2026-11-26`, indexed it as current and
left `2026-q4-2026-11-15.json` unchanged. The new source rows use Stats NZ's
population estimate of 5,372,400 at 30 September (published 17 November) and
October goods trade (published 19 November): a monthly goods deficit of
NZ$2,771.697m and annual imports of NZ$93.710bn for the year ended October.
The chart now has 13 monthly points through October and incorporates revisions
to recent monthly imports and balances. It documents the NZ$1 independent
rounding difference in the October components.

All eight sector-scale entries were checked on 26 November. June 2026 remains
the latest Business Financial Data period, with September data scheduled for
8 December. Each turnover proxy retains its broad industry boundary,
inter-industry-sales and no-company-market-inference limits. ECE continues to
use its exact 2025 structural measures; 2026 factsheets were not listed as
published, and the broader Education and Training turnover comparison remains
low-fit. The narrative and valuation/credit implications reflect the updated
population and goods-trade context and list scheduled December releases.

Regenerated `output/html/sector-research-library-review.html`. Focused
market-intelligence and sector-library tests passed (**21 passed**); full
backend tests passed (**1003 passed, 1 skipped**). The official table's
independently rounded component values prompted a one-dollar reconciliation
tolerance in the regression assertion. Compact JSON serialization keeps the
complete sector prompt context within its existing size limit without dropping
evidence. A fresh isolated route replay at
`/private/tmp/accountiq-market-snapshot-20261126-r4` confirmed valuation and
credit content both carry the new snapshot ID and latest population/trade
periods; all five rendered/content artifact audits passed. It tied 78 fictional
statement values, resolved six overlaps, and checked balance-sheet, cash-flow
and scenario identities. No client data, live provider, payment or external
delivery was used.

## Scope and decisions

- Prepare one operator-run Indicative SME Valuation and Exit-Readiness Review.
- Current proposed valuation tiers are NZ$1,995 / NZ$2,995 / from NZ$3,995,
  excluding GST where applicable. They sit about 11%–12% below Bizval NZ's
  published turnover bands; professional scope is not equivalent. See
  `docs/market-pricing-benchmark-2026-10-15.md`. GST, contracting entity,
  reviewer authority, engagement terms and timing remain decisions before selling.
- Seven-day target: two paid pilots and measured usefulness/review effort; demand
  and revenue are unverified hypotheses.
- Preserve current FastAPI, Next, SQLite and local storage architecture and all
  existing uncommitted extraction/report changes. No migration or new purchases.
- Private local operation with manual invoice/payment reconciliation and delivery.
- All public-facing draft/sample content must be fictional or source-safe.

## Initial implementation

2026-09-13: Inspected current project instructions, code, commercial plan and
September 6 acceptance evidence. Existing reports become downloadable and notify
the owner immediately on generation. Implementing a persistent pilot review gate,
version-bound approval, manual payment evidence, an operator audit trail, and a
closed draft offer page. Pilot mode restricts new intake/generation to operators,
closes registration and keeps the scope to valuations. Historical unflagged
report routes remain compatible. Fresh verification is still pending; historical
passes are not fresh results.

## Completed local implementation — 2026-09-13

- Added persistent pilot review/payment records and operator audit events without
  changing the FastAPI/Next/SQLite architecture. Pilot intake and generation are
  operator-only; registration is closed and valuations are the pilot scope.
- Added a draft-only /pilot offer, fictional PDF sample and /admin/pilot queue.
  The login and wizard reflect private pilot mode. No checkout or public intake
  was created. The missing fictional sample link was supplied before browser QA.
- Added preview HTML and a PDF with an unreleased watermark on every page. Normal
  download routes stay blocked until an authorised operator records payment or a
  waiver, completes the checklist and releases the reviewed version.
- Approval includes content, source research, intake, source IDs, company name,
  report type, date and generation mode. Regeneration and payment changes reset
  release. Delivery reads approval and content in one database snapshot; approved
  PDFs use request-specific files deleted after transmission, preventing later
  rendering from replacing an approved download. A later hold blocks new requests
  but cannot recall a completed or already-authorised in-flight response.
- Pilot generation/release sends no automatic ready email. Delivery remains a
  recorded manual act. Payment evidence is a manual record, not a charge or a
  processor-verified receipt.
- Added a separate local pilot launcher, prompted operator creation, stopped-store
  backup and a source-safe sample guide. data/pilot is ignored by Git.

## Failures found and resolved during verification

The synthetic source pack exposed an initially incorrect operating-expense mapping
in the acceptance setup; it was corrected to the supported operating_expenses key.
Source-failure wording now passes the source-ledger validator while explicitly
disclosing the failed retrieval. Net cash is recognised as a valid equity bridge
alternative to net debt. The PDF cover now accommodates long business names without
pushing the engagement basis onto a second cover page. The synthetic label was
placed first in the fictional name so it remains visible in running headers.

The final release audit found a check/read race: approval could be checked before
a later read loaded changed report inputs. Delivery now renders only the snapshot
that passed the check; regression changes the company during the request and
verifies that only the prior approved version can be downloaded. Report date and
type changes also invalidate approval.

The first backup manifest included transient WAL/SHM files because SQLite's context
manager committed without closing the connections. Closing both connections before
hashing fixed the post-exit manifest. A new regression verifies a WAL-mode backup
after its subprocess exits and opens the copied database successfully.

## Fresh checks and retained evidence

### Forecast coverage and leverage indicators — 15 November 2026

The editable three-year cash-flow scenario now reports projected closing gross
debt / EBITDA, closing net debt / EBITDA, EBIT / modelled interest, and cash
available / modelled debt service. It groups operating cash flow, the cash/debt
roll-forward, and coverage/leverage indicators for easier review. It shows
leverage as N/M when EBITDA is zero or negative, and interest cover as N/M when
no interest is modelled. These ratios remain scenario indicators, not lender
covenants or approval thresholds. Saved calculations missing these fields are
withheld until recalculated; the user-entered assumptions are retained.

Focused deterministic scenario checks passed (**15 passed**); the full backend
suite passed (**939 passed, 1 skipped**); frontend lint and typecheck passed; the
Webpack production build passed; and the scenario browser journey passed against
development and standalone production (**1 passed each**). Tests used isolated
storage under `/private/tmp`.

### Local operator launch path — 15 November 2026

The exact account-creation CLI was run with an isolated `/private/tmp` pilot
store. The separate loopback backend launcher then started on port 18876; its
health endpoint returned 200, the new operator logged in, and the authenticated
admin review queue returned 200. The service was stopped after the smoke check.
No user/client data, email or payment was involved. `tests/test_pilot_operator.py`
now covers the prompted account-creation command and verifies that rerunning it
for a duplicate email cannot replace the existing password. Focused operator
setup and backup checks passed (**2 passed**), and the full backend suite passed
(**937 passed, 1 skipped**). The focused cash-flow scenario suite passed (**13
passed**) after adding an invariant that reconciles cash, debt and debt service
for every projected year.
The frontend dev and standalone production commands were tightened to bind to
`127.0.0.1` by default. Development and production browser suites each passed
(**57 passed, 1 skipped**); the closed-checkout production journey passed
separately (**1 passed**). `lsof` confirmed both development and standalone
production listeners on loopback only; both were stopped after the check.
Frontend lint and typecheck passed.
With `COOKIE_SECURE=true`, a browser login over loopback retained the Secure
session cookie and opened the private review queue.

| Check | Actual result |
|---|---|
| Full backend after final changes | 623 passed, 1 skipped; one Starlette deprecation warning |
| Focused release/view/PDF/wizard suite | 132 passed |
| Frontend lint, typecheck, production build | Passed |
| Dev Playwright | 19 passed |
| Standalone production Playwright | 19 passed |
| Fictional pilot API acceptance | Passed: actual PDFs, extraction, six conflicts, generation, gated preview/release/download |
| Fictional operator production browser | Passed: closed registration, login, hold, blocked download, waiver, checklist release, download and manual delivery record; no page errors |
| Backup/copy validation | Five stable manifest files; hashes match; SQLite integrity ok; 1 user, 2 documents, 1 report and review/history retained |
| Original-account acceptance | Four reports passed with live client website retrieval and matching financial tables |
| Original-account production browser | Both report types downloaded from real Towing uploads; five classifications reused; no route mocks or page errors |

The frontend checks used matching source and package-lock.json in
/private/tmp/accountiq-pilot-web because synced workspace dependencies stalled on
reads. Regression databases and servers were isolated from real application data.
The deterministic Playwright suite is separate from real-file acceptance; it is
not used as proof of real extraction. No dependency version changed.

Private pilot evidence is in output/verification/20260913-pilot-current-proof/:
verification.json, operator-browser-verification.json, backup-verification.json,
retained financial/research JSON, sample/preview/browser PDFs, rendered pages,
screenshots, exact test logs and verified-code-sha256.json. The earlier successful
synthetic store in 20260913-pilot-final-proof supplied the stopped-store backup.
The backup was copied into a new temporary location and validated; a full running
application disaster restore at the original absolute path was not claimed.

Original private-client evidence remains in output/verification/20260913-accounts-goal/
and 20260913-accounts-browser/. See docs/accounts-to-report-acceptance.md for the
source scope and reproducible commands. Original files/reports and test credentials
are never copied into the public offer or central shareable sample pack.

The fictional PDF was visually checked on the cover, financial/normalisation,
DCF and source pages; source labels and the unreleased watermark were also checked
across all 36 pages. The original-account covers, all four website-background
pages and representative financial/source pages were inspected. Website facts
were programmatically tied to retained retrieved passages and delivered PDF text.

Reproduction entry points from the project root:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 venv/bin/python -m pytest -p pytest_asyncio.plugin tests/test_*.py -q --tb=short
venv/bin/python scripts/verify_pilot.py --output NEW_PRIVATE_OUTPUT_DIRECTORY
venv/bin/python scripts/verify_accounts_to_reports.py --spec PRIVATE_ORIGINAL_ACCOUNT_SPEC --output NEW_PRIVATE_OUTPUT_DIRECTORY
node scripts/verify_accounts_browser.mjs --spec PRIVATE_ORIGINAL_ACCOUNT_SPEC --url http://localhost:3007 --output PRIVATE_BROWSER_OUTPUT --runtime web
```

The browser command requires isolated evidence-mode FastAPI and production Next
servers, SMTP disabled and the approved original files. The spec is private and
contains explicitly illustrative credit terms; it is not a client instruction.

## Require statement-scale confirmation before reports — 2026-11-15

An extraction review found that an omitted statement scale could be treated as
whole currency units, and that explicit mixed scales could be represented by a
single file-level scale. Extraction now keeps unidentified scale null, retains
the detected source basis and flags mixed evidence. Existing undocumented
legacy rows are marked unverified without changing monetary values.

The owner review exposes source-scale provenance and an explicit whole,
thousands or millions confirmation after the owner checks the original page.
Explicitly identified source scales cannot be overridden; conflicting scales
cannot be resolved through a file-level confirmation. Until a scale is
verified, normalized figures, ratios and cash-flow/balance-sheet calculations
are withheld, and the report picker/generation path is blocked. Reclassification
preserves a valid owner confirmation.

Verification: full backend suite **959 passed, 1 skipped**; frontend lint
passed; full development and standalone-production Playwright suites each
passed (**61 passed, 1 skipped**). Frontend typecheck and Webpack production
build passed after application-code changes. Isolated local databases and
alternate loopback ports were used. These checks establish scale gating and
normalization behavior, not universal OCR/provider scale-recognition accuracy.
Public registration and checkout remain closed; this work is private-pilot
preparation only.

## Preserve tax-benefit direction in earnings bridge — 2026-11-15

A synthetic extraction replay exposed that an explicitly labelled income-tax
benefit was added to net profit as though it were an expense when PBT was not
reported. The resulting EBITDA was overstated ($130,000 rather than $110,000
for net profit of $110,000 including a $10,000 benefit, $10,000 depreciation,
and no interest). The bridge now subtracts labelled benefits and adds labelled
expenses. A generic positive tax amount or mixed expense/benefit wording makes
derived EBITDA unavailable; negative signed tax amounts are treated as expenses.

Statement labels were stored in `financial_rows.source_text` but were dropped
by reconciliation and report queries. The selected raw label now travels into
financial review, valuation readiness, and the grouped calculations used for
valuation and credit reports. A source-label endpoint regression confirms
$220,000 debt / $110,000 EBITDA is compiled as 2.00x gross debt / EBITDA.

The owner-facing readiness text now explains that a positive generic tax amount
does not establish the direction of the tax adjustment. The issue label asks
for a reported EBITDA or a complete earnings bridge with tax direction clear
when starting from net profit. The generation error gives the same next step.

Verification: focused financial, reconciliation, valuation, credit-prompt and
wizard suites **278 passed**; full backend suite **965 passed, 1 skipped**;
credit-paper owner browser journey **1 passed**; readiness-copy browser
regression **1 passed**. Full browser suites had passed before this backend-only
correction. Frontend lint, typecheck and production build passed. One
pre-existing Starlette/httpx deprecation warning remains. Explicit tax direction
is handled; generic positive and ambiguous aggregate tax labels continue to
require source review.

## Current verifier revalidation — 2026-11-14

The 2026-09 verifier no longer ran against current defaults: it attempted to
open the public registration route, which is intentionally closed, and its
synthetic valuation omitted the current debt/cash confirmation and specific
activity evidence needed for the private-company beta gate. The harness now
creates a fictional operator only in its isolated verification database, signs
in through the normal login route, and continues to assert that public
registration is closed. Its synthetic valuation uses the latest PDF's
NZ$80,000 cash and NZ$140,000 debt, explicit collision-repair activity mapped
through the reviewed activity rule, and no public web sources. `COOKIE_SECURE`
is false only for the harness's local HTTP TestClient; production cookie
settings are unchanged.

`scripts/verify_pilot.py` passed against the current app in evidence mode with
demo and E2E modes disabled. It extracted two synthetic PDFs, resolved six
statement conflicts, generated a 37-page valuation, blocked regular downloads
before review and release without payment evidence, verified the unreleased
watermark across every preview page, released and retrieved the fictional PDF,
and recorded only an explicitly simulated delivery. No live payment or
external message occurred. Current output is in
`output/verification/20261114-pilot-market-readiness-retest-r7/`. Focused auth,
pilot, operator and private-beta regressions passed (**77 passed**). The
automated release remains a test only; it does not constitute professional
approval or authorize a real client report.

Structured-content, rendered-HTML and PDF audits passed with zero issues. The
cover, financial/ratio page and closing pages were visually inspected with no
clipping or overlap.

## Current pilot verifier rerun — 2026-11-15

After the latest statement-reading and production-build changes, the private
pilot verifier passed again against the current application. It used two newly
generated fictional financial-statement PDFs and an isolated SQLite store at
`/private/tmp/accountiq-pilot-market-20261115-r1/`. The actual upload and
extraction routes retained both years, resolved six statement conflicts, and
generated a 37-page valuation. Normal report downloads stayed blocked before
review; the operator preview watermark was present on all 37 pages; release
without payment evidence was rejected; and the script recorded only a clearly
simulated zero-fee waiver and delivery. The verifier confirms no live payment,
external message, or real-client data was used.

The structured content, browser HTML, and PDF artifact audits all passed with
zero issues. The fixture confirms the isolated local review and release path;
its automated waiver is not professional approval or a real client release.
The operator backup command also passed against this synthetic store and
produced a five-file manifest with a successful SQLite integrity check. This
temporary test copy is not an encrypted or off-device business backup.

## Completion boundary and owner actions

Local pilot preparation is complete. There is no technical blocker to reviewing
the prepared pack. Commercial operation has not begun. No live payment, provider
purchase, outreach, client email, public deployment or professional client report
approval was performed. The PDF demonstrates the normal evidence engine, not
independent current-market research or automatic professional judgment.

William's remaining actions are the four ordered steps in READINESS.md: approve
entity/reviewer/offer/terms; establish the real operator and secure channels;
authorise or conduct outreach and reconcile actual payment; professionally review,
release and deliver each engagement. Tests and synthetic release records do not
complete those actions. Two paid pilots remain a target, with actual measures blank.

The project is authoritative. Copies of these documents and the fictional PDF are
placed in the originating task's outputs/accountiq-pilot/ folder for convenience.

## Currency provenance and report-integrity retest — 2026-11-15

The statement pipeline no longer treats the NZ locale, a bare `$` marker, or
an exchange-rate note as evidence of statement currency. The deterministic
source detector recognizes explicit declarations and currency codes/symbols in
statement headings, and conflicting identified currencies block report
readiness. Provider extraction may return an unknown currency; ingestion
persists the source result and provenance independently of provider guesses.

The migration rechecks saved source pages. Rows lacking explicit evidence are
marked `legacy_unverified`; existing financial amounts are not rewritten. An
owner can review the original page and confirm an unidentified file as NZD.
Conflicting source evidence and an explicitly identified non-NZD currency stay
blocked. Reports disclose when NZD was owner-confirmed, and currency-sensitive
report calculations no longer inherit the historical NZD default silently.

The migration, extraction, reconciliation, owner-review, and wizard regression
suite passed (**171 passed**). Full backend tests passed (**946 passed, 1
skipped**); frontend lint, typecheck and production build passed; full
development and standalone production browser suites each passed (**58 passed,
1 skipped**). The focused production browser cases for confirmation, unknown
currency visibility, and mixed-currency blocking passed (**3 passed**).
`verify_pilot.py` passed against two new fictional PDFs with explicit NZD
source text, six resolved conflicts, and a 37-page valuation. Its output is in
`/private/tmp/accountiq-pilot-currency-20261115-r2/`; all verification used
isolated local stores. Registration and checkout remain closed, and this work
does not authorize hosted launch or professional report release.

## Forecast model period guard — 2026-11-15

The three-year scenario prefills financial inputs only when periods match, but
its editable period fields previously let a user run annual cash-flow
projections with a different opening balance-sheet date. The scenario API now
rejects recognized interim P&L periods, different explicit period-end dates,
and different identified financial years. When the labels do not establish a
full-year P&L or exact date alignment, the result includes a warning to check
the original statements. The model form explains the period requirements.

Five new calculation cases cover cutoff mismatch, fiscal-year mismatch, interim
P&L rejection, unverified period warnings, and aligned dates. The focused
scenario suite passed (**20 passed**); the full backend suite passed (**951
passed, 1 skipped**); frontend lint, typecheck and production build passed.
The scenario browser flow rejects a stale balance-sheet date, then successfully
runs after the user corrects it. Full development and standalone production
browser suites each passed (**58 passed, 1 skipped**), including that scenario
flow and mobile layouts. Browser stores and documents stayed under
`/private/tmp` on alternate loopback ports; the existing local API on 8765 was
untouched. Public registration and checkout remain closed.

## Scenario currency basis guard — 2026-11-15

The cash-flow scenario exposed a free-text currency field beside values
prefilled from the uploaded statements. Editing the code could relabel those
amounts without converting them. The form now takes its displayed currency
from the matched P&L and balance-sheet source rows. Owners cannot change that
label in the scenario; an unidentified source remains unlabelled. Currency
confirmation and conversion stay in the statement-review workflow.

The existing identified-NZD scenario browser case now asserts that the source
currency is displayed without an edit control. A new unidentified-currency case
checks that the model remains unlabelled and does not show NZD formatting.
Both cases passed in development and standalone production (**2 passed in
each**). Frontend lint, typecheck and production build passed. Test data was
isolated under `/private/tmp`; public registration and checkout remain closed.

## Explain currency-basis blocks in historical analysis — 2026-11-15

Historical balance-sheet and cash-flow calculations already withheld measures
when known source currencies differed or one currency was missing. The table
only said “Unavailable,” so owners could not tell whether the problem was a
missing figure or an unsafe currency basis. Metrics now return explicit
`currency_mismatch` or `currency_unidentified` statuses and list the affected
measure and source currencies in the warning panel. The UI renders those states
as “Currency mismatch” or “Currency not identified.” It still does not convert
currencies or calculate across conflicting sources.

The financial-metrics suite passed (**20 passed**), including mixed-currency
debt, cash-flow and unidentified-currency cases. The full backend suite passed
(**952 passed, 1 skipped**). Frontend lint, typecheck and production build
passed. The owner-facing warning case passed in development and standalone
production (**1 passed each**). All browser data was isolated under
`/private/tmp`; public registration and checkout remain closed.

## Refresh Q4 NZ market intelligence for September migration — 2026-11-15

Stats NZ published the September 2026 international-migration release on
12 November, after the prior 8 November snapshot had recorded that release as
upcoming. A new immutable `nz-market-intelligence-2026-q4-2026-11-15` snapshot
now points to the official release and updates year-ended net migration to the
exact provisional mean estimate of 22,611 people (release headline 22,600;
95% model interval ±1,500). The chart-ready rolling series uses the latest
13 monthly year-ended values published by Stats NZ for September 2025 through
September 2026. The earlier snapshot files were not changed.

The narrative continues to use the provisional 30 June population estimate of
5,357,300 while the 30 September national estimate is scheduled for
17 November. September 2026 merchandise trade is still latest (October due
19 November), and June-quarter Business Financial Data remains latest
(September due 8 December). The 2025 ECE census remains the latest
sector-specific structural dataset; Education Counts lists no publication date
for 2026 factsheets as at 15 November. The eight sector-scale entries, their
industry boundaries, and turnover-proxy caveats were retained. The next review
is set for 11 December, after the scheduled October migration and September BFD
releases.

`venv/bin/python -m pytest tests/test_market_intelligence.py tests/test_sector_library.py -q`
passed (**21 passed**); the full backend suite
passed (**952 passed, 1 skipped**, one existing Starlette deprecation warning).
`scripts/generate_sector_research_review.py` regenerated
`output/html/sector-research-library-review.html`. The current index, snapshot
ID, migration value, and eight sector entries were checked. Existing snapshots
were preserved; no commit, push, or deployment was made.

## Verify source-unit normalization in owner financial analysis — 2026-11-15

The integration suite previously tested unit normalization during statement
reconciliation but did not carry a statement reported in thousands through the
owner financial-review endpoint. A new regression seeds a full P&L, balance
sheet and cash-flow set in thousands, then verifies the endpoint returns whole
currency units and calculates current/quick ratios, working capital, cash
conversion, operating-plus-investing flow, and the activity-to-cash balance
tie-out from those normalized values. The prior-year and current-year cash
balances validate the adjacent-period movement.

`venv/bin/python -m pytest tests/test_wizard_endpoints.py -q` passed (**96
passed**); `venv/bin/python -m pytest tests -q` passed (**953 passed, 1
skipped**, one existing Starlette deprecation warning). This verifies unit
normalization after extraction; it does not establish that unseen OCR or
provider extraction always identifies the source unit correctly.

The same financial-review journey passed against the standalone production
build (**1 focused Playwright test passed**), and the new statement-table copy
explaining whole-unit amounts was visible. Frontend lint, typecheck, and the
Webpack production build passed. The first production-test invocation used the
package script's default port and was stopped before the browser run; the
focused retry used dedicated loopback ports and an isolated database. No
listener remained on the test ports afterward.

## Full browser regression after earnings-bridge correction — 15 November 2026

After preserving tax-benefit direction in EBITDA derivation and clarifying the
valuation-readiness message, the full development and standalone production
browser suites were rerun against isolated SQLite databases and files under
`/private/tmp`, using alternate loopback ports. Each completed with **61 passed,
1 skipped**. The skipped case covers checkout, which remains closed. The
standalone run rebuilt the production frontend before starting the tests. Both
servers shut down after completion; no commit, push or deployment was made.

## Label proposed EBITDA interest cover precisely — 15 November 2026

The proposed-facility coverage calculation used EBITDA divided by cash interest
but exposed the result as “ICR.” The Reserve Bank of New Zealand defines
interest cover as EBIT divided by interest payments in its [May 2016 Financial
Stability Report](https://www.rbnz.govt.nz/-/media/project/sites/rbnz/files/publications/financial-stability-reports/2016/fsr-may2016.pdf?sc_lang=en). AccountIQ keeps its
existing screening calculation but now calls it “EBITDA interest cover” across
the intake, generated tables, covenant proposal, risk narrative, report cover
basis and demo pack. The app tells users and reviewers to confirm the lender's
contractual ratio definition and permitted EBITDA adjustments.

The report prompt/viewer/quality/sample-generator tests passed (**237 passed**),
the complete backend suite passed (**966 passed, 1 skipped**), and frontend lint
and typecheck passed. Full development and standalone production browser suites
each passed (**61 passed, 1 skipped**); the production suite rebuilt the app.
The deterministic sample credit HTML and 17-page PDF were regenerated and
audited. The skipped browser case covers the closed checkout. No deployment,
commit or push was made.

## Audit rendered valuation and credit reports in the pilot verifier — 26 November 2026

The private-pilot verifier previously opened the credit-paper HTML route but
did not save or audit that rendered artifact. It now saves the actual credit
HTML, then runs the valuation content/HTML/PDF audits and credit HTML/PDF
audits on the reports generated through the isolated application routes. Each
audit must pass for the verifier to finish successfully.

The fresh run passed at `/private/tmp/accountiq-pilot-followup-20261126-r3`.
It read two fictional PDF statements, tied all 78 expected P&L,
balance-sheet and cash-flow values, verified balance identities and cash-flow
reconciliations, checked the three-year selected-balance scenario, generated a
37-page valuation and 21-page credit paper, and confirmed release gates and
preview watermarking. All five final-artifact audits passed with zero issues.
No client data, provider-backed response, payment, recipient delivery or
deployment was used.

The full backend suite passed (**1003 passed, 1 skipped**); frontend lint and
typecheck passed; and the verifier compiled and passed. The existing
Starlette/httpx test-client deprecation warning remains. An initial rerun caught
that the valuation content audit was placed before the verifier loaded content
from SQLite; the verifier was corrected and the fresh full run then passed.

## Preserve confirmed scale through remapping; separate combined trade captions — 2026-11-15

The synthetic private-pilot verifier exposed a real provenance flaw: confirming
an unidentified statement scale and then applying a source-line mapping could
rerun the rule-based extractor and drop the owner-confirmed scale. Selected
financial-review and report-generation queries also read only the row-level
scale, so older rows with a valid document-level confirmation remained blocked.
Reclassification now carries the confirmed scale into refreshed rows; report
queries use the document confirmation or source-identified scale as a fallback.
The regression covers confirmation, remapping, and reconciliation of both fresh
and legacy rows.

The statement-mapping audit also found that “trade and other receivables” and
“trade and other payables” had been mapped to narrower pure trade AR/AP keys.
The extractor, assisted review categories, balance-sheet reconciliation,
credit paper and valuation schedules now retain those captions separately.
They are visible with their own source dates and excluded from pure AR/AP,
borrowing-base, operating-working-capital and NTOA calculations until a
breakdown is confirmed. Current asset/liability reconciliation still includes
the extracted combined lines.

The focused extraction-review and wizard-endpoint suites passed (**116 passed**)
and the full backend suite passed (**974 passed, 1 skipped**, one existing
Starlette/httpx deprecation warning). `scripts/verify_pilot.py` passed against
the real app routes using fictional accounts, resolving six material overlaps
and producing a 37-page reviewed sample. It verified that downloads stay blocked
before release, payment conditions gate unpaid release, and released PDFs carry
the expected watermark. It made no client contact or external payment. The
reproducible sample credit HTML/PDF generators passed their built-in audits; the
PDF has 17 pages. HTML and PDF were checked for the separate combined-caption
rows and no remaining “ICR” label. The full development and standalone
production browser suites were rerun after this backend-only change and each
passed (**61 passed, 1 skipped**). Frontend lint and TypeScript checks passed;
the production suite rebuilt the app. No deployment, commit or push was made.

## Extend synthetic financial-statement and credit-paper verification — 2026-11-15

The isolated synthetic account pack now includes current assets, current
liabilities, split current and long-term debt, and an annual cash-flow statement
that reconciles operating, investing and financing flows to net cash movement.
The verifier checks the extracted values and the financial-review calculations
for working capital, cash ratio, gross/net debt, leverage and operating cash
conversion. The FY2026 fictional data produced $180,000 current assets less
current liabilities, $140,000 gross debt, $60,000 net debt and a 0.67x gross
debt / EBITDA ratio. Its $155,000 operating cash flow, ($50,000) investing cash
flow, ($90,000) financing cash flow and $15,000 net change reconcile to the
balance-sheet cash movement.

Using the same uploaded synthetic statements, the verifier also generated the
21-page evidence-mode Bank Credit Paper outside pilot mode and audited its
compiled schedules: proposed-facility DSCR 2.95x, EBITDA interest-cover proxy
9.88x, source-period debt and cash metrics, and the historical cash-flow table.
The private-pilot mode remains intentionally valuation-only; this additional
credit run verifies the separate report compiler without changing that offer.
No live provider, customer data, payment or external message was used. The
extended verifier passed, and the full backend suite passed (**974 passed, 1
skipped**, one existing Starlette/httpx deprecation warning). No deployment,
commit or push was made.

## Refresh the customer-facing fictional report examples — 2026-11-15

The marketing site still linked to a 36-page valuation from September and a
15-page credit paper whose cover and ratio table used old demo wording,
including “ICR.” Both current links now serve the reports generated by the
real application routes from the same fictional statements: a 37-page
valuation dated 15 November and a 21-page evidence-mode credit paper. The
previous valuation PDFs remain preserved with date-stamped names; the older
credit example remains in the dated output archive.

The reading guide now shows the current valuation range and cross-check,
explains the credit paper's proposed-facility DSCR and EBITDA-interest-cover
proxy, and gives its source-period balance-sheet and cash-flow figures with the
limitations attached. The marketing copy no longer describes the ranges as a
gap, and its page counts match the actual files. Covers, valuation balance-sheet
schedule, credit coverage, and credit debt-capacity pages were rendered and
visually checked; all pages carry the synthetic label, with no operator
watermark on released samples. The PDF text checks confirm the current credit
labels and reconciled FY2026 cash movement.

The public-sample artifact tests passed (**2 passed**), the production marketing
browser suite passed (**6 passed**), and the production frontend rebuilt
successfully. Frontend lint and typecheck passed. The full backend suite passed
(**976 passed, 1 skipped**, one existing Starlette/httpx deprecation warning).
No real customer information, payment, message, deployment, commit or push was
involved.

## Withhold conflicting duplicate source lines — 2026-11-15

A statement replay exposed a reconciliation case that was not covered by the
cross-file overlap checks: two materially different values for the same
canonical financial line and year inside one uploaded file. The old behavior
kept the highest-confidence extraction and left only a warning. It could mark
the file ready and pass that value into analysis.

The reconciliation response now identifies the document, statement line,
period, source labels, amounts and page references, and omits that ambiguous
line from normalized rows. Financial review stays open; owner intake and report
generation return a review error until the source line is reclassified or a
clearer statement is uploaded. The wizard expands and highlights the relevant
source lines and disables continuation while the conflict remains. Equal
repeated values continue through normal deduplication.

The focused reconciliation and wizard endpoint suite passed (**138 passed**),
and an extraction-review regression confirmed that reclassifying the duplicate
as supporting information clears the conflict (**1 passed**). The full backend
suite passed (**981 passed, 1 skipped**, one existing Starlette/httpx
deprecation warning). Frontend lint and TypeScript checks passed. A focused
owner-flow browser test passed in both development and standalone production
(**1 passed in each**), and the production build completed. The source
statements in the automated browser test are fictional.

## Explain the scenario working-capital starting balance — 2026-11-15

The opening operating-working-capital field now states the prefill formula and
reminds owners to exclude cash and interest-bearing debt. It also calls out
that other current balances may be tax, financing or non-operating items and
need source review before the prefilled amount is used. This changes the input
guidance only; it does not change the scenario calculation or its documented
screening-model limits.

Frontend lint and typecheck passed. The isolated owner browser flow passed
(**1 passed**) and verified the guidance alongside prefilled figures, scenario
calculations, warning states and save/restore behavior.

## Handle negative credit-balance liabilities in the identity check — 2026-11-15

A synthetic balance-sheet replay with assets 120, liabilities -60 and equity
60 exposed a false unbalanced result of 120. The review check now uses the
reported liability magnitude for the identity while preserving the signed
source value. It marks the row as a negative credit-balance presentation and
shows that explanation in the customer financial review. A separate regression
keeps a wrong liability magnitude classified as unbalanced.

The focused financial reconciliation and wizard API suites passed (**141
passed**). The full backend suite passed (**984 passed, 1 skipped**), frontend
lint and typecheck passed, and the full standalone production browser suite
passed (**63 passed, 1 skipped**) after a successful production build. The
production suite included mobile coverage. All statement values in these new
regressions are synthetic.

## Label break-even all-debt cash coverage accurately — 2026-11-15

A synthetic 12-month budget with cash available equal to all listed interest
and principal produced zero surplus, but the compiled recommendation said a
surplus existed. The report now classifies the amount at the same whole-dollar
precision as the coverage table and states that no cash cushion is shown when
the displayed surplus rounds to zero. It replaces any positive recommendation
in that case and requests verification before a positive lending
recommendation.

The adaptive-intake suite passed (**27 passed**), the full backend suite passed
(**985 passed, 1 skipped**), frontend lint and typecheck passed, and the
standalone production credit-intake flow passed (**1 passed**) with the
break-even case. The inputs are synthetic and do not establish borrower
repayment capacity.

## Re-run the private-pilot release path — 2026-11-15

The isolated `scripts/verify_pilot.py` workflow passed against the current
workspace in `/private/tmp/accountiq-pilot-verification-27f613e796ff`, using two
fictional NZD PDF statements and a disposable SQLite database. The real
upload/extraction path produced 23 lines per statement; the verifier resolved
six cross-period conflicts, confirmed the source unit, and checked FY2026
revenue, EBITDA, profit, assets, working capital, debt, cash flow and model
ratios against the fixture. The actual application routes generated a 37-page
valuation and 21-page evidence-mode credit paper. The valuation remained
`awaiting_review`; regular downloads were blocked before release, the operator
preview watermark was present, and release was initially blocked without the
test fee waiver. The synthetic checklist and zero-value waiver then exercised
release/download without a real payment, recipient or client approval.

The same run called the authenticated three-year scenario endpoint with the
FY2026 source-period figures. Opening operating working capital was derived as
$120,000 from reviewed balance-sheet rows, including $20,000 of other current
liabilities, and matched the valuation working-capital basis. Under stated
synthetic assumptions, year-one revenue was $1,512,000, closing cash $171,204,
closing debt $120,000, and cash available / modelled debt service was 3.94x.
The endpoint returned all three
years and its screening-model caveats. It does not generate a complete
projected balance sheet or feed those user-entered projections into the
valuation/credit report compiler. After adding this check to the verifier, the
pilot and scenario test modules passed (**34 passed**), and the scoped diff
check was clean. The full backend suite passed (**985 passed, 1 skipped**),
with the existing Starlette/httpx test-client deprecation warning.

The verifier was then strengthened to compare all 78 expected P&L,
balance-sheet and cash-flow period values with the reviewed extraction; check
the balance-sheet identities, current-component subtotals and cash-flow
reconciliations; and tie historical P&L, balance-sheet and cash-flow table
values in the valuation and credit reports back to the source fixture. This
extended end-to-end run passed in `/private/tmp/accountiq-pilot-verification-27f613e796ff`.
The full backend suite passed after the verifier update (**986 passed, 1
skipped**), with one existing Starlette/httpx test-client deprecation warning.

The focused historical metrics, cash-flow scenario, reconciliation, wizard
and credit-intake suites passed (**210 passed**). The verifier emitted one
existing Starlette/httpx deprecation warning. This proves the deterministic
fictional-account route and gate behavior only: live provider extraction,
external research, human source checking and independent professional review
were not exercised. The editable projection remains a screening model for
cash, operating working capital and debt service; it is not a full projected
balance sheet or full three-statement forecast. No project database, previous
snapshot, payment service, external recipient, deployment, commit or push was
used.

## Match EBITDA source wording to the earnings review — 2026-11-15

Inspection of the generated valuation JSON showed a provenance mismatch: when
the earnings review submitted no adjustments, the Normalised EBITDA row still
said that management-confirmed adjustments were included. The assumption
source trail now says whether adjustments were recorded, explicitly empty, or
not supplied. The synthetic pilot verifier checks the actual generated
valuation content for the explicit-empty case and passed in
`/private/tmp/accountiq-pilot-verification-27f613e796ff`.

Focused source-trail tests passed (**3 passed**); the full backend suite passed
(**986 passed, 1 skipped**). One existing Starlette/httpx test-client
deprecation warning remains. No real client data, external message, payment,
deployment, commit or push was involved.

### Link the owner scenario to selected balance-sheet projections — 15 November 2026

The three-year wizard model now presents an indicative income statement and a
cash-flow statement split into operating, investing and financing activities.
It accepts optional same-date opening total assets, total liabilities, equity
and net fixed assets. It checks the opening accounting identity within the
greater of one currency unit or 0.5% of assets, checks cash/fixed assets/debt
against the source totals, rolls cash, working capital, net fixed assets,
liabilities and equity, and withholds the schedule when balances or projected
fixed assets fail the checks. Owner distributions default to zero and reduce
both financing cash and equity when entered. Other assets and liabilities stay
constant. The scenario remains illustrative and is not a complete set of
prospective financial statements or input to valuation/credit compilation.

The first current-workspace pilot-verifier rerun stopped before report
generation because its assertion expected the previous warning text. The
verifier was updated to supply the source-matched opening balance-sheet totals
and check all three projection years. The rerun passed in
`/private/tmp/accountiq-pilot-market-20261115-r4`: 23 extracted rows per
fictional statement, all 78 expected period values tied, six overlaps
resolved, and valuation/credit reports of 37/21 pages generated through the
application routes. It verified the normal download and unpaid-release gates,
operator-preview watermark, and test-only waiver. For FY2026, year-one assets
of NZD $800,564 tied to liabilities of $260,000 and equity of $540,564; the
balance check was zero. Three projected years balanced. Closing cash was
$171,204 and cash available / modelled debt service was 3.94x.

The focused model suite passed (**24 passed**); the full backend suite passed
(**990 passed, 1 skipped**); frontend lint, typecheck and production build
passed. The full development and standalone production browser suites each
passed (**66 passed, 1 skipped**), including mobile, account switching,
financial review, valuation/credit intake, pilot gates, and the scenario
journey. Three source-ambiguity cases pass in the full suites: duplicate
same-date assets and conflicting cash/receivables aliases remain blank and are
named for review; conflicting latest-period annual revenue/EBITDA pairs are
withheld; and revenue/EBITDA from different files are not combined. The
four-case focused scenario rerun also passed in development and standalone
production (**4 passed in each**). It includes the saved version-1
draft migration, verifying that prior inputs restore while incomplete old
results are withheld for recalculation.
The skipped browser case exercises closed checkout. The one backend warning is the existing
Starlette/httpx test-client deprecation. No provider, real client data, real
payment or external message was used. This remains local synthetic evidence;
no hosted service, independent first-time-user study, professional approval,
lender acceptance or commercial agreement was tested.

## Explain incomplete debt totals in valuation intake — 2026-11-15

A replay of the signed annual accounts showed classified long-term borrowing,
but no source-backed total covering all interest-bearing debt. The valuation
correctly requested a user confirmation, but the message incorrectly said that
no debt line had been identified. The report-readiness panel and valuation
intake now distinguish a missing debt line from a partial debt schedule. When
partial debt is present, the owner is asked to check the latest accounts and
debt schedule, including current and non-current loans, finance leases and
shareholder loans. The $0 option is explicitly limited to a verified nil
balance.

Frontend lint, TypeScript and production build passed. Both focused browser
journeys passed, and the complete development and standalone production suites
each passed (**67 passed, 1 skipped**). The skip remains the closed-checkout
case. All test data was synthetic; no customer records, payment or external
message were used.

## Annual statement period propagation and local enquiry test — 2026-11-27

The real annual-account replay exposed two statement-reader issues: compact
balance-sheet column dates were not retained on a continuation page, and the
following P&L page did not repeat its exact annual period heading. The parser
now recognizes printed compact dates and carries explicit source-period context
only to an adjacent page with the identical ordered reporting columns. Added
regressions cover PDF extraction and annual P&L continuation parsing.

The no-provider credit replay passed with 68 extracted rows, five reviewed
classifications, three balance-sheet tie-outs, and zero HTML audit issues. It
produced a 21-page report. Classified non-current debt remains only a floor,
short-term debt terms are incomplete, and no cash-flow statement is present;
the paper keeps debt headroom and historical cash-conversion conclusions
unavailable. This run produced no valuation from unconfirmed debt information.

The report output now calls its calculated limit a gross screening debt
ceiling before existing obligations, marks it as neither additional borrowing
capacity nor approval, and displays incremental headroom separately. The
updated real-account report passed expected JSON, HTML and PDF checks. The
public fictional credit sample is now 22 pages and uses the same wording.

The full backend suite passed (**1023 passed, 1 skipped**); focused report tests
passed (**288**) and sample artifact tests passed (**4**). Frontend production
build and lint passed. All eight production marketing checks passed, including
the private-pilot sign-in → offer → enquiry path using the local test email.
The link opened no mail app and no email was sent. No customer upload, payment
or deployment occurred.

## Verify the earnings bridge through the model and test the enquiry link — 2026-11-27

The annual same-file PBT bridge browser case now continues beyond prefill: it
runs the three-year cash-flow scenario and checks that the resulting EBITDA
feeds the model output. The targeted scenario passed in development (**1
passed**) and in a fresh standalone production build (**1 passed**). The
configured test enquiry link also passed in development and in that production
build (**1 passed in each**), using the test address from ignored local
configuration. The link was inspected without launching a mail client; no
message was sent. The production build passed. The email value is not stored in
tracked files, and this run did not deploy the app or use client data, a
provider or payment service.

## Withhold EBITDA comparisons across different annual cut-offs — 2026-11-27

Review of the report-input reconciliation found that its alternate EBITDA
calculation grouped lines by normalized fiscal year but did not verify the
underlying source period labels. A PBT and finance-cost bridge ending 31 March
could therefore be offered alongside depreciation ending 30 June under the
same FY key, even though the downstream EBITDA model correctly rejects those
periods as incompatible. The reconciliation now requires the reported EBITDA
and every bridge component, including optional interest income, to identify a
compatible annual period and currency before offering the calculated choice.
The chosen bridge carries the exact source period label into the reconciled
row.

Regression tests first reproduced the invalid selectable bridge, then verified
that the pure reconciliation path and `/wizard/financial-review` endpoint
withhold it. Additional zero-value cases confirm that explicit zero PBT,
interest or reported EBITDA rows are not confused with absent source rows.
The historical model now passes a source-specific warning to the financial
snapshot for a withheld bridge/cross-check, so users see why the period was not
combined. The endpoint warning check passed and a focused browser case confirmed
that financial-model warnings render. ESLint and TypeScript passed; the full
backend suite passed (**1021 passed, 1 skipped**) with the existing
Starlette/httpx deprecation warning. No provider, customer data, external
message, payment or deployment was involved.

## Reconcile reported debt against maturity components — 2026-11-27

The historical credit-paper audit found that an explicitly reported total-debt
figure could differ materially from the current and non-current debt lines
without a reconciliation check. The review now compares all three only when
their source dates and currencies match. A mismatch stays visible as a review
variance in the credit paper; the reported total remains identified as the
source figure. Date or currency mismatches are marked “Not compared” with the
reason shown, and no comparison is invented from incomplete data.

Regression tests cover mismatched and reconciled signed debt, date/currency
withholding, and the compiled credit-paper table. Focused metrics,
reconciliation, and report tests passed (**112 passed**); the full backend
suite passed (**1,043 passed, 1 skipped**) with the existing
Starlette/httpx deprecation warning. Tests use synthetic figures; no provider,
customer data, external message, payment, or deployment was involved.

## Catch a damaged revenue OCR result before drafting — 2026-11-29

Added a synthetic degraded-scan regression that reads revenue as NZ$440 while
cost of sales and gross profit remain NZ$720,000. Same-period and same-currency
gross-profit arithmetic now runs during reconciliation with a 0.5% revenue
tolerance. A failed check keeps the wizard in review and blocks valuation and
credit reports both before queueing and in the worker recheck. The owner sees
source-linked amounts and a direction to upload a clearer or corrected
statement; no amount is automatically changed. If a partial set of lines is
available, the UI discloses that the arithmetic check could not be completed.

Backend regressions cover positive and negative cost signs, rounding, period
and currency withholding, the degraded OCR fixture, readiness, and both report
types. The full suite passed (**1,108 passed, 1 skipped**), frontend typecheck
and lint passed, and the two focused browser checks passed. The local pilot
enquiry destination matched the supplied test address, but no email was opened
or sent. This is a narrow arithmetic guard; other extraction errors and
statements where the three required lines are missing still need human review.
No production build, external message, commit, push or deployment was made.

## Reconcile debt and equity signs across generated valuation outputs — 2026-11-30

The source-to-report replay confirms the midpoint enterprise-to-equity bridge
is consistent in the executive summary, balance-sheet table, DCF table and
rendered PDF: enterprise value NZ$879,589; net debt deducted NZ$60,000; equity
before marketability NZ$819,589; marketability adjustment NZ$79,657; equity
after adjustment NZ$739,932. The net-cash path is covered separately by
valuation, rendering and quality regressions. PDF pages 19 and 29 were visually
reviewed after generation.

The replay matched all **84 expected source-period rows**, reconciled FY2024–
FY2026 cash-flow checks and passed valuation and credit report audits. Backend
pytest passed (**1,164 passed, 1 skipped**); frontend lint, typecheck, build
and all **96 unique production browser cases** passed across isolated
configurations. Evidence:
[`valuation bridge replay r1`](VERIFICATION-RESULTS-2026-11-30-valuation-bridge-replay-r1.json).
No customer information, email, payment, commit, push or deployment was used.
This remains synthetic coverage, not independent professional or user
acceptance.

## Make homepage enquiry language match the contact gate — 2026-11-30

The public homepage used to say “ask about the private pilot” even when the
production contact gate removed every enquiry link. The no-contact state now
explains that enquiry details are not published on the site. The configured
state keeps its scope invitation and statement/credential email warning.

The focused standalone production browser case passed once with contact
unconfigured and once with a reserved `.invalid` destination; both production
builds, TypeScript checks and contact artifact audits passed. Frontend ESLint
passed. A localhost-only run with the supplied test contact rendered working
homepage and proposal links without sending a message. Evidence:
[`pilot contact copy r1`](VERIFICATION-RESULTS-2026-11-30-pilot-contact-copy-r1.json).
No payment, client intake or deployment occurred.

## Verify the full public marketing and mobile paths — 2026-11-30

Ran the standalone production marketing and responsive specs after the
contact-state copy change. The first run exposed a stale assertion tied to the
old copy; after updating the test to recognize both states, the rerun passed
**19 tests with two configuration-gated skips**. Ten responsive checks passed
across the desktop Chromium and mobile projects. The build, TypeScript and
contact artifact audit passed, and frontend lint passed. A separate
configured-contact test used only a reserved `.invalid` address; the local
preview with the user's address remained loopback-only and sent no email.
Evidence:
[`marketing responsive r1`](VERIFICATION-RESULTS-2026-11-30-marketing-responsive-r1.json).

## Make the first action accurate when pilot contact is unpublished — 2026-11-30

The no-contact homepage previously said “Find your report” despite closed
customer registration and report requests. It now directs visitors to explore
report options. Configured visitors still receive the private-pilot enquiry
action. The full production marketing/responsive suite passed (**19 passed, 2
configuration skips**), including ten desktop/mobile responsive checks. The
configured-contact branch passed separately (**1 passed**) using a reserved
`.invalid` destination. Build, TypeScript, contact audit and lint passed.
Evidence:
[`marketing CTA r1`](VERIFICATION-RESULTS-2026-11-30-marketing-cta-r1.json).
