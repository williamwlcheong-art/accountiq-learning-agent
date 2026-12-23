# AccountIQ pilot readiness

The [release decisions](RELEASE-DECISIONS.md) collect the commercial and
information handling decisions still required. Intake and backup tests passed
35 checks with local Unix socket integration enabled. The scanner responses
were simulated. ClamD, ClamScan and FreshClam were unavailable on this host,
so the deployed scanner and signature updates remain unverified.

The running walkthrough passed automated valuation comparison and credit
appendix journeys, including OCR, forecast export and sampled accessibility.
See [walkthrough evidence](VERIFICATION-RESULTS-current-live-walkthrough-r1.json).

A fresh local owner and adviser walkthrough is running at
[http://127.0.0.1:3563/](http://127.0.0.1:3563/). The homepage returned HTTP 200.
The launcher uses a disposable store and local extraction. Use fictional
accounts and the supplied sample statements. Stop the launcher with Ctrl-C
to remove its temporary data. Independent sessions remain outstanding.

The 19 cases skipped in the standard production browser run passed in
separate configurations. Ten used real fictional PDF extraction, six used
local fault, account recovery or operator queue settings, two used a reserved
test enquiry address and one used isolated registration with checkout closed.
No email or payment was sent. The first closed checkout attempt lacked the
registration setting required by its test account; the corrected run passed.

The current isolated production build and contact audit passed. The standard
Chromium suite passed 218 tests with 19 gated skips out of 237 cases. The
statement review journey also passed separately against that build with real
extraction of fictional scanned accounts. The standard suite uses simulated
extraction for placeholder files. Independent acceptance remains outstanding.

The business history review link also passed a browser test with a real local
extraction of the fictional scanned statements. The test uploaded the file,
opened business history and returned to the financial review workflow.
Typecheck and lint passed. This browser check uses a disposable test account.

The current fictional scanned-statement replay passed through extraction,
valuation and credit report delivery. The 43-page valuation and 30-page credit
PDFs passed the verifier, including four scenario tables per report. The
valuation cash flow and credit debt schedules were also checked. See
[replay evidence](VERIFICATION-RESULTS-current-synthetic-report-replay-r1.json).
This uses local evidence mode and fictional assumptions. Independent owner and
adviser acceptance and accuracy on unseen SME statements remain unverified.

Statement recovery now shows the original and reviewed amounts with their
currency and unit. After restoration, the upload link opens the same business.
The focused backend suite passed 39 tests. The recovery browser check passed
in development and production using fictional responses. Typecheck, lint and
the isolated production build and contact audit passed.
The full backend suite passed 1,970 tests with 3 skipped and one existing
Starlette deprecation warning.

Failed statements now have a recovery screen linked from business history.
Owners can restore reviewed amounts before uploading the original statement
again. The screen shows the amounts being replaced.

The development and production browser checks, typecheck, lint and isolated
build passed. The full backend suite passed 1,970 with 3 skipped. The browser
check uses a fictional response and the backend test verifies restoration
against the application database.

Interrupted statement recovery now uses the application database schema.
Reuploading a failed statement with reviewed amounts preserves those amounts
and asks for their restoration before extraction can be retried. The focused
recovery checks passed 15 tests. The full backend suite passed 1,970 with 3
skipped and one existing Starlette deprecation warning.

Report headline figures now identify NZD when the report contains the explicit
NZD disclosure. Reports without that disclosure direct readers to check the
full report for currency. Seven focused backend checks and frontend typecheck
passed. Focused development and standalone production browser checks passed.
The isolated production build and contact audit passed.

## Local statement ingestion browser checks

Eight additional production browser checks passed with real local extraction
enabled for fictional PDFs. They cover conflicting captions, correction recovery,
degraded OCR, scale confirmation and combined working capital captions on a
phone. See [verification evidence](VERIFICATION-RESULTS-real-ingestion-r1.json).

## Report headline figures

The report status page now shows selected figures from the report’s executive
summary, with their published labels and credit interpretations. The full
report remains the source for assumptions and limitations. Held pilot reports
omit the figures and a subsequent hold removes them from the status response.

The fictional statement-to-report replay verified the figures for both report
types. Five focused backend tests passed. The full backend run passed 1,963
with 3 skipped, and the final hold regression passed separately. Typecheck,
lint, standalone build and contact audit passed. The production browser suite
passed 222 with 18 configuration-gated skips. The focused headline view also
passed at phone width. The [local preview](http://127.0.0.1:3698/) uses
fictional data. See [verification evidence](VERIFICATION-RESULTS-report-glance-r1.json).

## Statement-to-report reserve stress replay

The fictional scanned-statement replay now checks the reverse-stress table
in both valuation and credit report content and checks its threshold and
cash amount in the delivered PDFs. With a NZ$150,000 reserve, the first
breach occurred at a 3.70 percentage-point margin reduction and NZ$149,955.84
year-end cash. The HTML and PDF headings were verified for both reports.
The replay uses fictional assumptions and does not establish accuracy on
unseen client statements. See [verification evidence](VERIFICATION-RESULTS-reserve-source-replay-r1.json).

## Workspace next steps

Business cards now highlight the suggested action for saved applications,
ready reports, report status and statement review. The guidance also explains
when files are still being read or need attention.

Typecheck, lint, standalone build and contact audit passed. Five focused
production checks passed. The full production browser run passed 221 with 18
configuration-gated skips. The [local preview](http://127.0.0.1:3595/) uses
fictional data. See [verification evidence](VERIFICATION-RESULTS-workspace-next-step-r1.json).

## Reverse stress in report appendices

Owners and advisers can opt into a cash reserve reverse-stress table when
including a saved scenario in a valuation or credit paper. AccountIQ recalculates
the base-case threshold and labels the timing basis and limitations.

The full backend passed 1,957 with 3 skipped. After test refinements, 12 focused
backend checks passed, including report submission, worker, validation and
HTML/PDF rendering. The focused production browser test, typecheck, lint and
standalone build/contact audit passed. The [local preview](http://127.0.0.1:3594/)
uses fictional data. See [verification evidence](VERIFICATION-RESULTS-reverse-stress-report-r1.json).

## Reverse stress in the scenario workbook

The exported workbook now searches for the first uniform EBITDA-margin
reduction that breaches the cash reserve. It uses the base case and uses
month-end balances when a monthly schedule is present. The result includes
the lowest cash and breach location. Invalid timing is withheld.

LibreOffice recalculation matched the application in annual, monthly and
gross-financing cases, including 12 seeded variations. The focused tests
passed 32 and the full backend passed 1,948 with 3 skipped. The
[local preview](http://127.0.0.1:3593/) uses fictional data. See
[verification evidence](VERIFICATION-RESULTS-reverse-stress-workbook-r1.json).

## Cash reserve workbook summary

The exported scenario workbook now shows the first year-end and month-end
reserve breaches and the largest gaps. Monthly results require a valid timing
schedule. Gaps are not summed across years.

LibreOffice recalculation matched the application for base and downside cases.
The focused workbook and reserve tests passed 29, and the full backend passed
1,945 with 3 skipped. The [local preview](http://127.0.0.1:3592/) uses fictional
data. See [verification evidence](VERIFICATION-RESULTS-reserve-workbook-summary-r1.json).

## Deployment environment and pilot access checks

Unrecognised deployment environment names now block startup before database
initialisation. Pilot mode and registration checks trim whitespace consistently
with production validation, so a padded true value still closes self-service.
Production checks continue to require an explicit production environment.

Focused configuration, pilot and authentication tests passed 95. The full
backend suite passed 1,944 with 3 skipped. The
[local preview](http://127.0.0.1:3591/) remains a fictional-data sandbox.
See [verification evidence](VERIFICATION-RESULTS-deployment-guard-r1.json).

## Statement retry integrity

Administrator retries now claim failed or pending extractions under a database
write lock. Completed, processing and source-reviewed statements retain their
rows when a retry is rejected. New administrator uploads are marked processing
before background extraction begins. The no-key PDF name lookup also skips
provider imports.

The [local preview](http://127.0.0.1:3589/) uses disposable fictional data.
The full backend suite passed 1,933 with 3 skipped. Focused upload, isolation
and source-review checks passed 50 with 1 skipped. The production browser suite
was last run before these backend-only changes. See
[verification evidence](VERIFICATION-RESULTS-retry-integrity-r1.json).

## Comparing credit papers

Report history now lets users compare two released credit papers for the same
business. Published screening figures, facility terms and their explanations
appear side by side. The comparison does not calculate changes or treat gross
screening limits as additional borrowing capacity. Valuation and credit
reports cannot be mixed in a comparison.

The [updated local preview](http://127.0.0.1:3588/) uses disposable storage and
fictional data. The production browser suite passed 220 tests with 18
configuration-gated skips, including comparison of generated credit papers
and valuations.
The full backend suite passed 1,926 with 3 skipped. The production build and
contact audit passed, as did frontend typecheck and lint.
See [verification evidence](VERIFICATION-RESULTS-credit-compare-r1.json).

## Currency checks for saved valuation adjustments

Saved adjustments in currencies other than NZD cannot be copied directly into
the NZD valuation draft. The review explains how to enter a verified NZD
conversion manually, including its exchange-rate source and date.

The [updated local preview](http://127.0.0.1:3587/) uses fictional data and
disposable storage. The focused browser check passed in development and
against the new standalone production build. Typecheck, lint, build and the
contact audit passed. The full browser suite was not rerun for this change.
See [verification evidence](VERIFICATION-RESULTS-profile-currency-r1.json).

## Reviewing saved business context in reports

Owners and advisers can explicitly select saved business-profile fields for
valuation and credit drafts. The copied context remains editable and carries
the profile version. Both report types identify it as account-user supplied
and requiring independent verification. It does not change financial models.

The [local preview](http://127.0.0.1:3586/) uses a disposable database and is
for fictional data only. The supplied test enquiry address was verified on the
local pilot page. Public contact approval remains off and no email was sent.
The full backend suite passed 1,924 with 3 skipped. The production browser
run passed 213 with 18 gated skips and 5 failures. All five failed cases passed
on an isolated retry. The initial failure cause was not established.
The synthetic source-to-report replay, frontend typecheck, lint, production
build and contact audit passed. See
[verification evidence](VERIFICATION-RESULTS-reviewed-profile-r1.json).

## Create businesses before statements arrive

Owners and advisers can add a business from the workspace, complete its
profile and upload statements later. Businesses without statements remain
visible in both workspace views. Profile creation and uploads share an
account-scoped, transaction-protected name check. When a matching name exists,
the creation form offers to open that profile.

The [local preview](http://127.0.0.1:3582/) uses
`.next-release-create-business-r1` and backend port `18802`. It is for
fictional data only. The full backend suite passed 1,920 with 3 skipped.
The production browser suite passed 216 with 18 configuration-gated skips.
Desktop and phone accessibility checks passed for creation and profile forms.
See [verification evidence](VERIFICATION-RESULTS-create-business-r1.json).

## Reviewing saved adjustments in valuation

The valuation earnings review can load saved business-profile notes on request.
Each note shows its period, currency, amount and rationale. The user checks
the note against the selected accounts before adding it to the draft. The
period and currency travel with the rationale. Notes with unsupported amounts
or text lengths require manual entry. No notes are imported automatically.

The [updated local preview](http://127.0.0.1:3575/) uses
`.next-release-profile-review-r1` and backend port `18797`. The production
browser suite passed 214 with 18 configuration-gated skips. A focused browser
test checked explicit review and the submitted valuation inputs. A fictional
PDF and scanned-FX replay passed valuation and credit artifact audits, with
84 expected source-period rows. The separately sourced FX reconciliation
remained withheld as expected. See
[verification evidence](VERIFICATION-RESULTS-profile-review-r1.json).

## Saved business profiles

The workspace now links to an owner-scoped profile for business context,
products and services, market position and management. Proposed EBITDA
adjustment notes retain their signed amount, currency, period and rationale.
These notes require separate confirmation before use in a report. Concurrent
edits are protected by a version check and can be resolved by reloading.

The [local preview](http://127.0.0.1:3572/) uses
`.next-release-business-profile-r1` and backend port `18794`. It accepts
fictional data only and uses temporary storage. The supplied test enquiry
contact remains local and no email was sent.

The full backend suite passed 1,917 with 3 skipped. The production browser
suite passed 213 with 18 configuration-gated skips. Typecheck, lint, build and
the contact audit passed. See [verification evidence](VERIFICATION-RESULTS-business-profile-r1.json).
Independent owner and adviser acceptance and the private-pilot release gates
remain outstanding.

## Base and downside cash comparison

The forecast now explains the difference in closing cash through opening cash
and operating, investing and financing movements. The same comparison appears
in both report appendices and the editable Excel case comparison. The schedules
withhold comparisons when the cash roll-forwards cannot be reconciled.

The [local preview](http://127.0.0.1:3569/) uses
`.next-release-cash-difference-r1` with backend port `18791`. The full backend
suite passed 1,914 with 3 skipped. The production browser suite passed 211
with 18 gated skips. Both fictional report journeys and workbook recalculation
checks passed. See [verification evidence](VERIFICATION-RESULTS-cash-difference-r1.json).

## Facilitator protocol coverage

The local review tool now reports missing owner and adviser task records,
public-page device coverage and safety follow-up codes. The exported summary
includes the audit without free-text notes. Critical issues still require a
fresh retest and a separate release decision.

The [local review preview](http://127.0.0.1:3568/usability-review) uses
`.next-release-protocol-r1` with backend port `18790`. Four focused checks
passed, including the local accessibility and export checks. The production
browser suite passed 209 with 18 configuration-gated skips.
See [verification evidence](VERIFICATION-RESULTS-protocol-coverage-r1.json).

## Reported income movements

The historical movement schedule now includes source-reported revenue and
EBITDA when annual periods, currency and source lines can be checked. The
report compiler preserves reported EBITDA separately from calculated earnings
bridges. A year-only comparative requires both columns from the same document
and carries a cutoff warning. Conflicting lines and interim periods are withheld.

The [local preview](http://127.0.0.1:3567/) uses fictional data and the updated
compiler. To restart, use the local walkthrough command with
`.next-release-income-r1`, frontend port `3567` and backend port `18789`.
Both fictional report journeys passed browser accessibility checks, and the
47-page valuation and 33-page credit PDFs were checked at the movement tables.
See [verification evidence](VERIFICATION-RESULTS-income-movements-r1.json).

## Historical movements in report compilation

Valuation and credit papers now include the checked historical movement
schedule when comparable figures are available. Both formats retain the source
periods and any year-only cutoff warning. The fictional source-to-report replay
passed HTML and PDF audits for both papers. The full backend suite passed 1,906
with 3 skipped. Final formatting passed 70 focused checks and a fresh replay.

The [local preview](http://127.0.0.1:3566/) uses the updated compiler. To restart,
use the sandbox command in the walkthrough section with `.next-release-movements-r2`,
frontend port `3566` and backend port `18788`. See the
[verification evidence](VERIFICATION-RESULTS-2026-12-21-movement-report-r1.json).

## Historical movement review

The financial review compares checked historical balances and cash flows.
Year-only comparative columns are shown only for the same source document,
with a warning to confirm the prior cutoff and restatements. Cash-flow source
labels must establish annual duration. Percentages are withheld for non-positive
prior amounts and negative current amounts. Currency mismatches and mixed
source periods are withheld.
The backend suite passed 1,902 with 3 skipped. The final focused metrics and
movement suite passed 67, including the additional mixed-period regression.
Two standalone browser checks and both fictional report walkthroughs passed.

The updated [local walkthrough](http://127.0.0.1:3565/) uses fictional data.
See [verification evidence](VERIFICATION-RESULTS-2026-12-21-annual-movements-r2.json).
To restart after stopping, use the sandbox command in the local walkthrough
section with `.next-release-movements-r2`, frontend port `3565` and backend
port `18786`.

## Current source to report replay

The fictional scanned statement replay passed the 54 source period checks,
valuation bridge checks and HTML and PDF checks for both report types.
The generated valuation and credit PDFs contained 38 and 25 pages.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-21-current-source-replay-r1.json`.

The operator can verify a downloaded handoff ZIP with
`scripts/verify_pilot_handoff.py`. The focused test passed for a released bundle
and rejected a modified PDF and an unexpected report ID. The full backend
passed 1,849 with 3 skipped. Checksums establish consistency with the manifest.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-21-handoff-verifier-r1.json`.

## Reviewed handoff checksums

The released handoff ZIP includes a file list with SHA-256 checksums for the
report and summary. The focused release and handoff test passed. The ZIP
requires the agreed secure delivery channel because it is unencrypted.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-21-handoff-checksums-r1.json`.

## Workspace authentication recovery

Protected pages now offer a retry when the authentication service is
unavailable. A local fault proxy verified retry with the existing session and
report page recovery. Typecheck and lint passed.
Both checks also passed against the optimized production build and its contact
audit. The full production browser suite passed 192 tests with 13 gated skips.
The two fault proxy checks passed separately.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-21-auth-recovery-r1.json`.

## Production checks for sample and report recovery

The optimized build and contact audit passed. Twelve focused production browser
checks passed, including the fictional reserve demonstration and a simulated
report status outage.
The complete backend suite passed 1,849 with 3 skipped and one existing
Starlette deprecation warning. The production browser suite passed 192 with
12 configuration gated skips. The report outage check passed separately
with the fault proxy enabled.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-21-market-review-production-r1.json`.

## Public fictional reserve stress demonstration

The sample guide lets visitors test a fixed reserve against the applied
fictional assumptions. All 27 combinations were checked against the model.
Thirteen public sample tests, a focused browser check, typecheck and lint
passed. Full suites were not rerun.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-21-public-reserve-stress-r1.json`.

## Saved report page recovery

Opening a saved report during a temporary status outage now displays the
retryable status card. A local fault proxy browser check passed for outage
and missing report responses. Typecheck and lint passed.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-21-report-page-recovery-r1.json`.

## Reserve timing in report appendices

Valuation and credit scenario appendices now identify the first year-end below
the reserve, including when monthly timing is unavailable. The focused scenario
and credit tests passed 145 checks.
The focused HTML and PDF rendering check passed for both report types.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-21-report-reserve-year-r1.json`.

## First reserve breach timing

Reverse stress results now show the first period below reserve alongside the
lowest cash balance. Ten focused backend tests, one development browser
journey and TypeScript passed. Full suite results below precede this change.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-21-first-breach-r1.json`.

## Cash reserve reverse stress test — 21 December 2026

The scenario workspace can find the margin reduction that first breaches
the entered reserve on a 0.01 percentage point grid. It uses saved month-end
timing when available and year-end balances otherwise. The exploration leaves
the saved scenario and report unchanged.

The full backend passed 1,846 tests with 3 skipped. The production browser
suite passed 191 with 11 gated skips. Focused checks, typecheck, lint and the
production build contact audit passed.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-21-reverse-stress-r1.json`.

## Checkpoint assumptions and export — 21 December 2026

Checkpoint comparisons now show annual assumptions and offer a CSV download
of base-case inputs and results. The download contains financial information
and is initiated by the user. The focused development checks passed, and the
standalone production browser suite passed 191 tests with 11 configuration-
gated skips. Typecheck, lint and the production build contact audit passed.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-21-checkpoint-drivers-r1.json`.

## Named scenario checkpoints — 21 December 2026

Owners and advisers can save up to three calculated cases, compare annual
revenue, cash, debt and balance-sheet status, and restore a case after
confirmation. Checkpoints are bound to the statement basis. Changed sources
disable restoration. Restoring clears report inclusion, and comparison
recalculates the saved inputs on the server.

The full backend passed 1,836 tests with 3 skipped. Standalone production
browser testing passed 189 with 11 configuration-gated skips. The checkpoint
journey passed in development and production, including accessibility and
phone-width checks. Typecheck, lint and the build contact audit passed.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-21-scenario-checkpoints-r1.json`.

## Opening balance-sheet source scope — 21 December 2026

Scenario prefill now withholds opening balances assembled from different
files, even when dates and currencies match. The workspace explains how to
select a complete balance sheet or enter verified balances. P&L inputs remain
available for review. The development regression and full standalone
production browser suite passed with 188 passed and 11 gated skips.
Scenario, workbook and credit coverage tests passed 156. Typecheck, lint and
the production build contact audit passed.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-21-opening-scope-r1.json`.

## Valuation industry preview — 21 December 2026

The industry-fit check now shows the source beta, region, workbook cell and
firm count, with the undiversified-investor assumption. Changes to the
inputs clear the preview. The final report still checks available evidence.
The public AFT statement replay produced a 40-page valuation and reconciled
the discount rates and enterprise-to-equity bridge. The replay used an
illustrative inventory-only working-capital proxy, with other operating
balances omitted pending review.

The full backend passed 1,829 tests with 3 skipped. Focused tests, development
and production browser checks, typecheck, lint and the build contact audit
passed. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-21-beta-preview-r1.json`.

## Cash-conversion source checks — 21 December 2026

Cash conversion is withheld when the selected profit and operating cash flow
come from different files. The workspace asks reviewers to confirm the
reporting entity and scope. The fictional report replay verifies the warning
in the credit paper. The full backend passed 1,829 tests with 3 skipped.
Focused development and production browser checks, typecheck, lint and the
production build contact audit passed.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-21-cash-source-r1.json`.

## Client summary readability — 21 December 2026

Client summaries fit one page at a minimum 8.5-point body size. Overlong
entries require correction before saving or release. The full backend passed
1,825 tests with 3 skipped. Focused browser and build checks passed.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-21-summary-layout-r1.json`.

## Statement batch recovery — 21 December 2026

A failed statement can now be excluded or replaced while retaining the
business and completed statements. Three focused browser cases passed in
development and standalone production. Typecheck, lint and the build contact
audit passed. The extraction failures were simulated.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-21-batch-recovery-r1.json`.

## First cash reserve breach — 21 December 2026

The scenario, workbook and report now identify the first month-end below the
entered reserve. A replay caught and corrected an assumptions-table collision.
The full backend passed 1,824 tests with 3 skipped, and the fictional report
replay and focused browser checks passed.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-21-reserve-first-month-r1.json`.

## Scenario earnings review — 21 December 2026

Scenario PBT prefill now withholds EBITDA when separately reported fair-value
or financing items require classification. Seven focused browser cases passed
in development and standalone production, including ordinary PBT and EBIT
bridges. Typecheck, lint and the build contact audit passed.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-21-scenario-pbt-cautions-r1.json`.

## Statement numeric range — 21 December 2026

Out-of-range and nonfinite statement amounts now require source review before
report preparation. The fictional replay verified 84 source-period rows and
passed valuation and credit artifact audits. The full backend suite passed
1,821 tests with 3 skipped. The supplied enquiry address remains local only.
Independent acceptance and secure intake and delivery approval remain open.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-21-source-numeric-range-r1.json`.

## Cash reserve report replay — 21 December 2026

The fictional upload-to-report replay verified 84 source-period rows and
included the cash reserve target and headroom in valuation and credit reports.
Both HTML and PDF audits passed. The reserve tables were visually checked and
changed reserve figures are rejected by report validation. The full backend
suite passed 1,815 tests with 3 skipped. Independent acceptance and secure
delivery approval remain open.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-21-reserve-report-replay-r1.json`.

## Local review recovery — 18 December 2026

The local review tools warn before leaving unexported work. Self-guided
collections can be restored from downloads containing anonymous records,
with summaries recalculated from validated responses. Development and
standalone sandbox checks each passed three tests. Typecheck, lint and the
build passed after preserving a malformed ignored Next.js development
validator outside the build tree.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-review-collection-recovery-r1.json`.

## Review answer navigation — 18 December 2026

Information gaps now link directly to the relevant answer. Owners can edit
and return to the refreshed review. Two focused development checks passed.
The standalone production suite passed 159 with 11 gated skips after updating
an outdated workbook request assertion. Typecheck, lint and build passed.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-review-answer-navigation-r1.json`.

## Required evidence guidance — 18 December 2026

When a valuation needs supported replacement spending, the review returns the
owner to the missing amount or reference and explains how to change an unknown
answer. Focused development and production browser checks passed with a
simulated blocking response. Backend checks passed separately, including the
full suite of 1,741 passed and 3 skipped. Typecheck, lint and build passed.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-required-evidence-guidance-r1.json`.

## Valuation revenue basis — 18 December 2026

Valuation readiness and the DCF now use the same revenue resolver. Conflicting
amounts, documents and reporting cutoffs withhold the affected period.
Historical growth uses distinct, resolved fiscal years. Focused valuation
tests passed 259, the fictional valuation and credit report replay passed,
and the full backend passed 1,741 with 3 skipped.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-valuation-revenue-basis-r1.json`.

## Earnings provenance — 18 December 2026

Equal amounts on duplicate earnings captions now retain source-file and
currency checks. Conflicting sources withhold the affected bridge, and the
credit trend table also flags conflicting reported EBITDA. Regression cases
cover input order and compatible duplicates. Focused tests passed 269 and the
full backend passed 1,735 with 3 skipped and one deprecation warning.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-earnings-provenance-r1.json`.

## Public monthly workbook export — 18 December 2026

The fictional Excel download now includes the selected monthly timing preset
for all three years. Changing the case on Inputs updates the monthly schedule.
LibreOffice recalculation matched the server for both presets and cases.
The focused development and production browser checks, typecheck, lint and
standalone build/contact audit passed. The full backend suite passed 1,728
tests with 3 skipped.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-public-monthly-workbook-r1.json`.

## Public timing calculation parity — 18 December 2026

The reusable parity check compared the public preview's actual timing presets
with the server across all 27 fictional assumption combinations, both cases
and three forecast years. All 324 cases and 3,888 monthly rows matched.
The focused development and standalone browser checks, build/contact audit,
typecheck and lint passed.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-cash-timing-parity-r1.json`.

## Public fictional cash timing — 18 December 2026

The sample guide now lets visitors compare even cash allocation with early
investment and later operating cash. It shows monthly movements, the lowest
month-end cash and any shortfall while preserving the annual forecast. The
downloaded public workbook contains annual scenarios only.

The full backend suite passed 1,725 with 3 skipped. The standalone browser
suite passed 158 with 11 configuration-gated skips. The final standalone timing
check, build/contact audit, typecheck and lint passed.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-public-cash-timing-r1.json`.

## Save before wizard navigation — 18 December 2026

Workspace and report links now wait for the latest draft save before leaving.
If the save fails, users can stay and retry or explicitly leave. Focused
development and standalone browser runs each passed three checks, including
a delayed save and a failed save. Typecheck, lint and the standalone build
and contact audit passed.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-draft-navigation-r1.json`.

## Standalone market workflow audit — 18 December 2026

The current standalone build and contact audit passed. The full browser run
passed 156 tests with 11 configuration-gated skips. Separate runs passed the
real ingestion, password recovery, operator queue, pilot access, enquiry and
closed-checkout paths. The enquiry used a reserved test address and no email
was sent.

A fictional statement-to-report replay verified 84 source-period rows,
transcription correction, scanned FX reconciliation and the balance-sheet
and cash-flow scenarios. The 43-page valuation and 31-page credit PDFs and
their HTML audits passed. No live payment occurred.
Visual review of the selected balance-sheet pages in both PDFs found no
clipping or overlap.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-market-audit-r1.json`.

## Review links for conflicting figures — 18 December 2026

Withheld historical measures now offer links to the source lines when the
analysis is current. Extracted amounts retain their fractional precision and
show the currency code. The focused browser regression, typecheck and lint
passed. The browser check uses a simulated review response.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-conflict-source-links-r1.json`.

## Historical duplicate source lines — 18 December 2026

Historical balance-sheet and cash-flow indicators now withhold affected
measures and dependent ratios when duplicate source values disagree. Checks
cover normalized period labels and cash-flow depreciation addbacks. The
focused metrics suite passed 45 tests and the full backend suite passed 1,725
with 3 skipped and one Starlette/httpx deprecation warning.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-historical-duplicates-r1.json`.

## Conflicting duplicate earnings lines — 18 December 2026

The shared EBITDA calculation now withholds conflicting duplicate source
lines regardless of input order. An unambiguous reported EBITDA remains
available when only its supporting bridge conflicts. Focused checks passed
186 tests. The full backend suite passed 1,721 with 3 skipped and one
Starlette/httpx deprecation warning.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-duplicate-earnings-r1.json`.

## Credit annual-period matching — 18 December 2026

Credit readiness now requires at least one annual period with both revenue
and earnings. The wizard explains how to select matching source figures.
The focused backend suite passed 14 tests, the browser guidance check passed,
and typecheck and lint passed. The full backend suite passed 1,717 with 3
skipped and one Starlette/httpx deprecation warning.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-credit-period-readiness-r1.json`.

## Monthly cash preview rounding — 18 December 2026

The monthly preview now rounds signed half-cent amounts using the server's
decimal half-up rule. A regression checks positive and negative flows in both
implementations. Focused checks passed 17 backend and 6 browser tests.
Typecheck and lint passed. The full backend suite passed 1,716 with 3 skipped
and one Starlette/httpx deprecation warning.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-monthly-rounding-r1.json`.

## Bounded source downloads and local enquiry — 18 December 2026

Public-source downloads now limit transferred and decompressed bytes. Focused
tests passed (17), and the full backend suite passed 1,715 with 3 skipped.
Two local enquiry browser checks passed with the supplied test contact. The
draft was inspected without sending email. Public contact approval remains off.

The AFT homepage was reachable, but its About page returned HTTP 503. A
homepage-only replay failed the website-background acceptance check because
it retained insufficient supported facts. The earlier successful replay remains
documented below.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-bounded-source-fetch-r1.json`.

## Preserve public evidence on timeout — 18 December 2026

Public-source research now retains completed website and document evidence if
another requested page exceeds the overall time limit. The brief discloses
that remaining pages were not reviewed. Regression tests cover a stalled
child page and a stalled separately requested source.

A fresh public AFT FY2025 upload-to-valuation replay passed the source,
discount-rate, enterprise/equity bridge, HTML and PDF checks. The 40-page PDF's
beta and valuation-bridge pages were visually reviewed. The official
Damodaran workbook content comparison matched 96 industries and 4,278 regional
members. Downloaded workbook hashes differ from the pinned hashes, so the
comparison does not establish byte identity. The membership workbook has no
embedded date. The pinned dataset remains unchanged.

Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-public-evidence-r1.json`.
The replay uses illustrative valuation assumptions and does not establish
independent SME acceptance or a professional valuation opinion.

## Workbook working-capital reconciliation — 18 December 2026

A recalculated Excel export could show an available balance sheet when
forecast gross operating assets less liabilities differed slightly from the
net working capital used in cash flow. The workbook now checks the gross/net
difference at the same arithmetic tolerance as the application and withholds
selected balances when the assumptions disagree.

The focused workbook suite passed 11 tests, including LibreOffice
recalculation. A separate 160-case base/downside comparison matched the
application across the sampled scenarios. The full backend suite passed
1,708 tests with 3 skipped and one existing Starlette/httpx warning.
The updated disposable walkthrough is at http://127.0.0.1:3562/.
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-workbook-parity-r1.json`.

## Yearly depreciation schedules — 18 December 2026

Owners can enter depreciation and amortisation as a percentage of revenue for
each forecast year. The schedule flows through income, cash tax, selected
balance-sheet balances, downside scenarios, report appendices and the editable
workbook. The recurring assumption remains available.

The full backend suite passed 1,707 tests with 3 skipped and one existing
Starlette/httpx warning. Focused development and optimized browser journeys,
typecheck, lint and the optimized build/contact audit passed. The first full
run exposed an incorrect test expectation for a guarded workbook formula,
which was corrected before the successful rerun.

An updated disposable preview is available at http://127.0.0.1:3561/.
It uses a separate temporary store. Independent acceptance and hosted release
approvals remain open.
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-yearly-depreciation-r1.json`.

## Registration shortcut — 18 December 2026

The local walkthrough now opens the account-creation form directly from either
homepage action. The shortcut respects the server's registration and operator-only
settings. Two focused browser checks passed in each of the development,
closed-pilot and optimized sandbox configurations. Typecheck, lint and the
optimized build/contact audit passed. No email was sent.
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-sandbox-registration-r1.json`.

## Current local owner and adviser walkthrough — 18 December 2026

A disposable preview is running at http://127.0.0.1:3560/ for fictional
statements and local enquiry-draft testing. The homepage, guide, review page
and backend health returned HTTP 200. The browser displayed the local sandbox
banner and unsent enquiry link. No email was sent.

Use `scripts/start-owner-adviser-walkthrough.sh` to start another session
with available ports. Ctrl-C stops the sandbox and removes its temporary
store. The running preview uses the same sandbox launcher directly.
Independent acceptance and hosted release approvals remain open.
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-local-walkthrough-r1.json`.


## Correct fractional credit terms — 18 December 2026

Credit schedules now prorate interest for partial years. First-year service
reflects a short facility's actual term, while coverage is labelled annualised.
The term display preserves fractions and intake rejects invalid numeric inputs.
Interest-only balloons remain separate from the coverage proxy.

The report tests and focused intake tests passed. The full backend passed
1,696 tests with 3 skipped and one existing Starlette/httpx warning. Targeted
development and production credit journeys, typecheck, lint and the optimized
build/contact audit passed.
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-fractional-credit-terms-r1.json`.


## Restore monthly allocation drafts — 18 December 2026

Incomplete monthly allocation edits now autosave with the authenticated
workspace draft and restore after reload. Applying allocations to the model
still requires a valid schedule and an explicit save. Downloads and report
attachment changes remain disabled while edits differ from the applied
schedule. Backend validation limits the draft shape and text length.

The full backend suite passed 1,689 tests with 3 skipped and one existing
Starlette/httpx warning. Six targeted browser checks passed in development
and standalone production. Typecheck, lint and the optimized build/contact
audit passed.
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-monthly-draft-persistence-r1.json`.


## Recover monthly allocation edits — 18 December 2026

Monthly cash allocation edits now survive annual recalculation on the page.
A visible warning and save/discard controls explain their effect on downloads
and report attachments. The workspace now retains unapplied edits as draft answers, as recorded above. Previously
attached appendices retain the saved allocation until the scenario is saved
and attached again.
Targeted development and production browser checks, typecheck, lint and the
optimized build/contact audit passed.
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-monthly-edit-recovery-r1.json`.


## Preserve leap-year fiscal month-end — 18 December 2026

The scenario now preserves calendar month-end when the annual source closes
at month-end, including February in leap years. Other cutoffs retain their
day where possible. The scenario, workbook and report tables passed targeted
checks. The full backend suite passed 1,684 tests with 3 skipped and one
existing Starlette/httpx warning.
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-fiscal-leap-year-r1.json`.


## Full browser journeys — 18 December 2026

Development and standalone production each passed 152 browser tests with
11 configuration-gated skips. All 11 gated cases passed separately against
the same production build, covering ingestion, recovery, queue setup, pilot
access, closed checkout and enquiry navigation. Typecheck, lint and the
optimized build/contact audit passed. Tests used isolated services and
simulated email. Independent acceptance and hosted operations remain open.
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-full-browser-journeys-r2.json`.


## Correct single-year statement page boundaries — 18 December 2026

A full fictional OCR-to-report replay found that a page with a new annual
heading inherited the preceding page's comparative year. The extractor now
retains the explicitly different year. The replay also needed the current
reviewed-client-summary release payload, which is now exercised.

Two fresh replays passed through valuation and credit HTML/PDF output,
including an image-only FX schedule, year-specific assumptions and a
financed valuation with documented working capital. The 44-page valuation
and 31-page credit outputs passed their automated audits. The focused
extractor/OCR/reconciliation suite passed 148 tests and the full backend
passed 1,681 with 3 skipped and one existing deprecation warning.
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-scanned-page-year-r1.json`.

## Verify intake scanner preflight — 18 December 2026

An operator command now checks the local ClamD version, clean stream and
standard EICAR detection. The result records the check time and version.
It leaves signature freshness, limits, socket access and intake approval
for separate verification.

The focused protocol tests passed with a simulated scanner, including
31 checks with the opt-in Unix socket tests enabled. The full backend suite
passed 1,680 with 3 skipped and one existing Starlette/httpx warning.
The first full run encountered sandbox socket permission failures in the
new tests. The tests now use a simulated connection by default.
No actual ClamAV daemon was available for verification. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-18-intake-scanner-preflight-r1.json`.

## Review uncertain cash-flow exchange effects — 18 December 2026

The cash-flow review withholds the balance-sheet cash bridge when the
activity totals cannot establish whether reported net movement includes
exchange-rate effects. Ambiguous totals require source review before report
preparation. Existing checks for clearly reported before- and after-exchange
movements remain in place.

The focused reconciliation, metrics, parser and wizard checks passed 329
tests. The full backend suite passed 1,675 with 2 skipped and one existing
Starlette/httpx deprecation warning. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-18-cash-fx-basis-r1.json`.

## Page the adviser workspace on the server — 18 December 2026

The workspace now requests 12 businesses at a time. Search, activity filters
and sorting operate over the account portfolio on the server. Duplicate-name
references and processing status include businesses outside the visible page.
The existing unpaged API remains available to older callers. Offset pages may
shift as activity changes.

Six focused workspace API checks passed. The full backend suite passed 1,672
with 2 skipped and one existing Starlette/httpx warning. All 16 account browser
cases passed on the final optimized build, and three targeted development
cases passed after the final loading-state refinement. Typecheck, lint and the
build contact audit passed. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-18-paged-workspace-r1.json`.

## Label monthly cash timing by fiscal month — 18 December 2026

The scenario screen, report appendix and Excel workbook now identify the
calendar month and year for each timing bucket when the annual source has a
confirmed calendar month-end cutoff. Unknown and mid-month cutoffs retain
numbered buckets. The labels do not establish actual payment dates.

Focused backend checks passed 132 tests. The full backend suite passed 1,671
with 2 skipped and one existing Starlette/httpx deprecation warning.
The focused development and production browser journeys, typecheck, lint
and optimized build/contact audit passed. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-18-fiscal-month-r1.json`.

## Workspace portfolio navigation — 18 December 2026

The workspace displays businesses in groups of 12. Show more moves keyboard
focus to the first newly displayed business. Search and filters cover the
complete loaded portfolio and reset the displayed count. The API still
returns the full account list.

Three focused browser cases passed in development and on the optimized
production build. Typecheck, lint and the build contact audit passed.
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-18-workspace-more-r1.json`.
Independent owner/adviser acceptance and hosted pilot readiness remain open.

## Recheck non-current assets and cash-flow roll-forward — 16 December 2026

An upload-to-credit-paper replay on Comvita Limited's published FY2026 annual
report found that the statement reader omitted the non-current captions
"Intangible assets and goodwill" and "Biological assets" even though total
assets equalled liabilities plus equity. Those captions now have separate
balance-sheet categories, appear in the generated paper, and participate in a
non-current-asset component check that calls out unexplained differences.

The extraction recovered NZ$225,000 of FY2026 intangible assets and goodwill
(a dash in FY2025), and biological assets of NZ$1,668,000 in FY2026 and
NZ$1,274,000 in FY2025. The source review matched all 56 previously specified
rows; balance-sheet identity and current/non-current asset and liability
checks reconciled exactly in both years. The generated 24-page credit paper
passed its HTML audit; page 13 was visually reviewed with no clipping. The
cash-flow activity totals reconciled in both periods, and FY2026 FX plus net
cash movement reconciled to closing balance-sheet cash.

The statement still does not support NTOA or operating working capital because
trade and other payables are combined. Extracted debt groups lease liabilities
with loans and borrowings, so the report asks for the debt/lease split and
current schedule. FY2025 cash movement cannot be tied to the balance-sheet
cash roll-forward because FY2024 opening cash was not supplied. These caveats
remain in the report.

The full backend suite passed (**1,470 passed, 1 skipped**) with one existing
Starlette/httpx deprecation warning. This is one listed-company public-source
case, not evidence of unseen-SME accuracy or independent owner/adviser
acceptance. Evidence: [Comvita non-current assets replay r1](VERIFICATION-RESULTS-2026-12-16-comvita-noncurrent-assets-r1.json).

## Check private-pilot enquiry contact — 16 December 2026

The configured owner-supplied address was checked in the local enquiry draft
with public-contact approval disabled. The enquiry-link and desktop/mobile
instruction browser checks passed (**2 tests**). No mail application opened and
no message was sent. The address remains only in ignored local configuration;
it is not included in this evidence record or approved for a production build.

See the [verification record](VERIFICATION-RESULTS-2026-12-16-pilot-enquiry-contact-r1.json).

## Run current backend suites — 16 December 2026

The New Zealand market-intelligence and sector-library tests passed (**26**).
The full backend suite passed (**1,466**, with **1 skipped** and no failures).
Pytest reported one Starlette deprecation warning for `httpx` integration with
`starlette.testclient`.

See the [verification record](VERIFICATION-RESULTS-2026-12-16-current-backend-suite-r1.json).

## Verify full development and production browser flows — 16 December 2026

The complete development and standalone production suites each passed **119
tests with 9 configuration-gated skips and no failures**. All nine skipped
paths passed in isolated configurations, covering real PDF/OCR intake and
source correction, fake-SMTP recovery, the closed-checkout route, and both
production contact states. This provides current passing evidence for **128
unique browser cases**. TypeScript, lint and both production contact-artifact
audits passed.

One first closed-checkout gate attempt kept registration disabled and stopped
at sign-in. It passed on rerun after enabling registration only in the
disposable E2E database. The supplied contact was used only for a local
unsent `mailto:` draft; the production pilot-route gate used a reserved
`.invalid` address. No email or payment was sent or processed. These are
synthetic checks, not independent owner/adviser acceptance or unseen-SME
validation.

See the [browser verification record](VERIFICATION-RESULTS-2026-12-16-full-browser-readiness-r1.json).

## Re-run statement-to-report compilation — 16 December 2026

A fresh current-code replay uploaded fictional annual statements and an
image-only cash-flow FX schedule through the application routes. All 84
expected source-period rows matched; six source conflicts were resolved; the
reviewed source-transcription correction was disclosed; and the balance-sheet,
cash-flow and FX checks reconciled. Both valuation and credit reports used
market snapshot `nz-market-intelligence-2026-q4-2026-12-16`.

The replay included financed valuation, documented working capital, terminal
growth reinvestment, year-specific operating/funding/repayment/working-capital
scenarios and an intentional NZ$3,000 opening balance residual. The residual
and review tolerance remained visible in both reports. The selected
balance-sheet D&A limitation appeared in both report-content objects and both
HTML outputs. The limitation was also visually checked on valuation PDF page
44 and credit PDF page 30; it is readable in both. The 44-page valuation and
30-page credit PDF passed artifact audits. Unpaid release controls and
watermarks remained enforced.

The isolated replay completed with **passed** status and no external email or
payment. Its statements were invented for testing. This does not establish
accuracy on unseen SME records or independent owner/adviser acceptance.
Evidence: [current source-to-report replay r1](VERIFICATION-RESULTS-2026-12-16-current-source-to-report-r1.json).

## Clarify scenario fixed-asset roll-forward — 16 December 2026

The scenario input now explains that the selected balance-sheet forecast adds
capital expenditure to opening net fixed assets and deducts the full D&A
assumption. The report limitations repeat this convention when all three
selected balance-sheet periods are available, and flag the need to check the
asset mix where right-of-use assets or intangibles are present. The calculation
is unchanged.

The scenario suite passed **91 tests** and the full backend passed
**1,466 tests with 1 skipped**. Frontend typecheck and lint passed. The
fictional sample-model browser suite passed **5 tests**.

The model does not split D&A by asset category or separately project asset
disposals and impairments. The opening asset base and aggregate D&A assumption
still need reviewer judgement. This evidence does not establish unseen-SME
accuracy or independent owner/adviser acceptance.

See the [verification record](VERIFICATION-RESULTS-2026-12-16-fixed-asset-da-disclosure-r1.json).

## Fund valuation terminal growth — 16 December 2026

The DCF terminal year now includes net reinvestment for stable growth,
calculated using each scenario's discount rate as a growth-investment return
hurdle. Scaled maintenance capex remains a floor. The report displays terminal
NOPAT, maintenance and growth capex, operating working capital, net
reinvestment and free cash flow beside the assumption. Base, high and low
valuation cases and the sensitivity matrix use the same method. A proxy is
retained with a review warning when positive terminal NOPAT or a positive
return hurdle is unavailable.

A fictional upload-to-report replay matched 84 FY2024–FY2026 statement rows,
resolved six source conflicts, exercised scanned cash flow, financed WACC and
dated working capital, and reconciled both scenario balance sheets. The
42-page valuation and 29-page credit reports passed content, HTML and PDF
audits. The terminal schedule was visually checked on valuation PDF page 30.
Focused valuation/report tests passed **418**; the full backend passed
**1,465 tests with 1 skipped**. Frontend typecheck and lint passed.

The [current loopback preview](http://127.0.0.1:3556/) uses disposable
fictional data. Its private-pilot enquiry link is configured for the supplied
test address as an unsent draft. No email was sent. The quarterly market index
still selects `nz-market-intelligence-2026-q4-2026-12-16`; no snapshot was
changed in this model-verification pass.

The growth return hurdle is an explicit model assumption, not a measured
subject-company ROIC. Its use and the maintenance-capex floor need reviewer
judgement. Unseen-SME accuracy and independent owner/adviser acceptance remain
unverified. Service terms, privacy, reviewer authority, secure intake and
delivery, retention, hosted operations and recovery remain open.
See the [verification record](VERIFICATION-RESULTS-2026-12-16-terminal-reinvestment-r1.json).

## Check loss-making credit scenarios — 16 December 2026

Credit-paper EBITDA downside now increases a loss by the stated percentage
of its absolute value. Coverage calculations use the same stressed earnings.
For nonpositive EBITDA, the paper explains the method and validation checks
that the explanation is present.

A fictional PDF-to-credit replay passed in evidence mode with demo mode off.
The 23-page PDF and HTML showed the expected negative earnings and coverage
figures. The replay is also covered by a repeatable ingestion regression.
The [local preview](http://127.0.0.1:3555/) uses disposable fictional data and
the supplied test contact for unsent enquiry drafts. Public contact approval
remains off and no email was sent.

Independent owner and adviser acceptance, unseen-SME validation and
commercial, privacy, reviewer and hosted-operation approvals remain open.
See the [verification record](VERIFICATION-RESULTS-2026-12-16-credit-negative-stress-r1.json).

## Review incomplete valuation working capital — 16 December 2026

Combined trade captions, incomplete balances and current components that fail
to reconcile now require review. Historical working capital and NTOA are
marked unavailable when the source is insufficient. The valuation review
explains the zero forecast assumption and points advisers to the documented
ratio input.

The full backend passed **1,448 with 1 skipped**. A fictional source-to-report
replay matched 84 source-period rows and passed both report audits. A real
fictional PDF upload and the new mobile browser regression passed. Typecheck
and lint passed.

The [local preview](http://127.0.0.1:3554/) uses disposable fictional data and
the supplied test contact for unsent drafts. No email was sent. Independent
acceptance, unseen-SME validation and commercial, privacy, reviewer and hosted
operations approvals remain open.

See the [verification record](VERIFICATION-RESULTS-2026-12-16-working-capital-source-r1.json).

## Verify forecast cash precision — 16 December 2026

The model now treats closing cash below 0.005 currency units in magnitude as
zero. Larger shortfalls remain visible and debt-service warnings remain
independent. The Excel copy uses the same rule and shows cash to two decimals.
The report discloses the convention when it is applied.

An additional 27 LibreOffice-recalculated workbooks covered cash boundaries
and stressed annual scenarios. A fictional PDF/OCR replay matched 84
source-period rows and passed both report audits. The full backend passed
**1,439 with 1 skipped**. Desktop Excel and unseen SME statements remain
unverified. Independent acceptance and commercial, privacy, reviewer and hosted
operations approvals remain open.

The [local preview](http://127.0.0.1:3553/) uses the supplied test contact for
unsent enquiry drafts only. No email was sent. See the
[verification record](VERIFICATION-RESULTS-2026-12-16-cash-boundary-r1.json).

## Forecast reading and market refresh — 16 December 2026

The workspace and fictional sample now summarise closing cash and debt, the first
modelled shortfalls, and balance-sheet review status above the detailed schedules.
The fresh [local sandbox](http://127.0.0.1:3552/) uses the supplied test enquiry
address for unsent drafts only. It has separate disposable storage from the prior
preview.

The current market snapshot is `nz-market-intelligence-2026-q4-2026-12-16`.
Direct Stats NZ workbook checks corrected a few dollars of trade-data precision.
September GDP and November trade remain scheduled for 17 and 18 December.
The 2025 ECE structural census remains explicitly stale. The loader now detects
index changes while running.

The backend passed **1,435 tests with 1 skipped**. The production browser suite
passed **119 with 8 gated skips**, and all eight gates passed in isolated runs.
Typecheck, lint, build, contact audit and the 26 focused market tests passed.
Independent acceptance, unseen-SME validation and commercial, privacy, reviewer
and hosted-operation approvals remain open. See the
[verification record](VERIFICATION-RESULTS-2026-12-16-scenario-reading-market-r1.json).

## Record credit scenario debt scope — 16 December 2026

The scenario attachment now lets a user record whether the requested facility
and existing debts are included, with an optional supporting reference. The
credit paper displays these answers beside cash coverage and labels them as
unverified. Unanswered scope remains explicitly unconfirmed.

The full backend passed **1,434 with 1 skipped**. A fictional source-to-report
replay passed the valuation and credit HTML/PDF audits. Credit PDF page 13 was
visually checked. Typecheck, lint, standalone build and contact audit passed.
The production browser run passed **117 with 2 passing on retry and 8 gated
skips**. The two retry cases each passed twice in isolation. The eight gates
were not rerun on this build.

The [updated local sandbox](http://127.0.0.1:3551/) uses fictional data and the
supplied test enquiry contact. No email was sent. Independent acceptance,
unseen-SME testing and commercial, privacy, reviewer and hosted-operation
approvals remain open. See the [verification record](VERIFICATION-RESULTS-2026-12-16-credit-debt-scope-r1.json).

## Credit cash coverage — 16 December 2026

An attached scenario now adds a base and downside cash-coverage table to the
credit paper. It shows cash available after tax, working-capital movements and
capital expenditure, modelled debt service, closing cash and shortfall flags.
The proposed-facility screen remains separate. The report asks the reviewer to
confirm debt scope, currency and source periods.

The fictional source-to-report replay passed with year-specific funding,
operations, repayments and working capital. The 42-page valuation and 30-page
credit PDFs passed their audits. The full backend passed **1,428 with 1 skipped**.
The final production browser run passed **119 with 8 configuration-gated
skips**. The polling recovery test passed three consecutive runs after its
response timing was made deterministic. Typecheck, lint, standalone build and
contact audit passed. The eight gates were not rerun on this build.

The [local preview](http://127.0.0.1:3550/) uses the supplied address for a test
enquiry draft. No email was sent. Independent acceptance, unseen-SME testing,
commercial and privacy approvals, reviewer authority and hosted operations
remain open. See the [verification record](VERIFICATION-RESULTS-2026-12-16-credit-modelled-cash-coverage-r1.json).

## Document forecast working capital — 15 December 2026

The valuation review can record a supported adviser forecast ratio, source,
date and confirmation that cash and interest-bearing debt are excluded. The
historical balance sheet remains separate. The report discloses the assumption
and any cap applied to a statement-based ratio.

A fictional source-to-report replay verified the 15.25% assumption across
forecast and terminal cash flows, the base sensitivity, and HTML and PDF
disclosures. The valuation and credit PDFs passed their audits. The full
backend passed **1,425 with 1 skipped**. The production browser suite passed
**119 with 8 configuration-gated skips**, and all eight gates passed separately.
Typecheck, lint, the standalone build and contact audit passed.

The updated preview is available on loopback at
[AccountIQ](http://127.0.0.1:3550/). The supplied address is used for a local
test enquiry draft only. Independent acceptance, unseen-SME validation and
commercial, privacy, reviewer and hosted-operation approvals remain open.

See the [verification record](VERIFICATION-RESULTS-2026-12-15-valuation-working-capital-r1.json).

## Improve scenario and action recovery — 15 December 2026

Scenario edits and newer calculations now invalidate older responses, protecting
the latest inputs and attached results. Sign-in offers a reload path while
scripts load, and interrupted registration points users to sign in first.
Operator actions retain their confirmation if the detail refresh fails and
require a successful refresh before another action. Standalone E2E builds
include the synthetic statement fixture needed by the local sandbox.

The full backend suite passed **1,408 with 1 skipped**. The final standalone
browser suite passed **118 with 8 configuration-gated skips**. All eight gates
passed separately against the same build, and two standalone sandbox checks
passed. The optimized build and contact artifact audit passed. The browser
run allowed one retry and finished with no flaky tests.

The supplied test contact is available in the local preview enquiry draft.
No email was sent. Independent owner/adviser acceptance, unseen-SME accuracy,
and commercial, privacy, reviewer and hosted-operation approvals remain open.

See the [verification record](VERIFICATION-RESULTS-2026-12-15-scenario-recovery-r1.json).

## Improve report navigation and status recovery — 15 December 2026

Browser reports now link back to My reports and provide persistent contents
navigation and a return link after each section. Navigation labels are excluded
from narrative quality checks. Report status checks resume when the page
regains focus and offer a manual refresh while a report is in progress.

The full backend suite passed **1,408 with 1 skipped**. The production browser
suite passed **116 with 8 configuration-gated skips**, and all eight gates
passed separately. Typecheck, lint, the isolated production build and its
contact audit passed. A fictional source-to-report replay matched 84 rows,
reconciled base and downside balance sheets, and passed both report audits.
The valuation and credit PDFs were 42 and 28 pages respectively.

The loopback preview uses the supplied address for an unsent test enquiry
draft only. Independent acceptance, unseen-SME accuracy and commercial,
privacy, reviewer and hosted-operation approvals remain open.

See the [verification record](VERIFICATION-RESULTS-2026-12-15-report-navigation-r1.json).

## Flag repayment caps and downside alerts — 15 December 2026

Recurring principal repayments now flag when the requested amount exceeds
opening debt. The alert shows the requested and modelled amounts. Both report
types disclose base and downside alerts separately, including a shortfall
that occurs only in the downside case.

The full backend suite passed **1,407 with 1 skipped**. The production browser
suite passed **116 with 8 configuration-gated skips**, and all eight gates
passed separately. The owner scenario browser check, typecheck and lint passed.
Fictional HTML/PDF rendering checks covered downside-only alerts in both report
types. A source-to-report replay matched 84 rows and passed both report audits.

The local preview uses the supplied test enquiry address for an unsent draft.
Independent user acceptance, unseen-SME validation and commercial, privacy,
reviewer and hosted-operation approvals remain open.

See the [verification record](VERIFICATION-RESULTS-2026-12-15-repayment-alerts-r1.json).

## Review optional valuation financing assumptions — 15 December 2026

The valuation intake now allows an adviser to document a target market-value
debt/equity ratio, pre-tax debt cost and tax rate. The default remains an
explicit all-equity operating basis. Financed reports disclose the supplied
source and date, show weighted equity and after-tax debt costs, and use the
same tax assumption in forecast cash flows. Actual debt remains in the equity
bridge. The supplied assumptions still require independent review.

Fictional all-equity and financed source-to-report replays each matched 84
source-period rows and passed valuation and credit artifact audits. The
financed case also reconciled WACC, DCF, the equity bridge and multiples.
The full backend passed **1,405 with 1 skipped**. The production browser suite
passed **116 with 8 configuration-gated skips**, and all eight passed separately.
Typecheck, lint, production build and contact audit passed. The financing form
was checked for validation, submission and retained inputs when switching basis.

The local preview uses the supplied test enquiry destination for an unsent
draft. No email was sent or public contact approved. Independent owner/adviser
acceptance, unseen-SME validation and commercial, privacy, reviewer and hosted
operation approvals remain open.

See the [verification record](VERIFICATION-RESULTS-2026-12-15-financed-valuation-r1.json).

## Review a misread PDF amount — 15 December 2026

Owners and advisers can transcribe a page-linked PDF amount for a specific
period after checking the original page. AccountIQ keeps the extracted amount,
records the reason and owner confirmation, and permits restoration. Only
unambiguous source rows with identified or confirmed currency and scale are
eligible. Restore corrections before reclassifying the statement or retrying
extraction. New valuation and credit reports disclose selected corrections.
Queued reports stop if reviewed amounts change after submission.

A fictional PDF replay simulated a NZ$710,000 gross-profit extraction and
corrected it to the NZ$720,000 printed amount. All 84 expected source-period
rows and both report artifact audits passed. The 43-page valuation and 28-page
credit PDFs and their HTML versions contain the transcription disclosure.
The full backend suite passed **1,391 with 1 skipped**. The production browser
suite passed **115 with 8 configuration-gated skips**. All eight gates passed
separately, including the real-PDF save and restore journey. Typecheck, lint,
production build and contact audit passed.

The loopback usability sandbox uses the supplied address for an unsent test
enquiry draft. No public contact was approved and no email was sent. Owner
transcription remains unverified independently. Unseen-SME accuracy, independent
user acceptance and commercial and hosted-operation approvals remain open.

See the [verification record](VERIFICATION-RESULTS-2026-12-15-source-transcription-r1.json).

## Record anonymous facilitator observations — 15 December 2026

The local usability sandbox now includes facilitator observation sheets for
the public and workspace protocols. A facilitator can record consent, task
outcomes, time, confidence and severity, edit a record, download it and import
records into a summary. The summary shows role and device coverage and flags
critical or repeated material issues. No observations are sent to the server.
Downloaded files should be kept privately outside the repository.

Local and production browser checks covered recording, editing, cancellation,
import validation, downloads, accessibility, narrow screens and the disabled
route. The production suite passed **115 with 7 configuration-gated skips**.
All seven gates passed separately against the final build.
The final build, contact audit, typecheck and lint passed. No independent
sessions have been conducted and the release gates remain open.

See the [facilitator guide](LOCAL-FACILITATOR-REVIEW.md) and
[verification record](VERIFICATION-RESULTS-2026-12-15-facilitator-review-r1.json).

## Download an editable scenario workbook — 15 December 2026

After running the financial scenario, an owner or adviser can download an
Excel workbook with editable assumptions and formula-linked three-year
forecasts. The workbook supports the base and downside cases, annual schedules,
cash flow, selected balance-sheet checks and repayment-cap warnings. It is an
independent copy. Changes do not update the application or reports.

LibreOffice recalculation matched the application across four base and
downside workbooks. Missing inputs, cash shortfalls, working-capital mismatches
and capped repayments were also checked. The two sheets were rendered and
visually reviewed. Desktop Excel was not independently tested.

The full backend suite passed **1,388 with 1 skipped**. The production browser
suite passed **113 with 7 configuration-gated skips**, and all seven passed
separately. The final workbook download browser check passed. Typecheck, lint,
production build and contact audit passed. A fictional statement-to-report
replay passed the valuation and credit artifact audits and scenario checks.

The local preview uses the supplied test enquiry destination for unsent drafts.
No email was sent or public contact approved. Independent owner/adviser
acceptance, unseen-SME validation and commercial, privacy, reviewer and hosted
operation approvals remain open.

See the [verification record](VERIFICATION-RESULTS-2026-12-15-scenario-workbook-r1.json).

## Schedule operating working capital by year — 15 December 2026

The editable scenario can derive net operating working capital from separately
entered operating current assets and liabilities as percentages of each year's
revenue. Selecting the schedule replaces the three recurring working-capital
ratios. Cash flow, the selected balance sheet and the downside use the same
gross balances. The report appendices show the annual assumptions and gross
balances. Opening balances still require source review.

The fictional upload-to-report replay verified 84 source-period rows, six
overlap resolutions and both report routes. The 42-page valuation and 29-page
credit PDFs passed audits. Their schedule pages were visually reviewed. The
backend passed **1,383 with 1 skipped**. The production browser suite passed
**113 with 7 configuration-gated skips**, and all seven passed separately.
Typecheck, lint, production build and contact audit passed. The browser also
verified schedule entry and restoration.

See the [verification record](VERIFICATION-RESULTS-2026-12-15-working-capital-schedule-r1.json).
The local preview uses disposable fictional data. Independent owner/adviser
acceptance, unseen-SME validation and commercial, privacy, reviewer and hosted
operation approvals remain open.

## Schedule principal repayments and distributions — 15 December 2026

The editable three-year model can now schedule principal repayments and owner
distributions separately for each year. The schedule replaces recurring
amounts. Principal is capped at opening debt and the model flags a requested
repayment above that balance. New borrowing can be repaid from the following
year under the model convention. Cash, interest, debt and equity are recalculated
for both the base case and downside. Both report appendices show the requested
schedule and actual modelled cash payments.

A fictional source-to-report replay checked 84 source-period rows, six resolved
overlaps, the scheduled cash and debt roll-forwards and both report routes. The
42-page valuation and 28-page credit PDFs passed audits. Representative schedule
and cash-flow pages were visually inspected. The backend passed **1,371 with
1 skipped** and the production browser suite passed **113 with 7 gated skips**.
All seven gates passed separately. Typecheck, lint, production build and contact
audit passed. The browser test also checked schedule restoration.

See the [verification record](VERIFICATION-RESULTS-2026-12-15-repayment-schedule-r1.json).
Independent owner/adviser sessions, unseen-SME validation and commercial,
privacy, reviewer and hosted-operation approvals remain open. The local preview
uses a disposable store and fictional records only.

## Find clients and review their history — 15 December 2026

The workspace now searches business names, sectors and countries, filters by
activity and sorts by recent activity or name. Each business has a statement
and report history with source links, review and payment status, retry and
pagination for older reports. The server checks account ownership for each
history request. Recent activity includes newer statements and saved drafts.
The latest-report action also reflects operator review and payment status.

The backend passed **1,362 with 1 skipped**. The production browser suite
passed **112 with 7 configuration-gated skips**. All seven gates passed in
separate configurations. An additional real fictional-PDF upload-to-history
test passed in both default and local extraction configurations. Typecheck,
lint, production build and contact audit passed. The local preview returned
200 for public pages, redirected the workspace to sign-in and returned 401
for unauthenticated history access.

See the [verification record](VERIFICATION-RESULTS-2026-12-15-workspace-history-r1.json).
The preview uses a disposable local store. Independent owner/adviser sessions,
unseen-SME validation and commercial, privacy, reviewer and hosted-operation
approvals remain open.

## Explore the fictional model without an account — 15 December 2026

The sample guide now lets visitors choose preset revenue growth, EBITDA
margin and capital-expenditure assumptions. The same scenario engine recalculates
the base and downside cash-flow and selected balance-sheet views. Choices are
stateless and limited to fictional presets. The published PDF samples remain
unchanged. A cash shortfall explains why the selected balance-sheet projection
is withheld, and a failed update preserves the previous results.

All **27** combinations were checked against the model calculations, including
the shortfall case. The backend passed **1,360 with 1 skipped**. The production
browser suite passed **111 with 7 configuration-gated skips** and all seven
gates passed separately. Typecheck, lint, production build and contact audit
passed. Local desktop and mobile preview updates and resets passed.

See the [verification record](VERIFICATION-RESULTS-2026-12-15-public-explorer-r1.json).
Independent owner/adviser acceptance, unseen-SME validation and commercial,
privacy, reviewer and hosted-operation approvals remain open.

## Schedule operating assumptions by year — 15 December 2026

Owners and advisers can enter separate revenue growth, EBITDA margin and
capital expenditure percentages for each of the three forecast years. The
schedule replaces the recurring values for those three assumptions. Other
operating assumptions remain annual. The downside applies the entered changes
to each year's growth and margin and retains the capex schedule.

A fictional source-to-report replay checked 84 source-period rows, the base
and downside roll-forwards, and both report appendices. The 42-page valuation
and 28-page credit PDFs passed their audits. The schedule pages were visually
reviewed. The backend passed **1,354 with 1 skipped** and the production
browser suite passed **108 with 7 configuration-gated skips**, including
schedule entry and draft restoration. All seven skipped cases passed in
separate isolated configurations. Typecheck, lint, build and the contact audit
passed. The closed-checkout test required enabling registration in its
disposable test environment on rerun.

See the [verification record](VERIFICATION-RESULTS-2026-12-15-operating-schedule-r1.json).
Independent owner/adviser acceptance, unseen-SME validation and commercial
and hosted-operation approvals remain open. The refreshed preview uses
fictional data in a disposable local sandbox.

## Enter funding by forecast year — 15 December 2026

The scenario form can now replace recurring annual borrowing and owner
contributions with an explicit three-year schedule. Each year requires both
amounts, including zero where no funding is planned. The model rejects
conflicting recurring and scheduled funding, and uses the same schedule in the
downside case. Principal repayments and distributions remain annual.

A fictional upload-to-report replay verified differing funding amounts,
debt and interest roll-forwards, cash flow and equity in both report routes.
The 42-page valuation and 28-page credit PDFs passed their audits. Their
funding-assumption pages were visually reviewed. The backend suite passed
**1,346 with 1 skipped** and the production browser suite passed **108 with
7 configuration-gated skips**. The browser regression also checked saving and
restoring the schedule. Typecheck, lint, optimized build and contact audit passed.

See the [verification record](VERIFICATION-RESULTS-2026-12-15-year-funding-r1.json).
Independent owner/adviser acceptance, unseen-SME validation and commercial and
hosted-operation approvals remain open.


## Model planned funding in cash flow and equity — 15 December 2026

The editable three-year scenario accepts annual new borrowing and owner
capital contributions. Both default to zero and repeat in each forecast year
when entered. New borrowing increases debt and financing cash flow. Owner
contributions increase equity and financing cash flow. Interest uses average
opening and closing debt, and principal repayment is capped at opening debt.
The model does not automatically fund a shortfall. The report appendix now
shows the equity roll-forward and the funding cash flows.

A fictional upload-to-report replay used NZ$60,000 annual new borrowing and
NZ$25,000 annual owner contributions. Both report routes passed content and PDF
audits, including funding rows and the NZ$3,000 opening-balance residual.
The 42-page valuation and 28-page credit PDFs passed their audits. The
valuation balance-sheet page was visually reviewed. The full backend suite
passed **1,338 with 1 skipped**. The production browser suite passed **108 with
7 configuration-gated skips**. The targeted funding browser case, typecheck,
lint, optimized build and contact-artifact audit passed.

See the [verification record](VERIFICATION-RESULTS-2026-12-15-funding-model-r1.json).
Independent owner/adviser acceptance, unseen-SME validation and commercial
and hosted-operation approvals remain open. The local preview uses fictional
data only.


## Explain the valuation industry selection — 15 December 2026

The valuation intake now calls the published industry a selection for review.
Users can record why the broad proxy fits the business. Changing the industry
clears the prior reason. The report identifies the reason as user-supplied,
flags missing reasons and makes clear that the selection has not been
independently verified. Older saved selections receive the same disclosure.

A fictional upload-to-report replay verified 84 source-period rows, the
selected beta, scenario discount rates, DCF, enterprise-to-equity bridge,
multiples, and the balance-sheet and cash-flow scenario appendix. Both report
artifacts passed their audits. The regional workbook comparison matched
96 industry rows and 4,278 constituents within the stated numeric tolerance.
The downloaded workbook hashes differ from the pinned hashes. The comparison
used converted workbooks and does not establish original byte identity.

The full backend suite passed **1,330 with 1 skipped**. The production browser
suite passed **108 with 7 configuration-gated skips**. The gated OCR, password
recovery, local enquiry, private-pilot routing and closed-checkout cases passed
in isolated runs. Typecheck, lint, optimized build, contact-artifact audit and
the **25** market/sector tests passed. The HTML sector review was regenerated.

See the [verification record](VERIFICATION-RESULTS-2026-12-15-industry-review-r1.json).
The local usability preview is for fictional data only. Independent acceptance,
unseen-SME validation and the outstanding commercial and hosted-operation
approvals remain open.


## Match earnings and valuation sources — 15 December 2026

Calculated EBITDA now requires compatible source files as well as matching
periods and currencies. The review option applies the same finance-item
cautions as the model. A selected calculated EBITDA retains its underlying
source identity. Revenue and earnings must also share a source and reporting
cutoff for the valuation base. The DCF uses depreciation from the matched
earnings source and requests a supported maintenance-capex estimate when no
matched D&A is available. Narrow-screen account access was also corrected.

The focused backend suite passed 387 tests and the full suite passed 1,328
with 1 skipped. A fresh fictional PDF-to-report replay verified 84 source rows,
both report artifacts and the base and downside scenarios. The production
browser suite passed 108 tests with 7 configuration-gated skips. Typecheck,
lint, build and the contact-artifact audit passed. Narrow-screen browser
regressions passed in both projects. See the
[verification record](VERIFICATION-RESULTS-2026-12-15-earnings-source-provenance-r1.json).
Independent owner/adviser acceptance and unseen-SME accuracy remain unverified.

## Keep scenario depreciation with its annual source — 15 December 2026

The scenario form previously could prefill depreciation from a different
uploaded file with the same period and currency. It now uses the matched annual
P&L file and warns when a value in another file was excluded. Reported revenue
and EBITDA also require matching document IDs and filenames.

Four focused development browser cases passed. The standalone production suite
passed **106 tests with 7 configuration-gated skips**; typecheck, lint, build
and contact audit passed. The market/sector suite passed **25**, and the full
backend suite passed **1,314 with 1 skipped**. Two local enquiry checks passed
with the owner-supplied address in ignored settings only. No email was sent.
See [the verification record](VERIFICATION-RESULTS-2026-12-15-scenario-depreciation-source-r1.json).

The source cases use controlled browser data. Independent owner/adviser
acceptance and unseen SME statement accuracy remain unverified.

## Define current and quick ratios in the statement review — 15 December 2026

The review screen now states that the current ratio is total current assets
divided by total current liabilities, and that the quick ratio is cash plus
trade receivables divided by total current liabilities. It says inventory and
other current assets are excluded from this quick-ratio calculation, and
clarifies that both ratios are point-in-time balance-sheet measures rather than
cash-flow coverage or lender covenants. The calculation and source guards did
not change.

Frontend typecheck and lint passed. The optimized production build and pilot
contact-artifact audit passed. A targeted browser test on that build verified
both definitions and confirmed that a mixed-currency ratio stays withheld.
Evidence: [`liquidity ratio definitions r1`](VERIFICATION-RESULTS-2026-12-15-liquidity-ratio-definitions-r1.json).

The browser response used controlled test data. This does not prove owner or
adviser comprehension or establish accuracy on unseen statements.

## Explain the historical working-capital basis — 15 December 2026

The financial-analysis table's “Net working capital” is total current assets
less total current liabilities. Without a definition, a business owner or
adviser could confuse this broad balance-sheet subtotal—which includes cash,
current debt and any grouped current balances—with operating working capital
used in forecasts, valuation and NTOA. The statement analysis now shows that
basis beside the historical metrics; the calculation and source selection did
not change.

The focused browser replay passed against the fictional scanned statement. It
confirmed that scale confirmation still gates analysis, the metric retains its
links to current assets and current liabilities, and the mobile financial
tables have no horizontal overflow. Typecheck and lint passed. The optimized
production build and contact-artifact audit passed; the full production browser
suite passed **105 tests with 7 configuration-gated skips**. A targeted check
against that built app also confirmed the definition and source links. Evidence:
[`working-capital basis r2`](VERIFICATION-RESULTS-2026-12-15-working-capital-basis-r2.json);
the earlier scan-only record remains in r1.

This is a wording fix and a single fictional layout check. It does not replace
independent owner/adviser comprehension sessions or establish accuracy on
unseen statements.

## Re-run the Comvita FY2026 statement-to-credit route — 15 December 2026 revision 2

The current application was replayed against Comvita Limited's official
FY2026 Annual Report, published 28 August 2026. The 68-page report presents
NZD thousands and covers income and cash-flow years ended 30 June 2025 and
2026, with balance sheets as at those dates. The reader extracted 36 line
items across 72 source-period rows. A fresh source tie-out matched all **56
specified values** within NZ$1, including exact period labels, captions,
source pages, filename and currency. Entity identity matched and no source
conflicts remained.

Both balance sheets balance, and current-asset and current-liability
components reconcile. FY2025 operating, investing and financing cash flows
reconcile to the reported movement before FX; no cash roll-forward is claimed
because FY2024 opening cash is unavailable. FY2026 activity reconciles to the
NZ$3.347m movement before FX; the NZ$654k exchange effect then reconciles
NZ$9.001m opening cash to NZ$13.002m closing cash. FY2026 EBITDA of NZ$23.010m
and FY2025 negative EBITDA of NZ$16.692m are derived from operating profit
plus D&A in the supporting cash-flow reconciliation note, which is not
mislabelled as statement activity.

The 24-page credit paper passed the 15-section HTML audit and PDF audit.
Visual review of pages 1, 10, 12 and 24 found the sensitivity and source-limit
disclosures legible without clipping or overlap. The report keeps the combined
trade-and-other-payables caption out of pure trade-payables, operating
working-capital, NTOA and borrowing-base calculations until composition is
confirmed. Loan balances remain combined with lease liabilities, with an
explicit request to confirm their split and repayment schedule. Right-of-use
assets remain separate and excluded from collateral proxies. The facility
inputs are fictional QA assumptions. Focused extraction, reconciliation,
model and report tests passed **487 cases**; the full backend suite passed
**1,314 tests with 1 skipped** and one existing Starlette/httpx deprecation
warning. Evidence: [`Comvita current credit replay
r2`](VERIFICATION-RESULTS-2026-12-15-comvita-current-credit-replay-r2.json).

This is one listed-company example, not unseen-SME validation. The report is
not a credit decision; reviewer follow-up, independent owner/adviser sessions
and the existing privacy, service-term and hosted-operation gates remain open.

## Re-run the current source-to-report path — 15 December 2026, revision 3

A fresh run of the current application compiled fictional FY2025/FY2024 and
FY2026/FY2025 statements plus an image-only cash-flow FX schedule through file
upload, extraction, entity review, reconciliation, financial modeling,
valuation and credit generation. All **84 expected source-period rows** tied
to the selected business; six statement overlaps were resolved; statement
balance and cash-flow checks passed; and the FX cash effects reconciled at
NZ$1,250, NZ$1,000 and NZ$4,000 for FY2024–FY2026.

The model calculated historical balance-sheet/cash-flow analysis and editable
base/downside forecasts. The intentional NZ$3,000 opening balance difference
remained explicitly `within_review_tolerance`, with its tolerance visible in
both reports. Every forecast-year debt-schedule row was checked against the
server projection. Mixed source-period labels correctly withheld the FY2025
PBT bridge and three historical credit ratios while retaining reported
EBITDA; the reason was carried into the report. The 41-page valuation and
28-page credit report passed their content, HTML and PDF audits. Market
snapshot references and pre-release download/payment controls also passed.
Twelve separate arithmetic cross-checks tied the P&L bridges, cash movement,
closing cash/debt, debt-service coverage and base/downside balance tolerances.
Visual review of valuation pages 1 and 39–41 and credit pages 1 and 26–28
found no clipping or overlap.
Evidence: [`current source-to-report r3`](VERIFICATION-RESULTS-2026-12-15-current-source-to-report-r3.json).

All statements were fictional and the isolated output folder was owner-only.
This strengthens current-code regression coverage; it does not prove accuracy
on unseen SME accounts or independent owner/adviser comprehension. The pilot
remains closed to financial-record uploads and checkout.

## Recheck demo disclosures and complete user flows — 15 December 2026

The full backend run found demo credit text that did not match the cover and
quality-audit terminology, demo report assertions that still expected live
financial-input labels, and a deterministic sample HTML generator that did not
pass its demo flag to the shared cover renderer. The credit demo wording,
generator call and assertions now agree on the fictional accounts and inputs
shown to readers.

The full backend suite passed **1,314 tests with 1 skipped**. Frontend lint and
typecheck passed. The full development browser suite passed **105 of 112 cases**
with seven configuration-gated skips; this included the local scope-enquiry
mailto-draft test and the valuation and credit sample downloads. The isolated
optimized production build and contact-artifact audit passed with public contact
approval off, and a direct artifact scan found no configured test contact in the
build. Two production browser checks passed for the report viewer and both
sample PDFs. Evidence: [`current user-flow regression r1`](VERIFICATION-RESULTS-2026-12-15-current-user-flow-r1.json).

The test address is stored in the ignored development-only
`web/.env.development.local`; it loads in Next.js development and is excluded
from production configuration. A local browser confirmed the homepage creates
the scope-only draft with the no-attachments instruction without opening a mail
app. The rebuilt production bundle contained no test address, and the
production browser check confirmed the unapproved contact stays hidden. No
email was sent. The private pilot remains closed to financial-record uploads
and checkout. Independent
owner/adviser acceptance, unseen-SME validation, reviewer authority, approved
fees and terms, privacy/retention, secure intake/delivery, and hosted operations
and recovery remain open.

## Align the homepage with the current scope-only pilot — 15 December 2026

A copy review found that the hero invited visitors to start with existing
accounts even though the pilot cannot accept financial records. Search metadata
also implied statements could already be turned into reports, and the social
preview retained that claim. The hero now describes the financial story for
business owners and advisers without inviting an upload; the page and social
descriptions share the same 159-character statement that the pilot is by
arrangement and financial records are not accepted.

The targeted homepage and metadata regressions passed in development and in an
isolated optimized production build (**2 passed in each**). The hero action and
scope status also stayed visible without scrolling across desktop and mobile
in both modes (**2 cases passed in each**). The build and contact-artifact
audit, TypeScript check and lint passed. Evidence:
[`marketing scope-copy review r1`](VERIFICATION-RESULTS-2026-12-15-marketing-scope-copy-r1.json).

This corrects copy consistency; it is not a first-time user study. Independent
owner/adviser sessions, unseen-SME validation, approved service terms and
reviewer authority, privacy and retention, secure intake and delivery, and
hosted operations and recovery remain open.

## Recheck current source-to-report compilation and production browser build — 15 December 2026

A fresh fictional FY2024–FY2026 upload-to-report replay tied 84 selected
source-period rows, resolved six overlapping statement conflicts, and
reconciled the scanned FX schedule. Server-recomputed base and downside models
were checked against every forecast-year debt schedule row shown in both
valuation and credit appendices. The intentional NZ$3,000 balance difference
remained labelled `within_review_tolerance`, with its difference and tolerance
visible in both reports. The 41-page valuation and 28-page credit report passed
content, HTML and PDF audits; unpaid and unreleased download controls remained
closed.

The first verifier attempt found outdated assertions for debt captions and
credit-coverage EBITDA formatting. Those expectations in
`scripts/verify_pilot.py` were corrected, and the fresh replay passed; the
application figures reconciled to the source and server projection. This was
verifier drift rather than an application accounting defect. Both the current
development and isolated standalone-production browser suites passed 105 of
112 cases, with seven configuration-gated skips and no failures. The production
build and contact-artifact audit passed. Typecheck, lint and the full backend
suite also passed (**1,311 passed, 1 skipped**; one existing Starlette/httpx
deprecation warning). Evidence:
[`current source-to-report r2`](VERIFICATION-RESULTS-2026-12-15-current-source-to-report-r2.json).

All financial records in this replay were fictional. Automated results do not
establish unseen-SME accuracy or independent owner/adviser acceptance. Reviewer
authority, approved service terms and fees, privacy and retention, secure
intake and delivery, and hosted operations and recovery remain open. The
private pilot stays closed to customer uploads and checkout.

## Replay Comvita's FY2026 annual report through the credit route — 15 December 2026

A fresh current-code replay uploaded Comvita Limited's official FY2026 Annual
Report through extraction, source review and credit-paper generation. The PDF
was published 28 August 2026 and reports the years ended 30 June 2025 and 2026;
the balance sheets are as at those dates. Fifty-six expected normalized values
and their source periods, filenames, pages, captions and currency tied to the
report. The rule-based reader extracted 36 line items across 72 period rows;
entity identity matched and there were no unresolved conflicts.

The review reconciled both balance-sheet identities and the cash-flow movement
checks. FY2026 EBITDA is derived from operating profit plus D&A in the supporting
cash-flow reconciliation note (NZ$23.010m); the note is not treated as P&L or
cash-flow activity. FY2025 operating-cash-flow/net-profit is shown as N/M because
net profit is negative; FY2026 is 5.20x, labelled as cash conversion rather than
DSCR or free cash flow. The FY2025 opening-cash balance is unavailable, so a
cash roll-forward check for that year is not claimed.

The replay surfaced two source limitations that remain visible in the report:
loans and lease liabilities share source captions, and trade-and-other payables
do not provide a pure trade-creditor amount. The balance-sheet identity
reconciles, but complete normalized balance-sheet readiness remains withheld;
the combined caption is excluded from NTOA and working-capital calculations.
Right-of-use assets remain separate and their book value is excluded from
collateral proxies. The 24-page credit paper passed its HTML and content checks;
visual review of pages 10 and 12 found no clipping or split words after the
sensitivity headings were shortened. The focused provenance/verifier checks
passed **21 tests** and the full backend suite passed **1,311 tests with 1
skipped**. Evidence: [`Comvita current credit replay r1`](VERIFICATION-RESULTS-2026-12-15-comvita-current-credit-replay-r1.json).

The report uses fictional facility QA inputs and is not a credit decision. This
single listed-company case does not establish unseen-SME accuracy or
independent owner/adviser acceptance. The private pilot remains closed to
customer uploads and checkout.

## Verify historical period guards and both report routes — 15 December 2026

A fresh current-code replay uploaded fictional FY2024–FY2026 statements and an
image-only FX schedule through the real extraction, source-review, modeling,
valuation and credit routes. All 84 selected source-period rows tied, six
overlapping P&L conflicts were resolved, and the balance-sheet, cash-flow and
FX-effect checks reconciled. The reports used the immutable 15 December market
snapshot. Server-recomputed base and downside schedules preserved an intentional
NZ$3,000 opening balance difference as `within_review_tolerance`, with its
difference and tolerance visible in both reports.

The replay surfaced a source-period edge that is now asserted in the integrated
verifier: reported FY2025 EBITDA remains visible, while the derived PBT bridge
and three historical credit ratios are withheld because some comparative rows
are year-only and other inputs carry an exact 31 March date. The report retains
the reason that exact period alignment is not established. It calculates the
other periods where source periods and currencies align.

The 41-page valuation and 26-page credit reports passed content, HTML and PDF
audits. Visual review of valuation pages 1, 40–41 and credit pages 11, 25–26
found no clipping or overlap. Three browser checks passed: the public sample
model, the editable owner model, and accessibility checks across 14 desktop
and mobile page/viewport combinations. The latest full backend suite passed
**1,303 tests with 1 skipped**; frontend lint and typecheck passed. Evidence:
[`current source-to-report r1`](VERIFICATION-RESULTS-2026-12-15-source-to-report-r1.json).

All accounts were fictional. This confirms behavior on the included layouts;
it does not establish unseen-SME accuracy or independent owner/adviser
acceptance. The pilot remains closed to public uploads and checkout.

## Resolve entity detection from the first financial statement — 15 December 2026

The first Turners replay found no legal suffix on PDF page 1 and therefore
carried an identity limitation into the credit paper. The official report names
Turners Automotive Group Limited beside its first consolidated financial
statement on PDF page 45; its auditor report names the issuer on page 40 but is
not itself treated as statement identity evidence. The identity reader now
checks for one legal-name candidate near a formal financial-statement heading,
skips auditor-report pages, and leaves conflicting candidates unresolved. The
owner review links to the detected source page and asks the owner to review that
page before confirming any same-business name difference.

A fresh 100-page upload-to-credit-paper replay using the same official PDF and
SHA-256 tied all 13 expected source rows. Identity review now reports
`matched`, `Turners Automotive Group Limited`, PDF page 45; the new report JSON,
HTML and PDF carry no source-identity limitation. The 23-page report passed
HTML/PDF audits, and visual review of its cover, contents and executive summary
found no clipping or overlap. The mismatch remains blocked until a same-business
legal/trading-name difference is confirmed; related-entity accounts cannot be
cleared this way.

The focused identity/extraction backend checks passed **40**, the owner review
browser regression passed **1**, and the full backend suite passed **1,303
tests with 1 skipped**. Frontend lint, optimized build, TypeScript and the
production contact-artifact audit passed. Evidence: [`Turners identity and
credit replay r2`](VERIFICATION-RESULTS-2026-12-15-turners-current-credit-replay-r2.json).

This remains one listed-company case. It does not establish unseen-SME
accuracy or independent owner/adviser acceptance. Facility values are
illustrative QA inputs, and historical DSCR remains unavailable.

## Replay a public FY2026 annual report through credit output — 15 December 2026

A fresh 100-page upload-to-report replay against Turners Automotive Group's
official FY2026 annual report found two statement-reading gaps. A generic
“Liabilities” heading had been treated as a non-current section without a
non-current subtotal, and the parser did not apply the lease-liability note's
current/non-current split. The reader now leaves generic headings unclassified
unless the statement provides maturity context, reads a numbered lease note
when its totals reconcile, and limits the note-period lookup to the table's
source context.

The live extraction tied 13 selected FY2026 rows to the source, including the
balance-sheet identity, the cash-flow roll-forward, gross debt, and the
current/non-current debt split. Borrowings of NZ$586.322m plus lease liabilities
of NZ$20.065m reconcile to gross interest-bearing debt of NZ$606.387m; net debt
is NZ$586.144m. The report shows FY2026 operating cash flow of negative
NZ$74.981m, a -0.79x operating-cash-flow/EBITDA conversion indicator, and does
not calculate historical DSCR without scheduled historical principal and
interest. The 23-page credit report passed HTML/PDF audits. Visual review of its
financial trend, cash-flow, ratio, and balance-sheet pages found no split
amounts, clipping, or overlap after correcting the PDF table widths.

The focused parser and PDF-width regressions passed (**2**), and the full
backend suite passed **1,299 tests with 1 skipped**. The owner-supplied test
email was not used for report delivery; SMTP was unconfigured and no email was
sent. Evidence: [`Turners public-source credit replay r1`](VERIFICATION-RESULTS-2026-12-15-turners-current-credit-replay-r1.json).

This first revision used illustrative QA facility assumptions and initially
did not match the entity on page 1. The source-page identity gap was resolved in
the follow-up above; historical DSCR remains unavailable. Current management
accounts, verified borrower/guarantor details, debt payout evidence, and
security valuations remain necessary before a lender could rely on it.

## Local private-pilot enquiry contact check — 15 December 2026

The supplied test address is configured only in gitignored `web/.env.local`.
Two focused Playwright checks passed against a fresh isolated development
server: the homepage and proposal draft links matched, the scope-only draft
copy was present, and the proposal instructions displayed at 390px and 1280px.
The link was not activated; no mail app was opened and no email was sent.

The optimized production build and contact-artifact audit also passed with
public-contact approval off; the local address was absent from production
artifacts. This address is for checking the draft link only. Enquiries are not
received automatically, and financial records must not be emailed. Evidence:
[`local enquiry contact r1`](VERIFICATION-RESULTS-2026-12-15-enquiry-contact-r1.json).

## Explain period mismatches and interim P&Ls — 15 December 2026

The valuation report picker now gives a practical next step when revenue and
EBITDA come from different financial periods: select matched full-year accounts
or upload the missing year. For interim-only P&Ls, it explains that AccountIQ
does not annualise quarterly, monthly or year-to-date figures and asks for a
complete 12-month statement with start and end dates. The period guidance was
checked at 320px with no horizontal overflow.

The focused development browser checks passed (**2**). The same-period case
also passed against a fresh standalone production build, alongside the EBITDA
basis and interim-period cases (**3**). The unapproved-contact build audit,
frontend typecheck and lint passed. The full backend suite passed **1,298 tests
with 1 skipped** during this session before these frontend-only copy changes;
no backend files changed. Evidence:
[`period readiness guidance r1`](VERIFICATION-RESULTS-2026-12-15-period-readiness-guidance-r1.json).

These checks verify that the blockers are explained consistently in development
and production. They use synthetic browser fixtures and do not prove statement
accuracy on unseen businesses or independent owner/adviser comprehension.

## Explain an unsupported EBITDA basis in the report picker — 15 December 2026

When valuation readiness cannot establish EBITDA, the report picker now explains
why a subtotal called “profit before depreciation” may include finance costs or
interest income and therefore cannot be assumed to equal EBITDA. The next step
names the same-period operating profit, depreciation and amortisation, finance
cost, interest income and tax detail needed for a supported bridge. The app
does not fill missing inputs with zero. An accessible note presents the guidance
and stays within a 320px phone viewport.

The full development and standalone production browser suites each passed
(**105 passed, 7 configuration-gated skips**), including the new guidance and
narrow-phone regression. The focused private-pilot enquiry-draft check passed
(**1**); it used the owner-supplied address only as a local `mailto`
destination, with public-contact approval off. No mail application was opened
and no message was sent. Both optimized build and unapproved-contact artifact
audits passed, as did frontend typecheck, lint and `git diff --check`. Evidence:
[`EBITDA readiness guidance r1`](VERIFICATION-RESULTS-2026-12-15-ebitda-readiness-guidance-r1.json).

This improves explanation of one report blocker; it does not establish
statement-reading accuracy on unseen SME layouts or independent owner/adviser
acceptance. The pilot remains manually reviewed, and privacy/retention,
approved engagement terms, secure intake and delivery, and hosted operations
remain open.

## Trace a split-page SME profit-and-loss statement — 15 December 2026

A private local replay found that the OCR reader skipped a profit-and-loss
continuation page when Tesseract joined a distant, low-confidence accountant
logo fragment to the formal statement heading. Heading recognition now
tolerates a short all-caps suffix for identification only and retains the
original source text. A regression covers the split statement and the PDF page
reference.

The fresh replay used two later annual statements covering FY2024–FY2026. All
six specified source-row tie-outs passed, and four confirmed classifications
were reused on a repeat upload. The credit paper passed its HTML/PDF audits and
rendered as a 23-page PDF. It keeps EBITDA-based coverage and leverage ratios
unavailable because the reported “profit before depreciation” subtotal does
not establish EBITDA without a supported finance-cost bridge; historical cash
flow analysis also remains unavailable. The draft lists these measures and
other lender evidence still to be obtained; it does not present them as
calculated results.

The valuation route remains blocked until a reliable EBITDA basis and current
interest-bearing debt are confirmed. A separately supplied older statement
had no readable unit scale; the reader withheld calculations when that file
was included. It was excluded from this replay rather than assigned a guessed
scale. No account amounts or source identifiers are retained in the evidence
record. The SMTP path was unconfigured and no email was sent.

Focused extraction, modelling and readiness tests passed (**137**); the full
backend suite passed (**1,298 passed, 1 skipped**). Evidence:
[`statement layout replay r1`](VERIFICATION-RESULTS-2026-12-15-statement-layout-r1.json).

This single supplied-business replay does not establish unseen-SME accuracy or
independent owner/adviser acceptance. It does not resolve reviewer authority,
service terms, privacy/retention, secure intake and delivery, or hosted
operations and recovery.

## Current owner, adviser and report-flow regression — 15 December 2026

The current development and standalone production browser suites each passed
**105 tests with 7 configuration-gated skips and no failures** (112 discovered).
Frontend lint and typecheck passed. Browser coverage includes public and
signed-in accessibility on desktop/mobile, statement source review,
balance-sheet and cash-flow modelling, valuation and credit intake, report
delivery status and saved-answer retry behavior. At the time of that browser
run, the full backend suite passed **1,297 tests with 1 skipped** after the
market-layer refresh; the later statement-layout replay and its full-suite
result are recorded above.

The report-viewer accessibility check now runs the full structural rule set on
the report and checks colour contrast on representative front matter,
navigation, report content and financial-chart regions at desktop and phone
widths. The earlier full-page contrast scan exceeded the browser test limit on
the long report; the revised focused run and full suite pass. Evidence:
[`current full browser regression r1`](VERIFICATION-RESULTS-2026-12-15-full-browser-regression-r1.json)
and [`current browser and backend regression r1`](VERIFICATION-RESULTS-2026-12-15-current-browser-backend-r1.json).

The local sandbox homepage now offers the exact fictional PDF used in the
statement-reading walkthrough. The attachment route requires the dedicated
sandbox flag, E2E mode, test deployment, real-ingestion and registration flags,
and a loopback host. In the ordinary app configuration the link is absent and
the route returns 404. Frontend lint and typecheck passed; the focused ordinary
mode browser check passed 1 test, and the sandbox checks passed 2 tests. The
downloaded file matched the checked-in synthetic fixture byte for byte. The
full browser path then downloaded and uploaded that file, confirmed statement
scale, and verified source-linked revenue, profit, liquidity, working-capital
and cash-flow analysis. The sandbox banner, sample link and signed-in owner
pages passed the existing axe accessibility checks at desktop and phone widths
(14 page/viewport audits). The supplied test address was inspected only in an
unsent enquiry draft; no mail app was opened and no email was sent. Evidence:
[`local sample download r1`](VERIFICATION-RESULTS-2026-12-15-sandbox-sample-download-r1.json).
The banner now tells a first-time tester to download the fictional PDF, create a
disposable account, and upload the file; the sequence and local links passed a
focused browser check at 320px and 390px.
The optimized production build and contact-artifact audit passed; one browser
check against the built server confirmed that the local download link remains
hidden and the fixture endpoint returns 404 in ordinary runtime configuration.

## Refresh NZ market snapshot and release status — 15 December 2026

The quarterly index now selects immutable snapshot
`nz-market-intelligence-2026-q4-2026-12-15.json`. Official macro, OCR, migration,
trade, BFD and Education Counts sources were rechecked; no numeric observations
changed from 14 December. Latest source periods remain September 2026 CPI and
labour-market data, June 2026 GDP, October 2026 migration and goods trade,
September 2026 BFD, September 2026 provisional ERP, and the 9 December OCR
decision. September-quarter GDP is scheduled for 17 December and November goods
trade for 18 December. No final 2026 ECE structural factsheets or publication
date are listed, so exact 2025 census measures retain a stale-period warning.
All eight sector-scale entries and the chart histories retain their source
periods, units, source links and series IDs; BFD measures remain turnover/scale
proxies with industry-boundary and inter-industry-sales caveats, and broad
Education and Training sales remain a low-fit ECE comparator.

The focused market/sector suite passed **25 tests**, the full backend suite
passed **1,297 tests with 1 skipped**, and the sector-library HTML review was
regenerated. The previous 14 December snapshot hash is unchanged. Evidence:
[`15 December market snapshot r1`](VERIFICATION-RESULTS-2026-12-15-market-snapshot-r1.json).

These are automated fixture and synthetic-data checks. The user-facing,
loopback-only walkthrough remains available for feedback with fictional
statements; no participant feedback is recorded here. The run does not
establish unseen-SME accuracy or independent owner/adviser acceptance.
Reviewer authority, approved service terms, privacy/retention, secure intake
and delivery, and hosted operations/recovery remain open. Public registration,
customer records, checkout and production deployment remain closed or
unverified.

## Repeat statement-to-report and PDF review — 14 December 2026

A fresh isolated upload-to-report replay used fictional FY2024–FY2026 accounts
plus an image-only FX schedule. All **84 expected source-period rows** matched;
six source conflicts were resolved, the scanned FX effects reconciled, and the
cash-flow and balance-sheet checks passed. The server recomputed both base and
downside scenarios. The NZ$3,000 scenario residual and its review tolerance
remained visible in valuation and credit output.

The **41-page valuation** and **26-page bank credit paper** passed their
content/HTML/PDF audits against the 14 December market snapshot. Fresh PDF
visual checks covered the valuation bridge, market tables, forecast schedules,
credit tables, and limitations pages; no clipping or overlap was found.
Evidence: [`current source-to-report replay r1`](VERIFICATION-RESULTS-2026-12-14-source-to-report-r1.json).

This replay is synthetic. It does not establish unseen-SME accuracy or
independent owner/adviser acceptance.

## Recheck full owner/adviser browser journeys and scanned statements — 14 December 2026

After the mobile login contrast fix and the added valid-scan journey, the full
development and standalone production browser suites each passed **104 tests
with 7 configuration-gated skips and no failures** (111 discovered). The
desktop/mobile accessibility audit passed. Frontend lint, typecheck, isolated
production build and the no-unapproved-contact artifact audit passed. The
focused market/sector suite passed **25 tests** and the full backend suite
passed **1,297 tests with 1 skipped**.

Three real-ingestion browser checks passed against the same standalone
production build. The valid fictional scan kept ratios and report choices
hidden until the owner confirmed statement scale, then showed source-linked
revenue, profit, current ratio, working capital and operating cash flow. The
conflicting-caption and degraded-OCR paths continued to hold unresolved
figures back. Two local enquiry checks confirmed the supplied address appears
only in the prepared homepage/pilot email draft and its phone/desktop guidance;
the mail app was not opened and no email was sent. Evidence:
[`current user-friendly state r3`](VERIFICATION-RESULTS-2026-12-14-status-recovery-r3.json).

The quarterly index selects the existing immutable
`nz-market-intelligence-2026-q4-2026-12-14` snapshot; the sector-library HTML
was regenerated. The latest migration observation is the provisional October
2026-year estimate of +22,501, and September 2026 BFD remains the latest
sector-turnover vintage. Upcoming September GDP and November goods-trade
releases remain scheduled for 17 and 18 December.

The valid scan is one synthetic layout, not evidence of unseen-SME accuracy or
independent owner/adviser acceptance. Reviewer authority, service terms,
privacy/retention, secure intake and delivery, hosting and recovery remain
open. Registration, customer uploads and checkout stay closed.

## Complete the isolated degraded-scan browser replay — 14 December 2026

The follow-up isolated browser replay passed against the standalone production
build (**1 passed, 0 failed**; 8.1 seconds in the test, 15.0 seconds including
runner setup). The fictional image-only statement completed local OCR, then
showed the inconsistent FY2026 income figures after the owner confirmed whole
currency units: revenue 440 and cost of sales 720,000. The page explained the
reconciliation difference, requested clearer or corrected source pages,
kept Continue disabled, and did not offer a report choice. Frontend lint and
typecheck also passed. The full backend suite passed **1,297 tests with 1
skipped**; the existing Starlette/httpx `TestClient` deprecation warning
remains. The refreshed development and standalone production browser suites
each passed **104 tests with 6 configuration-gated skips and no failures**
(110 discovered); the optimized build and contact-artifact audit passed.
Evidence: [`current degraded-scan and regression replay r2`](VERIFICATION-RESULTS-2026-12-14-status-recovery-r2.json).

This closes the specific interactive completion gap recorded in the initial
r1 run for this fixture. It does not establish OCR accuracy on other layouts,
unseen SME statements, owner/adviser comprehension or hosted readiness. The
real-ingestion browser case was run explicitly in isolation; the full suites
include it as a configuration-gated skip.

## Clear recovered statement-status errors and recheck the degraded scan — 14 December 2026

A transient failure during statement-status polling could leave a generic error
on screen after a later poll succeeded. A successful status response now clears
that earlier error while extraction continues. The browser regression injects
one temporary 503, verifies the error clears on the next successful processing
response, and confirms the uploaded sample proceeds to financial review.

The exact degraded image-only scan backend integration passed (**1 passed, 128
deselected**) and continues to verify that the inconsistent OCR values block
both valuation and credit report generation. Frontend lint, typecheck, the
optimized production build, the pilot-contact artifact audit and
`git diff --check` passed. The full development browser suite then passed **104 tests,
with 5 configuration-gated skips and no failures**. It covered the public and
signed-in accessibility audit on desktop and mobile, marketing pages, statement
review, financial modeling, valuation and credit intake, report states, and
the retry regression. The standalone production build and full production
browser suite also passed **104 tests with 5 configuration-gated skips and no
failures**; its contact-artifact audit confirmed the unapproved test address
was absent. Evidence: [`status recovery and degraded scan r1`](VERIFICATION-RESULTS-2026-12-14-status-recovery-r1.json).

In that initial shared-environment run, one scanned-PDF browser replay remained
in `processing` beyond its 90-second limit. The isolated follow-up recorded
above completed the same fictional degraded-scan journey. The backend fixture
integration passed; no real client records or email were used. Neither run
establishes unseen-SME OCR accuracy or independent owner/adviser comprehension.

## Expose the local pilot-enquiry draft for testing — 14 December 2026

The disposable usability launcher now accepts an optional local-only test
address for the scope-enquiry link. It defaults to no address, uses a dedicated
Next.js output directory, and continues to keep public-contact approval, SMTP,
and live AI disabled. When configured, the link opens only a prefilled draft;
the message says the discussion is scope-only and warns against sending
statements, client information or credentials.

The live local homepage and pilot proposal showed the configured link and
safety text. The link was inspected without activating it or opening an email
application. The focused marketing browser suite passed **10 tests, with 2
configuration-gated skips**. It also exposed stale assertions that assumed the
public-mode sign-in label and prior pilot wording; those checks now recognize
the local test-account label and current scope/intake disclosures. Evidence:
[`local enquiry sandbox verification r1`](VERIFICATION-RESULTS-2026-12-14-local-enquiry-sandbox-r1.json).

The address is only a local test destination and is omitted from tracked
evidence. This does not approve public contact or record intake and does not
replace first-time owner/adviser sessions.

## Make financial tables usable on phones — 14 December 2026

Visual review at phone width found that financial and extracted-source tables
were being squeezed into narrow columns without telling the reader they could
scroll. The owner financial snapshot and source-line review now show a short
swipe instruction on small screens. Tables keep a readable minimum width inside
bounded horizontal scroll regions, with accessible names and keyboard focus;
the page itself remains free of horizontal overflow.

The mobile financial-model and real-extraction conflict-review checks passed.
Frontend typecheck and lint passed. The full development and optimized
production browser suites each passed **103 tests, with 5 configuration-gated
skips**. The production build and pilot-contact artifact audit passed. A
fictional scanned-statement replay matched 9 source rows across 2026 and 2025,
kept calculations behind the scale-confirmation step, and displayed a 2.12x
2026 current ratio after confirmation. The replay had no page errors or mobile
overflow. Evidence: [`mobile financial-table verification r1`](VERIFICATION-RESULTS-2026-12-14-mobile-financial-tables-r1.json).

These checks use synthetic statements. They do not establish accuracy on
unseen SME records or substitute for independent first-time owner/adviser
sessions.

## Re-run current frontend, production and backend checks — 14 December 2026

The frontend typecheck and lint passed. The full development browser suite and
the optimized standalone production browser suite each passed **103 tests, with
5 configuration-gated skips and no failures**. The production build and its
contact-artifact audit passed; the unapproved local test contact was absent
from production artifacts, and the production pages omitted the unapproved
contact. The full backend suite passed **1,297 tests, with 1 skipped**; the
existing Starlette/httpx `TestClient` deprecation warning remains.

Two focused browser checks used the supplied email only as the local test
recipient. They verified the homepage and pilot-page draft link plus desktop
and mobile instruction placement. The address is already present in the ignored
`web/.env.local`; public-contact approval is off and no separate public address
is configured. The tests inspected the `mailto:` link only: no email app was
opened and no message was sent.

Evidence: [`current frontend and backend verification r1`](VERIFICATION-RESULTS-2026-12-14-current-frontend-backend-r1.json).
These synthetic checks do not replace four independent first-time owner/adviser
sessions or establish accuracy on unseen business statements. The service
remains closed to public sign-up, customer financial-record intake and live
payments.

## Replay the Comvita FY2026 audited report and match its legal name — 14 December 2026

The official [Comvita investor centre](https://comvita.co.nz/pages/investor-centre-1) lists its FY26 annual report; the [NZX results release](https://announcements.nzx.com/announcement/478722) is dated 28 August 2026. The 68-page report presents NZD thousands and covers the years ended / balance-sheet dates 30 June 2026 and 2025. A real PDF upload, extraction, review and bank-credit-paper replay processed 36 canonical row types (72 period rows) with the source labels, periods and PDF page references retained.

The replay exposed two additional reader gaps: wide two-page statement spreads interleaved P&L, balance-sheet, cash-flow and note columns, and legal-name matching rejected a valid one-word company name. Column splitting now preserves the original source page; the identity check now matches the visible `COMVITA LIMITED` cover name. Artifact review also found a false warning because the report compared period-label text instead of the date: `As at 30 June 2026` and `For the year ended 30 June 2026` now align by their parsed date, while genuinely different dates retain a warning. The report also described an unconfirmed business sector as “General SME”; it now calls this a broad profile label, not an industry classification. P&L gross-profit identity, both balance-sheet equations and current-asset/current-liability subtotals, and the FY2025/FY2026 cash-flow activity totals reconciled with zero differences. The FY2026 separate NZ$654k FX movement reconciled the reported NZ$3.347m net increase to the NZ$4.001m change in cash. A 23-page draft credit paper was generated and its HTML audit passed. Visual review of PDF pages 3, 11 and 13 found no clipping or overlap; the draft status and source limitations were legible. No valuation paper was produced for this listed-company parser case.

FY2026/FY2025 revenue was NZ$212.964m/NZ$192.428m, operating profit before financing costs NZ$14.018m/(NZ$28.986m), and NPAT NZ$7.743m/(NZ$104.759m). Derived EBITDA was NZ$23.010m/(NZ$16.692m), adding depreciation and amortisation from the supporting cash-flow reconciliation note; the report preserves that note as supplemental evidence and does not relabel it as P&L activity. Values are NZD thousands in the source.

The parser retains the combined trade-and-other receivables/payables warning and excludes these values from pure AR/AP, working-capital, NTOA and borrowing-base calculations pending a breakdown. Pure trade creditors therefore remain unavailable and balance-sheet analysis is not marked ready for that measure. The FY2025 cash movement is not compared with balance-sheet cash because FY2024 opening cash was not supplied. The draft correctly remains `needs_information` with 14 owner questions unanswered; the credit-paper transaction assumptions were fictional QA inputs. This listed-company example does not establish unseen-SME accuracy or owner/adviser acceptance.

Focused extraction/reconciliation tests passed **124**, identity/extraction-review tests passed **36**, credit-report prompt tests passed **64**, evidence-research wording tests passed **10**, and the full backend suite passed **1,297 tests with 1 skipped**. One existing Starlette/httpx `TestClient` deprecation warning remains. Evidence: [`Comvita public-source replay r1`](VERIFICATION-RESULTS-2026-12-14-comvita-public-source-replay-r1.json).

## Explain unavailable balance-sheet scenarios in plain language — 14 December 2026

The scenario form previously paired every unavailable balance-sheet status with the same generic advice. That could send an owner to the wrong figures, especially when the actual issue was statement scale or forecast numeric range. The UI now gives status-specific next steps for missing or inconsistent opening figures, working-capital assumptions, negative cash, negative fixed assets, reconciliation and numeric-range limits. The downside summary uses readable labels as well. Income and cash-flow projections are called out as still available where that applies.

The current owner-model end-to-end regressions passed **3 tests**: the editable model flow, conflicting balance-sheet handling, and a real extreme-input calculation where only the balance-sheet schedule is withheld. Frontend typecheck and lint passed. A stale ignored Next.js cache had duplicate generated type files; the duplicate cache artifacts and per-run build output were removed before the clean typecheck. Evidence: [`scenario status guidance r1`](VERIFICATION-RESULTS-2026-12-14-scenario-status-guidance-r1.json).

This verifies synthetic UI behavior, not first-time owner/adviser comprehension. The independent usability sessions remain unrun.

## Harden the scenario model numeric range — 14 December 2026

An extreme-input probe found that finite opening or forecast inputs could overflow balance-sheet calculations. A `NaN` comparison could then bypass the balance tolerance and expose a non-finite balance sheet as available; in other cases `Infinity` could break API JSON serialization. The model now withholds only the affected balance sheet, returns an explicit numeric-range status and explanation, and preserves income and cash-flow outputs when those remain finite. API responses and report appendices are covered by regressions.

The focused scenario/report suite passed **376 tests**, the endpoint regression passed, and the full backend suite passed **1,289 tests with 1 skipped**. A 1,500-case randomized roll-forward audit passed finite JSON serialization and cash, debt, cash-flow, CFADS and selected balance-sheet checks. A fresh fictional source-to-report replay passed both valuation and credit audits; three targeted production-browser model/extraction checks passed. Evidence: [`scenario numeric-range verification r1`](VERIFICATION-RESULTS-2026-12-14-scenario-numeric-range-r1.json).

This is synthetic evidence and does not establish unseen-SME accuracy, independent owner/adviser acceptance, lender acceptance or hosted readiness.

## Full current frontend verification — 14 December 2026

Frontend lint and TypeScript checks passed. The current development browser suite passed **102 tests with 5 configuration-gated skips**. The isolated standalone production build passed its contact-artifact audit and its browser suite passed **102 tests with 5 gated skips**. The five skipped production paths were then exercised separately against the same build: fake-SMTP password reset, the configured enquiry layout and operator-only proposal route with a reserved `.invalid` address, synthetic conflicting-P&L PDF extraction, and the closed-checkout route. Across the standard suite and separate gates, all **107 unique browser cases** have current-build passing evidence.

The owner-supplied address was used only in the local development enquiry draft test and is omitted from tracked evidence. No email app was opened or message sent. The production build audit found no unapproved contact embedded in server or static artifacts; public contact approval remained off. Test records and uploaded statement fixtures were fictional, and the gated registration test used a generated temporary database. Evidence: [`full current browser verification r1`](VERIFICATION-RESULTS-2026-12-14-full-browser-r1.json).

These checks verify local software behavior, not unseen-SME accuracy, independent owner/adviser acceptance, lender acceptance or hosted production readiness. Public registration, client uploads, checkout and deployment remain closed or unverified.

## Refresh the quarterly market layer and replay current reports — 14 December 2026

The index now selects immutable [`2026-q4-2026-12-14.json`](../../sector_reports/quarterly/2026-q4-2026-12-14.json). Stats NZ's 10 December October migration release updates the provisional rolling-year estimate to 22,501 people (headline 22,500; 95% model interval ±1,700). The October release revises its September-year estimate to 20,767 from 22,611 in the earlier September-release vintage. The 13-point migration chart uses the October release vintage. The previous 9 December r5 snapshot is byte-for-byte unchanged.

Other latest periods remain September 2026 for CPI (3.7%), labour measures (unemployment 5.7%; annual LCI wage growth 2.1%), official ERP (5,372,400), and BFD; June 2026 for real GDP (+0.2% q/q; +1.7% y/y); 9 December 2026 for the OCR (3.0%); and October 2026 for merchandise trade (NZ$2.772bn monthly deficit). September BFD all-industry sales were NZ$214bn, up 8.3% year on year. All eight sector-scale entries retain exact periods, units, source identifiers and boundary caveats. Private-sector monetary measures remain turnover/scale proxies, not market capitalisation; the low-fit Education and Training comparator is not ECE market size. The 2025 ECE census remains the latest listed structural provider measure; no final 2026 structural factsheet or publication date is listed. The next review is 17 December for September-quarter GDP; November goods trade is scheduled for 18 December.

A fresh fictional upload-to-report replay matched 84 FY2024–FY2026 source-period rows, resolved six source conflicts, reconciled the scanned FX schedule, checked statement identities and regenerated both reports against the 14 December snapshot. The 41-page valuation and 26-page bank credit paper passed content, HTML and PDF audits. Base and downside scenarios were server-recomputed; a NZ$3,000 opening balance residual and its tolerance/status remained visible in both reports. Visual review of valuation pages 11–12 and 40–41 and credit pages 16–17 and 25–26 found no clipping or overlap. The curated-source ledger now shows the snapshot review date without inventing a midnight timestamp or a fixed NZST offset during daylight saving.

The focused market/sector suite passed **25 tests**, sample archive checks passed **9 tests**, and the full backend suite passed **1,286 tests with 1 skipped**. The existing Starlette/httpx `TestClient` deprecation warning remains. The sector-library review HTML was regenerated. Evidence: [`market refresh and report replay r1`](VERIFICATION-RESULTS-2026-12-14-market-refresh-source-to-report-r1.json).

This is synthetic regression evidence only. It does not establish unseen-SME accuracy or independent owner/adviser acceptance. Commercial, legal, reviewer-authority, privacy/retention, secure intake/delivery, hosted storage/recovery, and independent acceptance gates remain open; public registration, uploads, checkout and deployment remain closed or unverified.

## Refresh the quarterly NZ market-intelligence layer — 9 December 2026 post-release

The current index selects immutable [`2026-q4-2026-12-09-r5.json`](../../sector_reports/quarterly/2026-q4-2026-12-09-r5.json). After the morning source check, RBNZ raised the OCR from 2.75% to 3.0% on 9 December and said further increases are likely. September-quarter CPI remains 3.7%; RBNZ forecasts 4.3% December-quarter inflation. Stats NZ published Population measures 2025 as an initial technical release explicitly **not official statistics**. It is contextual only: the official ERP remains 5,372,400 at 30 September 2026.

The September 2026 BFD vintage, published 8 December, reports all-industry sales of NZ$214bn, up 8.3% year on year; the audited industry-series history runs September 2024 to September 2026, with 63 directly matched observations and a visible NZ$2m manufacturing-component reconciliation difference. All eight sector-scale entries remain nominal turnover/scale proxies. Industry boundaries and inter-industry sales limit comparability; the figures do not establish subject-company market share, addressable market, equity value or enterprise value. ECE structure still uses the 2025 census week (23–29 June 2025); no final 2026 structural factsheet or release date is listed. Education and Training turnover remains a low-fit comparator.

Latest source periods are September 2026 for CPI, labour measures, ERP, migration and BFD; June 2026 for GDP; October 2026 for goods trade; 9 December 2026 for the OCR decision; and 2025 census week for ECE structure. October migration is scheduled for 10 December, September GDP for 17 December, and November goods trade for 18 December. The latest date for 2026 ECE structural factsheets remains unavailable. The next national population estimate is scheduled for 17 February 2027.

The focused market/sector suite passed **25 tests**; the full backend suite passed **1,286 tests, with 1 skipped**. The review HTML was regenerated. The first full-suite run found two stale tests that expected the old index pointer; they were corrected to verify that archived December 8 samples keep their old snapshot while the index advances. Earlier snapshots remain unchanged: Dec 9 r2 SHA-256 `8c3b371a4efe637f691cd2fb16f47d50915b5000a6e246a3da4d0812ca54b720`, r3 `2de7ca9e56a41a0ceecdb749b076fcd1f0c979fe317f857dd1528288ad168282`, and r4 `f4af16d7b9b629559da0bb9f79478b9efdb4ce6370882aeea2f349613023b205`. Evidence: [`market snapshot r5`](VERIFICATION-RESULTS-2026-12-09-market-snapshot-r5.json).

**Private, manually reviewed pilot preparation — commercial launch is not approved.**
This document is maintained in the owning project. Any central output is a copy.

## Check the local enquiry draft and mobile sandbox copy — 9 December 2026

The supervised usability sandbox now states that email sending and live AI are
disabled, clarifies that a configured enquiry link opens only an unsent draft,
and distinguishes test-account actions from the closed public pilot. Its
responsive browser regression checks the notice and primary action at 320 px
and 390 px and verifies there is no horizontal overflow.

The configured-contact view at `http://127.0.0.1:3332` uses the owner-supplied
address from ignored local settings only. The contact-off sandbox remains
available at `http://127.0.0.1:3330`; both share the disposable synthetic-data
backend started for this testing session. Public-contact approval is off.
Three configured-contact browser checks passed, covering the sandbox notice,
the pre-addressed `mailto:` draft, and the enquiry instructions at mobile and
desktop widths. The contact-off sandbox regression passed separately. The
browser inspected the link only: no email application was opened and no
message was sent. Frontend typecheck, lint and `git diff --check` passed.

Evidence: [`local contact and sandbox responsive r1`](VERIFICATION-RESULTS-2026-12-09-local-contact-sandbox-responsive-r1.json).

The full development and production browser suites were rerun after this
change: each passed **102 tests with 5 configuration-gated skips** (107
discovered). All five gated paths then passed against the same production
build, giving passing evidence for **all 107 unique browser cases**. The
optimized build and contact-artifact audit passed; the full backend suite
passed **1,286 tests with 1 skipped**. See
[`current full-suite verification`](VERIFICATION-RESULTS-2026-12-09-current-full-suite-r1.json).

The second frontend is a development server bound to loopback only. These
checks do not approve public contact, send email, accept client data, or
establish commercial or hosted production readiness.

## Re-run current financial and backend regressions — 9 December 2026

The current financial extraction, reconciliation, OCR, scenario, valuation and
report-quality regression set passed **549 tests**. The full backend suite then
passed **1,286 tests, with 1 skipped**. Frontend TypeScript typecheck and ESLint
also passed. The backend run emitted one Starlette/httpx `TestClient`
deprecation warning; there were no test failures. Evidence:
[`current checkout regression r1`](VERIFICATION-RESULTS-2026-12-09-current-checkout-regression-r1.json).

## Trace every input used in derived EBITDA analysis — 9 December 2026

The backend can derive EBITDA using D&A from a supporting cash-flow
reconciliation and, for a pre-tax bridge, subtract reported interest income.
The owner-facing financial-analysis table previously omitted supporting
cash-flow D&A from its “Show source inputs” links; its net-profit bridge also
omitted interest income. The displayed ratio could therefore be opened without
all of its calculation inputs.

The source-link helper now follows the calculation hierarchy: prefer P&L D&A,
then use the identified supporting cash-flow D&A row, and include interest
income where the bridge uses it. The browser regression verifies all five
inputs and the source-page link for the supporting note. It passed (**1
Playwright test**); frontend typecheck and lint passed. Evidence:
[`derived EBITDA source links r1`](VERIFICATION-RESULTS-2026-12-09-derived-ebitda-source-links-r1.json).

This corrects traceability in the financial-analysis screen; it does not change
the EBITDA calculation or establish accuracy on unseen statements.

## Re-run the full development browser suite — 9 December 2026

The full browser suite passed (**101 passed, 5 configuration-gated skips; 106
tests discovered**) against an isolated development build and temporary E2E
database. It covered owner/adviser workspaces, statement review and conflict
gates, balance-sheet and cash-flow modeling, valuation and credit intake,
report status recovery, pilot disclosures, accessibility and mobile layouts.
The new EBITDA source-link regression passed within this run.

The five skips require separate configurations for password recovery, the
production contact-omission and private-pilot sign-in routes, the closed
checkout route, and the real-PDF conflict-review flow. Evidence:
[`full development browser r2`](VERIFICATION-RESULTS-2026-12-09-full-development-browser-r2.json).

The supplied email is used only to check the local private-pilot enquiry link,
which opens a pre-addressed email draft. No message was sent. Production
contact approval remains off. These scripted synthetic cases do not replace
independent owner/adviser sessions or establish accuracy on unseen statements.

## Re-run the standalone production browser suite — 9 December 2026

The isolated optimized build and contact-artifact audit passed; the unapproved
pilot address was not embedded in production output. The full standalone
browser suite passed (**101 passed, 5 configuration-gated skips; 106 tests
discovered**). It exercised the owner/adviser workspace, statement review,
editable financial scenarios, valuation and credit flows, report states,
accessibility and mobile layouts. The production contact-omission check passed,
and the new EBITDA source-link regression passed against the optimized build.

The five skipped cases require separate configurations for password recovery,
contact-enabled enquiry layout, private-pilot sign-in, closed checkout and real
PDF conflict review. All five were exercised separately in the preceding
current-worktree production gate run. Evidence:
[`full production browser r2`](VERIFICATION-RESULTS-2026-12-09-full-production-browser-r2.json).

This production run used synthetic business data and disabled public contact;
no message was sent. The source-link UI fix and production verification do not
establish unseen-statement accuracy or independent owner/adviser acceptance.

## Refresh the fictional valuation sample and current user-flow checks — 9 December 2026

A fresh fictional source-to-report replay matched all **84** expected statement-
period rows, resolved six source conflicts, reconciled three scanned FX effects,
and passed the content, HTML and PDF audits for the 41-page valuation and
26-page credit report. Base and downside scenario sheets reconciled; the
NZ$3,000 opening balance difference remained explicitly labelled within review
tolerance. Unpaid report release and regular download remained blocked.

The old valuation sample cover used a confidential-client label and implied a
review team and secure workspace that are not part of the current pilot offer.
The new public 41-page fictional sample is generated only from a passed
synthetic replay and now says that no client engagement or customer records are
represented. Its sample answers are marked fictional, and the model and
scenario limitations are visible. Content/PDF audits passed; visual review of
pages 1, 4, 23, 38, 40 and 41 found no clipping. The public and archived copies
share SHA-256
`5028a422c28e3b8a42c7fcd111d6832e4e0506eb12462ebd8e68e240e62bbe58`.
The homepage, `/pilot` and `/sample-guide` now link to this version; older
versioned samples were not overwritten. The report text was regenerated from
the same passed fictional replay and matched exactly. PDF timestamps and
document identifiers are created at write time, so the regenerated file's
binary hash varies. The source-gated generator is
[`generate_verified_public_valuation_sample.py`](../../scripts/generate_verified_public_valuation_sample.py).

The full development browser suite passed **100 tests, with 5
configuration-gated skips**, and no failures. The focused pilot marketing and
offer run passed **11 tests, with 2 configuration-gated skips**, including the
local mailto draft, desktop/mobile instruction placement, sample downloads,
operator-only enquiry route and closed intake/checkout. The isolated optimized
web build and contact-artifact audit passed; the supplied test address was not
embedded in production output. Frontend typecheck and lint passed. The full
backend suite passed **1,286 tests, with 1 skipped**; the market/sector suite
passed **25**, and the sample artifact suite passed **9** after the valuation
and credit dates/snapshot IDs were aligned in the reading guide. Against the
standalone build, sample/contact-off checks passed **10 tests with 3 gated
skips**; the operator sign-in proposal route passed separately with a reserved
`.invalid` contact. The production E2E case now skips when no approved public
contact is available.

Evidence: [`sample disclosure and current browser checks r1`](VERIFICATION-RESULTS-2026-12-09-sample-disclosure-r1.json).

The supplied address was used only to inspect a local enquiry draft; no mail
app was opened and no message was sent. Public-contact approval remains off.
This is still a closed preparation for a private, manually reviewed valuation
pilot. Secure record intake, privacy/retention and recovery approvals, reviewer
credentials and authority, commercial terms, hosted operations and independent
first-time owner/adviser acceptance remain open. Do not accept business records
or present the service as commercially ready until those gates are resolved.

## Prepare hands-on owner/adviser workflow sessions — 9 December 2026

The existing first-time-user protocol covered the public pages and fictional
reports, but not authenticated use of the business workspace. Added a separate
hands-on owner/adviser session plan for account setup, synthetic statement
upload, source review, financial analysis, editable scenarios, report status and
adviser business separation. Its only test environment is a new
loopback-bound E2E sandbox with disposable temporary storage; registration and
uploads are enabled there only, live mail/AI credentials are absent, and
stopping the launcher deletes that session's records and files.

The session plan and invitation draft are ready in
[`AUTHENTICATED-USER-SESSIONS.md`](AUTHENTICATED-USER-SESSIONS.md) and
[`USER-TEST-INVITATIONS.md`](USER-TEST-INVITATIONS.md). **No independent owner
or adviser session has been run. A disposable local sandbox smoke test passed:
`/health` and `/login` returned 200; a browser test registered a temporary
synthetic user, uploaded the bundled fictional conflicting-P&L PDF, and
completed extraction conflict review (**1 passed**). Local OCR regressions also
passed (**3 passed**). The temporary database/files were removed on Ctrl-C and
the sandbox ports closed.

The owner-supplied email was used only as the destination for the local
pre-filled mailto scope-enquiry draft. Homepage and `/pilot` checks passed on
desktop/mobile (**2 passed**); the mail app was not opened and nothing was
sent. Public-contact approval remains off and the address is absent from this
tracked evidence. See
[`authenticated usability sandbox r1`](VERIFICATION-RESULTS-2026-12-09-authenticated-usability-sandbox-r1.json).

These scripted checks do not substitute for participant feedback or permit
client record intake. The four independent owner/adviser sessions, commercial
terms, privacy, secure intake and hosted-operation approvals remain open.

## Extend the AFT replay to a supporting D&A schedule — 9 December 2026

The AFT annual-report replay now reads the separately titled cash-flow
reconciliation on printed page 72 (PDF page 74). It sums the exact source lines
“Depreciation”, “Depreciation ROU assets” and “Amortisation” to NZ$2.669m for
FY2025 and NZ$2.013m for FY2024. With matched operating-profit periods, the
model derives EBITDA of NZ$20.317m and NZ$26.248m. The note is kept outside
cash-flow activity totals and labelled as supplemental source data, not a P&L
subtotal or cash-flow activity. Period/currency mismatch checks and P&L D&A
priority have focused regressions.

A fresh application-route credit replay matched all 47 specified source rows;
the generated 24-page report passed HTML and PDF text audits including the
exact captions, source period, filename, PDF page and EBITDA caveat. The full
backend suite passed **1,284 tests, with 1 skipped**. Evidence:
[`AFT public report replay r2`](VERIFICATION-RESULTS-2026-12-09-aft-public-report-replay-r2.json).

The valuation route was not generated from this listed-company report. This
replay does not establish accuracy on unseen SME statements, independent owner
or adviser acceptance, or hosted production readiness. Commercial, privacy,
secure-intake and hosted-operation gates remain open.

## Test an official annual report through the reader and credit compiler — 9 December 2026

An isolated upload-to-report replay used AFT Pharmaceuticals' official FY2025
Annual Report, released on 22 May 2025. The source covers years ended 31 March
2025 and 2024, with the balance sheet as at those dates, and presents NZD in
thousands. All **47 specified FY2025/FY2024 P&L, balance-sheet and cash-flow
rows** matched the source within NZ$1 after unit normalization. The review had
no unresolved value or source-line conflicts; the credit paper generated as a
23-page PDF and its HTML audit passed. Source and execution details are in
[`AFT public report replay r1`](VERIFICATION-RESULTS-2026-12-09-aft-public-report-replay-r1.json).

This real-source test exposed and corrected the annual-period-heading reversal,
the risk of mapping total comprehensive income to NPAT, missing cash-flow
captions, right-of-use assets being merged into owned fixed assets, and the
singular “Related party loan” being omitted from current debt. The report now
shows the NZ$2.771m FY2025 right-of-use asset separately and excludes it from
NTOA and borrowing-base proxies. Its existing classified borrowing total
includes NZ$1.811m current debt and NZ$28.186m non-current debt, including lease
liabilities. Separate finance income and finance gains remain visible, and a
PBT-based EBITDA bridge is withheld when those items are reported.

Combined trade-and-other receivables/payables remain explicitly combined and
are excluded from pure AR/AP, working capital, NTOA and borrowing-base
calculations until broken down. The generated credit draft still needs business
and lender context: its information review is `needs_information` with 0 of 14
business-context items answered. A completed generation status is not a final
credit assessment. The valuation route was not exercised because the source
review did not produce a valuation-ready EBITDA basis; no valuation was
inferred. The annual report is from a listed pharmaceutical issuer, so this
single public-source run does not establish accuracy on unseen SME accounts.

Focused statement, metric, reconciliation, ingestion, valuation and report
prompt tests passed (**346**); the full backend suite passed (**1,275 passed,
1 skipped**). One existing Starlette/httpx deprecation warning remains.
No customer data, email, payment, deployment, commit or push was used.
Independent owner/adviser acceptance and the commercial, privacy, secure-intake
and hosted-operation gates remain open.

## Keep long business names visible in generated PDFs — 9 December 2026

Visual review found the valuation PDF running header truncated a long company
name at a fixed 82-character limit even when the A4 line had room. The renderer
now fits the label to the actual header width and reserves space for the
right-side demo warning. A regression checks full-name rendering when it fits
and safe truncation when the measured width is constrained.

The rendering suite passed (**47 tests**) and the full backend suite passed
(**1,272 passed, 1 skipped**). A fresh synthetic upload-to-report replay
matched 84 statement-period rows, reconciled six source conflicts and three
scanned-FX effects, and passed content/HTML/PDF audits for the 41-page
valuation and 26-page credit paper. Visual checks confirmed the complete
synthetic business name in both report headers and clear scenario appendices.
Evidence: [`PDF header rendering r1`](VERIFICATION-RESULTS-2026-12-09-pdf-header-rendering-r1.json).

This remains synthetic report verification and does not establish accuracy
on unseen statements or independent owner/adviser acceptance.

## Continue financial-model and market checks — 9 December 2026

At the 09:15 NZDT source check, before the scheduled releases, the index still
pointed to [`2026-q4-2026-12-09.json`](../../sector_reports/quarterly/2026-q4-2026-12-09.json). The post-release current snapshot is now
[`2026-q4-2026-12-09-r5.json`](../../sector_reports/quarterly/2026-q4-2026-12-09-r5.json), documented above. The earlier check confirmed that the September 2026
BFD release published on 8 December is the latest BFD vintage; the 9 December
Stats NZ Population measures 2025 release was scheduled for noon and the
RBNZ MPS/OCR decision for 2pm. Neither release had occurred at the recheck
time, so the immutable snapshot was retained with its pending-release notes.
The 2025 ECE census remains the latest listed provider-structure measure, with
no 2026 factsheet publication date listed. The sector review HTML was
regenerated.

The scenario and historical financial metrics suites passed (**70 tests**),
the quarterly market and sector suites passed (**25 tests**), and the full
backend suite passed (**1,271 passed, 1 skipped**). Frontend typecheck and lint
passed. The local enquiry-link checks passed (**2 browser tests**), the sample
scenario checks passed (**2**), and the authenticated editable owner-scenario
workflow passed (**1**). The supplied address was tested only in the local
enquiry draft; no mail app was opened and no email was sent. Evidence:
[`model-market recheck r1`](VERIFICATION-RESULTS-2026-12-09-model-market-recheck-r1.json).

These synthetic checks do not establish accuracy on unseen statements or
replace independent owner/adviser acceptance. Secure intake, approved terms,
reviewer authority and hosted operations remain open before accepting client
records or opening the pilot.

## Verify the current standalone production build — 9 December 2026

The isolated optimized build and pilot-contact audit passed. Its full standalone
browser suite passed **100 tests, with 5 configuration-gated skips** and no
failures. Each skipped case then passed against the same build in the required
isolated configuration: password recovery with intercepted APIs, enquiry
layout and operator sign-in with a reserved `.invalid` contact, conflicting-P&L
PDF review, and closed checkout. The unapproved-contact omission test passed
in the default production suite with public contact approval off. Together,
the default and isolated runs cover **all 105 unique browser cases**. Evidence:
[full production browser r1](VERIFICATION-RESULTS-2026-12-09-full-production-browser-r1.json).

The app remains closed to customer records and checkout. All browser accounts
and statements were synthetic; no email was delivered. These checks do not
replace independent owner/adviser sessions or validate unseen SME statements.

## Rerun the full development browser suite — 9 December 2026

The current worktree passed the full development Playwright suite: **100
passed, 5 configuration-gated skips**, with no failures. Coverage includes the
accessibility check, desktop/mobile pages, owner and adviser workspaces,
statement review, editable cash-flow and balance-sheet scenarios, valuation
and credit intake, report viewing, and operator review/release controls. The
five isolated configuration paths remain gated in this run. The current
isolated production build and pilot-contact artifact audit also passed. See
[full development browser r1](VERIFICATION-RESULTS-2026-12-09-full-development-browser-r1.json)
and [secure-intake copy r1](VERIFICATION-RESULTS-2026-12-09-secure-intake-copy-r1.json).

The enquiry link was inspected locally only; no email was sent. Browser
automation uses synthetic statements and does not replace first-time owner or
adviser acceptance.

## State the private pilot cannot accept financial records yet — 9 December 2026

A copy review found that the homepage and private-pilot proposal said the
operator would arrange or coordinate secure statement intake, although approved
secure intake, access, privacy, retention and backup arrangements remain open.
The homepage, FAQ, proposal and sample guide now state that the pilot cannot
accept financial records yet. Enquiry email is scope-only; visitors are told
not to email or attach statements, client information or credentials. Later
analysis steps are conditional on the required channel and engagement being
approved.

The focused marketing and pilot browser suites passed (**11 passed, 2
configuration-gated skips**); frontend typecheck and lint passed. No financial
records were used or accepted and no email was sent. Evidence:
[secure-intake copy r1](VERIFICATION-RESULTS-2026-12-09-secure-intake-copy-r1.json).

This copy correction does not approve a secure intake service, replace
first-time owner/adviser sessions or authorize accepting records.

## Keep exact periods in the compiled credit forecast — 9 December 2026

A fresh source-to-report replay exposed a duplicated FY2026 credit forecast
header (`Year ended 31 March 2026 - Year ended 31 March 2026`). The report
builder had appended source-period detail even when it already matched the
display header. It now emits that date once and still retains differing source
cutoffs when P&L lines do not align. The verifier was also updated to assert
the exact source headers instead of indexing report rows by the shorter
normalized fiscal-year keys.

The regression passed in the focused report-prompt suite (**62 tests**). The
fresh synthetic PDF-to-report replay matched **84** expected FY2024–FY2026
statement rows, reconciled the scanned FX schedule, generated and audited the
41-page valuation and 26-page credit reports, and confirmed the exact credit
forecast periods. Base and downside scenarios retained the deliberate
NZ$3,000 balance-sheet difference as `within_review_tolerance`, with the
difference and threshold shown in both reports. The full backend suite passed
**1,271 tests, with 1 skipped** and one existing Starlette/httpx deprecation
warning. Evidence: [credit period-label replay r1](VERIFICATION-RESULTS-2026-12-09-credit-period-label-r1.json).

The source-to-report replay uses fictional statements. It does not establish
accuracy on unseen SME records or replace independent owner/adviser acceptance.

## Recheck the quarterly NZ market-intelligence layer — 9 December 2026

At the 08:02 NZDT cut-off, the index pointed to immutable
`2026-q4-2026-12-09.json`; that file remains an unchanged historical snapshot.
After the scheduled releases, the index advanced through post-release revisions
to current immutable `2026-q4-2026-12-09-r5.json` (see the post-release section
at the top of this document). The sector-research review page was regenerated. The earlier 8 December r3 snapshot remains byte-for-byte unchanged
(SHA-256
`92b00e7bbec372c79350400701b31bb11571ee10779ac0eb7f9e63a95aeda127`).

The retained source periods are September 2026 for CPI, labour measures,
population, migration and Business Financial Data; June 2026 for GDP; October
2026 for goods trade; and 2025 census week for ECE structure. BFD sales and the
industry series remain nominal sector-turnover/scale proxies, not company
market size or value; broad industry boundaries and inter-industry sales remain
explicit caveats. The Education and Training BFD series remains a low-fit ECE
comparator.

At the snapshot cut-off, the 9 December 2pm RBNZ decision was still pending.
The report layer labels 2.75% on 28 October as the prior published OCR and
shows the pending-period warning. Stats NZ's noon release of Population
measures 2025 was also still pending; no value was inferred from it. The next
review is 10 December for the migration release. September GDP and November
trade remain scheduled for 17 and 18 December. The ECE 2026 structural
factsheet publication date remains unavailable.

The focused market and sector tests passed (**25**); the full backend suite
passed (**1,270 passed, 1 skipped**). The marketing browser specification
passed **10** tests with **1** production-only gate skipped, including the
locally configured pilot enquiry link; no email app was opened and no message
was sent. Evidence:
[market snapshot r1](VERIFICATION-RESULTS-2026-12-09-market-snapshot-r1.json).

## Withhold incompatible P&L lines in valuation compilation — 9 December 2026

A valuation-table review found that a revenue/sales alias conflict could be
silently resolved in favour of one caption, and that EBITDA margin could be
calculated across different year ends or currencies even when the table header
said the source periods were mixed. The performance table now applies the
source value, currency and period checks used by the ratio table. It shows
`Review source lines`, `Not comparable` or `Currency mismatch` as applicable,
retains individually usable statement values, and adds a `Source-period detail`
row when source periods or currencies differ. Derived P&L bridges are withheld
when their inputs cannot be combined safely. Valuation prompt instructions now
preserve these statuses and prevent an incompatible margin narrative.

Focused valuation, prompt, report-validation, quality and rendering tests
passed (**455**). The full backend suite passed (**1,270 passed, 1 skipped**;
one existing Starlette/httpx deprecation warning). Frontend typecheck and lint
passed. The isolated optimized production build and pilot-contact artifact
audit passed. The first build attempt exposed duplicate Next.js cache-life
declarations from stale generated E2E type directories in `tsconfig.json`;
those stale output paths were removed, and the clean isolated build passed.
Evidence: [P&L source compatibility r1](VERIFICATION-RESULTS-2026-12-09-pnl-source-compatibility-r1.json).

These checks use synthetic inputs and do not establish accuracy on unseen
business statements. On 9 December, the full development and standalone
production browser suites each passed **100 tests with 5 gated skips**. The
conflicting-P&L extraction gate, production pilot sign-in, fake-SMTP password
recovery and closed-checkout gates each passed separately against the current
worktree/build. No customer records, email delivery, payment, deployment,
commit or push occurred. The owner-supplied email remains a local enquiry-link
test destination only. Evidence:
[current browser readiness r1](VERIFICATION-RESULTS-2026-12-09-current-browser-readiness-r1.json).

## Recheck the quarterly market-intelligence layer — 8 December 2026 revision 3

The quarterly index now points to immutable snapshot
2026-q4-2026-12-08-r3. Revision 3 adds no numeric change from the same-day
revision 2; the earlier file remains unchanged (SHA-256
3485a30c4cbab7025e10ca845a9f5f274fc2fd8fa3ca4a3e486a142ecb5e3aed). The
official source pages and publication calendar were rechecked, and the sector
research review HTML was regenerated from the new index.

The current source periods remain September 2026 for CPI, unemployment, LCI
wages, net migration, population and Business Financial Data; June 2026 for
GDP; October 2026 for merchandise trade; and the 28 October 2026 RBNZ OCR
decision. The 8 December BFD vintage reports all-industry sales of NZ$214
billion, up 8.3 percent year on year. The seven broad industry turnover
proxies retain their September 2026 quarter and nine-quarter chart histories.
They remain nominal sector-scale measures, with industry-boundary and
inter-industry-sales caveats; they do not establish company market share,
addressable market, equity value or enterprise value.

ECE remains based on the 2025 census week (23–29 June 2025): 4,390 licensed
services, 193,033 children attending, 33,712 teaching staff and 82 percent
education-and-care occupancy. Education Counts has not listed a 2026 structural
factsheet or release date. The broad Education and Training turnover series
remains a low-fit comparator. The snapshot also retains the scheduled 9
December OCR decision, 10 December October migration release, 17 December
September GDP release and 18 December November goods-trade release.

The focused market-intelligence and sector-library suite passed **25 tests**;
the full backend suite passed **1,249 tests, with 1 skipped** and one existing
Starlette/httpx deprecation warning. Evidence:
[market snapshot r3](VERIFICATION-RESULTS-2026-12-08-market-snapshot-r3.json).

## Interactive sample-model browser walkthrough — 8 December 2026

A local browser replay opened the homepage and sample guide, loaded the
fictional three-year cash-flow and balance-sheet model, and switched between
its base and downside cases. Revenue, cash and coverage outputs changed under
the stated downside assumptions; all three projected balance checks remained
NZ$0 in both cases. The sample period and matching opening balance-sheet date
were visible. Evidence:
[`sample-model browser r1`](VERIFICATION-RESULTS-2026-12-08-sample-model-browser-r1.json).

The first load was attempted while only the frontend was running and displayed
the retry state. Starting the disposable E2E backend and retrying loaded the
model. The frontend-only preview therefore needs the documented backend; this
is not a statement-reading or model-calculation failure. Inputs were fictional,
and no account, record or email link was used. This internal walkthrough is not
independent owner/adviser acceptance.

## Remove partial API-key previews from admin settings — 8 December 2026

The admin settings API previously returned the first and last characters of a
configured OpenAI key. The response now reports only whether a live key is
configured, and the settings page displays that boolean state without a key
fragment. Regressions cover both a configured synthetic key and the E2E
placeholder. The private-pilot settings write remains blocked; non-pilot
settings persistence remains local-development-only. Focused admin tests passed
(**25**), the full backend suite passed (**1,249 passed, 1 skipped**), and
frontend typecheck and lint passed. The isolated Playwright admin workflow also
passed (**1 test**), including a browser assertion that the E2E placeholder is
not rendered. Evidence:
[`admin key scrubbing r1`](VERIFICATION-RESULTS-2026-12-08-admin-key-scrubbing-r1.json).

This removes a partial secret disclosure from the settings response; it does
not create a hosted secret manager or establish production readiness.

## Improve the scenario appendix in the current sample reports — 8 December 2026 revision 2

Visual review of the latest synthetic valuation and credit PDFs found two
readability issues in the optional scenario appendix: the same general
forecast/valuation limitation appeared twice, and long sensitivity labels sat
too close to the case values. The report generator now emits the general scope
limitation once, while retaining the unaudited-management-input caveat and
specific model warnings. The shared PDF renderer gives measure labels more
space without narrowing the base/downside values. The refreshed 41-page
valuation and 26-page credit samples were visually reviewed; the columns scan
cleanly and the duplicated limitation is gone. New revision 2 sample files are
linked from the homepage, pilot proposal and sample guide. The previous 8
December revision 1 remains unchanged. Focused scenario, rendering, report
validation and public-sample tests passed (**160 passed**). The full backend
suite passed **1,249 tests with 1 skipped**; typecheck and lint passed. The
updated isolated production build passed its contact audit, and the full
production browser suite passed **100 tests with 5 expected gated skips** and
no failures. Evidence:
[`sample parity r2`](VERIFICATION-RESULTS-2026-12-08-sample-parity-r2.json).

The refreshed reports use fictional inputs. This is a presentation correction;
it does not verify unseen-statement accuracy or independent owner/adviser
usability.

## Replay statement reading, scenario modeling and both report routes — 8 December 2026

A fresh synthetic end-to-end replay on the current build processed two annual
statement PDFs and an image-only cash-flow/FX schedule through upload, local
extraction, owner review, reconciliation, modeling, valuation and credit-paper
generation. All **84 expected source-period rows** matched; six source conflicts
were resolved; and the FY2024–FY2026 FX effects reconciled. The valuation and
credit reports passed their content/HTML/PDF audits at 41 and 26 pages. The
server recomputed base and downside scenarios and retained the deliberate
NZ$3,000 balance-sheet differences as `within_review_tolerance`, with the
applicable tolerance visible in both report appendices. Unpaid release and
pre-release downloads remained blocked. Evidence:
[`current source-to-report replay r1`](VERIFICATION-RESULTS-2026-12-08-active-goal-source-to-report-r1.json).

This is repeatable synthetic evidence, not accuracy evidence for unseen SME
statements or independent owner/adviser acceptance. The four planned
first-time-user sessions and the commercial, privacy and hosted-operation gates
remain open.

## Refresh current sample reports from the September-quarter market data — 8 December 2026

The report narrative repeated macro figures already shown in the sourced
indicator table. It is now shorter and separates the economy summary from
valuation and credit implications. A new immutable snapshot revision,
`nz-market-intelligence-2026-q4-2026-12-08-r2`, records this copy change;
source observations are unchanged and the 8 December r1 snapshot is retained.

A fresh fictional upload-to-report replay used the current snapshot and an
8 December valuation date. All 84 expected FY2024–FY2026 statement rows
matched, six source conflicts were resolved, financial checks and base/downside
scenario balance sheets tied, and the valuation and credit HTML/PDF audits
passed. The 41-page valuation and 26-page credit paper were visually reviewed;
the shorter market narrative and charts are readable without clipping. The
homepage, pilot proposal and sample guide now link to new 8 December r1 sample
PDFs. The 7 December r1/r2 and earlier PDFs remain unchanged. Evidence:
[`sample parity r1`](VERIFICATION-RESULTS-2026-12-08-sample-parity-r1.json).

The focused market, sector, pilot and sample-artifact suite passed **48 tests**;
the full backend suite passed **1,247 tests with 1 skipped**. Frontend
typecheck, lint, isolated production build and contact audit passed. Two
production-browser checks confirmed the dated PDFs load through the homepage,
pilot and sample-guide routes while uploads and checkout remain closed.

The samples are entirely fictional and do not establish unseen-statement
accuracy or independent owner/adviser usability. No customer email was sent,
no customer record or payment was used, and no deployment occurred. Public
registration, uploads and checkout remain closed.

The updated build's full isolated production browser suite passed **100 tests**
with **5 expected configuration-gated skips** and no failures. Coverage included
accessibility, owner/adviser workflows, statement review, cash-flow and balance-
sheet modeling, report routes, admin review and responsive layouts. The separate
local-contact regression passed **2 tests** with the owner's supplied address
set only in a loopback development runtime; it checked the prepared enquiry
link and safety copy without opening an email app. The same link regression
passed using the ignored local setting with the shell variable unset (**1 test**).
Production contact approval remains off. Evidence: [`current-build browser and local-contact checks r1`](VERIFICATION-RESULTS-2026-12-08-browser-and-contact-r1.json).

## Recheck the scenario model and current acceptance evidence — 7 December 2026

I reviewed the cash, debt, working-capital, tax, distribution and selected
balance-sheet roll-forwards. The key identities agree, and the model withholds
the selected balance sheet when negative cash or an invalid schedule would
otherwise imply unsupported funding. The focused scenario, financial-metric,
scanned-statement and public sample-scenario tests passed (**74 passed**),
including the deterministic 500-case assumption-boundary stress test. No model
code change was warranted.
Evidence: [`scenario review r1`](VERIFICATION-RESULTS-2026-12-07-scenario-review-r1.json).

The default E2E upload path inserts canned rows and must not be counted as
statement-reading evidence. The separate fixture-ingestion path uses local
extraction; E2E mode disables sending statement contents to OpenAI. The
existing independent-session protocol covers the public pages and fictional
samples, not authenticated owner/adviser workflows. Independent sessions
remain unrun.

I attempted a fresh production accessibility/responsive rerun for the refreshed
sample build, but the local environment denied binding its disposable backend
port before any test started. The earlier 104-case browser record and the two
focused development-mode sample-route checks remain separate evidence. This
attempt adds no browser pass. No launch or extraction-accuracy claim is based
on it.

## Opening-balance review and full browser regression — 7 December 2026

The extraction-review UI now has a browser regression confirming that an
opening balance is displayed with its source date (for example, “As at 1
January 2024”) rather than the internal `ASAT:2024-01-01` key. The focused
browser regression passed (**1 test**). The full isolated Playwright suite
passed **100 tests**, with **5 configuration-gated skips** and no failures
across desktop and mobile projects. Coverage includes owner and adviser
workspaces, statement upload and source review, balance-sheet and cash-flow
analysis, editable scenarios, valuation and credit intake, report viewing,
operator review, accessibility and responsive layouts. Frontend TypeScript
typecheck and lint passed. Evidence:
[`opening-balance and browser regression r1`](VERIFICATION-RESULTS-2026-12-07-opening-balance-browser-r1.json).

The five skips require isolated settings for fake-SMTP password recovery,
production-only contact auditing, private-pilot sign-in, closed checkout, and
real ingestion of the synthetic conflicting-P&L PDF. The E2E run used a
temporary database and synthetic records; no email, payment, customer data or
deployment was involved. This automated coverage does not replace independent
owner/adviser usability sessions or prove accuracy on unseen statements.

## Recheck report compilation and clarify net-cash leverage — 7 December 2026

Visual review of a fresh synthetic valuation and credit report found that a
negative net debt / EBITDA ratio could be mistaken for negative leverage when
closing cash exceeds debt. The report appendix now labels the measure
“Closing net debt / EBITDA (negative = net cash),” matching the interactive
scenario. The debt and cash figures and ratio calculation are unchanged. A
regression confirms the ratio remains negative in a net-cash case and that
the appendix explains its meaning.

After the change, the full backend suite passed **1,240 tests**, with **1
skipped**. A fresh upload-to-report replay matched all **84** expected
FY2024–FY2026 statement rows, resolved six source conflicts, reconciled the
three scanned FX amounts, and passed the valuation content/HTML/PDF audits
and credit HTML/PDF audits for the 41-page valuation and 26-page credit paper.
The $3,000 opening balance-sheet residual and its review tolerance remained
visible. Rendered scenario and
warning pages were inspected for both reports; the new label fits without
clipping or overlap. Evidence:
[`post-fix source-to-report replay r2`](VERIFICATION-RESULTS-2026-12-07-current-code-source-to-report-r2.json).
The final full-suite result is recorded in
[`full backend suite r2`](VERIFICATION-RESULTS-2026-12-07-full-backend-r2.json).

The replay used fictional statements and a private temporary output folder.
No client data, email, payment or deployment was involved. Automated tests do
not replace independent owner/adviser sessions or verify unseen statements.

## Refresh the versioned valuation and credit samples — 7 December 2026 revision 2

The homepage, `/pilot` and `/sample-guide` now link to new immutable samples
generated through the current evidence-mode upload and report routes. The
41-page valuation and 26-page credit paper use snapshot
`nz-market-intelligence-2026-q4-2026-12-07`; their three-year scenario balance
checks are zero. The scenario label now explains that negative net debt / EBITDA
means net cash. The r1 sample files and 5 December versions remain unchanged;
SHA-256 hashes and public/archive parity are recorded in
[`sample parity r2`](VERIFICATION-RESULTS-2026-12-07-sample-parity-r2.json).

The sample-artifact and scenario regressions passed (**44 tests**); the full
backend suite passed **1,240 tests with 1 skipped**. Frontend typecheck and lint
passed, as did an isolated production build with the enquiry contact unset and
the contact-artifact audit. A scan found no local test contact in that build.
Two focused Playwright checks confirmed both sample routes return PDFs and the
sample guide explains the net-cash ratio. Valuation pages 40–41
and credit pages 25–26 were rendered and visually checked. Every page has a
synthetic watermark; neither PDF contains an email address or an unreleased
operator-preview marker.

These are fictional examples. No contact message, payment or deployment
occurred. Independent business-owner and adviser usability sessions, service
terms, reviewer authority, privacy decisions and hosted operations remain open.

## Public audited statement extraction stress test — 7 December 2026

An external public-source replay caught a material statement-reading error in the 156-page [NZX Annual Report 2025](https://downloads.ctfassets.net/m5mydry9e35f/5q9AYrKagg8ReHkRG6gkWb/6f179a0625c195caf5832762d22a5704/NZX_2025_Annual_Report.pdf). The reader had selected the Note 8 restatement schedule on page 98 instead of the Group Income Statement on page 84, mapped “Previously reported / Adjustments / Restated” amounts to year columns, and missed the Group Statement of Financial Position on page 86. A page 23 market summary denominated in millions also caused a false scale conflict with the audited statements in $000.

The parser now accepts scoped Group/Consolidated/Company statement titles, prefers Group statements when both group and company pages are present, excludes restatement reconciliation schedules, and uses aligned day/month/year headers for balance-sheet columns. The opening 1 January 2024 balance remains a separate `ASAT:2024-01-01` period and appears before year-end balances in the historical model. A footnote number attached to “Operating earnings (EBITDA)2” no longer prevents EBITDA classification. The replay recovered revenue of 128,948 / 120,122, EBITDA of 51,689 / 46,549, cash of 32,055 / 28,825 / 24,670, total assets of 277,389 / 282,434 / 276,470, and operating cash flow of 39,492 / 35,887 for the source periods shown in the report, all in NZD thousands. Currency and scale are identified as NZD and thousands, with no conflict. Evidence: [`NZX statement parser r1`](VERIFICATION-RESULTS-2026-12-07-nzx-statement-parser-r1.json).

Focused financial extraction, reconciliation and model checks passed **156 tests**; the full backend suite passed **1,237 tests with 1 skipped**. Frontend typecheck and lint passed. This covers one public audited report and synthetic regressions; unseen business-owner statements and independent adviser review remain unverified.

## Second audited statement parser replay — 7 December 2026

A replay of Ryman Healthcare Limited's audited Consolidated Financial
Statements for the year ended 31 March 2025 found a second material reader
failure. Its PDF text layer splits the current and comparative year headings
across lines. The parser omitted the FY2025 column or assigned a comparative
amount to the current year, missed the `$000` scale because a note repeated a
cash-flow heading without a unit row, failed to map the report's net operating,
investing and financing cash-flow subtotals, and dropped comparative
`(restated)` labels.

The parser now reconstructs split columns only when the year count matches the
repeated `$000` column markers, retains restatement labels only when all
comparative columns are marked, and ignores an unmarked duplicate heading only
when the same statement type has an explicit unit elsewhere. The actual
93-page PDF replay recovered FY2025/FY2024 revenue of 760,695/689,886; cash of
17,658/41,809/27,879; total assets of 12,063,362/11,903,502/11,451,438; and
operating cash flow of 410,250/595,261, all in the report's `$000` unit. The
2024 and 2023 balance-sheet comparatives and 2024 income and cash-flow
comparatives remain labelled restated. Because the statements use only a bare
dollar sign, currency is left unknown. Source: [Ryman Healthcare Consolidated
Financial Statements, 31 March 2025](https://www.rymanhealthcare.co.nz/hubfs/Investor%20Centre/Annual%20and%20interim%20reports/Ryman%20Healthcare%20Limited%20-%20Consolidated%20Financial%20Statements%20-%2031%20March%202025.pdf), approved for issue 28 May 2025. Evidence:
[`Ryman statement parser r1`](VERIFICATION-RESULTS-2026-12-07-ryman-statement-parser-r1.json).

The focused extraction, reconciliation and readiness suite passed **152
tests**. The full backend suite passed **1,241 tests with 1 skipped**. This
adds evidence for a second public audited report; it does not establish
accuracy on unseen owner-prepared statements or replace independent owner and
adviser review. Full-suite record: [`full backend suite r3`](VERIFICATION-RESULTS-2026-12-07-full-backend-r3.json).

## Preserve sparse balance-sheet rows and reported borrowings — 7 December 2026

A follow-up audit of the same report found two balance-sheet errors. The FY2025
inventory cell was blank, but the Note-column number `13` was treated as NZ$13k.
The explicit `Interest-bearing loans and borrowings` row was left unmapped,
understating recognized debt. The reader now uses the explicit Notes header to
keep a likely footnote number out of a blank period, while retaining small
financial amounts when no Notes column is present. The reported borrowings
caption maps to total interest-bearing debt; the separately disclosed
`Occupancy advances (non-interest bearing)` remain unmapped to debt, and lease
liabilities remain a separate maturity-unspecified line.

The 93-page PDF was reprocessed through the full ingestion path with OCR. It
kept FY2025 inventory missing, mapped borrowings to 1,682,552 / 2,546,947 /
2,330,950 and retained the non-interest-bearing advances separately, all in
`$000`; currency remains unknown. The 292 focused extraction, reconciliation,
financial-metric, readiness and valuation tests passed. The full backend suite
passed **1,242 tests with 1 skipped**. Evidence:
[`Ryman statement parser r2`](VERIFICATION-RESULTS-2026-12-07-ryman-statement-parser-r2.json)
and [`full backend suite r4`](VERIFICATION-RESULTS-2026-12-07-full-backend-r4.json).

This is a second report-specific parser review. It does not validate unseen
owner-prepared statements or replace an owner/adviser checking the extracted
source lines before a report is used.

## Audited P&L compilation and currency declaration review — 8 December 2026

A further review against Ryman's audited consolidated income statement found
that its PBT, tax and NPAT captions were unmapped, and that `Total expenses`
could overwrite the separate `Operating expenses` subtotal. It also showed
that an unqualified PBT-to-EBITDA bridge would carry the separately reported
fair-value movement into EBITDA. The source's Note 1 explicitly states that
the information is presented in thousands of New Zealand Dollars; the earlier
header-only review had left currency unknown because the statement tables use
a bare `$`.

The reader now maps the earnings captions and separate fair-value, impairment,
imputed-interest and total-expense lines. It keeps the broad total separate
from operating expenses when both are shown, repairs the source's wrapped
fair-value and imputed-interest labels and Note 3 references, and recognizes
the explicit NZD presentation note. It withholds derived EBITDA when the
period contains a separately reported fair-value movement or imputed interest
income/charge, with a review warning. It does not infer adjusted EBITDA from
Ryman's non-GAAP PBTF measure. The official PDF was fetched to temporary
storage and its SHA-256 matched the previous review. The current full 93-page
ingestion replay recovered both years' imputed-interest income and charge,
kept the Note 3 reference out of those amounts, and recovered the P&L, balance
sheet and cash-flow values and periods recorded in the evidence. The associated
source-based model regression also asserts that gross debt / EBITDA stays
unavailable when this bridge is withheld. See
[`Ryman statement parser r3`](VERIFICATION-RESULTS-2026-12-08-ryman-statement-parser-r3.json).

The focused extraction, reconciliation, metric, readiness and valuation suite
passed **293 tests**. The full backend suite passed **1,243 tests with 1
skipped**. Evidence:
[`full backend suite r5`](VERIFICATION-RESULTS-2026-12-08-full-backend-r5.json).

This report-specific review does not validate unseen SME statements or replace
independent owner and adviser acceptance.

## Local private-pilot enquiry draft check — 8 December 2026

The homepage and pilot proposal were checked in Chromium with the owner-supplied
address configured in ignored local settings. Both routes produced the same
prefilled scope-enquiry link, including the no-records-or-credentials warning.
No email app was opened and no email was sent. This validates the local draft
link only; it does not approve a public production contact. Evidence:
[`local enquiry test r1`](VERIFICATION-RESULTS-2026-12-08-private-pilot-enquiry-local-r1.json).

## Current frontend and owner/adviser workflow regression — 8 December 2026

Frontend typecheck, lint and standalone production build passed; the production
contact-artifact audit found no unapproved public contact address. The full
development and standalone production browser suites each passed **100 tests**
with **5 configuration-gated skips** and no failures. The operator-only
private-pilot sign-in-to-proposal gate also passed separately (**1 test**).
The suites cover account separation, report intake and viewing, source review,
balance-sheet and cash-flow analysis, editable scenarios, valuation and credit
flows, accessibility, responsive layouts and operator review. Evidence:
[`current frontend readiness r1`](VERIFICATION-RESULTS-2026-12-08-current-frontend-readiness-r1.json).

The supplied email was used only to inspect a local enquiry draft; no email was
sent. The tests used synthetic records and disposable E2E stores. They do not
establish unseen-statement accuracy or independent owner/adviser acceptance.
Registration, customer uploads and checkout remain closed; hosted operations,
legal terms, privacy and retention decisions, secure intake and reviewer
authority still need resolution before a customer pilot.

## Ryman credit maturity disclosure and cash-flow checks — 8 December 2026

A source-page replay of the audited Ryman statements confirmed that operating,
investing and financing cash flows tie to net cash movement for FY2025 and
FY2024 restated; the same movement ties consecutive closing cash balances, and
total equity plus liabilities ties to assets. The source reports aggregate
interest-bearing debt without current/non-current principal balances. Its
contractual maturity note includes interest and other financial liabilities,
so those cash flows are not used as principal buckets.

The credit-readiness screen now warns that the aggregate debt maturity split
has not been established. The compiled credit balance-sheet table carries the
same limitation and directs reviewers to the borrowings notes and current
lender schedule. The new source transcriptions and code passed the full backend
suite (**1,245 passed, 1 skipped**). Evidence:
[`Ryman credit maturity r1`](VERIFICATION-RESULTS-2026-12-08-ryman-credit-maturity-r1.json).

This review concerns one listed company and does not establish accuracy on
unseen SME statements. A final Ryman PDF was not generated; independent
owner/adviser acceptance remains outstanding.

## Current valuation and model checks — 7 December 2026

The current official Damodaran regional beta workbook's 96 industry and
aggregate rows matched the pinned JSON snapshot. The companion workbook's
4,278 regional company records also matched by source row and all eight fields,
with no missing, extra or changed members. Both downloaded file hashes differ
from their imported hashes; the original XLS bytes are not retained, so those
original hashes cannot be independently reproduced. No beta snapshot values
were changed.
Focused checks passed: 50 private-beta/reporting tests, 10 discount-rate and
terminal-cash-flow tests, and 68 financial-metric/scenario tests. The reviewed
cash available for debt service is before interest and principal, modelled debt
service includes both, and non-zero balance-sheet residuals remain visible.
This synthetic and source-level review does not verify unseen business
statements or substitute for independent owner/adviser acceptance. Evidence:
[`beta and model review r1`](VERIFICATION-RESULTS-2026-12-07-beta-model-review-r1.json).

## Full standalone production browser regression — 7 December 2026 revision 4

A fresh isolated production build passed its contact-artifact audit. The
default browser suite passed **99 tests**, with **5 configuration-gated skips**
and no failures. The five skipped cases were then run separately against the
same build: fake-SMTP password recovery; two approved pilot contact/sign-in
checks using a reserved `.invalid` destination; closed checkout with
production-like route behavior; and a synthetic conflicting-P&L PDF through
the local parser and owner review. All five passed, giving current-build
passing evidence for **104 unique browser cases**. Evidence:
[`standalone production browser r4`](VERIFICATION-RESULTS-2026-12-07-full-production-browser-r4.json).

The temporary browser databases were cleaned. The test email destination was
reserved, no email or payment was sent, and no deployment occurred. Independent
owner/adviser acceptance and hosted operations remain open.

## Approved private-pilot enquiry route in production mode — 7 December 2026

An isolated production build with public contact explicitly approved and a
reserved `example.invalid` address passed the contact-artifact audit. The
production browser test passed (**1 test**): operator-only sign-in showed
registration closed, linked to the pilot proposal, and used the approved test
address only in a scope-only mail draft with a no-sensitive-attachments warning.
No mail app was opened and no message was sent. Evidence:
[`private-pilot production enquiry r1`](VERIFICATION-RESULTS-2026-12-07-private-pilot-enquiry-prod-r1.json).

The test address is reserved for examples and is not a live contact. The
owner's local test email remains unpublished; public use still needs a
business-controlled destination and approval.

## Production-mode isolated contact audit — 7 December 2026

A production-mode build with an explicit isolated output directory exposed a
contact-audit mismatch: Next.js used the requested directory while the audit
still inspected `.next`. The audit now resolves the explicit directory even
when E2E mode is off, and a regression test verifies an unapproved address in
that directory is caught. The production-mode isolated build passed, the audit
confirmed no local test contact in its artifacts, and the no-contact browser
check passed on `/` and `/pilot` (**1 test**). Lint and typecheck passed.
Evidence:
[`production-mode contact audit r1`](VERIFICATION-RESULTS-2026-12-07-contact-audit-production-mode-r1.json).

This improves release verification; it does not turn on a public enquiry
address or make the service hosted. Registration, customer uploads and checkout
remain closed.

## Current accessibility, responsive and financial regression — 7 December 2026

The focused extraction/reconciliation/model regressions passed (**166 tests**).
The isolated Playwright run passed **11 tests**, including axe checks across
14 public/authenticated page and desktop/mobile combinations, phone/tablet/
desktop overflow checks, keyboard access to sample tables, and mobile menu
navigation. The full backend suite passed **1,234 tests, with 1 skipped**.
Evidence:
[`current UX and financial regression r1`](VERIFICATION-RESULTS-2026-12-07-current-ux-financial-regression-r1.json).

The E2E run used dedicated loopback ports and a temporary database directory;
the first default-port launch was denied by the local sandbox, and the isolated
rerun passed. All records were synthetic. These automated checks do not replace
the four independent owner/adviser sessions or prove accuracy on unseen
statements. Hosted operations, privacy and service terms remain open.

## Current source-to-report replay and PDF layout — 7 December 2026

The isolated synthetic replay matched all 84 expected FY2024–FY2026
source-period rows, resolved six conflicts, reconciled scanned FX effects, and
passed the valuation and credit HTML/PDF audits. Both three-year base and
downside scenarios retained the NZ$3,000 opening balance difference with its
review tolerance visible. I rendered and inspected valuation pages 40–41 and
credit pages 25–26: the scenario tables, limitations and footers are readable
with no clipping or overlap. The valuation PDF is 41 pages and the credit
paper is 26 pages. Evidence:
[`current-code source-to-report r2`](VERIFICATION-RESULTS-2026-12-07-current-code-source-to-report-r2.json).

This replay uses fictional statements and declared assumptions. It does not
establish accuracy on unseen statements or acceptance by independent owners,
advisers or lenders.

## Fail closed on unsafe hosted startup — 7 December 2026

FastAPI now validates an explicitly declared production environment before it
initializes the database. Production requires a private non-placeholder signing
key, secure cookies, an HTTPS app URL with a non-local and non-reserved host,
operator-only pilot mode, and explicit absolute `ACCOUNTIQ_DATA_DIR` and
`ACCOUNTIQ_DB_PATH` values outside the source tree. The database path must sit
beneath the data directory. Authentication bypass, demo/E2E mode, public
registration, checkout and the legacy frontend must remain disabled. Unsafe
values stop startup before database initialization; errors name settings but
never print secret values. Local pilot and E2E launchers explicitly use
`local` and `test` environments.

Focused auth/configuration tests passed (**54**); the full backend suite passed
**1,230 tests, with 1 skipped**. Positive synthetic production startup passed;
negative checks confirmed unsafe cookies and missing explicit storage paths
block startup. The current production browser suite passed **98 tests with 5
gated skips**; all five gates passed separately, and the production no-contact
check passed in the default suite. Across those runs, all **103 unique browser
cases** have current-build passing evidence. The targeted credit-paper intake
regression also passed (**1**). Evidence:
[`production startup preflight r2`](VERIFICATION-RESULTS-2026-12-07-production-startup-preflight-r2.json).

The guard only runs when the host sets `ACCOUNTIQ_DEPLOYMENT_ENV=production`.
It does not verify that configured paths use a persistent mount, or verify real
DNS/TLS, storage encryption, monitoring, provider approval, backup recovery,
legal terms or independent user acceptance. Those launch gates remain open.

## Owner-confirmed business workspace deletion — 7 December 2026

The account workspace now offers permanent deletion after the user types the
business's exact displayed name. The API scopes deletion to the signed-in
account; in the closed operator-only pilot, non-admin users are denied. The
existing reviewed erasure utility holds a SQLite writer lock while it rechecks
ownership, checks processing and paid/released state, validates file paths,
then removes active database records, source files, report exports and drafts.
Shared-label ambiguity and unsafe paths stop deletion. Processing statements
or reports and paid or released reports require the work to finish or an
operator retention review first.

The confirmation text explains that a minimal deletion log remains and that
separate backup archives or reports previously downloaded or delivered are
not removed. Focused API and operator-utility regressions passed (**3** and
**6**); the production workspace-confirmation browser check passed (**1**).
The default production browser suite passed **99 tests with 5 gated skips**;
all five gates passed separately, giving passing evidence for **104 unique
browser cases** on the current build. The owner/privacy retention, audit and
backup-expiry decisions remain open; the feature does not set those periods or
perform forensic sanitisation.

## Complete the local development browser suite — 7 December 2026

The full Playwright development suite passed **99 tests**, with five
configuration-gated skips and no failures. It covered accessibility, owner and
adviser workspaces, upload and source review, statement conflicts, balance-sheet
and cash-flow analysis, editable scenarios, valuation and credit intake,
report viewing and mobile layouts. Four applicable gated paths also passed in
separate development runs: password recovery with fake loopback SMTP, private-
pilot sign-in with a reserved `.invalid` address, synthetic conflicting-P&L
PDF review, and the closed-checkout route. The production-only no-contact gate
remains covered by the isolated production browser run. Evidence:
[`development browser r1`](VERIFICATION-RESULTS-2026-12-07-development-browser-r1.json).

The checkout gate exposed a Next.js lock collision when it disabled E2E route
behavior and fell back to the shared `.next` output. Next.js now honors the
explicit `ACCOUNTIQ_E2E_DIST_DIR` in that configuration. The route passed on
its isolated output while the existing local dev server remained untouched.
Frontend typecheck and lint passed; an isolated production build and
contact-artifact audit passed. These are synthetic local checks, not
independent user acceptance or validation on unseen company statements.

## Re-run the isolated standalone production browser suite — 7 December 2026

After the E2E output-directory fix, a fresh optimized standalone build and
contact-artifact audit passed. The full production browser suite passed **99
tests**, with five configuration-gated skips and no failures. The production
no-contact page test passed; the supplied local test address was absent from
the build artifacts. Evidence:
[`standalone production current r1`](VERIFICATION-RESULTS-2026-12-07-standalone-production-current-r1.json).
All five gated routes were also rerun against this same standalone build:
password recovery; enquiry layout and pilot sign-in; conflicting-P&L ingestion;
and closed checkout. Together these results give passing evidence for all
**104 unique production browser cases**. These local synthetic tests do not
establish hosted readiness or independent user acceptance.

## Latest backend and production-browser evidence — 7 December 2026

The latest full backend suite passed **1,234 tests, with 1 skipped**. Frontend
typecheck and lint passed. The current code also passed a focused owner-wizard
browser regression (**1 test**) for conflicting debt captions. A current
isolated production build (`.next-e2e-debt-alias-prod-20261207`) and
contact-artifact audit also passed; no unapproved contact address was embedded.

The staged interest-only repayment regression also passed: a synthetic
NZ$300,000 facility with a five-year term, two interest-only years and an 8%
funding cost has no principal due in Years 1–2, repays NZ$100,000 in each of
Years 3–5 and has NZ$124,000 first-amortising-year debt service. With NZ$300,000
EBITDA and a 1.40x screening threshold, the DSCR-based gross screening ceiling
is NZ$518,433. A full-term interest-only schedule shows its NZ$300,000 balloon
at maturity and states that the annual interest-only coverage proxy excludes
it. The isolated production-mode intake/report browser regression passed
(**1 test**), including the invalid grace-period check. The full backend suite
passed **1,200 tests, 1 skipped**; frontend lint and typecheck passed. Evidence:
[`credit repayment r1`](VERIFICATION-RESULTS-2026-12-07-credit-repayment-r1.json).
Inputs were fictional. This does not establish performance on unseen
statements or independent owner/adviser acceptance.

A fresh standalone production build passed the contact-artifact audit, and
the default browser suite passed **98 of 103 cases**, with five
configuration-gated skips and no failures. The staged credit journey opens the
generated paper and asserts the Year 1 interest-only row, first amortising-year
base case, and repayment table with the expected $83,333 principal and Year 3
row. That targeted browser check passed (**1**); frontend lint and typecheck
passed. The five configuration-gated browser cases then passed on the same
build in isolated settings (**5 passed**), so all **103 unique browser cases**
have current-build passing evidence. A separate local-development browser
smoke test confirmed the owner-supplied contact address appears only in the
mailto draft, with the scope and no-attachments warning; public-contact
approval remains disabled, no email app opened and no message was sent. Evidence:
[`credit repayment report output r2`](VERIFICATION-RESULTS-2026-12-07-credit-repayment-r2.json) and
[`latest-build gated paths r2`](VERIFICATION-RESULTS-2026-12-07-latest-build-gated-paths-r2.json).

The earlier debt-alias production build passed **98 of 103 browser cases**,
with five configuration-gated skips and no failures. It covered accessibility,
owner and adviser workspaces, upload/source review, balance-sheet and cash-flow
analysis, editable scenarios, valuation and credit intake, report viewing,
operator review, marketing disclosures and mobile layouts. The two debt review
regressions passed: material component variance blocks valuation debt use until
confirmation, and recognized alias conflicts block partial debt aggregation.
After the debt-alias fix, all five gated cases also passed in isolated
configurations against this same production build: password recovery with fake
loopback SMTP and stubbed reset endpoints; enquiry guidance at desktop and
phone widths with a reserved `.invalid` contact; private-pilot sign-in and
proposal routing with that contact; closed-checkout navigation with synthetic
registration enabled only for the temporary test database; and real ingestion
of the synthetic conflicting P&L PDF through owner review. Across the default
suite and these gated runs, all **103 unique browser cases** have current-build
passing evidence. The configurations are separate because some routes require
mutually exclusive pilot, registration, and checkout settings. Evidence:
[`latest-build gated paths r1`](VERIFICATION-RESULTS-2026-12-07-latest-build-gated-paths-r1.json).
Evidence: [`debt-component confirmation r1`](VERIFICATION-RESULTS-2026-12-07-debt-component-confirmation-r1.json),
[`debt alias conflict aggregation r1`](VERIFICATION-RESULTS-2026-12-07-debt-alias-conflict-aggregation-r1.json).

The production E2E commands now set test mode during both build and browser
execution, so the standalone output and temporary database use the configured
isolated E2E paths without requiring callers to remember the build flag. The
full run used fictional records and a generated temporary database; no client
records, email, payment or deployment were used. Evidence:
[`full production browser r3`](VERIFICATION-RESULTS-2026-12-07-full-production-browser-r3.json).

The separately gated private-pilot sign-in → proposal → enquiry route also
passed (**1 test**) against a fresh isolated production build using the
reserved `.invalid` contact. It did not use the owner's local address, open an
email client or send a message; public-contact approval and customer intake
remain closed.

This browser evidence uses synthetic records and local isolated services. It is
regression evidence, not participant acceptance or validation on unseen
business statements.

## Repeat full source-to-report replay on current code — 7 December 2026

The fresh rerun again matched all **84 expected FY2024–FY2026 source-period
rows**, confirmed the selected business against every source document, resolved
six source conflicts, and reconciled the image-only FX effects of NZ$1,250,
NZ$1,000 and NZ$4,000. Both the 41-page valuation and the 26-page credit paper
passed their content, HTML and PDF audits with no issues, using the
7 December market snapshot.

Server-recomputed base and downside schedules retained the deliberate
NZ$3,000 difference and showed it as `within_review_tolerance`, with respective
tolerances of NZ$4,037.82 and NZ$3,859.18. Pre-release download and unpaid
release remained blocked and synthetic watermarks were present. All 35 output
files were mode 0600 under a mode 0700 temporary directory. Evidence:
[`current-code source-to-report replay r2`](VERIFICATION-RESULTS-2026-12-07-current-code-source-to-report-r2.json).

The inputs were fictional. This repeat confirms the tested formats and
assumptions only; it does not establish unseen-statement accuracy or independent
owner/adviser acceptance.

## Re-run statement extraction through valuation and credit on current code — 7 December 2026

A fresh fictional PDF-to-report replay exercised two annual statements and an
image-only cash-flow/FX page through upload, extraction, source review,
reconciliation, scenario modeling, valuation, credit and release controls.
All **84 expected FY2024–FY2026 source-period rows** matched; six overlaps
were resolved; FX effects of NZ$1,250, NZ$1,000 and NZ$4,000 reconciled; and
the reports used the current 7 December market snapshot. Both reports passed
their content, HTML and PDF audits: the valuation was 41 pages and the credit
paper 26 pages.

The base/downside appendices were recalculated by the server and matched in
both reports. A deliberate NZ$3,000 opening-equity difference remained visible
as `within_review_tolerance`, with thresholds of NZ$4,037.82 and NZ$3,859.18.
The verifier's 35 generated files were private (`0600`) under a private output
directory (`0700`); review images were stored in a separate `0700`
subdirectory. Pre-release download, unpaid release and watermark controls
passed.
Evidence: [`current-code source-to-report replay r1`](VERIFICATION-RESULTS-2026-12-07-current-code-source-to-report-r1.json).

All statements were fictional. This validates only the tested formats and
inputs; unseen-statement accuracy and independent owner/adviser acceptance
remain unverified.

## Reconcile total debt before valuation and credit use — 7 December 2026

A synthetic FY2025 balance sheet reported NZ$120,000 total debt against
NZ$30,000 current debt and NZ$100,000 non-current debt. The NZ$10,000 component
variance exceeded the 1% review tolerance. Before the fix, the variance was
visible in reconciliation but valuation readiness did not require confirmation;
historical ratios and the credit paper still used the reported total.

The shared review now compares total debt with dated, same-currency current and
non-current components. If they materially disagree, valuation readiness
requires explicit owner confirmation and will not use the unconfirmed figure.
Historical gross debt, net debt and leverage metrics are withheld with a source
conflict. The credit paper retains the variance, marks debt and historical
leverage unavailable, and leaves headroom unresolved. The owner-confirmed
override is passed into the queued valuation inputs.

Focused regressions passed (**385**); the full backend suite passed (**1,192
passed, 1 skipped**); frontend lint and typecheck passed; the isolated
production build and contact-artifact audit passed; and the default production
browser suite passed **97**, skipped five gated cases and had no failures. All
All values were synthetic. The five gated cases have since passed against the
current build in isolated configurations. This does not establish accuracy on
unseen statements or independent owner/adviser/lender acceptance. Evidence:
[`debt-component confirmation r1`](VERIFICATION-RESULTS-2026-12-07-debt-component-confirmation-r1.json).

## Withhold partial debt totals after alias conflicts — 7 December 2026

A follow-up test found that conflicting short-term-debt aliases were withheld
from the balance-sheet snapshot, but the remaining long-term and
maturity-unspecified lines were still added together as if they were complete
interest-bearing debt. In a synthetic FY2025 case, valuation readiness allowed
NZ$55,000 of partial debt; the credit paper showed NZ$55,000 gross debt and
NZ$45,000 net debt despite the unresolved current-debt captions.

Debt aggregation now stops when any recognized total, short-term or long-term
debt alias group conflicts. Valuation requires an owner-confirmed debt amount;
credit papers withhold gross debt, net debt, historical leverage and headroom.
Direct report generation also fails closed if no override or complete debt
amount is available. The source warning explains that the full debt schedule
must be confirmed.

The focused financial/report/readiness/wizard suites passed (**456**); the
full backend suite passed (**1,195 passed, 1 skipped**); frontend lint and
typecheck passed; and the owner-facing wizard browser regression passed (**1**).
The current full production browser run passed **98 of 103 cases**, skipped
five gated tests and had no failures; its build and contact audit passed. All
five gated cases have since passed against the same build in isolated
configurations (see latest-build gated-path evidence above). All amounts were
synthetic. This is not validation on
unseen statements or independent owner/adviser/lender acceptance. Evidence:
[`debt alias conflict aggregation r1`](VERIFICATION-RESULTS-2026-12-07-debt-alias-conflict-aggregation-r1.json).

## Detect conflicting statement headers on one page — 7 December 2026

A source-reading edge-case check found that the rule extractor inspected only
the first financial-statement heading on each PDF page. When a later heading
declared another currency or scale, the extractor could retain the first
declaration and miss the conflict. The detector now checks the local context
around every financial-statement heading throughout each page.

Synthetic regressions cover one page declaring NZD/thousands for its balance
sheet and USD/millions for its cash-flow statement. The extractor now marks
both currency and scale as conflicting; owner review disables manual overrides
for those source conflicts and returns 409 if a user attempts to confirm either
one. The full backend suite passed (**1,186 passed, 1 skipped**) after the
change. Evidence:
[`same-page scale/currency detection r1`](VERIFICATION-RESULTS-2026-12-07-financial-scale-detection-r1.json).
This verifies the controlled synthetic case, not every PDF layout or unseen
client statement.

## Keep currency conflicts visible when scale blocks row normalization — 7 December 2026

A reconciliation check found that an unresolved scale conflict correctly hid
unscaled values, but then currency review ran on the now-empty normalized rows.
When the same file also declared conflicting currencies, the response showed
currency review as ready even though the source review knew the declaration
conflicted. Reconciliation now checks original source evidence whenever a
document-level currency conflict is present, while still withholding all
normalized values until the scale issue is resolved.

The source-review API confirms neither conflict can be manually overridden.
The financial-review endpoint now surfaces both currency and scale problems,
reports both valuation and credit readiness as blocked, and returns HTTP 422
for both report types without inserting a report. Focused reconciliation tests
passed (**65**) and the full backend suite passed (**1,188 passed, 1 skipped**).
Evidence:
[`source-conflict report gates r1`](VERIFICATION-RESULTS-2026-12-07-financial-source-conflict-gates-r1.json).

The owner-supplied enquiry address is configured only in ignored local
`web/.env.local` settings. A fresh browser check against the running local app
passed (**1 test**) and confirmed that the homepage link uses it for a
pre-filled scope-enquiry email draft. The test did not open a mail app or send
email; public production contact approval remains off. The address is omitted
from repository evidence. See
[`local enquiry contact r1`](VERIFICATION-RESULTS-2026-12-07-local-enquiry-contact-r1.json).

After confirming the local test address, a follow-up browser run passed both
the homepage/pilot-proposal link check and the enquiry-instruction layout check
at desktop and mobile widths (**2 tests**). It reused the already-running local
app without changing its servers. No email was sent and no statement was
submitted. Evidence:
[`local enquiry flow r2`](VERIFICATION-RESULTS-2026-12-07-local-enquiry-contact-r2.json).

The local encrypted backup and restore operator suite also passed (**12
tests**) on this worktree. It covers a WAL-backed SQLite snapshot, restored
source-file paths at a replacement location, hash and integrity checks, wrong
passphrase/tampering rejection without partial restore, unsafe-path rejection,
legacy backup handling and restrictive file modes. Inputs were fictional and
isolated under pytest temporary directories. Evidence:
[`local backup/restore r1`](VERIFICATION-RESULTS-2026-12-07-local-backup-restore-r1.json).
This verifies the local utility only; an approved off-device destination,
provider/device encryption, schedule and expiry, retention decisions and a
restore drill on the intended host remain open.

## Make balance-sheet tolerance visible in review and forecasts — 7 December 2026

A synthetic review found that a balance sheet with NZ$850,000 assets,
NZ$420,000 liabilities and NZ$426,000 equity differed by NZ$4,000, yet the
existing 0.5% tolerance allowed it to appear as balanced and ready. The
scenario model similarly carried a NZ$4,000 opening difference on NZ$1 million
of assets as balanced. This was a review-status ambiguity; the tolerance
calculation itself remains unchanged.

Exact identities remain labelled balanced. A non-zero difference within the
existing tolerance is now labelled `within_review_tolerance`, includes the
difference and tolerance in the warning, and does not receive a ready source
review status. The scenario keeps its calculation available while marking each
affected forecast balance sheet with its difference and tolerance. The wizard
and compiled scenario appendix show those values so a reviewer can identify
and resolve the source variance.

The focused reconciliation/scenario/report/wizard tests passed (**287**), and
the full backend suite passed (**1,184 passed, 1 skipped**). Frontend typecheck,
lint, an isolated production build and its contact-artifact audit passed. Both
focused browser regressions passed (**2**): source review shows the NZ$4,000
residual against NZ$4,250 tolerance, and the forecast/table/appendix retain the
NZ$4,000 residual with its status and threshold. Evidence:
[`balance-sheet tolerance r1`](VERIFICATION-RESULTS-2026-12-07-balance-sheet-tolerance-r1.json).
All amounts were synthetic. This does not validate extraction accuracy on
unseen client statements or replace owner/adviser review.

## Re-run the complete synthetic PDF-to-valuation-and-credit flow — 7 December 2026

A fresh run processed fictional FY2024–FY2026 statements through the actual
upload, OCR, source review, reconciliation, financial models, valuation and
credit generation, operator preview, and reviewed HTML/PDF routes. All **84**
expected source-period rows matched and six source overlaps were resolved. An
image-only cash-flow FX schedule was recognized and reconciled. The 41-page
valuation and 26-page credit PDF passed content, HTML and PDF audits.

The run checked the scenario appendix by row label rather than row position,
matching base/downside balance status, difference and tolerance to the server
model. Those fields appeared in both HTML and PDF. The first rerun had found a
stale verifier assertion that assumed the balance-check difference would remain
the final table row; the verifier was corrected to check each named row and the
fresh replay then passed. Both release controls remained active in the test:
regular download stayed blocked before review release and unpaid release was
rejected. Evidence:
[`source-to-report balance appendix r1`](VERIFICATION-RESULTS-2026-12-07-source-to-report-balance-appendix-r1.json).

All documents and figures were fictional. This full flow used exact opening
balance identities; the separate tolerance regressions cover non-zero
in-tolerance differences. It is not evidence of accuracy on unseen accounts
or independent owner/adviser acceptance.

The same PDF-to-report verifier was then run with a synthetic NZ$3,000 opening
equity difference against NZ$700,000 of assets. The NZ$3,500 opening tolerance
was preserved, and both base and downside scenario forecasts stayed labelled
`within_review_tolerance` with the difference and forecast threshold intact.
The generated valuation HTML/PDF visibly carried those rows; the 41-page
valuation and separate 26-page credit paper both passed artifact audits. Exact
source statements still reconciled, all 84 expected source rows matched, and
the image-only FX line reconciled. Evidence:
[`source-to-report balance tolerance r1`](VERIFICATION-RESULTS-2026-12-07-source-to-report-balance-tolerance-r1.json).
The discrepancy was introduced only in editable synthetic scenario inputs.

The synthetic verifier now asserts these same status/difference/tolerance rows
in both the valuation and credit scenario appendices, HTML and PDFs. A fresh
run passed those checks and both report audits. Visual review of valuation PDF
page 40 and credit PDF pages 24–25 found the scenario tables legible, aligned
and unclipped. Evidence:
[`balance tolerance in both reports r1`](VERIFICATION-RESULTS-2026-12-07-balance-tolerance-both-reports-r1.json).

## Refresh quarterly NZ market intelligence — 7 December 2026

New immutable snapshot `nz-market-intelligence-2026-q4-2026-12-07` is indexed
for reports. Official release pages and calendars were checked; no new numeric
observations were published after the 5 December snapshot, so source-verified
values and periods were retained. The macro layer still uses September 2026
CPI, labour, population and migration; June 2026 GDP; October 2026 goods trade;
and the 28 October OCR decision. All eight BFD sector-turnover proxies and 64
chart observations remain the exact June 2026 CSV series, with broad industry
boundaries and inter-industry-sales caveats visible. ECE keeps exact 2025
structural counts; broad Education and Training turnover remains a low-fit
comparator. BFD is explicitly stale against the scheduled 8 December release;
the 2026 ECE structural factsheet still has no listed publication date.

The sector-library review HTML was regenerated. The focused market and sector
tests passed (**24**), and the full backend suite passed (**1,182 passed, 1
skipped**). The new snapshot includes official upcoming release dates through
18 December and leaves every prior snapshot unchanged. Evidence:
[`market snapshot r1`](VERIFICATION-RESULTS-2026-12-07-market-snapshot-r1.json).

## Earlier standalone production browser verification (r2) — 7 December 2026

The full browser suite passed **95 of 100 cases** on the current standalone
production build, with no failures. Five tests were intentionally gated: password
recovery needs fake SMTP; the pilot enquiry-link layout needs an address in the
test build; private-pilot sign-in needs pilot mode; the closed-checkout route
needs its separate non-E2E mode; and the real-ingestion conflict case needs
isolated local extraction. These gates keep the run from sending email, exposing
an unapproved public contact, or changing the intended E2E environment. The
suite exercised the refreshed sample PDFs, statement reading and reconciliation,
balance-sheet and cash-flow scenarios, owner/adviser workflows, report routes,
accessibility and mobile layouts. Evidence:
[`full production browser r2`](VERIFICATION-RESULTS-2026-12-07-full-production-browser-r2.json).

The real-ingestion PDF conflict case was then run separately against the same
production build (**1 passed**). It showed conflicting profit-before-tax
captions and blocked report continuation until the user reclassified the
duplicate line; the saved choice remained visible after refresh. Evidence:
[`production real-ingestion conflict r1`](VERIFICATION-RESULTS-2026-12-07-production-real-ingestion-conflict-r1.json).
Focused financial metrics, statement reconciliation, scanned-statement OCR and
credit-report calculation tests passed (**147 passed**).

The test enquiry email remains in ignored local settings for a pre-addressed
scope-enquiry draft. It is used to verify that a visitor can click an email link
to ask about a reviewed pilot; it does not send a message or collect financial
statements. Public-contact approval remains off, and the address was omitted
from this production browser build.

## Earlier production browser and report-status verification (r2) — 7 December 2026

The full backend suite passed **1,179 tests, with 1 skipped** and one existing
Starlette/httpx deprecation warning. The focused document-status, financial
metrics, scenario, valuation and report-generation regression set passed **239
tests**. Frontend typecheck and lint passed. Evidence:
[`market readiness r1`](VERIFICATION-RESULTS-2026-12-07-market-readiness-r1.json).

The isolated production browser suite passed **95 of 100 cases**, with five
configuration-gated skips and no failures. It covered report-status polling,
statement extraction and reconciliation, balance-sheet and cash-flow models,
owner/adviser workspaces, report generation, accessibility and mobile layouts.
The full suite ran on isolated build `r3`; after restoring the existing
hydration snapshot hook, final isolated build `r4` also passed the focused login
hydration regression (**1 passed**). The optimized build and pilot-contact
artifact audit passed.

The report-status case exposed browser caching of authenticated GET responses;
the shared API client now requests fresh data, so completed credit reports do
not remain stuck at “Building report”. The production Playwright launcher now
starts the configured isolated build directory instead of silently using the
default build. Horizontally scrollable sample tables retain a visible keyboard
focus indicator.

The supplied test email remains only in ignored local settings for prepared
pilot-enquiry drafts. The production artifact audit found no unapproved contact
address embedded; public-contact approval remains off and no email was sent.
Independent owner/adviser acceptance, contracting and privacy decisions, secure
hosted intake/delivery, retention/deletion, backup recovery and production
operations remain open gates.

## Fresh financial-statement-to-report replay — 7 December 2026

The isolated verifier processed fictional FY2024–FY2026 annual accounts and an
image-only cash-flow/FX schedule through the current upload, extraction,
reconciliation, historical financial model, three-year scenario, valuation,
credit and release-control routes. All **84 expected source-period rows**
matched; six overlapping-source choices were resolved; scanned FX effects of
NZ$1,250, NZ$1,000 and NZ$4,000 reconciled; and cash-conversion ratios remained
aligned to their annual periods. Base and downside forecast balance sheets
balanced at zero for the year ending 31 March 2027. The 41-page valuation and
26-page credit paper passed content/HTML/PDF audits and used market snapshot
`nz-market-intelligence-2026-q4-2026-12-05`. Unpaid release remained blocked
and the synthetic watermark was present. Evidence:
[`source-to-report replay r1`](VERIFICATION-RESULTS-2026-12-07-source-to-report-r1.json).

Two isolated Playwright checks passed for the locally configured pilot enquiry:
the homepage and proposal link use the supplied test contact, and safety
instructions remain below the call to action at desktop and phone widths. The
address stays in ignored `web/.env.local`; public-contact approval is off. No
email app was opened and no message was sent. This replay does not establish
accuracy on unseen statements or replace independent owner/adviser acceptance.

A follow-up OCR-enabled source-to-report replay passed against the 7 December
market snapshot. The image-only FX schedule was recognized and reconciled with
the cash-flow statement; all 84 expected statement rows matched across
FY2024–FY2026, and six overlapping-source choices were resolved. Historical
balance-sheet and cash-flow checks, three-year base/downside scenarios, and
the 41-page valuation and 26-page credit paper passed their content, HTML and
PDF checks. The first-year base and downside balance sheets balanced, and the
credit paper used explicit net operating cash flow. Evidence:
[`source-to-report replay r2`](VERIFICATION-RESULTS-2026-12-07-source-to-report-r2.json).
This remains a synthetic regression, not acceptance evidence for unseen
statements or by independent owners/advisers.

The complete local marketing journey then passed **9 of 11 cases**, with two
configuration-gated skips and no failures. It exercised proposed pricing,
report scope, fictional examples, the configured enquiry draft, disclosure
copy, navigation and sample PDFs. A fresh isolated production build passed its
contact-artifact audit with the local test address omitted; the production
no-contact route check passed (**1 test**) with public-contact approval off.
The private-pilot sign-in route also passed separately against the isolated
production build (**1 test**) with pilot mode enabled and a reserved `.invalid`
contact. Evidence: [`marketing contact r2`](VERIFICATION-RESULTS-2026-12-07-marketing-contact-r2.json).
No email was sent. Registration, uploads and checkout remain closed.

## Inspect and version the customer-facing report samples — 7 December 2026

Visual review found that the valuation and credit reports concatenated the
financial-period heading with a reporting-currency warning. The report caveat
builder now preserves “Reporting currency limitation” as its own heading, with
a regression covering both report types. A fresh source-to-report run matched
all 84 expected rows across three fictional statements; all three source entity
names matched the selected synthetic business; base and downside balance
sheets reconciled; and both reports passed their content, HTML and PDF audits.

The 41-page valuation and 26-page credit PDF were visually reviewed on their
covers, financial-history/cash-flow pages and final scenario/limitations pages.
The corrected currency caveat is readable and separated; no clipping or table
overflow was found. New dated sample files are linked from the homepage, pilot
proposal and sample guide. The 5 December samples remain immutable. Evidence:
[`sample parity r1`](VERIFICATION-RESULTS-2026-12-07-sample-parity-r1.json) and
[`report caveat replay r1`](VERIFICATION-RESULTS-2026-12-07-report-caveat-r1.json).
The focused backend set passed **151 tests**; the refreshed marketing/pilot
browser checks passed **2** in development and **2** against the optimized
production build. The full backend suite passed **1,181 tests, with 1 skipped**.
Frontend build/contact audit, typecheck and lint passed. Evidence:
[`sample browser checks r1`](VERIFICATION-RESULTS-2026-12-07-sample-browser-r1.json),
[`production sample browser r1`](VERIFICATION-RESULTS-2026-12-07-sample-production-browser-r1.json),
and [`full backend r1`](VERIFICATION-RESULTS-2026-12-07-full-backend-r1.json).

## Prior statement, browser and contact verification — 6 December 2026

The full backend suite was rerun against this worktree and passed **1,169 tests,
with 1 skipped** and one existing Starlette/httpx deprecation warning. Evidence:
[`full backend suite r2`](VERIFICATION-RESULTS-2026-12-05-full-backend-suite-r2.json).

The complete isolated development browser suite passed **93 of 98 tests**;
five configuration-gated tests were skipped and none failed. It covered
owner/adviser workspaces, statement reading and reconciliation, balance-sheet
and cash-flow modeling, report workflows, accessibility and mobile layouts.
Evidence: [`full development browser r2`](VERIFICATION-RESULTS-2026-12-05-full-development-browser-r2.json).

The owner's supplied email is configured only in ignored local `web/.env.local`
settings for pre-addressed enquiry-draft testing. The two focused homepage and
pilot-page checks passed. Public-contact approval remains off, no production
contact is set, and no email app was opened or message sent. The existing
production artifact audit passed and found no unapproved contact embedded. Evidence:
[`local enquiry contact r1`](VERIFICATION-RESULTS-2026-12-05-local-enquiry-contact-r1.json).
The email link is a scope-enquiry draft; its instructions tell visitors not to
attach financial statements, client information or account credentials.
The current local preview also returned HTTP 200 for `/` and `/pilot` and
rendered the configured test link on both routes. It is available at
[`http://127.0.0.1:3000`](http://127.0.0.1:3000) on this machine only. Evidence:
[`local preview contact r1`](VERIFICATION-RESULTS-2026-12-05-local-preview-contact-r1.json).

A further isolated pilot replay confirmed all **27 expected canonical rows**
from the synthetic image-only statement for FY2025–FY2026. The balance sheet
and cash-flow checks reconciled. The UI correctly withheld calculations until
the statement scale was confirmed, then showed valuation as available and kept
credit papers out of the pilot. Three currency-and-period headings had been
listed as unclassified financial lines; the rule extractor now filters those
metadata rows. While the scale is unresolved, the UI now pauses report-readiness
guidance instead of saying that extracted figures are missing. Focused parser
checks passed (**49 tests**), the full backend suite passed (**1,169 passed,
1 skipped**), and typecheck, lint and the isolated browser check passed. Evidence:
[`pilot source review gate r1`](VERIFICATION-RESULTS-2026-12-05-pilot-source-review-gate-r1.json).

This replay exposed an unresolved entity check: the synthetic source says
“Fictional Workshop Limited” while the entered business name was “Harbour Panel
Repairs Limited”. The application did not flag that mismatch. No report was
generated from that pair. The identity gate and report disclosure follow-up is
recorded below.

Independent owner/adviser sessions, privacy and commercial decisions, secure
intake, and hosted operations remain open release gates.

## Gate source statements against the selected business — 6 December 2026

The source review now flags a legal entity name on page 1 that differs from the
selected business. Intake and report generation stop until the owner checks the
source and confirms it is the same business under another legal or trading
name. Group, parent/subsidiary and predecessor/successor accounts cannot be
cleared through this confirmation. If a name cannot be identified, the wizard
asks the owner to check the original and any generated report carries that
limitation. Confirmed name differences are disclosed in the report, including
that AccountIQ did not independently verify the relationship.

The focused identity, extraction-review and degraded-scan checks passed (**35
tests**), as did report-intake and failed-report retry handoff regressions. The
full backend suite passed (**1,178 passed, 1 skipped**); frontend typecheck and
lint passed.
The targeted browser regression passed (**1 passed**) using loopback ports
`3173`/`8793` and a separate Next.js output directory so the existing preview
could continue running. The full browser suite was not run. Evidence:
[`document identity gate r1`](VERIFICATION-RESULTS-2026-12-06-document-identity-gate-r1.json).

This closes the tested synthetic name-mismatch case, not overall commercial
readiness. Independent owner/adviser sessions, reviewer authority, service and
privacy decisions, secure hosted intake and delivery, retention/deletion,
backup recovery and production operations remain open.

## Extend full-route OCR and industry-matching acceptance — 5 December 2026

The three-page image-only financial-statement fixture was previously tested at
parser and reconciliation level only. It now passes the isolated real upload,
source-review and valuation/credit report routes. OCR extracted 27 canonical
statement rows for FY2025–FY2026; NZD was identified from the file and the owner
explicitly confirmed whole-unit scale. All 11 expected statement tie-outs
passed. The valuation report (37 pages) and credit paper (22 pages) passed
browser-HTML and PDF text checks; pages 16 and 9 were visually reviewed.
Evidence: [`image-only statement route r1`](VERIFICATION-RESULTS-2026-12-05-scanned-three-statement-full-route-r1.json).

The run also exposed a wording gap in activity matching. A precise owner answer
using “collision and panel repair” did not match the reviewed collision-repair
rule, even though “collision repair” and “panel beating” did. The activity rule
now accepts that natural phrasing while retaining checks against customer-only
and software-only mentions. The guided interview asks for a specific product
or service rather than a broad label such as “services”. No numeric beta is
altered by the wording or classification change.

Focused activity and interview tests passed (**79 passed**), the full backend
suite passed (**1,169 passed, 1 skipped**), and frontend typecheck and lint
passed. After isolating the E2E development output under `.next-e2e` and using a
separate port, the targeted valuation interview browser test passed (**1 passed**)
without stopping the existing preview. Evidence: [`adaptive interview browser
r1`](VERIFICATION-RESULTS-2026-12-05-adaptive-business-activity-browser-r1.json).
The scanned-report run used fictional data in owner-only temporary storage; no
email, payment or deployment occurred. Four independent owner/adviser sessions
remain open.

## Correct FY period labels in valuation and credit reports — 5 December 2026

Visual review of the earlier synthetic replay found that FY2025 was labelled
“mixed source periods” where the same annual period included one undated
`FY2025` label and an exact annual end date. The selected statement values
were correct, but the presentation was confusing and the credit ratios were
withheld. Annual-period compatibility now accepts an explicit fiscal-year label
alongside a matching dated annual statement. It still rejects an `FY2025`
annual flow as evidence of an exact balance-sheet snapshot cutoff.

The regression checks passed with the valuation, reconciliation and financial
metrics suites (**197 passed**). A new synthetic upload-to-report replay
matched all 84 expected source-period rows, generated both audited PDFs, and
confirmed “Year ended 31 March 2025” in valuation and credit report JSON and
PDF text. Valuation PDF page 17 was visually reviewed. Evidence:
[`statement-to-report replay r4`](VERIFICATION-RESULTS-2026-12-05-production-and-financial-replay-r4.json). The full backend suite also passed **1,166 tests with 1 skipped**; it emitted one Starlette/httpx deprecation warning ([full-suite result](VERIFICATION-RESULTS-2026-12-05-full-backend-suite-r1.json)).

The run used fictional records in a private local temporary directory. No
message was sent and no payment or deployment occurred. This correction does
not establish accuracy on unseen statements; owner/adviser acceptance and the
commercial, privacy and hosted-operations gates remain open.

## Repeat full synthetic statement-to-report replay — 5 December 2026

The current worktree passed a fresh real-route replay with two fictional annual
accounts PDFs and one image-only cash-flow schedule. All **84 expected
source-period rows** matched, six overlap choices were reviewed, and the OCR
FX effects for FY2024–FY2026 reconciled. Historical balance-sheet, cash-flow,
cash-conversion and debt-maturity checks passed. The 41-page valuation and
26-page credit paper passed their content/HTML/PDF audits; the server
recalculated both scenario appendices, and the base/downside Year 1 balance
sheets each balanced to NZ$0. Manual review and blocked unpaid-release checks
remained in force. The SMTP-disabled run sent no message. Evidence:
[`statement-to-report replay r3`](VERIFICATION-RESULTS-2026-12-05-production-and-financial-replay-r3.json).

The run used synthetic records and does not establish accuracy on unseen
statements or replace owner/adviser acceptance. The commercial, privacy and
hosted-operations launch gates below remain open.

## Make sample-model failures understandable — 5 December 2026

A frontend-only preview without FastAPI exposed the sample endpoint's raw
`500 Internal Server Error` text to visitors. The sample model now replaces
API and network failures with a clear retry message, keeps the fictional PDF
samples available, and does not reveal backend error details. A regression
stubs an HTTP 500 and checks the message and retry control.

The focused Playwright sample-model suite passed in development and against the
standalone production server (**2 passed in each run**). Both runs also checked
the actual three-year base/downside outputs and zero balance-sheet differences.
Production build, TypeScript, pilot-contact artifact audit and frontend lint
passed. Evidence:
[`sample model error handling r1`](VERIFICATION-RESULTS-2026-12-05-sample-model-error-r1.json).

The owner preview runs only with fictional data and an isolated temporary
database. No customer records, email, payment or deployment were involved.
Independent owner/adviser acceptance and the commercial, privacy and hosted
operations gates remain open.

## Hide internal API failures from owner and adviser screens — 5 December 2026

Statement uploads, source review, financial scenarios, workspace loading and
report actions all use the shared browser API client. It previously forwarded
HTTP 500 details or browser fetch exceptions into user-facing alerts. The client
now shows a safe retry/connection message for server and network failures while
preserving actionable 4xx validation details, including source-review guidance.

The API-client regression confirms internal server details are hidden, statement
validation feedback remains visible, and connection errors are generalized. The
focused development sample/API suite passed (**3 passed**). The complete
standalone production browser suite passed **93 tests, with 5 configuration-
gated skips and no failures** (98 collected); production build, TypeScript,
contact-artifact audit and frontend lint passed. Evidence:
[`API error handling r1`](VERIFICATION-RESULTS-2026-12-05-api-error-handling-r1.json).

The five gated browser cases were not run in this suite; see prior isolated
production-gate evidence for those paths. No real customer data, email,
payment or deployment was involved. Independent owner/adviser acceptance and
the commercial, privacy and hosted operations gates remain open.

## Recheck financial modeling and report compilation — 5 December 2026

The cash-flow scenario and financial-statement reconciliation suites passed
**99 tests**. Scenario invariants include 500 randomized boundary combinations
and 40 additional assumption combinations; tests verify cash, debt, working
capital and balance-sheet identity roll-forwards or withholding when an
unsupported balance sheet would result. The valuation, report-generation
validation, report-quality, report-readiness, rendering and prompt suites passed
**437 tests**. Evidence:
[`model and report regression r1`](VERIFICATION-RESULTS-2026-12-05-model-and-report-regression-r1.json).

These are deterministic tests with synthetic figures. They do not establish
accuracy on unseen client statements or replace independent owner/adviser
acceptance.

## Run the full development browser suite — 5 December 2026

The full Playwright development suite passed **91 of 96 cases**, with five
configuration-gated skips and no failures. It covered accessibility, owner and
adviser workspaces, statement review, balance-sheet and cash-flow modeling,
report intake and release, and responsive layouts. The initial sandbox attempt
failed before browser tests because loopback binding returned `EPERM`; with
local loopback access enabled for the test process, the Next.js development
server started and the suite completed. Three focused development checks also
passed for the configured local enquiry draft, its desktop/mobile instructions,
and pilot sign-in routing. No email was sent. Evidence:
[`development browser r1`](VERIFICATION-RESULTS-2026-12-05-development-browser-r1.json).

## Fix and verify password-recovery navigation — 5 December 2026

A gated browser test exposed that the recovery route could remain on the login
screen during its first development-mode load. The trace showed the route's
server-component request pending. The recovery link now has a separate 44px
click target, and `/forgot-password` provides an accessible loading state while
its reset configuration loads. The development test allows 30 seconds for a
cold route compile. The recovery flow then passed in development (**1 passed**)
and against the production server (**1 passed**); the latter used a fresh build
whose private-contact artifact audit passed. Reset request/confirm APIs were
stubbed and SMTP was configured to an unreachable loopback port. No email was
sent.

The other previously gated development checks now pass individually: closed
checkout with signup enabled only in the temporary E2E database (**1 passed**)
and conflicting P&L caption handling through local extraction of the bundled
synthetic PDF (**1 passed**). Frontend typecheck and lint passed after the UI
change. Evidence: [`auth and gated browser r1`](VERIFICATION-RESULTS-2026-12-05-auth-and-gated-browser-r1.json).

## Re-run the standalone production browser suite — 5 December 2026

The optimized Next.js production build passed, including TypeScript and the
pilot-contact artifact audit while the local test contact was configured. The
audit confirmed that the address was absent from production artifacts and no
public contact had been approved. The standalone browser suite passed **91 of
96 cases**, with five configuration-gated skips and no failures. Coverage
included accessibility, owner/adviser workspaces, statement review, cash-flow
and balance-sheet modeling, report generation/release and responsive layouts.
The five isolated cases had already passed in the 5 December r1 record; this
rerun does not claim to have repeated those gates. Evidence:
[`production browser r2`](VERIFICATION-RESULTS-2026-12-05-production-browser-r2.json).

The earlier default-sandbox development attempt could not bind the frontend
loopback port; the successful development rerun is recorded above. Both E2E
runs used generated temporary test storage. Existing project data was not
targeted.

## Re-run statement reading and report compilation — 5 December 2026

A fresh isolated run of the current synthetic PDFs passed against market
snapshot `nz-market-intelligence-2026-q4-2026-12-05`. All **84** expected
source-period rows matched, six overlap choices were resolved, and OCR read the
image-only FY2024–FY2026 FX effects as NZ$1,250, NZ$1,000 and NZ$4,000. Cash
flow, selected balance-sheet and report release checks passed. The 41-page
valuation and 26-page credit report passed their HTML/PDF audits; the server
recomputed base/downside scenarios and both selected year-one balance sheets
balanced to NZ$0. Focused financial-statement, valuation, credit and model
regressions passed (**570 passed**). Evidence:
[`production and financial replay r2`](VERIFICATION-RESULTS-2026-12-05-production-and-financial-replay-r2.json).

This replay used fictional records. It does not replace independent
owner/adviser sessions, professional review or validation against unseen
accounts. The commercial and privacy launch gates below remain open.

## Refresh immutable public report examples — 5 December 2026

The homepage, private-pilot proposal and sample guide now point to dated
synthetic report files from the latest source-to-report replay. The valuation
sample has 41 pages (valuation basis date: 28 November 2026); the credit sample
has 26 pages (prepared 5 December 2026). Its FY2026 cash-flow table keeps the
positive NZ$4,000 exchange-rate effect separate from NZ$94,000 financing cash
flow and reconciles to NZ$15,000 net movement. Earlier unversioned samples were
left unchanged as historical artifacts. PDF page/watermark, archive, guide,
link and responsive layout checks passed. Full backend pytest passed **1,165
tests, with 1 skipped**; the focused production browser checks passed **21
tests, with 2 configuration-gated skips**. Build/contact audit, typecheck, lint
and focused PDF artifact tests passed. The sample guide's interactive base and
downside models were manually checked; their three-year selected balance-sheet
roll-forwards each reported zero difference. Evidence:
[`versioned sample parity r1`](VERIFICATION-RESULTS-2026-12-05-sample-parity-r1.json).

The check uses fictional accounts and report inputs only. It does not represent
client acceptance, an independent valuation opinion, lender approval, or
approval to accept customer documents or open the paid service. The private
pilot remains operator-run with manual review and no public upload or checkout.

## Remaining release gates

The current worktree is ready for continued synthetic testing and supervised
demonstrations. It is not cleared for real client records or public customer
access. These gates need recorded evidence before that changes:

| Gate | Required decision or evidence | Current state |
|---|---|---|
| Service and contracting | Name the contracting/invoicing entity; approve scope, suitability, final fees/GST, timing, cancellation/refund, confidentiality and reliance wording. | Open — see `OFFER-DRAFT.md`. |
| Human review | Name the reviewer and approve authority, credentials, report checklist, escalation/decline rules and client-facing conclusion. | Open. |
| Privacy and client authority | Approve the actual collection notice, client/adviser authority, permitted providers/processing locations, access/correction process, incident contact and retention/deletion schedule. Obtain appropriate privacy/legal review. | Open — see `PRIVACY-DECISION-SHEET.md` and `PRIVACY-NOTICE-DRAFT.md`. |
| File intake and delivery | Identify an approved business-controlled secure channel, its authorised users and report recipients; verify device and destination encryption, access controls, backup expiry and a successful restore. | Open — no channel is approved. |
| Owner/adviser acceptance | Run four independent sessions (two owners and two advisers) covering the public pages/sample reports and authenticated workflows in `FIRST-TIME-USER-SESSIONS.md` plus `AUTHENTICATED-USER-SESSIONS.md`; use only fictional examples, record anonymous outcomes and resolve critical/material misunderstandings. | Open — both protocols and invitation drafts are ready; no participant sessions have run. |
| Hosted operations | Choose and verify production hosting, secrets, ingress limits, persistent database/files, monitoring, backup/recovery, support and closed-by-default registration/payment settings. | Open — no internet-facing customer service is verified. |

Until the required business and privacy decisions are documented, keep
registration, client uploads and checkout closed. Do not use the supplied local
test email as a public business contact.

## Cover all current standalone production browser cases — 5 December 2026

The latest standalone build passed **91 of 96** default browser tests, with
five configuration-gated skips and no failures. Each skipped case then passed
in a separate isolated production run: private-pilot enquiry layout and sign-in
(2), password recovery with fake unreachable SMTP and stubbed reset APIs (1),
closed checkout with registration enabled only in the throwaway E2E database
(1), and a conflicting-P&L PDF through actual local ingestion to owner review
(1). This covers **all 96 unique browser cases** on the current worktree,
including owner/adviser workspaces, statement review, cash-flow and
balance-sheet modeling, report controls, accessibility and responsive layouts.
The build and contact artifact audit passed. Evidence:
[`full production browser r1`](VERIFICATION-RESULTS-2026-12-05-full-production-browser-r1.json).

The first closed-checkout attempt used the normal closed-registration test
configuration, so the test helper could not create its isolated account. The
corrected rerun enabled registration only for its temporary database; checkout
and payment stayed disabled. This is test evidence, not permission to open
registration in a real deployment.

No real customer data, email, payment or deployment was involved. The
independent first-time owner/adviser sessions and secure intake/hosting
approvals remain open.

## Re-run production browser and statement-to-report checks — 5 December 2026

The standalone production build and private-contact artifact audit passed. The
default browser suite passed **91 cases**, with five configuration-gated skips;
each skipped case then passed in its isolated configuration. This covers all
**96 collected browser cases**. The supplied test contact was enabled only at
runtime on the loopback test server for three enquiry/layout/sign-in checks; the
production build stayed contact-free. No email app opened and no email was
sent. Frontend typecheck and lint passed.

The full backend suite passed **1,164 tests, 1 skipped, 0 failed** in 210.55
seconds. A fresh end-to-end replay processed three fictional statement PDFs,
including an image-only cash-flow page: all 84 expected source-period rows
matched, six overlaps were resolved, and FY2024–FY2026 FX cash movements
reconciled. The compiled 41-page valuation and 26-page bank credit paper passed
their content/HTML/PDF audits. Base and downside balance sheets tied, reports
used market snapshot `nz-market-intelligence-2026-q4-2026-11-29-r3`, and unpaid
or unreleased downloads remained blocked. Evidence:
[`production and financial replay r1`](VERIFICATION-RESULTS-2026-12-05-production-and-financial-replay-r1.json).

All account data was fictional and stored in an owner-only temporary directory.
No email, payment or deployment occurred. This verifies known synthetic paths,
not unseen customer statements. Independent owner/adviser sessions and the
secure-intake, privacy/legal, reviewer, service-term, hosted-storage, backup
and operations gates below remain open. The report snapshot is due for review
on 8 December 2026.

## Re-run the complete backend suite — 30 November 2026

The current backend suite passed **1,164 tests, with 1 skipped and no
failures** (`venv/bin/python -m pytest tests -q`). It completed in 119.62
seconds. Evidence:
[`full backend suite r1`](VERIFICATION-RESULTS-2026-11-30-full-backend-suite-r1.json).

Pytest reported the existing Starlette/httpx `TestClient` deprecation warning.
This automated run does not replace review of unseen statements or independent
owner/adviser acceptance; client records remain closed pending the business,
privacy, reviewer and secure-intake decisions below.

## Make the private-pilot enquiry easier and safer to start — 30 November 2026

The configured homepage and pilot-proposal enquiry links now open a draft with
optional role, broad business-size and preferred-discussion-time prompts. The
draft explicitly warns against attaching financial statements, client
information or account credentials and states that secure intake and terms
must be agreed separately. With no configured contact, the closed-enquiry
state remains in place. The homepage hero, FAQ, process steps, proposal and
sample guide now consistently call out client information as well.

The focused standalone-production browser checks passed with contact absent
(**2 passed**) and with a reserved `.invalid` test destination (**3 passed**),
including sign-in to the pilot proposal. The sample-guide safety-copy and PDF
link test passed separately (**1 passed**). All builds and contact-artifact
audits passed; frontend typecheck and lint passed. These tests inspect the
draft link only: no email app was opened and no email was sent.
Evidence:
[`pilot enquiry template r1`](VERIFICATION-RESULTS-2026-11-30-pilot-enquiry-template-r1.json).

This wording has not yet been reviewed in independent owner/adviser sessions.
Final service terms, reviewer authority, privacy/retention choices, secure
hosted intake, backup custody and production operations remain open.

## Complete current production browser coverage — 30 November 2026

The current standalone production build passed the default browser suite (**91
passed, 5 configuration-gated skips; 96 collected**). Each gated case was then
run separately with isolated settings and passed: password recovery with a
fake unreachable SMTP sink and browser-stubbed reset APIs; pilot enquiry
layout and pilot-mode sign-in with a local-only contact; closed checkout with
test-only registration; and a conflicting-caption PDF through deterministic
local extraction. This provides passing evidence for **all 96 unique browser
cases** across the default and gated configurations.

The production build/typecheck and pilot-contact artifact audit passed; the
local test contact was not embedded in production artifacts. The backend suite
passed (**1,164 passed, 1 skipped**), lint passed, and the rendered valuation
PDF bridge pages were visually checked after aligning DCF debt/net-cash labels
and signs. Evidence:
[`production browser gates r1`](VERIFICATION-RESULTS-2026-11-30-production-browser-gates-r1.json).

All test records were synthetic. No email, payment, customer intake or
deployment occurred. First-time owner/adviser acceptance, hosting, security and
privacy/retention arrangements, reviewer authority and final service terms
remain open; automated browser coverage does not establish report accuracy on
unseen customer statements or professional acceptance.

The default development-server browser startup still times out in this local
environment, so the acceptance above used the standalone production server.

## Verify source-page links through actual duplicated-PDF ingestion — 30 November 2026

A two-page fictional statement PDF with identical page text now passes through
PDF text extraction, rule-based compilation, persistence and the authenticated
owner line-items API. Both Revenue source links retain page numbers `[1, 2]`.
This exercises the actual uploaded-file path behind the earlier parser/API
regression. The full backend suite passed (**1,160 passed, 1 skipped**).
Evidence:
[source-page provenance r2](VERIFICATION-RESULTS-2026-11-30-source-page-provenance-r2.json).

The test uses a text PDF and synthetic data; unseen and scanned statements and
independent owner/adviser acceptance still need review.

## Re-run the complete synthetic statement-to-report path — 30 November 2026

The current app processed two freshly generated annual-account PDFs and an
image-only cash-flow PDF through upload, extraction, review, reconciliation,
scenario modeling, valuation and bank-credit compilation. All **84/84**
expected source-period rows matched, six source overlaps were resolved, and
the FY2024–FY2026 scanned FX effects reconciled. The 41-page valuation and
26-page credit paper passed their artifact audits on market snapshot
`nz-market-intelligence-2026-q4-2026-11-29-r3`. Base/downside balance sheets
tied; unpaid release and pre-release downloads remained blocked.

This run found permissive modes on nested synthetic verification output. The
verifier now applies `umask 077`; a fresh replay confirmed all **35 files at
0600** and all directories at **0700**. The permissions regression passed and
the full backend suite passed (**1,159 passed, 1 skipped**). Evidence:
[source-to-report replay r2](VERIFICATION-RESULTS-2026-11-30-source-to-report-r2.json).

The replay uses invented accounts, not customer records. It does not establish
accuracy on unseen statements or replace independent owner/adviser review.
Hosting, privacy/retention, reviewer authority and service terms remain open.

## Preserve exact source-page links when PDF pages repeat — 30 November 2026

The source-text extractor used `pages.index(page)` to record a line's page.
When two PDF pages produced identical text, both lines linked to the first
page. A regression reproduced `[1, 1]` where the review needed `[1, 2]`; the
extractor now records the actual page index. Both the parser test and the
owner line-items API regression pass. The full backend suite passed
(**1,158 passed, 1 skipped**). Frontend lint and typecheck also pass.
Evidence:
[source-page provenance r1](VERIFICATION-RESULTS-2026-11-30-source-page-provenance-r1.json).

This fixes source navigation for the reproduced case. Independent
owner/adviser review of unseen statements, hosted persistent storage,
privacy/retention, reviewer authority and final service terms remain open.

## Make frontend lint repeatable and recheck statement regressions — 30 November 2026

The default ESLint scan of the whole `web/` root produced no output after 180
seconds. Inspection showed 76 TypeScript/JavaScript source, config and script
files. The `web/package.json` lint script now names all source directories and
three root config files explicitly. The regular `npm run lint` check passed,
as did `npm run typecheck`. Financial extraction, source review, report
readiness and reconciliation tests passed (**126 passed**); scanned-statement
OCR and column-layout regressions passed (**5 passed**). Evidence:
[lint and financial regression r1](VERIFICATION-RESULTS-2026-11-30-lint-and-financial-regression-r1.json).

These checks use synthetic statements. Independent first-time owner/adviser
sessions, hosted persistent storage, privacy/retention, reviewer authority and
final service terms remain open pilot gates.

## Withhold unusable extracted values and refresh production acceptance — 30 November 2026

Credit readiness now treats `current_borrowings` and
`non_current_borrowings` as extracted debt, consistent with the financial
model and report compiler. More importantly, tracing non-finite values back to
the provider response found a persistence gap: Python accepted `NaN`/`Infinity`
tokens and ingestion could write them before downstream model filters ran.
Ingestion now replaces unusable amounts with missing values before storage and
shows an owner-facing warning with the original-statement link. The persistence,
API and browser regressions pass. The full backend suite passed (**1,156
passed, 1 skipped**); focused extraction and review tests passed (**72 passed**).
The optimized production build passed TypeScript and the private-contact
artifact audit. The full standalone browser suite passed (**91 passed, 5
configuration-gated skips**). The exact pilot-contact destination, desktop and
mobile enquiry layout, and sign-in-to-proposal route passed separately (**3
tests**). The supplied address remained local/process-scoped; no message or
deployment occurred. Evidence: [readiness follow-up revision 1](VERIFICATION-RESULTS-2026-11-30-readiness-follow-up-r1.json).

At the time of that prior verification, frontend lint was unverified.
Independent owner/adviser sessions, hosting, privacy/retention, reviewer
authority and final service terms remain open.

## Stress the balance-sheet and cash-flow scenario — 30 November 2026

Ran 500 deterministic, seeded synthetic business cases across revenue, opening
cash/debt, working capital, fixed assets, growth, margins, tax, capex, interest,
repayments and distributions. All **1,500** cash roll-forwards and cash-flow
component identities passed; the displayed components differed from the
independently rounded net movement by at most **NZ$0.02**. The model published
480 selected balance-sheet scenarios, and all **1,440** forecast balance checks
tied. It withheld the selected balance sheet in 20 cases with negative closing
cash, with a funding alert and no projected balance-sheet rows.

The existing boundary-assumption regression was increased from 250 to 500
seeded cases. Its focused test passed; the financial-scenario module passed
**36 tests** and the full backend suite passed **1,153 tests, 1 skipped** with
the existing Starlette/httpx deprecation warning. Evidence:
[`VERIFICATION-RESULTS-2026-11-30-financial-scenario-stress-r1.json`](VERIFICATION-RESULTS-2026-11-30-financial-scenario-stress-r1.json).

This tests deterministic arithmetic only. It does not validate business
assumptions or replace review of source statements and forecasts.

## Recheck a hosted preview route — 30 November 2026

A read-only search of the connected Netlify account found no AccountIQ project.
This checkout also has no Netlify, container or other host deployment manifest.
The app's Next.js standalone build does not host the FastAPI API or persist its
SQLite database, uploaded statements and generated reports; the pilot backend
still binds to loopback. A public frontend-only deployment would therefore not
make the owner/adviser application usable. No hosting project was created and
nothing was deployed.

The next deployment decision is a persistent backend and file-storage target,
with HTTPS, protected access, tested recovery, monitoring and the approved
privacy/retention arrangements. Keep real customer records closed until that
service design and the owner decisions are in place.

## Verify the supplied test contact in the private-pilot enquiry flow — 30 November 2026

The standalone production browser check passed (**1 passed**) with the user's
supplied email configured only for the isolated test. The sign-in-to-proposal
journey displayed that exact recipient in the `mailto:` link. The test did not
open an email app or send a message, and no deployment occurred. A fresh
production build was then generated with the enquiry contact blank; its
private-contact artifact audit passed across all 18 routes, leaving the address
out of the current build output. The recipient is not recorded in this evidence
log. Evidence: `VERIFICATION-RESULTS-2026-11-30-current-worktree-r1.json`.

The full standalone production browser suite also passed (**90 passed, 5
configuration-gated skips**). Frontend typecheck passed. ESLint remains
unverified because repeated runs stalled while loading its config/plugin graph;
the development browser server also did not report ready within its 60-second
timeout. The synthetic statement-to-report replay and backend suite are
recorded in the linked evidence JSON.

## Trace conflicting P&L figures through the browser — 30 November 2026

The default E2E backend uses simulated rows, so a browser test using it could
not prove that a real upload reaches the P&L conflict warning. An opt-in local
ingestion mode now parses a synthetic PDF in E2E while explicitly disabling
provider extraction. The browser flow showed both PBT values, blocked
continuation, let the owner classify the alternate line as supporting
information, cleared the conflict and proceeded to report selection. The
browser test passed (**1 passed**); focused parser, ingestion and review tests
passed (**79 passed**); frontend typecheck and lint passed; the full backend
suite passed (**1,153 passed, 1 skipped**) with the existing Starlette/httpx
deprecation warning. Evidence:
[`VERIFICATION-RESULTS-2026-11-30-parser-to-browser-r1.json`](VERIFICATION-RESULTS-2026-11-30-parser-to-browser-r1.json).

## Preserve conflicting P&L captions through ingestion — 30 November 2026

The local parser kept competing P&L captions in its review data but previously
collapsed them before database persistence. A synthetic PDF now verifies the
full local ingestion path: `Profit before tax` of 150,000 and `Net profit before
tax` of 50,000 are both stored, reconciliation marks the file `needs_review`,
and PBT is withheld from report-ready rows. The owner can classify the alternate
caption, rerun extraction and clear the conflict. Focused parser, ingestion and
source-review tests passed (**78 passed**); the full backend suite passed
(**1,152 passed, 1 skipped**) with the existing Starlette/httpx deprecation
warning. No customer data, external contact, payment or deployment was
involved. Evidence:
[`VERIFICATION-RESULTS-2026-11-30-pnl-parser-alias-conflict-r1.json`](VERIFICATION-RESULTS-2026-11-30-pnl-parser-alias-conflict-r1.json).

## Re-run the synthetic statement-to-report and scenario workflow — 30 November 2026

The current backend accepted two fictional annual-account PDFs through the
application, extracted and checked **84 source-period rows**, and resolved six
overlapping-source choices. Cash-flow totals reconciled for FY2024–FY2026 while
the cash-generated subtotal remained separate from reported operating cash
flow. The operating cash-conversion ratios matched the source captions and
periods. Valuation and credit HTML/PDF artifacts passed their built-in audits
(41-page and 26-page PDFs). The server recalculated the optional base/downside
scenario, both selected balance sheets balanced, and report access remained
blocked until review and release.

The run used synthetic records and owner-only temporary storage; no message,
payment or deployment occurred. The generated accounts were text-based PDFs,
so this replay does not add OCR coverage beyond the separate scanned-image
regression. Evidence:
[`VERIFICATION-RESULTS-2026-11-30-source-to-report-r1.json`](VERIFICATION-RESULTS-2026-11-30-source-to-report-r1.json).

## Withhold reports when alternative P&L captions conflict — 30 November 2026

Statement compilation could choose the first available P&L key when multiple
captions represented the same modeled input. A conflict between PBT captions,
for example, could feed the preferred amount into EBITDA without a warning.
Reconciliation now checks revenue, operating-profit/EBIT, PBT and net-profit
aliases for matching amounts, currencies and source periods. Conflicts keep the
source rows visible, withhold the affected EBITDA bridge and block valuation
and credit report preparation until the source statement is clarified. The
financial-review wizard identifies each caption, period, amount, file and page
when available.

The focused reconciliation, metrics and report-gating suites passed (**208
passed**); the full backend suite passed (**1,149 passed, 1 skipped**) with the
existing Starlette/httpx deprecation warning. Frontend typecheck, lint and the
Next.js production build passed. The contact audit ran with the local test
address configured and confirmed it was absent from production files. The
standalone production browser run passed **91 cases
with 4 configuration-gated skips** (**95 collected**). Those four routes then
passed separately, covering all **95 unique cases** for this version. Two
focused development browser regressions also passed for the changed warning
screen and local draft link. The local enquiry test setting matches the
supplied address and remains ignored local configuration; no email was sent.
Evidence:
[`VERIFICATION-RESULTS-2026-11-30-pnl-alias-bridge-r1.json`](VERIFICATION-RESULTS-2026-11-30-pnl-alias-bridge-r1.json).

## Withhold cash conversion when net-profit captions conflict — 30 November 2026

Cash-flow review previously selected the last available net-profit caption for
a period. When `net_profit` and `net_profit_after_tax` disagreed, that could
change the operating-cash-conversion ratio without review. The review now
checks the aliases for value, currency and reporting-period agreement. A
conflict withholds the ratio, sets `source_conflict`, and displays a warning.
The credit-paper table preserves that status as “Not available” instead of
recalculating the ratio from one caption. The focused reconciliation and report
compilation tests passed (**113 tests**); the full backend suite passed
(**1,145 passed, 1 skipped**) with the existing Starlette/httpx deprecation
warning. Evidence:
[`VERIFICATION-RESULTS-2026-11-30-profit-alias-cash-conversion-r1.json`](VERIFICATION-RESULTS-2026-11-30-profit-alias-cash-conversion-r1.json).

## Withhold cash movement checks when cash aliases conflict; isolate pytest files — 29 November 2026

Cash-flow review previously selected a balance-sheet cash caption without
checking whether other recognized cash captions for the same date disagreed.
It now withholds the balance-sheet movement comparison and displays a review
warning when aliases conflict on value, currency or reporting date in the
current or adjacent prior year. The cash-flow activity-total check remains
available. Testing also found pytest was sharing the project's `data/pdfs`
store despite using a temporary SQLite database; the upload test collided with
existing files and received suffixed names. Each pytest process now gets its
own temporary `ACCOUNTIQ_DATA_DIR`; existing project data was preserved.

The alias-conflict regression passed for current and prior periods, the
isolated storage/upload checks passed (**4 tests**), the financial
reconciliation module passed (**61 tests**), and the full backend suite passed
(**1,143 passed, 1 skipped**) with the existing Starlette/httpx deprecation
warning. Evidence:
[`VERIFICATION-RESULTS-2026-11-29-cash-alias-test-isolation-r1.json`](VERIFICATION-RESULTS-2026-11-29-cash-alias-test-isolation-r1.json).

## Protect and verify the public health route — 29 November 2026

The public `/health` route now checks that the existing SQLite file can be
opened read-only and that the expected users table exists. It returns generic
database readiness without exposing the server's absolute file path, and a
missing or unusable store returns HTTP 503 without creating a database. The
focused auth suite passed (**24 tests**); the full backend suite passed
(**1,140 passed, 1 skipped**) with the existing Starlette/httpx deprecation
warning. Frontend lint and TypeScript checks passed. Evidence:
[`VERIFICATION-RESULTS-2026-11-29-health-readiness-r1.json`](VERIFICATION-RESULTS-2026-11-29-health-readiness-r1.json).

## Verify isolated private-pilot backend startup — 29 November 2026

The pilot configuration initialized a fresh temporary SQLite store and the
in-process `/health` endpoint returned HTTP 200. The data directory and
database parent were mode `0700`; the database was `0600`. This check used an
ephemeral test-only signing key and synthetic empty storage. The environment
denied binding a network listener to `127.0.0.1`, so this does not verify a
live browser-to-backend connection. Device encryption also remains
unverified: `fdesetup status` returned “Unknown volume or device specifier: /”.
Evidence: [`VERIFICATION-RESULTS-2026-11-29-pilot-runtime-r1.json`](VERIFICATION-RESULTS-2026-11-29-pilot-runtime-r1.json).

## Run current owner/adviser browser acceptance — 29 November 2026

The full disposable development browser suite passed **90 cases with 4
configuration-gated skips** (**94 collected, no failures**). The four skipped
cases were then run separately and passed: password recovery with fake
loopback SMTP and browser-stubbed reset APIs; private-pilot sign-in to the
proposal; the closed-checkout route with registration limited to the isolated
E2E database; and omission of an unapproved contact address from production
pages. The production build and pilot-contact artifact audit passed with the
local test address configured; it was absent from production artifacts. No
email or payment was sent. Evidence:
[`VERIFICATION-RESULTS-2026-11-29-owner-adviser-browser-r4.json`](VERIFICATION-RESULTS-2026-11-29-owner-adviser-browser-r4.json).

Coverage includes marketing, owner/adviser workspaces, statement extraction and
source review, historical cash-flow and balance-sheet analysis, three-year
base/downside scenarios, valuation and credit intake, release controls,
accessibility and responsive layouts. All 94 browser cases now have a passing
run recorded across the default and isolated configurations. These are
synthetic tests; independent owner/adviser sessions and the privacy, service
terms, reviewer-authority, hosting, retention and backup gates remain open.

The full backend suite passed (**1,139 passed, 1 skipped**) with the existing
Starlette/httpx deprecation warning. Frontend lint and TypeScript checks passed.

The synthetic upload-to-report replay also passed with an image-only cash-flow
PDF containing the foreign-exchange effect. OCR recognized that source line;
the extracted value reconciled in all three annual cash-flow periods, and the
valuation and credit HTML/PDF audits passed. This checks one generated scan,
not OCR accuracy on unseen or real financial statements. Evidence:
[`VERIFICATION-RESULTS-2026-11-29-scenario-appendix-source-to-report-r9.json`](VERIFICATION-RESULTS-2026-11-29-scenario-appendix-source-to-report-r9.json).

## Clarify how the credit paper fits the private pilot — 29 November 2026

The private pilot page now says the proposal and fee cover valuation only,
identifies the bank-credit paper as a separate service, and links to its
proposed scope. The offer remains a draft with no checkout or customer upload;
credit scope, reviewer, fee and terms are still unapproved. The focused pilot
page browser check passed in development and production. The production build
also passed its contact-artifact audit; frontend lint and TypeScript passed.
Evidence:
[`VERIFICATION-RESULTS-2026-11-29-pilot-scope-credit-r2.json`](VERIFICATION-RESULTS-2026-11-29-pilot-scope-credit-r2.json).

## Replay financial statements through valuation and credit — 29 November 2026

The isolated synthetic verifier passed against the current backend. It uploaded
two fictional annual-account PDFs, checked 84 extracted source-period rows,
resolved six overlapping-source conflicts, and verified the historical P&L,
balance sheet, cash flow, working capital and scenario calculations. Valuation
and bank-credit content, HTML and PDFs passed their artifact audits; the
scenario appendix was recalculated server-side and its base/downside balance
sheets reconciled. Pre-review downloads and unpaid release stayed blocked, and
no email or payment was sent. Evidence:
[`VERIFICATION-RESULTS-2026-11-29-scenario-appendix-source-to-report-r8.json`](VERIFICATION-RESULTS-2026-11-29-scenario-appendix-source-to-report-r8.json).

The 123 focused financial tests, web lint and TypeScript checks passed. The
first Playwright attempt could not start because the default loopback ports
were occupied; the subsequent disposable-copy browser run and separately
gated production cases passed, as recorded above. These synthetic checks do
not replace independent owner/adviser sessions or resolve the privacy,
service-terms, reviewer-authority, hosting, retention and backup gates.

## Pass the configuration-gated production browser routes — 29 November 2026

The five cases skipped by the default standalone production suite were run
separately in their required isolated configurations and all passed: password
recovery using a fake loopback mail sink and browser-stubbed reset APIs;
unapproved-contact omission on the homepage and pilot page; pilot enquiry
instructions at desktop and phone widths; private-pilot sign-in to the proposal
using a reserved `.invalid` address; and closed checkout with synthetic
registration enabled only in an isolated test database. No email or payment was
sent. Combined with the default run's 89 passing cases, this covers all 94
unique collected production browser cases with no failures. The default run
still records its five configuration-gated skips; the separate passes do not
change that result.

The test enquiry recipient remains a local-only setting for opening an email
draft. It is ignored by git and was excluded from disposable production build
artifacts. It does not send email or authorize a live customer contact route.
Evidence: [`VERIFICATION-RESULTS-2026-11-29-scenario-appendix-source-to-report-r7.json`](VERIFICATION-RESULTS-2026-11-29-scenario-appendix-source-to-report-r7.json).

Independent owner/adviser acceptance, privacy and service terms, reviewer
authority, hosted security, retention/deletion and off-device backup decisions
remain open; no public launch or customer-record intake is approved.

## Verify the scenario workflow in the standalone production build — 29 November 2026

The current standalone Next.js production build passed its TypeScript build
check and pilot-contact artifact audit. The full production browser suite passed
**89 tests with 5 configuration-gated skips** (**94 collected, no failures**).
It includes the financial-scenario appendix journey along with owner/adviser
workspaces, statement review, valuation and credit intake, report access,
accessibility and mobile layouts. The disposable build excluded local
environment files; no local test address was included. Tests used synthetic
storage on temporary loopback ports and sent no email or payment.

The skipped cases need separate configurations: password recovery, enquiry
instructions, unapproved-contact omission, private-pilot sign-in and
closed-checkout access. This does not approve a live contact address or enable
any of those routes. Evidence:
[`VERIFICATION-RESULTS-2026-11-29-scenario-appendix-source-to-report-r6.json`](VERIFICATION-RESULTS-2026-11-29-scenario-appendix-source-to-report-r6.json).

Independent owner/adviser acceptance, privacy and service terms, reviewer
authority, hosted security, retention/deletion and off-device backup decisions
remain open; no public launch or customer-record intake is approved.

## Run the full development browser suite after the scenario UI change — 29 November 2026

The complete Playwright development suite passed **89 tests with 5
configuration-gated skips** (**94 collected, no failures**). The run covered
owner and adviser workspaces, financial statement upload/review, historical
balance-sheet and cash-flow analysis, scenario modeling and appendix opt-in,
valuation and credit intake, report access, operator review, accessibility,
marketing and responsive layouts. It ran from a disposable frontend copy with
Webpack, isolated synthetic backend storage and temporary loopback ports; no
client data, email or payment was used.

The skipped cases were password recovery, enquiry instructions, unapproved
production contact omission, private-pilot sign-in and closed checkout. They
require specific runtime/build configuration and were not exercised in this
run. This was a development browser suite; the complete standalone production
browser suite has not been rerun after the scenario appendix UI change.
Evidence: [`VERIFICATION-RESULTS-2026-11-29-scenario-appendix-source-to-report-r5.json`](VERIFICATION-RESULTS-2026-11-29-scenario-appendix-source-to-report-r5.json).

Independent first-time owner/adviser acceptance and all privacy, commercial,
professional-authority, hosted-security, retention and backup decisions remain
open launch gates.

## Pass the financial-scenario owner-workflow browser regression — 29 November 2026

The targeted Playwright journey passed (**1 passed**). It checked the editable
three-year income, cash-flow and selected balance-sheet outputs; base and
downside cases; report-appendix opt-in; clearing the stale result and opt-in
after changing an input; and restoring the saved scenario after reload. It ran
against a disposable frontend copy, fresh synthetic backend storage and
temporary loopback ports, leaving the existing development server untouched.

The browser journey now complements the passing valuation and credit
source-to-report replay and the full backend suite (**1,139 passed, 1 skipped**).
The complete browser suite has not been rerun after the appendix UI change, and
synthetic automation does not replace first-time owner/adviser acceptance.
Evidence: [`VERIFICATION-RESULTS-2026-11-29-scenario-appendix-source-to-report-r4.json`](VERIFICATION-RESULTS-2026-11-29-scenario-appendix-source-to-report-r4.json).

No customer records, email, payment, hosted service, commit, push or deployment
were used. Legal/privacy and service terms, reviewer authority, hosted security,
retention, backup and independent acceptance remain open launch gates.

## Record the scenario-model browser-test environment block — 29 November 2026

The existing Playwright journey for the interactive three-year scenario,
balance-sheet and cash-flow outputs, downside case, appendix opt-in and stale
input reset was attempted on isolated loopback ports. The sandbox denied the
FastAPI test server's bind before the app or test body ran, so this produced no
browser pass or product failure. The backend source-to-report replay and full
backend suite remain passed; the browser journey still needs a rerun in an
environment that permits isolated local servers.

Evidence: [`VERIFICATION-RESULTS-2026-11-29-scenario-appendix-source-to-report-r3.json`](VERIFICATION-RESULTS-2026-11-29-scenario-appendix-source-to-report-r3.json).
No customer data or contact message was used. The latest full production browser
suite predates the scenario appendix UI, so this remains an open verification
item.

## Verify the scenario appendix in valuation and credit papers — 29 November 2026

Expanded the synthetic route replay to include the optional scenario appendix in
both report types. The credit paper now also proves that its report worker
recalculates the owner-entered base case and downside, excludes private scenario
inputs from report context, and renders the appendix in HTML and PDF. Both
reports passed their artifact audits: 41-page valuation paper and 26-page
bank-credit paper. The verifier matched all 84 expected source-period rows;
base and downside balance sheets reconciled. Review/payment release gates
remained active.

The first versioned evidence note transcribed 81 expected rows. The verifier
output showed 84; revision 2 records the corrected count and adds credit-paper
appendix coverage without changing the earlier evidence file. Evidence:
[`VERIFICATION-RESULTS-2026-11-29-scenario-appendix-source-to-report-r2.json`](VERIFICATION-RESULTS-2026-11-29-scenario-appendix-source-to-report-r2.json).

All accounts and assumptions were fictional. The local contact build audit
passed and no message was sent. No payment, hosted release, commit, push or
deployment occurred. The appendix browser journey and independent
owner/adviser acceptance remain open; commercial pilot gates remain open.

## Verify the financial-scenario appendix through valuation and credit reports — 29 November 2026

The opt-in scenario appendix is now recalculated by the report worker from
allowlisted input fields. Its forecast, cash-flow, debt-service, selected
balance-sheet, downside and limitations tables render in the valuation paper;
the private input payload stays out of report context. The quality audit accepts
the appendix only when its tables are structurally valid, preserves all 21
required valuation sections, and continues to reject malformed appendices and
unrecognized report sections. This follow-up fixed an audit mismatch exposed by
the actual report replay.

The isolated synthetic upload-to-report verifier matched all 81 expected
statement rows. Valuation content, HTML and 41-page PDF audits passed; the
23-page bank-credit HTML/PDF audits passed. The base and downside year-one
balance sheets reconciled to NZ$807,564 and NZ$771,836 of assets. Review and
payment gates remained in force. Focused tests passed (**307 passed**); the full
backend suite passed (**1,139 passed, 1 skipped**) with the existing
Starlette/httpx deprecation warning. The local pilot-contact build audit passed
without finding an unapproved address in artifacts; no email was opened or
sent.

Evidence: [`VERIFICATION-RESULTS-2026-11-29-scenario-appendix-source-to-report-r1.json`](VERIFICATION-RESULTS-2026-11-29-scenario-appendix-source-to-report-r1.json).
The statement data and scenario are fictional. The scenario remains illustrative,
and the appendix browser flow was not rerun in this backend-only validator fix.
Privacy and service terms, reviewer authority, hosted security, retention and
backup decisions, and independent owner/adviser acceptance remain open. No
commit, push or deployment occurred.

Correction recorded 29 November 2026: the underlying verifier output for this
run showed 84 expected statement rows; this first prose/evidence draft stated
81. Revision 2 records the verified count and adds the credit-paper appendix
route.

## Withhold conflicting balance-sheet aliases — 29 November 2026

Financial analysis, valuation snapshots and credit-paper balance-sheet details
now withhold a measure when recognized aliases such as “cash and bank” and
“cash”, or “total debt” and “borrowings”, materially disagree or have
incompatible currency/reporting-date metadata. The owner review labels the
affected model value “Review source lines” and explains that the original
statement rows should be checked before relying on the measure. Matching
aliases remain usable. This prevents the report from silently choosing one
conflicting source row.

The focused financial-metrics, valuation and report-prompt tests passed (180);
the full backend suite passed (**1,131 passed, 1 skipped**). Frontend lint,
typecheck, optimized production build/contact artifact audit and the isolated
production browser regression passed (**1 browser case**). `git diff --check`
passed. The browser case used synthetic values, temporary app files and a
temporary database on isolated loopback ports; no customer records, email,
payment or hosted service were used. Evidence:
[`VERIFICATION-RESULTS-2026-11-29-balance-sheet-alias-conflicts-r1.json`](VERIFICATION-RESULTS-2026-11-29-balance-sheet-alias-conflicts-r1.json).

This check covers the tested alias groups and conflict conditions. It does not
prove all statement extraction or mapping is correct; owners and advisers must
still verify source pages before using generated valuation or credit material.

## Re-run the full production browser suite after the source-conflict fix — 29 November 2026

The current standalone production build and contact-artifact audit passed; the
full desktop and mobile browser suite passed **90 tests with 4
configuration-gated skips** (**94 collected**, no failures). It includes the
new source-alias warning regression and covers owner/adviser workspaces,
financial statement review, cash-flow and balance-sheet scenarios, valuation
and credit intake, report generation/delivery, marketing, accessibility and
responsive layouts. The four skipped routes are password recovery, pilot
enquiry instructions, private-pilot sign-in and closed checkout; separate
production-configuration tests for those routes are recorded below. The local
test enquiry address and `.env.local` were excluded from the isolated copy, and
the build audit confirmed no unapproved contact was embedded. The run used
temporary E2E storage and dedicated loopback ports; no customer data, email,
payment or hosted service was used. Evidence:
[`VERIFICATION-RESULTS-2026-11-29-owner-adviser-production-browser-r3.json`](VERIFICATION-RESULTS-2026-11-29-owner-adviser-production-browser-r3.json).

Synthetic browser coverage does not replace independent first-time owner and
adviser acceptance or verify behavior after deployment.

## Recheck the first-visit marketing flow on the local preview — 29 November 2026

The configured local pilot enquiry link matched the test destination on the
existing loopback preview. The full public-page Playwright subset passed **14
tests**, with **2 expected mode-gated skips** and no failures. Coverage included
proposed pricing and pilot disclosures, fictional report labels and PDFs,
statement-handling guidance, keyboard navigation, menu behavior, sample-table
accessibility, and layouts from 320 px through desktop. The test address remains
in ignored `web/.env.local`; it is not recorded in this evidence or production
artifacts. No email app opened, no message was sent, and no customer data was
used. Evidence: [`VERIFICATION-RESULTS-2026-11-29-public-marketing-local-r1.json`](VERIFICATION-RESULTS-2026-11-29-public-marketing-local-r1.json).

The NZ quarterly market-intelligence and sector-library regression tests also
passed (**23 passed**). The full backend suite passed (**1,126 passed, 1
skipped**) with one existing Starlette/httpx deprecation warning.

This is local UI evidence, not independent owner/adviser acceptance or approval
to collect records. Legal/privacy, professional authority, secure hosted
operation, retention and backup decisions remain open.

## Remove tracked test databases from the Git index — 29 November 2026

The 13 numbered `accountiq_e2e` SQLite snapshots are now removed from the Git
index. Their local files were preserved and remain covered by `.gitignore`;
the removals are staged but were not committed. The full database contents
were not read or printed. This removes them from a future release commit, but
does not rewrite existing Git history. If those snapshots were previously
published to a remote, assess that exposure separately before sharing the
repository again.

## Recheck customer-facing failure messages — 29 November 2026

An audit of the current backend found no reviewed 500 response that returns a
raw exception string. Registration and company creation use server-side
exception logging with generic responses; the report-status endpoint receives
customer-safe failure text from the report worker; payment setup returns fixed
configuration guidance. Existing tests for registration/company database
failures and report-worker sanitisation passed (**48 passed** across
`test_admin_gate.py` and `test_auth.py`; **1 passed** for the report-worker
failure route). The full backend suite most recently passed **1,126 tests**
with 1 skip.

The check is limited to these reviewed backend paths. Apply the same rule to
future handlers and avoid logging statement contents, credentials or other
client data.

## Keep the forecast margin aligned with edited starting figures — 29 November 2026

The scenario lets an owner edit starting revenue and EBITDA, while forecast
EBITDA is calculated from revenue and the separate margin assumption. That
separation was not obvious after a starting figure changed. The form now offers
“Copy margin from current base figures”, which recalculates EBITDA ÷ revenue
and updates the forecast assumption. A production-browser regression changed
both starting figures, checked the copied margin, restored the source amounts,
and confirmed the original margin before running the scenario (**1 passed**).

The backend suite passed (**1,126 passed, 1 skipped**); frontend lint and
typecheck passed; the optimized production build and pilot-contact artifact
audit passed. The production browser test used a fresh temporary database on
isolated loopback ports; the existing preview service was left running. No
message, payment or deployment occurred. Evidence:
[`VERIFICATION-RESULTS-2026-11-29-scenario-margin-copy-r1.json`](VERIFICATION-RESULTS-2026-11-29-scenario-margin-copy-r1.json).

Synthetic browser checks do not replace independent owner/adviser sessions or
validation against real business outcomes. Hosted-pilot operational, privacy,
legal, reviewer-authority and backup gates remain open.

## Render the pilot enquiry decision at production request time — 29 November 2026

A pilot-mode browser test showed that the production homepage and offer page
were statically rendered. Consequently, an approved contact configured only
at runtime remained hidden. Both routes now render per request, allowing the
runtime approval gate to control the link without embedding the local test
address in the built artifacts. The production route table reports both pages
as dynamic; the contact-artifact audit still passes.

The repeatable `npm run test:e2e:pilot-prod` command passes using a reserved
`.invalid` address. The corresponding production test with contact approval
disabled also passes, as do the production marketing and scenario regression
checks (**11 passed, 2 mode-gated skips**). The complete standalone production
browser suite then passed **89 tests**, with 4 configuration-gated skips and no
failures. It includes owner/adviser workspace journeys, statement review,
financial modeling, report flows, accessibility and mobile coverage. No email
was opened or sent. The E2E runner creates its database and PDFs under a fresh
temporary directory outside the repository and removes it in global teardown;
the completed suite left no generated directory behind.
Evidence:
[`VERIFICATION-RESULTS-2026-11-29-pilot-contact-runtime-r1.json`](VERIFICATION-RESULTS-2026-11-29-pilot-contact-runtime-r1.json).

The `.invalid` address is a test fixture and does not approve a real public
contact. Independent owner/adviser acceptance and hosted-pilot operational,
privacy and legal gates remain open.

## Show missing same-date scenario inputs explicitly — 29 November 2026

Source-confirmed statement testing showed that a matched balance-sheet date can
still have unfilled model inputs when the source uses broad captions such as
“trade and other receivables/payables.” The scenario now lists every same-date
opening figure it could not safely prefill and asks the user to check statement
notes and classifications. It continues to leave broad working-capital
captions blank instead of guessing their operating content. A Playwright
regression now passes against the production build and asserts that the inputs
remain blank. The existing end-to-end scenario case also passes, confirming
that exact same-date source balances still prefill and the three-year base and
downside model still calculates.

Frontend lint, typecheck and optimized production build passed; the build audit
confirmed the local pilot enquiry contact was not embedded. The two browser
tests ran with a dedicated temporary database; the existing preview services
and customer data were not used. The public marketing browser suite passed 9
checks with 2 expected mode-gated skips. It verified the local test enquiry
link and desktop/mobile instructions, and a separate production browser test
confirmed that the unapproved address is omitted from the homepage and pilot
proposal. No email was sent. Evidence:
[`VERIFICATION-RESULTS-2026-11-29-scenario-prefill-ui-r1.json`](VERIFICATION-RESULTS-2026-11-29-scenario-prefill-ui-r1.json).

The fixtures are synthetic. These checks do not validate unseen statement
layouts or establish independent owner/adviser acceptance.

## Re-run source-confirmed signed statements through current report routes — 29 November 2026

Three signed annual statements for 2023–2025 passed through current upload,
extraction, source review, reconciliation and both report routes. The five
source tie-out checks passed; NZD was identified in the statements; and whole
currency units were reused only after the original files matched their prior
user-confirmed unit reviews. Eighteen confirmed classifications were reused.
Valuation (37 pages) and credit (23 pages) HTML/PDF audits and expected-content
checks passed. Both compiled the current indexed market snapshot. No public
link was supplied in this test and no company-background facts were retained.
Evidence:
[`VERIFICATION-RESULTS-2026-11-29-source-confirmed-owner-statements-r1.json`](VERIFICATION-RESULTS-2026-11-29-source-confirmed-owner-statements-r1.json).

The first two setup attempts were safely held for missing unit/source choices;
the successful private run reused confirmations only for matching source
hashes. The output contains sensitive financial statements and reports and
remains owner-only in `/private/tmp/accountiq-wayne-readiness-20261129-r1/`.
OpenAI and SMTP were disabled. This is a single source-set retest, not general
accuracy evidence or independent professional approval.

## Keep local databases and statement-review artifacts out of new Git changes — 29 November 2026

The repository contained 13 tracked `accountiq_e2e` SQLite snapshots with
non-zero user/company/document/financial-row/report tables, plus untracked
runtime copies and PDF review scratch files. `.gitignore` now excludes SQLite
database/WAL files and temporary PDF review artifacts while keeping the two
reusable reference JSON templates visible. The current untracked runtime and
scratch files now match those ignore rules; their local copies were preserved.

The local snapshots were subsequently removed from the index in the current
workspace. Their files remain on disk; no database contents were printed or
deleted, and no commit or history rewrite was performed. See the current index
cleanup record at the top of this file.

## Re-run scanned statement-to-report paths against the current workspace — 29 November 2026

Two generated annual accounts PDFs and an image-only cash-flow PDF again passed
through upload, extraction, source review, reconciliation, financial scenarios
and both report routes. All **84/84** expected statement-period rows matched;
six conflicts were resolved; FX cash effects of NZ$1,250, NZ$1,000 and NZ$4,000
reconciled; and period-aligned cash-conversion ratios of 1.7094x, 1.3228x and
1.3625x were verified. The valuation and credit historical statement tables
matched the source expectations. Base and downside three-year scenarios
balanced; the 37-page valuation and 23-page credit paper passed their artifact
audits and carried the indexed NZ market snapshot. The review/release controls
and synthetic watermark passed. Evidence:
[`VERIFICATION-RESULTS-2026-11-29-fx-scanned-upload-to-report-r3.json`](VERIFICATION-RESULTS-2026-11-29-fx-scanned-upload-to-report-r3.json).

The source PDFs were generated and fictional; OCR confidence was 0.70. No live
provider, payment, email or deployment was used. The full backend suite passed
(1,126 passed, 1 skipped), and frontend lint, typecheck, production build and
the pilot-contact artifact audit passed. This does not establish accuracy on
real/unseen statements, independent adviser acceptance or hosted-pilot
readiness.

## Keep pilot settings inside the pilot runtime — 29 November 2026

The shared admin Settings endpoint could write a pilot API key, model or demo
mode to the project-level `.env`. The private pilot launcher deliberately
isolates its configuration, so this could make a later non-pilot run inherit a
setting entered while operating the pilot. Pilot-mode settings are now
read-only in the UI, and the API returns HTTP 409 for update attempts without
changing the process environment or `.env`. Non-pilot local settings retain
their existing behavior. The admin settings suite passed (**25 tests**), the
full backend suite passed (**1,126 passed, 1 skipped**), frontend lint,
typecheck and production build passed, and the production contact-artifact
audit confirmed the local enquiry address was not embedded. `git diff
--check` passed.

The UI e2e assertion now checks the pilot read-only state when pilot mode is
enabled. A new browser run was not started in this environment; earlier pilot
browser attempts were blocked before assertions by denied localhost binds. No
key, client data, message, payment or deployment was involved.

## Preserve revised statements uploaded through the admin route — 29 November 2026

A same-name PDF uploaded through the admin route could replace the source file
already referenced by an earlier extraction record, then fail on SQLite's
unique filepath constraint. This could make the stored source appear to disagree
with the values previously extracted from it. The route now stages company-name
extraction in a per-upload temporary directory, assigns a versioned filename
when a source name already exists, writes only to a newly created path, and
returns the selected company name. The owner wizard continues to preserve and
reuse identical source versions.

The regression first reproduced the overwrite/insert failure, then passed with
both original and revised source bytes retained (**17 focused upload and
isolation tests passed**). The full backend suite passed (**1,124 passed, 1
skipped**); `git diff --check` passed. Evidence:
[`VERIFICATION-RESULTS-2026-11-29-preserve-admin-upload-source-versions-r1.json`](VERIFICATION-RESULTS-2026-11-29-preserve-admin-upload-source-versions-r1.json).

The test uses fictional files and a temporary file store. The exclusive-create
fallback protects filename selection during concurrent uploads, but this
regression does not constitute load testing of concurrent uploads.

## Preserve simultaneous same-name admin uploads — 29 November 2026

Added a concurrent FastAPI regression for two different PDFs uploaded to the
same company with the same source filename. Both requests complete with distinct
document IDs and versioned filenames, and both stored paths retain their
respective source bytes. This exercises the exclusive-create retry used when
two uploads race for a candidate filename. The admin-upload fix, owner-wizard
versioning and user isolation passed **18 focused tests**. The full backend
suite passed (**1,125 passed, 1 skipped**); `git diff --check` passed. Evidence:
[`VERIFICATION-RESULTS-2026-11-29-concurrent-admin-upload-source-versions-r1.json`](VERIFICATION-RESULTS-2026-11-29-concurrent-admin-upload-source-versions-r1.json).

The concurrency test covers two requests using local synthetic files. It is a
regression check, not a multi-user load or hosted-storage durability test.

## Re-run the scanned source-to-report path against the current workspace — 29 November 2026

The current synthetic upload-to-report replay passed again through two annual
accounts PDFs and an image-only cash-flow PDF. All **84/84** expected
statement-period rows matched. The OCR-derived exchange-rate cash effects of
NZ$1,250, NZ$1,000 and NZ$4,000 reconciled for FY2024–FY2026, and cash
conversion remained 1.71x, 1.32x and 1.36x. The cash-conversion values,
selected historical statements and source periods reached both the valuation
and credit report pipelines. Base and downside three-year balance-sheet
scenarios reconciled; both generated HTML/PDF report pairs passed their content
or artifact audits. The valuation PDF had 37 pages and the bank credit PDF had
23 pages. Evidence:
[`VERIFICATION-RESULTS-2026-11-29-fx-scanned-upload-to-report-r2.json`](VERIFICATION-RESULTS-2026-11-29-fx-scanned-upload-to-report-r2.json).

The latest full backend suite passed (**1,123 passed, 1 skipped**) and frontend
lint and typecheck passed. The generated scan is fictional, and OCR confidence
was 0.70; its source-line mapping was reviewed and currency required explicit
confirmation. A focused browser rerun could not start its isolated backend
because the execution environment denied a localhost port bind. This replay
does not establish accuracy on unseen business statements, independent
owner/adviser acceptance, professional report approval or hosted-pilot
readiness.

## Carry a scanned cash-flow line through both report pipelines — 29 November 2026

A generated image-only cash-flow PDF passed through upload, Tesseract OCR,
source-line review, explicit currency confirmation, reconciliation, scenario
modeling and both report pipelines. All **84/84** expected statement-period
rows matched; the separately reported FX cash effects of NZ$1,250, NZ$1,000 and
NZ$4,000 for FY2024–FY2026 reconciled. The FY2025 operating cash-conversion
ratio now correctly displays as **1.32x**: the profit statement used a bare
comparative year while the cash-flow source stated “Year ended 31 March 2025.”
The shared annual-continuation rule accepts that matching annual period while
continuing to reject interim/annual mismatches and conflicting dated periods.

The pass also fixed a credit-paper schema failure: currency-confirmation
caveats now stay in the bank paper's financial section without adding an
unsupported `introduction` section. Valuation and credit HTML/PDF audits passed;
page 9 of the 23-page credit PDF was visually reviewed. The FY2024–FY2026
cash-conversion ratios were 1.71x, 1.32x and 1.36x, with cash-flow checks
reconciled. Base and downside forecast balance sheets tied to zero.

Focused reconciliation and wizard tests passed (**171 passed**); the full
backend suite passed (**1,123 passed, 1 skipped**). Evidence:
[`VERIFICATION-RESULTS-2026-11-29-fx-scanned-upload-to-report-r1.json`](VERIFICATION-RESULTS-2026-11-29-fx-scanned-upload-to-report-r1.json).

The scan is generated and fictional. OCR line confidence was 0.70, mapping was
reviewed, and NZD required explicit confirmation from the source. This is not
evidence of accuracy on real or unseen statement layouts. Independent
owner/adviser acceptance, approved service terms and reviewer authority,
hosted intake/storage, retention/deletion, backup custody and production
operations remain open pilot gates; commercial launch is not approved.

## Re-run owner/adviser journeys against the production build — 29 November 2026

The standalone production build passed **88 of 92** browser cases with no
failures; 4 conditional cases were skipped in this invocation. Owner and
adviser workspaces, client separation, statement review, financial modeling,
valuation/credit intake, operator release/hold, public marketing, accessibility
and mobile layouts passed. Frontend lint, typecheck, build and the contact
artifact audit passed; the local test address was not embedded. Separate
production-configured tests have already passed each of the four gated routes,
covering all 92 unique cases across the two runs. See
[`VERIFICATION-RESULTS-2026-11-29-owner-adviser-production-browser-r2.json`](VERIFICATION-RESULTS-2026-11-29-owner-adviser-production-browser-r2.json)
and [`VERIFICATION-RESULTS-2026-11-29-production-gated-paths-r1.json`](VERIFICATION-RESULTS-2026-11-29-production-gated-paths-r1.json).

The browser tests use synthetic data and local services; independent first-time
owner/adviser sessions and the hosted-pilot security, privacy, legal, retention,
backup and operations gates remain open.

## Make wide sample-model tables easier to discover — 29 November 2026

Visual review found that visitors could scroll through the nine-column
forecast table but were not told that additional columns existed. The sample
guide now shows a brief scroll/swipe instruction linked to both forecast table
regions, which remain keyboard focusable. A visible focus outline and
ArrowRight scrolling were confirmed in the browser. The focused sample-scenario
test passed against the standalone production build (**1 passed**); it also
checks the base/downside figures, mobile page overflow and accessibility. Lint,
typecheck, production build and the pilot-contact artifact audit passed.
Evidence:
[`VERIFICATION-RESULTS-2026-11-29-sample-table-scroll-r1.json`](VERIFICATION-RESULTS-2026-11-29-sample-table-scroll-r1.json).

The full production browser suite result above predates this small UI change;
the focused updated production check passed. Independent owner/adviser
acceptance and hosted-pilot gates remain open.

## Trace the FX cash effect through statement-PDF upload — 29 November 2026

The synthetic acceptance fixture now includes separately reported exchange-
rate effects in all three annual cash-flow statements. Two generated statement
PDFs passed through application upload, text extraction, source-line review,
financial reconciliation, scenario modeling, valuation and credit-report
generation. All **84/84** expected statement-period rows matched. The FX
effects were NZ$1,250, NZ$1,000 and NZ$4,000 for FY2024–FY2026 respectively;
each cash-movement check reconciled. Both reports passed their HTML/PDF audits,
and page 9 of the generated credit paper was visually checked after splitting
the wide cash-flow display into readable movement and checks tables.

Focused extraction/reconciliation/report tests passed (**199 passed**); the
full backend suite passed (**1,120 passed, 1 skipped**). The frontend
production build and pilot-contact artifact audit passed with the local test
address configured; the address was not embedded. Evidence:
[`VERIFICATION-RESULTS-2026-11-29-fx-upload-to-report-r2.json`](VERIFICATION-RESULTS-2026-11-29-fx-upload-to-report-r2.json).

The uploaded PDFs have native text layers and entirely fictional data. This
does not establish scanned-PDF OCR accuracy on unseen statement layouts or
replace owner/adviser acceptance. Hosted intake, retention/deletion, backup
custody, approved terms, reviewer authority and production operations remain
open pilot gates.

## Preserve separately reported FX effect on cash — 29 November 2026

Extraction now retains the separately reported effect of exchange-rate changes
on cash and cash equivalents. The historical cash-movement check includes the
line only when present and aligned to the same reporting period and currency;
the credit-paper table shows it in a separate optional column. General
unrealised foreign-exchange gains and losses are not treated as this line. This
matches the presentation in [NZ IAS 7 paragraph 28](https://standards.xrb.govt.nz/standards-navigator/nz-ias-7/).

Focused extraction, source-review, reconciliation and credit-table tests passed;
the financial-review API suite passed (**111 tests**). A seeded synthetic
source-page replay now follows the FX line through mapping review, financial
reconciliation, credit-report generation, browser HTML and PDF. Visual review
of the generated 22-page PDF found and fixed a dense cash-flow schedule: cash
movements and cash-conversion/reconciliation checks now render as two readable
tables, while the stored source schedule remains complete. The full backend
suite passed (**1,119 passed, 1 skipped**); frontend lint, typecheck, production
build and pilot-contact artifact audit passed. Evidence:
[`VERIFICATION-RESULTS-2026-11-29-cash-flow-fx-effect-r1.json`](VERIFICATION-RESULTS-2026-11-29-cash-flow-fx-effect-r1.json).

The replay uses synthetic source pages and does not exercise OCR on original
uploaded statement PDFs or validate unseen statement layouts. Independent
owner/adviser acceptance is still required. Hosted intake, retention/deletion,
backup custody, approved terms, reviewer authority and production operations
remain open pilot gates.

## Add a fictional model walkthrough to the public sample guide — 29 November 2026

The sample report guide now lets visitors compare a fixed fictional base case
and a predefined downside sensitivity for cash flow, debt service and the
selected balance-sheet roll-forward. `/public/sample-scenario` has no login,
accepts no visitor financial inputs, writes no records and calls the same
deterministic scenario engine used by the owner workflow. The guide shows the
matching 31 March 2026 source periods, assumptions and model limitations; the
two year-one balance sheets reconcile to zero.

The downside reduces revenue growth by 5 percentage points and EBITDA margin
by 2 points, and increases the interest rate by 2 points. Year-one closing cash
is NZ$171,204 in the base case and NZ$148,636 under stress; indicative
cash-available-for-debt-service coverage is 3.94x and 3.04x. API regression,
full backend suite (**1,111 passed, 1 skipped**), lint, TypeScript, production
build/contact audit and the full production browser suite (**88 passed, 4
configuration-gated skips**) passed. A targeted production run after the final
copy update also passed. Evidence:
[`VERIFICATION-RESULTS-2026-11-29-public-sample-model-r1.json`](VERIFICATION-RESULTS-2026-11-29-public-sample-model-r1.json).

All figures are fictional. This walkthrough does not accept business data or
create an account, report, valuation or lender recommendation. Independent
owner/adviser acceptance and hosted-pilot, privacy/legal and professional
approval gates remain open.

## Reverify the current workspace end to end — 29 November 2026

A fresh fictional upload-to-report replay matched all **81/81** expected
statement-period rows, reconciled historical balance-sheet and cash-flow
checks, and passed the valuation content/HTML/PDF and credit HTML/PDF audits.
Both report types carried the current market snapshot. The base and downside
cash-flow/balance-sheet scenarios balanced at zero; year-one closing cash was
NZ$171,204 and NZ$148,636 respectively. Pre-release download and unpaid release
remained blocked, and the preview watermark was present.

The current full backend suite passed (**1,110 passed, 1 skipped**); frontend
ESLint and typecheck passed. The standalone production browser suite passed
(**87 passed, 4 configuration-gated skips**) and the optimized build's
pilot-contact audit passed. Evidence:
[`VERIFICATION-RESULTS-2026-11-29-current-workspace-regression-r1.json`](VERIFICATION-RESULTS-2026-11-29-current-workspace-regression-r1.json).

All statement inputs were fictional; no email, payment or deployment occurred.
This does not establish accuracy on unseen statement formats or independent
owner/adviser acceptance. Four gated browser cases and the hosted-pilot
operational, privacy/legal and professional approval gates remain open.

## Verify statement-to-report compilation and market-source precision — 29 November 2026

The fictional source-to-report replay now checks that the current quarterly
snapshot, all eight source-backed macro rows and their periods reach both the
valuation and credit papers. It matched **81/81** extracted statement rows,
checked the historical P&L and balance-sheet schedules, reconciled cash flow,
and passed the valuation content/HTML/PDF and credit HTML/PDF audits. The
three-year base and downside balance-sheet scenarios both balanced; year-one
closing cash was NZ$171,204 and NZ$148,636 respectively. Both reports carried
snapshot `nz-market-intelligence-2026-q4-2026-11-29`.

This replay found a display-precision flaw: the macro table rounded the 2.75%
OCR to 2.8% while the narrative and source recorded 2.75%. The formatter now
preserves the source decimal precision for percentage values, and the report
integration regression requires the OCR to display as 2.75% with its
28 October 2026 period. Focused market-intelligence and sector-library tests
passed (**23 passed**). Evidence:
[`VERIFICATION-RESULTS-2026-11-29-report-market-snapshot-pipeline-r1.json`](VERIFICATION-RESULTS-2026-11-29-report-market-snapshot-pipeline-r1.json).

All records were fictional; the verifier used an isolated TestClient database
and local evidence mode. No payment, email, client delivery or deployment
occurred. This does not establish accuracy on unseen statement layouts or
replace professional review.

## Refresh quarterly New Zealand market intelligence — 29 November 2026

Created immutable snapshot `nz-market-intelligence-2026-q4-2026-11-29` and
pointed `sector_reports/quarterly/index.json` to it; earlier snapshots were not
rewritten. The macro and eight sector-scale numeric values were rechecked and
remain unchanged from 27 November. Source periods are CPI: September 2026;
GDP: June 2026; unemployment and LCI wage inflation: September 2026; resident
population: 30 September 2026; net migration: year ended September 2026; OCR:
28 October 2026; merchandise trade: October 2026; and BFD: June 2026 quarter.
The eight BFD measures remain broad turnover proxies with current-price,
inter-industry-sales and boundary limitations visible.

Education Counts lists the 2025 ECE Census (week of 23–29 June 2025) as the
latest provider-structure factsheets: 4,390 licensed services, 193,033 children
attending, 33,712 teaching staff and 82% education-and-care occupancy. A
separate prior-participation workbook for the year ended September 2026 was
updated in November; it measures attendance before starting school, not
provider structure, so it is recorded as a separate source-status item and is
not substituted for the exact census measures. The broad Education and
Training BFD series remains a low-fit comparator.

Stats NZ scheduled September-quarter BFD for 8 December, October migration for
10 December, September-quarter GDP for 17 December and November merchandise
trade for 18 December; the next OCR decision is scheduled for 9 December.
Education Counts has not listed 2026 ECE structural factsheets or a publication
date. The generator produced
[`sector-research-library-review.html`](../../output/html/sector-research-library-review.html).
Market-intelligence and sector-library tests passed (**23 passed**); the full
backend suite passed (**1,110 passed, 1 skipped**) with the existing
Starlette/httpx deprecation warning.

## Verify the current operator review and hold controls — 29 November 2026

Added a synthetic browser journey for the current operator screen. Release stays
disabled until payment evidence and every review check are recorded; the
operator can release the reviewed version, record a manual delivery, and place
it on hold. Hold now has its own required reason field, distinct from the
reviewer conclusion, and explains that it blocks future downloads but cannot
recall a delivered file or an in-flight download. Action confirmations now name
the payment-evidence, release, manual-delivery and hold outcomes. The
released-download control disappeared after the synthetic hold.

The new browser journey passed in development and against the optimized
production build (**1 passed in each**). The pilot backend regressions passed
(**27 passed**), as did ESLint and TypeScript. The production contact-artifact
audit passed with public contact unapproved; the supplied address remains only
in ignored local settings for draft-link testing. The browser test mocked the
report API; actual authorization, release policy, stale-version, hold, download
and event-history controls are covered by backend regressions. Evidence:
[`VERIFICATION-RESULTS-2026-11-29-operator-review-ui-r1.json`](VERIFICATION-RESULTS-2026-11-29-operator-review-ui-r1.json).

No payment, message, or delivery occurred. Independent owner/adviser review,
approved engagement terms, reviewer authority, secure hosted intake/storage,
retention/deletion and backup custody remain launch gates.

## Stress-test scenario calculations at their supported limits — 29 November 2026

Added a reproducible **250-case** stress regression over the documented
scenario bounds for revenue growth, EBITDA margin, depreciation, cash tax,
capex, working capital, interest, principal repayment and owner distributions.
The cases checked the cash, debt and net cash movement identities. Any selected
balance-sheet schedule either produced three years balanced within the
documented rounding tolerance or was withheld when projected cash or fixed
assets fell below zero; the regression confirms all three outcomes occurred
within the generated cases. Scenario tests passed (**34 passed**), the scenario and
wizard API suites passed (**145 passed**), and the full backend suite passed
(**1,110 passed, 1 skipped**), with the existing Starlette/httpx deprecation
warning. Evidence:
[`VERIFICATION-RESULTS-2026-11-29-scenario-boundary-stress-r1.json`](VERIFICATION-RESULTS-2026-11-29-scenario-boundary-stress-r1.json).

This expands synthetic assumption coverage; it does not test real extracted
accounts or replace professional review and independent owner/adviser sessions.

## Exercise every configuration-gated production route — 29 November 2026

The default production suite's four conditional skips were each run in a
separate local configuration and passed: password recovery, private-pilot
sign-in and enquiry link, closed checkout, and enquiry layout at phone and
desktop widths. Combined with the default run, all **90 unique browser cases**
are now covered. Reset endpoints were stubbed, SMTP was restricted to an
unreachable loopback sink, the payment path had no enablement or Stripe
credentials, and enquiry checks used only a reserved `example.invalid`
address. No email or payment occurred.

The final local production build was restored with public contact disabled;
its artifact audit passed. `/pilot` is statically rendered, so any approved
public contact must be configured before building the deployable site.
Evidence:
[`VERIFICATION-RESULTS-2026-11-29-production-gated-paths-r1.json`](VERIFICATION-RESULTS-2026-11-29-production-gated-paths-r1.json).

These synthetic browser checks do not establish independent owner/adviser
acceptance or close secure-hosting, privacy/legal, professional, backup or
commercial approval gates.

## Verify the full production browser journey — 29 November 2026

The production build and public-contact artifact audit passed, followed by
**86 passing browser cases and 4 configuration-gated skips** across marketing,
owner/adviser workspaces, source-linked financial review, the OCR arithmetic
guard, cash-flow/balance-sheet modeling, valuation and credit intake, report
access controls, accessibility and mobile layouts. The production build did
not include the local test contact without explicit approval.

The first development run exposed two tests selecting the first table by
position after the income-statement arithmetic table was inserted. The
reported figures, source link and mixed-period header were present in the
failure snapshots. Both tests now select the financial figures table by its
accessible caption, and the focused rerun passed (**2 passed**). Typecheck,
lint and `git diff --check` passed. Evidence:
[`VERIFICATION-RESULTS-2026-11-29-production-browser-regression-r1.json`](VERIFICATION-RESULTS-2026-11-29-production-browser-regression-r1.json).

Four production flows were skipped because their required email, private-pilot
or checkout configuration was not enabled. These automated synthetic-data
checks do not replace first-time owner/adviser sessions. Secure hosted pilot,
privacy/legal, professional, backup-custody and commercial approval gates
remain open.

## Exercise the degraded-OCR guard through the owner workflow — 29 November 2026

Uploaded a fictional blurred statement through the real owner flow and ran
local OCR and rule-based extraction. The source review surfaced the arithmetic
mismatch between FY2026 revenue (NZ$440), cost of sales (NZ$720,000) and
reported gross profit (NZ$720,000). Both valuation and credit submissions
were blocked with source-review guidance before report rows were created. The
focused integration regression passed (**1 passed**).

The clean fictional source-to-report replay passed with **81/81** statement
rows matched, six overlaps resolved, statement reconciliations passed, both
base and downside balance-sheet scenarios balanced, and valuation/credit
artifact audits passed. Full backend: **1,109 passed, 1 skipped**, with the
existing Starlette/httpx deprecation warning. Frontend typecheck, lint,
production build and contact-artifact audit passed. The supplied address is
configured only in ignored local settings to test an enquiry draft; it was not
included in production artifacts, and no email was sent. Evidence:
[`VERIFICATION-RESULTS-2026-11-29-pnl-arithmetic-guard-r2.json`](VERIFICATION-RESULTS-2026-11-29-pnl-arithmetic-guard-r2.json).

This is synthetic verification only. It does not replace review of unseen
financial statements or independent owner/adviser sessions. The secure hosted
pilot, privacy/legal, professional, backup-custody and commercial approval
gates remain open.

## Verify downside modeling from uploaded statements — 29 November 2026

The synthetic upload-to-report verifier now applies the optional downside
sensitivity to the same extracted annual accounts used for the base scenario.
It checked **81/81** expected statement rows, six resolved overlaps and all
balance-sheet/cash-flow reconciliations. Source periods of 31 March 2026
produced both base and downside forecast labels through 31 March 2029. The
first-year selected balance sheets reconciled to zero at NZ$807,564 assets in
the base case and NZ$771,836 under stress; closing cash was NZ$171,204 and
NZ$148,636 respectively. Debt remained NZ$120,000 in both cases. The valuation
and credit artifacts passed their content/HTML/PDF audits, and review, payment
and watermark controls passed. Evidence:
[`VERIFICATION-RESULTS-2026-11-29-downside-source-to-scenario-r1.json`](VERIFICATION-RESULTS-2026-11-29-downside-source-to-scenario-r1.json).

The focused backend suite passed (**157 passed**) and full suite passed
(**1,101 passed, 1 skipped**). The only warning was the existing
Starlette/httpx `TestClient` deprecation. All inputs were fictional; evidence
mode was used, and no payment, external email, live AI or deployment occurred.
This does not verify unseen statements or independent professional judgment.

## Verify encrypted backup and restore using fictional pilot data — 28 November 2026

The complete synthetic upload-to-report data store was encrypted and restored
to a separate machine path. SQLite integrity passed and all **19 table row
counts** matched; both source-document paths were rebased; and the hashes of
all **5 PDF/export files** matched. The encrypted backup had six hash entries
and file mode `0600`. Temporary restore material was removed. Evidence:
[`VERIFICATION-RESULTS-2026-11-28-synthetic-backup-restore-r1.json`](VERIFICATION-RESULTS-2026-11-28-synthetic-backup-restore-r1.json).

This local fictional-data check does not select or approve external backup
storage or passphrase custody, and it is not a live recovery rehearsal. Those
owner-approved operational gates remain open.

## Verify source dates through the uploaded-account scenario — 28 November 2026

The source-to-report verifier now checks that an explicitly dated annual P&L
and matching balance sheet produce the same calendar year-end labels in both
interactive schedules. Two generated fictional account PDFs passed through
the actual upload and extraction routes; **81/81** expected statement-period
rows matched, six overlap conflicts were resolved, and statement checks
reconciled. From the extracted 31 March 2026 cutoff, the cash-flow and selected
balance-sheet schedules both showed 31 March 2027, 2028 and 2029. Year-one
assets equalled liabilities and equity at NZ$807,564. The 37-page valuation and
22-page credit report passed their artifact audits, and review/release controls
held. Evidence:
[`VERIFICATION-RESULTS-2026-11-28-forecast-periods-source-to-scenario-r1.json`](VERIFICATION-RESULTS-2026-11-28-forecast-periods-source-to-scenario-r1.json).

All records were fictional and generation used local evidence mode. No client
data, live AI, payment or outbound email was used. This verifies the current
fixture path, not unseen statements or professional report quality.

## Label forecast years from the source reporting date — 28 November 2026

The three-year cash-flow model now uses calendar year-end labels when the
source P&L provides an exact annual period end, such as “Year ending 31 March
2026”. When the source period is only “FY2025”, it uses “Forecast year 1/2/3”
and does not imply a reporting date. Leap-day cutoffs roll to the last valid
day of February. The web tables use these labels for income, cash flow, debt,
selected balance sheet and scenario indicators.

Scenario regressions passed (**29 passed**). Frontend typecheck, ESLint and
production build passed; the build's pilot-contact artifact audit also passed.
The full backend suite passed (**1,097 passed, 1 skipped**) in 109.43 seconds,
with one existing Starlette/httpx `TestClient` deprecation warning. The focused
Playwright scenario passed (**1 passed**) in an isolated `/private/tmp` copy
using Webpack and a disposable database. The full development browser suite
had **83 passed, 4 conditional skips**; two responsive checks initially failed
because their locator also matched FAQ text. After scoping it to the hero
section, all **10 desktop/mobile marketing-responsive checks passed**. Evidence:
[`VERIFICATION-RESULTS-2026-11-28-forecast-period-labels-r1.json`](VERIFICATION-RESULTS-2026-11-28-forecast-period-labels-r1.json).

The current isolated production build and full desktop/mobile browser suite
also passed (**85 passed, 4 configuration-gated skips** in 1.8 minutes). The
production contact audit passed without a public enquiry address; the supplied
test address was exercised only in the development browser run. No email was
opened or sent.

This change improves the scenario's period labels; it does not verify unseen
statement extraction or constitute independent owner/adviser acceptance.
Commercial, professional, privacy, hosted-security and backup gates remain
open.

## Run full fictional upload-to-report verification — 28 November 2026

The isolated evidence-mode pilot verifier uploaded two generated fictional
account PDFs through the real upload and extraction routes. All **81 expected
financial row values** matched, six overlapping-source choices were resolved,
and balance-sheet and cash-flow checks reconciled. The extracted statements
fed the historical model and the three-year income, cash-flow and selected
balance-sheet scenario; the scenario's first-year balance check was zero.
Valuation content/HTML/PDF audits and credit HTML/PDF audits passed; the
generated reports were 37 and 22 pages. The run also checked the closed
registration gate, preview watermark, and download/release controls in an
isolated database. It used no client records, external AI, live payment, email
or deployment. Evidence:
[`VERIFICATION-RESULTS-2026-11-28-full-pilot-r1.json`](VERIFICATION-RESULTS-2026-11-28-full-pilot-r1.json).
The full backend suite also passed (**1,096 passed, 1 skipped**) in 176.06
seconds. Its only warning is the existing Starlette/httpx `TestClient`
deprecation recommending `httpx2`.

This verifies the synthetic source and report path, not accuracy on unseen
statements or professional report quality. Browser E2E, independent
owner/adviser sessions, secure hosted operation, privacy/legal review and
backup approvals remain open.

## Clarify the credit-paper research label — 28 November 2026

Local review of the credit-paper cover found “Public client context,” a vague
label for owners and advisers. Intake guidance, report status, report selection
and HTML/PDF report-basis cards now call this “Business and sector context”
and explain that public-source research is used where available. The fictional
credit-paper HTML and PDF were regenerated from the shared sample generator.
The focused viewer, PDF-delivery, rendering and sample-generator suites passed
(**96 passed**); report-quality audit tests also passed (**156 passed**).
Frontend typecheck, ESLint, production build and pilot-contact artifact audit
passed. This copy change does not verify the quality of external
research or replace independent owner/adviser sessions.

## Warn when reported debt has no maturity split — 28 November 2026

Review found that a balance sheet containing only a reported total-debt row
could prefill opening debt without prompting the user to check its maturity.
The scenario now marks maturity as unspecified unless both current and
non-current debt are available, or the source explicitly identifies an
unspecified-maturity component. The existing owner-flow browser regression now
uses a total-debt-only source row and expects the warning. It was not executable
in this pass: the isolated Playwright backend could not bind `127.0.0.1:8876`
(`operation not permitted`). Scenario backend tests passed (**28 passed**), as
did frontend typecheck, ESLint, and the production build/contact audit. The
browser assertion remains unverified; the model still requires users to
confirm repayment assumptions against source debt notes.

## Verify source currency and rows through actual scanned-PDF OCR — 28 November 2026

A three-page image-only synthetic PDF was processed through the installed
300-dpi Tesseract OCR path, then the no-key rule extractor. It contained a
profit and loss statement, a balance sheet and a cash-flow statement for the
years ended 31 March 2026 and 2025. All **27 canonical statement rows** and
their **54 period values** matched the generated source, including parentheses
signs. OCR explicitly read “NZ dollars”; the currency is now recognized as
NZD. Because the statement does not identify whether figures are dollars or
thousands, the unit remains unset pending confirmation. “Cash generated from
operations” remains unmapped and is not used in place of net operating cash
flow.

Those OCR-extracted rows also fed the historical financial model without
warnings: FY2026 working capital NZ$180,000, cash ratio 0.50x, gross debt
NZ$140,000, net debt NZ$60,000, net operating cash flow NZ$155,000, and
operating-plus-investing cash flow NZ$105,000. Investing cash flow was not
treated as maintenance capex or free cash flow.

The new fixture regression and OCR-layout tests passed (**3 passed**); parser
and extraction regressions passed (**66 passed**). After adding linked model
assertions, the scanned OCR regression passed again (**1 passed**). The full
backend suite passed (**1,096 passed, 1 skipped**) in 680.87 seconds. Evidence:
[`VERIFICATION-RESULTS-2026-11-28-synthetic-scan-ocr-r1.json`](VERIFICATION-RESULTS-2026-11-28-synthetic-scan-ocr-r1.json).
The synthetic scan uses local Tesseract only; no client files or external AI
service were used.

This confirms one clean, high-resolution scan. It does not establish accuracy
on noisy, skewed, low-resolution or unseen layouts. The optional OCR test skips
where Tesseract is unavailable. Independent owner/adviser acceptance and the
commercial, professional, privacy, hosting and backup gates remain open.

## Correct and recheck the published synthetic sample PDFs — 28 November 2026

Review found two defects in the static sample files: raw decimal forecast
amounts in the valuation PDF and a clipped debt-capacity note on the credit
cover. The PDF cover now lays out notes inside a bounded paragraph area and
fails visibly if content does not fit. Fresh 37-page valuation and 22-page
credit samples were generated and replaced the public copies; the superseded
files are preserved as dated archives. Rendered inspection confirmed the credit
cover fits and the valuation forecast displays currency-formatted figures.

The synthetic source-to-report replay matched **81 rows** across FY2024–FY2026,
resolved six overlap conflicts and reconciled balance-sheet and cash-flow
checks. Both report artifact audits passed, and the projected year-one balance
sheet tied at **NZ$807,564**. Focused PDF regression tests passed (**50
passed**); the full backend suite passed (**1,095 passed, 1 skipped**) in
246.41 seconds. Evidence:
[`VERIFICATION-RESULTS-2026-11-28-sample-pdf-rendering-r1.json`](VERIFICATION-RESULTS-2026-11-28-sample-pdf-rendering-r1.json).

The valuation sample uses market snapshot
`nz-market-intelligence-2026-q4-2026-11-27-r2` (as of 27 November); both PDFs
are dated 28 November. The supplied enquiry contact matches the ignored local
test setting. In the local browser, the homepage and `/pilot` links matched
that setting and showed the instruction not to email statements or credentials.
The mail app was not opened and no email was sent. TypeScript and ESLint checks
passed. A focused Playwright run could not bind its backend test port, so its
automated browser assertions remain outstanding. Independent owner/adviser
testing and commercial, professional, privacy, hosted-security and backup
approvals also remain open; public launch is not approved.

## Check the sample guide at narrow phone widths — 28 November 2026

Direct local-browser review of `/sample-guide` at **320×844** and **390×844**
found no horizontal page overflow. The sample title, fictional-only notice,
valuation and credit PDF links, and example summary remain readable. At 320px,
the selected financial-history and historical-cash-flow tables each stay in a
caption-named, keyboard-focusable horizontal-scroll region; their inner content
is wider than the available 238px but does not widen the page.

The responsive Playwright spec contains checks for the regions' accessible
names, tab stops and visible focus, but it was not run in this pass. A CLI
request to the local page from the command sandbox could not connect; direct
browser review succeeded. Evidence:
[`VERIFICATION-RESULTS-2026-11-28-sample-guide-mobile-r1.json`](VERIFICATION-RESULTS-2026-11-28-sample-guide-mobile-r1.json).
PDF viewer rendering and independent owner/adviser comprehension remain
unverified. Commercial, professional, privacy, hosting and backup approvals
remain open.

## Keep the pilot enquiry and safety guidance in view on narrow phones — 28 November 2026

Restructured the offer page so the fee hypothesis summary and private-pilot
enquiry action appear before detailed fee bands and outstanding approval
conditions. Direct local-browser checks at **320×844** and **390×844** show
the full enquiry action and the instruction not to email statements or
credentials within the first screen, with no horizontal overflow. At 320px the
safety note ended at 691px; at 390px it ended at 579px.

Frontend lint/typecheck, `git diff --check`, and an isolated production build
without local environment files passed. The build's unapproved-contact audit
passed. The marketing Playwright regression remains unrun in this pass. The
test destination was only inspected in the local page; no email was opened or
sent. Evidence:
[`VERIFICATION-RESULTS-2026-11-28-pilot-mobile-safe-enquiry-r1.json`](VERIFICATION-RESULTS-2026-11-28-pilot-mobile-safe-enquiry-r1.json).

This is not independent owner/adviser acceptance. Commercial, professional,
privacy, hosted-security and backup approvals remain open.

## Re-run the complete backend suite — 28 November 2026

The current workspace passed the full backend suite: **1,095 passed, 1
skipped, 0 failed** in 299.51 seconds. The run emitted one existing
Starlette/httpx TestClient deprecation warning. Evidence:
[`VERIFICATION-RESULTS-2026-11-28-full-backend-suite-r1.json`](VERIFICATION-RESULTS-2026-11-28-full-backend-suite-r1.json).
This covers backend logic and controls; the frontend Playwright marketing
regression and independent owner/adviser usability remain unverified.

## Check visitor navigation and public sample files — 28 November 2026

The local visitor journey reached the sample-report guide from the homepage
footer. At **390×844**, the Menu control expanded, exposed the five navigation
links, and collapsed after Pricing was selected. The guide's fictional-only
notice and its valuation/credit interpretation sections were visible. The
public valuation and credit samples parse as **37-page** and **22-page** PDFs;
the one-off extracted-text check found all selected guide values in the
respective files.

The in-app browser showed a blank native PDF canvas, so visual PDF rendering
remains unverified there. The source files themselves pass format, page-count
and selected text checks. Evidence:
[`VERIFICATION-RESULTS-2026-11-28-visitor-journey-r1.json`](VERIFICATION-RESULTS-2026-11-28-visitor-journey-r1.json).
This local manual review is not an automated browser suite or independent
owner/adviser acceptance. Commercial, professional, privacy, hosting and
backup approvals remain open.

## State safe-enquiry expectations on the first screen — 28 November 2026

The homepage now states that a first scope enquiry needs no documents and asks
visitors not to email statements or credentials. It explains that customer
registration, uploads and checkout are closed, the current valuation pilot is
by arrangement and credit papers need separate agreement. In direct local
browser checks at **1280×720**, **1024×768** and **390×844**, the full enquiry
action remained visible. At phone size the sample link also fit, with about
12 px below it.

Frontend lint, typecheck, `git diff --check`, an isolated production build
with local environment files excluded and its private-contact artifact audit
passed. Playwright assertions were added but not run in this pass; previous
attempts were blocked by loopback binding and Chromium MachPort restrictions.
The supplied address remains only a local test destination; no email was sent.
Evidence: [`VERIFICATION-RESULTS-2026-11-28-first-screen-enquiry-r3.json`](VERIFICATION-RESULTS-2026-11-28-first-screen-enquiry-r3.json).

This is not independent owner/adviser acceptance. Commercial, professional,
privacy, hosted-security and backup approvals remain open.

## Bring the primary enquiry into the first screen — 28 November 2026

Visual review found that the homepage's private-pilot action was below the
initial desktop viewport. Reduced hero spacing and headline size; the local
1280×720 browser now shows the full enquiry button and the disclosure that
registration, uploads and checkout are closed. Frontend lint, typecheck, an
isolated production build, and the unapproved-contact artifact audit passed.

The responsive Playwright regression is in place for laptop, tablet and phone,
but could not run here: the test backend could not bind a fresh loopback port,
and Chromium could not launch under the local macOS restrictions. The manual
measurement verifies desktop only. Evidence:
[`VERIFICATION-RESULTS-2026-11-28-first-screen-enquiry-r1.json`](VERIFICATION-RESULTS-2026-11-28-first-screen-enquiry-r1.json).
The test contact remains local-only; no email or deployment occurred. Independent
owner/adviser sessions and the open commercial, professional, privacy, hosting
and backup gates remain required.

## Verify the first-screen action at desktop, tablet and phone widths — 28 November 2026

Manual responsive measurements on the local page confirm that both the complete
private-pilot enquiry button and the closed-pilot disclosure fit without scrolling
at **1280×720**, **1024×768** and **390×844**. The responsive regression is
recorded in Playwright, but could not be launched in this environment because
loopback server binding and the Chromium process were restricted. Frontend lint,
typecheck, isolated production build and unapproved-contact artifact audit passed;
the phone layout was also visually checked and the original browser size was
restored afterward.

Evidence: [`VERIFICATION-RESULTS-2026-11-28-first-screen-enquiry-r2.json`](VERIFICATION-RESULTS-2026-11-28-first-screen-enquiry-r2.json).
The measurement used only the local development page; no message was sent and
the test contact is absent from the evidence. Independent user sessions and
commercial, professional and hosted-pilot approvals remain open.

## Recheck statement modeling and report compilation end to end — 28 November 2026

A fresh synthetic replay processed two annual account packs through extraction,
source review, reconciliation, the interactive cash-flow and balance-sheet
model, valuation compilation and credit-paper compilation. All **81 expected
statement-period rows** matched, six source conflicts were resolved and
balance-sheet/cash-flow checks reconciled. The valuation (**37 pages**) and
credit paper (**22 pages**) passed their content and artifact audits. The credit
paper used FY2026 net operating cash flow of NZ$155,000 and excluded the
NZ$180,000 pre-tax cash-generated subtotal. The year-one model balanced
NZ$807,564 of assets to NZ$807,564 of liabilities and equity, with a zero
difference. The four focused financial suites passed (**111 passed**).

Evidence: [`VERIFICATION-RESULTS-2026-11-28-financial-model-source-to-report-r1.json`](VERIFICATION-RESULTS-2026-11-28-financial-model-source-to-report-r1.json).
The test email is for local enquiry-link testing only; no email was opened or
sent, and the address is not recorded in the evidence snapshot. These are
synthetic results, not independent owner/adviser acceptance or provider-backed
extraction validation. Commercial approval, approved terms, professional
review, hosted security and backup arrangements remain open.

## Put the private-pilot enquiry first and recheck production gating — 28 November 2026

The homepage now uses the primary hero button for the private-pilot scope
discussion when a contact is configured. If there is no contact, it keeps the
existing report-list action. The contact is development-only unless separately
approved for public production use; the current production build hides it and
the build audit passed. Visual inspection confirmed the configured local link
on the homepage and offer page without opening an email app or sending a
message.

The production browser checks for the enquiry and unapproved-contact paths
passed (**2 passed**); production build, contact audit, frontend lint, typecheck
and `git diff --check` passed. Evidence:
[`VERIFICATION-RESULTS-2026-11-28-production-enquiry-path-r1.json`](VERIFICATION-RESULTS-2026-11-28-production-enquiry-path-r1.json).
Independent owner/adviser sessions, approved commercial and privacy terms,
hosted security and backup arrangements remain open.

## Gate the production pilot contact and verify the production build — 28 November 2026

The local test enquiry address is now development-only. Production hides the
pilot enquiry link unless a public contact address is explicitly approved using
the server-side approval setting. The production build then scans server,
static-client and standalone artifacts and fails if an unapproved configured
address is present. No test address was recorded in the snapshot or found in
the production artifacts.

The optimized Next.js build and contact audit passed. Frontend lint and
TypeScript checks passed. The production browser suite passed **83 tests with
4 conditional skips** across desktop Chromium and mobile. Coverage included
statement review and source conflicts, balance-sheet/cash-flow modeling,
valuation readiness, report access, marketing disclosures, accessibility and
responsive layouts. Evidence:
[`VERIFICATION-RESULTS-2026-11-28-production-contact-gate-r1.json`](VERIFICATION-RESULTS-2026-11-28-production-contact-gate-r1.json).

The run used synthetic records, isolated local ports and temporary test files.
No message, payment, provider request, deployment or public release occurred.
Independent owner/adviser acceptance, hosted security and backup decisions,
professional review and commercial approval remain open.

## Recheck source tax signs through full report compilation — 28 November 2026

A fresh replay found the synthetic verifier still expected tax expenses to be
stored as negative values, while current ingestion preserves the source amount
and caption. The fixture now expects the source's positive `Income tax expense`
amount in financial review and separately expects the valuation P&L schedule to
show that amount as a deduction. A regression asserts the synthetic PDF and its
source expectation use the same tax sign.

The current replay matched all **81 statement-period rows**, resolved six
overlapping-source conflicts and reconciled the balance-sheet and cash-flow
checks. The 37-page valuation and 22-page credit report passed their artifact
audits. The credit report retained FY2026 net operating cash flow of NZ$155,000
and excluded the NZ$180,000 pre-tax cash-generated subtotal. The first projected
balance sheet tied at NZ$807,564, with NZ$171,204 closing cash and 3.9373x
cash-available debt-service coverage. Pre-release and unpaid access remained
blocked, and the synthetic watermark passed.

`tests/test_pilot.py` passed (**15 passed**); the full backend suite passed
(**1,095 passed, 1 skipped**) with the existing Starlette/httpx deprecation
warning. Evidence: [`VERIFICATION-RESULTS-2026-11-28-tax-direction-source-to-report-r1.json`](VERIFICATION-RESULTS-2026-11-28-tax-direction-source-to-report-r1.json).
The isolated output is under
`/private/tmp/accountiq-continuation-20261128-tax-r3/`. All records were
fictional; no provider, payment, external message or deployment was used.
Unseen-layout accuracy, independent owner/adviser sessions, professional
review, backup/hosting decisions and commercial approval remain open.

## Prepare privacy notice draft for owner review — 28 November 2026

Prepared an internal client-facing draft limited to the closed, local,
operator-run valuation pilot. It identifies the current local storage and
provider limitations, indirect collection of personal information in company
records, and the decisions that must be made before intake. It contains no test
email address and is marked not for publication. The source links were checked
against current official Office of the Privacy Commissioner and New Zealand
Legislation pages. Draft: [`PRIVACY-NOTICE-DRAFT.md`](PRIVACY-NOTICE-DRAFT.md).

The legal entity, privacy contact, provider/processing locations, device
security, retention schedule, backup destination and legal review are still
open. No policy was published and no records were accepted.

## Fresh source-to-report replay on current code — 28 November 2026

The current verifier processed two fabricated annual statement packs through
the real upload, extraction, review, reconciliation, valuation and credit
routes. All **81 expected period/key rows** matched; six overlaps were resolved;
balance-sheet and cash-flow checks reconciled; the cash-generated subtotal
stayed out of historical operating cash flow. Current and non-current
liabilities remained separate through reports. Valuation (**37 pages**) passed
content, HTML and PDF audits; credit (**22 pages**) passed HTML and PDF audits.
The projected balance sheet tied at NZ$807,564 with NZ$171,204 closing cash and
3.9373x cash-available debt-service coverage. Pre-release and unpaid access
remained blocked and the synthetic watermark was present.

Evidence: [`VERIFICATION-RESULTS-2026-11-28-fresh-synthetic-accounts-to-report-r3.json`](VERIFICATION-RESULTS-2026-11-28-fresh-synthetic-accounts-to-report-r3.json).
The private run artifacts are under
`/private/tmp/accountiq-source-to-report-LLirXP/pilot-evidence/`; the generated
operator credential file is mode `0600`. The full backend suite passed (**1,086
passed, 1 skipped**) with one existing Starlette/httpx deprecation warning.
The statements were fictional, no live provider, payment, client email or
deployment was involved. Independent user acceptance and hosted-pilot gates
remain open.

## Exercise all configuration-gated production browser paths — 28 November 2026

The full production suite passed **83 tests**; its three opt-in cases were
then run individually in isolated production configurations and all **3
passed**. Together this covers all **86 unique browser cases**, including
password recovery with fake loopback email, private-pilot sign-in and the
closed-checkout route. The latter used synthetic registration only and no
payment credentials. Evidence:
[`VERIFICATION-RESULTS-2026-11-28-production-gated-paths-r1.json`](VERIFICATION-RESULTS-2026-11-28-production-gated-paths-r1.json).
No email, payment or external service was used. The tests do not replace
independent owner/adviser sessions or hosted-pilot approval.

## Full production suite after homepage clarity fix — 28 November 2026

The current standalone production build passed, followed by **83 passing
Playwright tests and 3 configuration-gated skips** across desktop and mobile.
This revision includes the scope-first homepage text and operator sign-in labels,
as well as the statement review, source traceability, balance-sheet/cash-flow
model, valuation/credit and report access flows. The configured enquiry link
passed without sending an email. Evidence:
[`VERIFICATION-RESULTS-2026-11-28-production-browser-regression-r2.json`](VERIFICATION-RESULTS-2026-11-28-production-browser-regression-r2.json).

The three skips require opt-in password-recovery email, pilot-mode sign-in and
checkout-disabled configurations. This remains synthetic local evidence, not
independent owner/adviser acceptance or hosted-pilot approval.

## Make the closed pilot call to action clear — 28 November 2026

Visual review found that the homepage closing section asked visitors to prepare
statements even though uploads are closed, and its login link did not say that
it is for the operator. The copy now says no documents are needed for an initial
scope discussion and labels the homepage header, closing and footer links
"Operator sign in". The production build passed; the targeted production browser
suite passed **16 tests with 2 configuration-gated skips**; lint and typecheck
passed. Evidence:
[`VERIFICATION-RESULTS-2026-11-28-scope-first-copy-r1.json`](VERIFICATION-RESULTS-2026-11-28-scope-first-copy-r1.json).
The two skips need opt-in password-recovery email and pilot-mode configuration.
This copy review is not independent owner/adviser acceptance.

## Production build and browser acceptance — 28 November 2026

The optimized standalone Next.js build completed successfully, followed by the
full production-browser suite: **83 passed, 3 configuration-gated skips**
across desktop Chromium and mobile. Financial source review, currency
safeguards, balance-sheet/cash-flow modeling, valuation and credit intake,
report access controls, marketing disclosures, accessibility and responsive
layouts passed against the production server. The configured pilot enquiry
link passed; no email was sent. Evidence:
[`VERIFICATION-RESULTS-2026-11-28-production-browser-regression-r1.json`](VERIFICATION-RESULTS-2026-11-28-production-browser-regression-r1.json).

Password recovery, pilot sign-in routing and the checkout-disabled entry route
remain untested in this default production run because they require opt-in E2E
configuration. The isolated run used synthetic data and does not replace
independent owner/adviser sessions or hosted-pilot approvals. Commercial launch
is not approved.

## Full isolated owner/adviser browser regression — 28 November 2026

The full Playwright suite passed **83 tests with 3 conditional skips** across
desktop Chromium and mobile. Coverage included marketing and pilot enquiry,
accounts and workspaces, statement extraction/review, source traceability,
balance-sheet and cash-flow modeling, valuation and credit intake, report
viewing and release controls, accessibility and responsive layouts. The
configured pilot enquiry link passed; the test opened no email draft for
delivery and sent no message. Evidence:
[`VERIFICATION-RESULTS-2026-11-28-full-browser-regression-r1.json`](VERIFICATION-RESULTS-2026-11-28-full-browser-regression-r1.json).

Three configuration-gated cases were skipped: password recovery requires
opt-in E2E email settings, pilot sign-in routing requires pilot mode, and the
closed-checkout route requires checkout-disabled E2E mode. The run used an
isolated temporary copy and synthetic records. This does not replace independent owner/adviser
sessions, real-provider tests, or hosted-pilot approvals. Commercial launch is
not approved.

## Let owners trace historical analysis inputs — 28 November 2026

Available working-capital, debt and cash-flow calculations now have expandable
source inputs. Each input links to the selected statement document and page,
and the source picker uses the same alias precedence as the calculation. If an
owner changes an overlapping-source choice, links are hidden until the revised
selection is rechecked so the prior result cannot appear to point at new inputs.

The balance-sheet/cash-flow source-link flow and the stale-link recheck flow
both passed (**2 Playwright tests**). Frontend lint and TypeScript checks
passed. Evidence:
[`VERIFICATION-RESULTS-2026-11-28-financial-metric-source-traceability-r1.json`](VERIFICATION-RESULTS-2026-11-28-financial-metric-source-traceability-r1.json).
The test used synthetic review data; reported values and formulas did not
change. Independent owner/adviser sessions and hosted-pilot approvals remain
open.

## Explain when source choices refresh the analysis — 28 November 2026

When an owner changed an overlapping-source dropdown, the figures and derived
ratios below still reflected the last checked choices until Continue submitted
the new selection for reconciliation. The financial-review screen now says so
and explains that the analysis refreshes before the owner can proceed; newly
revealed conflicts keep the review open.

The restored-review first-continue regression and the conflicting-source
selection/recheck flow both passed (**2 Playwright tests**). Frontend lint and
TypeScript checks passed. Evidence:
[`VERIFICATION-RESULTS-2026-11-28-review-source-choice-clarity-r1.json`](VERIFICATION-RESULTS-2026-11-28-review-source-choice-clarity-r1.json).
Tests used the synthetic E2E fixture in an isolated temporary copy. No
financial calculation changed. Independent owner/adviser sessions and hosted
pilot approvals remain open.

## Fresh synthetic accounts-to-report replay — 28 November 2026, revision 2

A clean evidence-mode run exercised two fictional annual statements through
upload, extraction, source review, reconciliation, valuation, credit and the
interactive three-year scenario. All **81 expected statement-period rows**
matched, six overlaps were resolved, balance-sheet and cash-flow checks
reconciled, and the cash-generated subtotal remained out of historical
operating cash flow. The 37-page valuation and 22-page credit paper passed
content/HTML/PDF audits. The year-one selected balance sheet tied at
NZ$807,564, including NZ$171,204 closing cash; modelled cash available for debt
service coverage was 3.9373x. Unpaid release/download controls and the
synthetic watermark also passed.

Evidence is in the owner-only local directory
`/private/tmp/accountiq-market-readiness-continuation-20261128-r1/`; generated
operator credentials are mode `0600`. Record:
[`VERIFICATION-RESULTS-2026-11-28-fresh-synthetic-accounts-to-report-r2.json`](VERIFICATION-RESULTS-2026-11-28-fresh-synthetic-accounts-to-report-r2.json).
The focused NZ market-library tests passed (**23 passed**), the full backend
suite passed (**1,086 passed, 1 skipped**), and frontend ESLint and TypeScript
checks passed. The suite reported the existing Starlette/httpx TestClient
deprecation warning; `git diff --check` and the verification JSON parse also
passed.
The run used deterministic evidence mode and fictional statements only. It
does not establish provider-backed quality, unseen-layout accuracy, real
professional or lender acceptance, independent usability or hosted readiness.
Independent owner/adviser sessions and hosted-pilot approvals remain open.

## Verify provider mapping safeguards — 28 November 2026, revision 2

The first provider regression confirmed that a saved owner mapping was reused,
but a follow-up review added guards for rows that cannot be matched safely.
The provider row must match one deterministic source line on statement,
section, normalized caption, period/date and amount. A mismatched amount or
conflicting confirmed source sections leaves the provider row untouched for
review instead of applying an ambiguous owner choice.

The extraction-review suite passed (**23 passed**) and the full backend suite
passed (**1,086 passed, 1 skipped**) with the existing Starlette/httpx
deprecation warning. `git diff --check` passed. Evidence:
[`VERIFICATION-RESULTS-2026-11-28-provider-confirmed-mappings-r2.json`](VERIFICATION-RESULTS-2026-11-28-provider-confirmed-mappings-r2.json).

The synthetic integration still confirms NZ$1,100,000 FY2029 revenue and
NZ$220,000 EBITDA after a prior category correction and supporting-line
exclusion. No live AI or client records were used. Independent owner/adviser
sessions and hosted-pilot approvals remain open.

## Reapply owner-confirmed mappings to provider-backed uploads — 28 November 2026

A synthetic provider-backed upload showed that a saved owner correction could
be ignored on the next upload. The rule reader respected the confirmed labels,
but provider rows could put a confirmed custom revenue label in other income
and add back a duplicate line the owner had marked as supporting. Ingestion
now applies a saved category or supporting-line choice only when the provider
row matches a deterministic source line by statement, section, caption,
reporting period and amount. Ambiguous or unreproduced rows are not
automatically reclassified.

The synthetic integration uploaded later-period values with a mocked provider
response. It corrected “Fleet service receipts” from other income to revenue,
removed the previously ignored “Total income” row, saved only NZ$1,100,000
revenue and NZ$220,000 EBITDA for FY2029, and produced no unresolved source
conflict. Extraction-review tests passed (**22 passed**); the full backend suite
passed (**1,085 passed, 1 skipped**) with the existing Starlette/httpx
deprecation warning. `git diff --check` passed. Evidence:
[`VERIFICATION-RESULTS-2026-11-28-provider-confirmed-mappings-r1.json`](VERIFICATION-RESULTS-2026-11-28-provider-confirmed-mappings-r1.json).

The provider was mocked and all figures were fictional. No live AI, client
records, payment, email or deployment was used. Independent owner/adviser
sessions and hosted-pilot approvals remain open.

## Respect current and non-current asset context — 28 November 2026

A synthetic balance-sheet probe found that generic “Other assets” was mapped
to current assets even when it appeared beneath a non-current-assets heading.
Generic prepayments, other receivables, accrued income, contract assets and
investments can also occur in either section. The rule-based reader now follows
an explicit current/non-current section; without one, these generic labels
remain unmapped for review. Explicit “Other current assets,” “Other
non-current assets” and “current investments” captions retain direct mappings.
The provider extraction prompt now applies the same rule. This prevents
unsupported liquidity classification from flowing into current-asset
component checks and working-capital analysis.

Focused extractor/prompt tests passed (**58 passed**); the full backend suite
passed (**1,076 passed, 1 skipped**) with the existing Starlette/httpx
deprecation warning. The owner-drawings/director-fee regression also remains in
the suite. Checks used synthetic statements; no external AI, client data,
payment, message or deployment was used.

## Respect current and non-current liability context — 28 November 2026

A synthetic balance-sheet probe found that generic provisions, accrued
liabilities and expenses, employee entitlements, deferred revenue, contract
liabilities and other liabilities can appear in either maturity section. The
reader now follows an explicit current or non-current liabilities heading;
without one, these generic labels stay unmapped for review instead of entering
current-liability or liquidity analysis by assumption. Explicit maturity
captions have direct mappings. The provider prompt follows the same rule.

The focused extractor/prompt suite passed (**62 passed**), the full backend
suite passed (**1,080 passed, 1 skipped**) with the existing Starlette/httpx
deprecation warning, and `git diff --check` passed. Synthetic regression cases
cover both section-driven and explicitly stated maturity. No real client data,
external AI, payment, message or deployment was used.

## Carry liability maturity through valuation and credit reports — 28 November 2026

The synthetic upload verifier now places provisions and contract liabilities
under current liabilities and a second provisions balance under non-current
liabilities. The live upload, reconciliation and report routes matched all 81
expected statement-period rows across three years and resolved six overlapping
period conflicts. For FY2026, the reader grouped NZ$40,000 as other current
liabilities and NZ$20,000 as other non-current liabilities; the valuation
balance-sheet table showed both values, and the credit paper's operating
working capital matched NZ$120,000. Balance-sheet and cash-flow checks
reconciled. Valuation (37 pages) and credit (22 pages) passed their artifact
audits. The interactive first-year balance sheet balanced at NZ$807,564, with
NZ$287,000 liabilities, NZ$520,564 equity and a zero balance difference.

The full backend suite passed (**1,080 passed, 1 skipped**) with the existing
Starlette/httpx deprecation warning. The verifier used fabricated accounts,
evidence mode, isolated temporary storage and no external AI, payment or
message. Its sanitized output is
[`VERIFICATION-RESULTS-2026-11-28-liability-r1.json`](VERIFICATION-RESULTS-2026-11-28-liability-r1.json).

## Keep cash-generated subtotals out of operating cash flow — 28 November 2026

A synthetic cash-flow statement showed that “Cash generated from operations”
was mapped as final operating cash flow even when it was only the subtotal
before interest and tax payments. The rule reader and provider prompt now keep
that subtotal unmapped for owner review. Only an explicit final “Net cash from
operating activities” line populates operating cash flow; when it is absent,
the model reports no extracted operating-cash-flow total rather than
substituting the subtotal.

Focused extractor/prompt tests passed (**64 passed**); the full backend suite
passed (**1,082 passed, 1 skipped**) with the existing Starlette/httpx
deprecation warning. An isolated synthetic upload-to-credit run matched all 81
expected statement-period rows, generated valuation and credit artifacts that
passed their audits, and verified that the FY2026 credit table uses NZ$155,000
net operating cash flow rather than the NZ$180,000 pre-tax subtotal. No real
accounts, external AI, payment or message was used. Evidence:
[`VERIFICATION-RESULTS-2026-11-28-cash-flow-r1.json`](VERIFICATION-RESULTS-2026-11-28-cash-flow-r1.json).

## Make cash-flow source review actionable — 28 November 2026

The extraction review offered manual categories for profit-and-loss and
balance-sheet lines but not cash-flow lines. An unfamiliar cash-flow caption
could be held out of calculations, yet the owner could not classify it. The
review API now offers the four cash-flow categories. It also explains why
“Cash generated from operations” stays unmapped as a possible pre-interest,
pre-tax subtotal and opens the review panel when that note is present. After
checking the original source, an owner can classify an unfamiliar final
operating cash-flow line and have it flow through the saved statement rows.

Extraction-review API tests passed (**20 passed**), the full backend suite
passed (**1,083 passed, 1 skipped**), frontend ESLint and TypeScript checks
passed, the targeted browser regression passed (**1 passed**), and an isolated
Next.js production build passed. The existing Starlette/httpx deprecation
warning remains. Tests used synthetic data only; no email, payment or live
client records were used. Evidence:
[`VERIFICATION-RESULTS-2026-11-28-cash-flow-review-r1.json`](VERIFICATION-RESULTS-2026-11-28-cash-flow-review-r1.json).

## Prevent partial provider cash-flow remaps — 28 November 2026

A provider may classify a source line that the local source-text reader cannot
reproduce. Previously, manually classifying another line in the same category
could replace the provider's combined figure with only the locally reproduced
amount. The API now matches source lines by statement, section and normalized
caption, and returns a reconciliation error if any other provider-classified
contributor cannot be reproduced. The owner must show and classify all
contributing lines together. A rejected correction leaves both the saved
financial row and confirmed mappings unchanged.

A synthetic regression confirmed that the NZ$200,000 provider subtotal remains
unchanged after a partial correction is rejected; classifying that subtotal as
ignored and the NZ$130,000 final cash-flow total as operating cash flow then
succeeds. Extraction-review tests passed (**21 passed**), the full backend suite
passed (**1,084 passed, 1 skipped**), and `git diff --check` passed. The
existing Starlette/httpx deprecation warning remains. Evidence:
[`VERIFICATION-RESULTS-2026-11-28-provider-cash-flow-safeguard-r1.json`](VERIFICATION-RESULTS-2026-11-28-provider-cash-flow-safeguard-r1.json).

Only fictional statement data was used. No live AI, client files, email,
payment, or deployment was involved. Independent owner/adviser sessions,
professional review and hosted-pilot approvals remain open.

## Reveal provider contributors after a rejected cash-flow correction — 28 November 2026

After the API correctly blocked a partial category replacement, the owner had
to discover and enable “Show already classified lines too” before they could
resolve it. The review now automatically reveals classified source lines when
the API returns the reconciliation message. Existing choices stay in place, so
the owner can mark the intermediate subtotal as supporting and retry the final
cash-flow classification in one request.

The targeted browser regression verified the NZ$200,000 provider subtotal and
NZ$130,000 final total, the rejection, automatic reveal and complete retry
(**1 passed**). The full isolated development browser suite passed (**81
passed, 4 conditional skips**) across accessibility, marketing, sign-in,
owner/adviser workspaces, reports, extraction review, the financial model and
mobile layouts. Frontend ESLint, TypeScript, an isolated Next.js production
build and `git diff --check` passed. Evidence:
[`VERIFICATION-RESULTS-2026-11-28-cash-flow-review-recovery-r1.json`](VERIFICATION-RESULTS-2026-11-28-cash-flow-review-recovery-r1.json).

The test used a fictional statement fixture and a disposable local database.
The user's enquiry address and all external services were disabled. No message
or deployment occurred. Independent owner/adviser sessions and hosted-pilot
approvals remain open.

## Keep owners' drawings and director fees out of reported expense totals — 28 November 2026

A synthetic extraction probe found that “Owners drawings” and “Directors fees”
were both mapped to `operating_expenses`. Since repeated source labels are
last-write for that category, either detail line could replace the reported
operating-expense total when it appeared later on the page, overstating
earnings in the compiled P&L. Owner drawings are now left unmapped for source
review; the existing review flow lets an owner mark them as supporting lines.
Director fees remain expense detail under other operating expenses and are not
treated as total expenses or automatically as owner remuneration. The provider
extraction instructions now state the same rules.

Regressions verify source classification and the compiled valuation P&L values.
The focused extraction/compiler suite passed (**55 passed**); the full backend
suite passed (**1,072 passed, 1 skipped**) with the existing Starlette/httpx
deprecation warning. `git diff --check` passed. Tests used invented accounts;
no external AI, client records, payment, message or deployment was involved.

## Confirm source choices when restoring a review — 28 November 2026

A restored review could show suggested statement sources as selected while its
saved override map was empty. The first Continue click then sent no choices
for reconciliation. The wizard now submits the suggestions already shown to
the owner. A Playwright regression restored a synthetic review without saved
overrides and verified one-click confirmation (**1 passed**); frontend
ESLint and TypeScript checks passed. The full backend suite then passed
(**1,070 passed, 1 skipped**) and the complete development-browser suite passed
(**80 passed, 4 conditional skips**) across desktop Chromium and mobile. The
reported credit-paper sample was also reviewed in the local browser: it clearly
labels facility coverage as an EBITDA proxy, keeps historical DSCR unavailable,
and flags missing debt, security and cash-budget evidence. Runs used synthetic
data and isolated temporary stores; no client data or email was used. An
isolated standalone production build also passed, and the restored-source
regression passed against that build (**1 passed**).

This usability correction does not change the market-release gates below.

## Re-run synthetic uploads through report generation after parser fix — 28 November 2026

After excluding year-end headings and mapping “service receipts” and
“operating expenses,” a fresh isolated `scripts/verify_pilot.py` run processed
two fictional annual statement packs through extraction, source reconciliation,
valuation, credit and the editable cash-flow/balance-sheet scenario. All 78
expected statement-period rows matched; six overlapping-year conflicts were
resolved, and statement checks reconciled. Valuation (37 pages) and credit (22
pages) content/HTML/PDF audits passed. The first-year model balanced at
NZ$807,564 (NZ$171,204 closing cash; 3.9373x modeled cash-available debt
service coverage). Release and download restrictions and the synthetic
watermark passed. Focused extractor/upload tests passed (**41 passed**) and
the full backend suite passed (**1,070 passed, 1 skipped**). The separate
390px browser review stopped before report generation; that was covered by the
verifier run. Payment and SMTP were disabled; no email was sent. Current
versioned details are in
[`VERIFICATION-RESULTS-2026-11-28-parser-r1.json`](VERIFICATION-RESULTS-2026-11-28-parser-r1.json).

This is repeatable synthetic evidence, not an unseen-layout accuracy claim or
independent professional review. Hosting, privacy, backup, contracting and
first-time-user launch gates remain open.

## Re-run fictional annual accounts through the live mobile review — 28 November 2026

A local evidence-mode upload of two fictional annual account packs exposed a
date-heading false positive (“Year ended …” was offered as an account line) and
two common P&L labels left unmapped. The rule extractor now excludes year-end
headings, maps service receipts to revenue and recognises “operating expenses”.
A regression covers the P&L, balance sheet and cash-flow pages. The live mobile
wizard then showed the statement-scale confirmation gate, the balance-sheet and
cash-flow model after confirmation, and a source choice for intentionally
different overlapping-year values. No report was generated. Payments, SMTP and
provider extraction were disabled; the upload used fictional data in an
owner-only temporary store. The full backend suite passed (**1,070 passed, 1
skipped**); its stale CSS assertion was updated to expect underlined report
links. One existing Starlette/httpx deprecation warning remains.

## Confirm current hosting state — 28 November 2026

A read-only Netlify inventory found no AccountIQ project, and this checkout has
no deployment manifest or hosted-backend configuration. No hosted AccountIQ
URL was available from the project state to test. The latest browser checks exercised a local
standalone-production build; the operator backend remains loopback-only and
client uploads/generation are not publicly open. A persistent hosting design,
access controls, approved data processing, and encrypted off-device recovery
must be settled before real client records can be accepted.

## Fix accessibility findings across public and owner-entry pages — 28 November 2026

An axe scan first found two serious issues. On mobile, the sample guide's
horizontally scrolling financial-history and cash-flow tables were not
keyboard-focusable. In the signed-in wizard, the workspace and report links had
only **3.02:1** text contrast against the dark header, below the **4.5:1** text
threshold. The sample-table scroll regions now have accessible names, tab stops
and visible focus outlines; the wizard navigation links now use high-contrast,
underlined text with a visible keyboard focus state.

Added a persistent axe-core Playwright test that scans the homepage, pilot
offer, sample guide, login, account, workspace and wizard at desktop and phone
widths. The production accessibility and responsive checks passed (**9
passed**); all fourteen route/viewport scans reported **0 violations** for
WCAG 2.0/2.1/2.2 A/AA and best-practice rules. Lint, TypeScript and production
build passed. The dedicated wizard-header contrast regression also passed
(**1 passed**) for both account links at desktop and phone widths.

This automated scope does not include every workflow or assistive technology;
it is not a full WCAG conformance audit or a substitute for user testing.

The scans were extended to actual generated valuation and credit reports. The
valuation scan found invalid description-list markup in 17 summary/detail
panels and mobile report tables that scrolled without keyboard focus. Notes now
render as valid `dd` items. Wide report, method-selection and cover-snapshot
tables use labelled, keyboard-focusable scroll areas with visible focus. Both
report viewers passed axe at desktop and 390px widths (**0 violations**); the
credit report also passed the 390px no-page-overflow check. Report
viewer/rendering/quality backend tests passed (**241 passed**). The full
standalone production browser suite passed with both report scans (**79 passed,
4 conditional skips**). The automated scan is scoped and does not establish
full WCAG conformance.

A scan of a saved source-based valuation report then found two content-driven
style issues not present in the short E2E report: navy labels over blue revenue
bars measured **2.49:1**, and embedded source links were not underlined. Bar
values now sit on a white contrast chip; report links are underlined at rest.
The generated-report E2E scan now includes a fixture for both styles.

## Re-run source-confirmed annual accounts through current report code — 28 November 2026

The private source-confirmed verifier processed three signed annual statements
through current extraction, source review, classification, reconciliation and
both report routes. It extracted 30 rows per statement, retained NZD as
source-identified and whole-dollar scale as a per-file confirmed input, and
reused 18 confirmed classifications. Valuation (37 pages) and credit (23
pages) browser/PDF expectations passed. The newly generated HTML reports both
passed axe at desktop and 390px with **zero violations**. No AI provider,
payment or email was used. Owner-only evidence is at
`/private/tmp/accountiq-wayne-market-readiness-20261128-a11y-r1/` (directory
`0700`, report files `0600`).

This replay exercises the previously supplied statements and current compiler;
it does not replace independent professional review or validate unseen layouts.

## Re-run statement-to-report verification after renderer changes — 28 November 2026

The fresh isolated `scripts/verify_pilot.py` run processed two fictional annual
statement PDFs through extraction, classification, reconciliation, valuation,
credit and the editable cash-flow/balance-sheet scenario. All **78 of 78**
expected statement-period rows matched, six source conflicts were resolved,
and balance-sheet and cash-flow checks reconciled. Valuation content, HTML and
PDF audits passed (**37 pages**); credit HTML and PDF audits passed (**22
pages**). Year-one projected assets equalled liabilities and equity at
NZ$807,564, with a zero balance check. Release/download controls and the
synthetic preview watermark passed. Payment and SMTP were disabled; no message
was sent. Owner-only evidence is at
`/private/tmp/accountiq-pilot-verification-20261128-report-a11y-r1/`.

Frontend ESLint and TypeScript checks also passed after adding the report-viewer
accessibility test. This validates the fictional fixture and current application
route; it does not prove accuracy on unseen statements or replace professional
review.

## Recheck the synthetic statement-to-report chain — 28 November 2026

A fresh `scripts/verify_pilot.py` run processed two fictional annual-account PDFs
through extraction, source-line verification, reconciliation, financial
analysis, the three-year cash-flow and balance-sheet scenario, valuation and
credit generation, release controls, and HTML/PDF rendering. All expected
statement rows matched, all balance-sheet and cash-flow checks passed, and six
source conflicts were resolved. The year-one projected balance sheet balanced
at NZ$807,564, closing cash was NZ$171,204, and modeled cash-available debt
service coverage was 3.9373x. Valuation content/HTML/PDF and credit HTML/PDF
artifact audits passed. Unpaid release and regular-user download stayed
blocked; SMTP was unconfigured and no email was sent. Synthetic evidence is at
`/private/tmp/accountiq-pilot-verification-20261128-market-readiness/`; its
directory is mode 0700 and operator credential file is mode 0600.

This checks a repeatable fictional pipeline run. It does not establish OCR
accuracy on unseen statement layouts or replace professional review.

## Revalidate the full standalone production journey — 28 November 2026

Frontend lint, TypeScript checks, and a production build passed. The complete
standalone-production Playwright suite passed (**79 passed, 4 conditional
skips**) using synthetic E2E data. Coverage included owner and adviser
workspaces, client separation, statement review and unit/currency safeguards,
the linked cash-flow and selected balance-sheet scenario, valuation and credit
intake, report viewing and recovery states, access controls, sample disclosures,
mobile navigation/layout, and axe scans across public/owner routes. All fourteen
route/viewport scans reported zero violations. The public enquiry setting was
blank for the production build; scans of `.next/server`, `.next/standalone` and `.next/static`
found no copy of the local test address. The four skips cover password recovery
without a mail provider, contact-only pilot layout/routing, and closed checkout.

A separate pilot-mode production build used the supplied local test address.
The focused marketing and pilot suite passed (**11 passed, 1 expected
role-specific skip**), including the exact `mailto:` destination, safe enquiry
instructions, and desktop/mobile CTA layout. No mail app opened and no message
was sent. The production build was then rebuilt with the public address blank;
a fresh scan of all three production output directories found **0** contact
matches.

These are automated local checks using fictional records. They do not replace
independent first-time owner/adviser sessions or approve hosted customer
intake.

## Restore encrypted backups at a replacement location — 28 November 2026

The first encrypted restore implementation required the backup's original
absolute data path, which was too restrictive for recovery onto a replacement
machine or storage mount. Restore now accepts a separately confirmed empty
target, checks the database's recorded relative path, and rebases every
`documents.filepath` from the authenticated source root to the chosen target.
Before creating a backup, the tool verifies that every database document path
is a canonical regular file under `pdfs/` and is included in the archive. A
missing, external or unarchived source stops backup or restore. The backup
manifest is removed after successful restore, while original files remain
untouched at their prior location.

The round-trip regression restored a WAL-backed nested-database store to a
different synthetic machine path, verified the rebased document path and PDF,
and confirmed the wrong database path was refused without partial files. The
operator suite passed (**12 passed**); the full backend suite passed (**1,069
passed, 1 skipped**) with the existing Starlette/httpx deprecation warning.
Older plaintext backups without source-path metadata cannot be safely moved;
restore those at their original location. Off-device storage, schedule, expiry
and a separate recovery drill remain unapproved and unverified.

## Add authenticated encrypted local backup and guarded restore — 28 November 2026

The former operator backup was a restricted-permission folder containing
plaintext financial statements and database files. Backup creation now writes a
single owner-only encrypted archive using Scrypt key derivation and
AES-256-GCM. It snapshots SQLite online, includes source PDFs, report exports
and the erasure log, and authenticates the complete archive before restore
inspects or extracts it. Operator account creation, erasure, backup and restore
now accept the same nested in-store database path supported by the pilot
launcher, and restore refuses a configured database-path mismatch. Restore
verifies each file hash and SQLite integrity,
rejects unsafe paths and links, and only installs into an absent or empty
target. The manifest records the source root and database-relative path. Restore
can use an explicitly confirmed new root, rebase each `documents.filepath` only
when it maps to a verified archived PDF, and abort on missing or external file
references. Legacy plaintext folders without source-path metadata can only be
restored safely to their original location. New backups are encrypted.

The operator regressions passed (**11 passed**), covering a WAL-backed
round-trip after process exit, owner-only file modes, plaintext-marker absence,
wrong passphrases, ciphertext tampering with no partial restore, and legacy
folder recovery. This establishes a local backup/restore implementation only.
The final full backend suite passed (**1,068 passed, 1 skipped**) with the
existing Starlette/httpx deprecation warning.
No off-device copy, provider, backup schedule or expiry was configured or
verified. The business still needs to approve storage, independent-copy,
retention and recovery procedures before receiving client records.

## Correctly classify current debt in a scanned statement pack — 28 November 2026

A new image-only three-statement regression exposed an extraction gap:
“Current portion of long term debt” was retained as an unfamiliar line instead
of joining short-term debt. Its NZ$20,000 was therefore absent from the current
liability component check, which showed a review difference. Added the specific
label and long-term-borrowings variant to the short-term-debt synonym list.

The test now processes three scanned pages through Tesseract, local
rule-based extraction, persistence and reconciliation. It verifies the NZD
thousands unit, two annual value columns, parentheses-based signs, the current
and non-current debt split, assets/liabilities/equity, and cash-flow movement.
The previously missing current-debt amount is classified automatically and
current-liability components reconcile. Reconciled rows are then passed through
the deterministic credit compiler, which must show NZ$20,000 short-term debt,
NZ$100,000 long-term debt and NZ$120,000 gross interest-bearing debt, with the
31 March 2025 source date. The ingestion and credit-prompt suites passed
(**55 passed**); the prior full backend suite passed (**1,066 passed, 1
skipped**). A subsequent full synthetic upload-to-report replay passed with
78/78 expected rows, six resolved conflicts, balanced scenario outputs, and
valuation/credit content, HTML and PDF audits. No client data or external
provider was used.

## Revalidate standalone production and the private-pilot route — 28 November 2026

The standalone production build and complete browser suite passed in a
disposable source copy with `web/.env.local` excluded and the public enquiry
setting blank (**75 passed, 4 conditional skips**). The changed financial-model
entry point, owner workspace, source review, valuation and credit journeys, and
phone-width owner flow were included. A separate production build with pilot
mode enabled and the supplied local test contact passed the marketing/pilot
suite (**10 passed**), covering closed registration, the `/pilot` proposal
route, the configured email-draft destination, and desktop/mobile CTA layout.
The mail link was inspected without opening an email app or sending a message.
Both runs used synthetic E2E data; the temporary production copy was removed.

These checks validate the local production routes. They do not authorize public
publication of the test contact or replace independent owner/adviser review.

## Put the historical DSCR status in the credit report — 28 November 2026

A fresh statement-to-report replay showed that the prompt prohibited unsupported
historical DSCR claims and the proposed-facility coverage table called its ratio
a proxy, but the compiled credit paper did not explicitly show that historical
DSCR was unavailable. The deterministic historical-ratio table now includes
“Historical DSCR — Not available — Not calculated,” with the missing historical
cash-available and scheduled principal/interest basis stated and the proposed
facility proxy kept separate. A PDF text regression checks that readers see
this disclosure in the rendered artifact.

The fictional credit sample HTML and PDF were regenerated. Focused report,
rendering, quality and sample-artifact tests passed (**247 passed**); the full
backend suite then passed (**1,065 passed, 1 skipped**, one existing
Starlette/httpx deprecation warning). A fresh isolated source-to-report replay
passed with all 78 source rows, statement reconciliations, balanced scenario,
release controls, and valuation/credit HTML and PDF audits. It sent no external
message. The new status is enforced by the deterministic table compiled into
new reports. Previously saved report content is not rewritten, and the viewer
still renders older saved reports.

## Recheck the private-pilot browser journey — 28 November 2026

After the default-port Playwright attempt timed out during frontend readiness,
the focused marketing and pilot suites were rerun on port 3001 with a fresh
temporary E2E database. Chromium passed (**11 passed, 1 expected
pilot-mode-only skip**). This included the configured local enquiry link,
warnings against emailing statements or credentials, its desktop/mobile
spacing, synthetic sample disclosures, closed checkout/intake, and denial of
ordinary-user pilot-review access. No email was opened or sent and no product
regression surfaced. The diagnostic backend shut down cleanly; independent
owner/adviser comprehension remains untested.

## Recheck owner financial-scenario journeys — 28 November 2026

The focused owner-wizard scenario browser subset passed (**10 passed**) on a
fresh temporary E2E database. It covered the editable three-year income,
cash-flow and selected balance-sheet model; reported and derived EBITDA
prefill; and safeguards that leave figures blank or withhold a result when
source files, currencies, periods or same-date balance-sheet rows conflict.
These checks use synthetic browser fixtures. They do not prove extraction
accuracy on unseen statements or replace review of each source document.

## Re-run the full statement-to-report chain and inspect the DSCR disclosure — 28 November 2026

A fresh isolated `scripts/verify_pilot.py` run processed two fictional annual
account PDFs through extraction, source-line mapping, reconciliation, financial
analysis, the three-year scenario, valuation and credit-paper generation,
release controls, and HTML/PDF rendering. All **78/78** expected
statement/period/key rows matched within one cent, six conflicts were resolved,
and balance-sheet and cash-flow checks reconciled. Both report content and
HTML/PDF artifact audits passed: 37-page valuation and 22-page credit paper.
The year-one selected balance sheet balanced at NZ$807,564, closing cash was
NZ$171,204, and modelled cash-available debt-service coverage was 3.9373x.

The generated credit PDF explicitly states “Historical DSCR — Not available —
Not calculated,” with the missing historical cash-available and scheduled
principal/interest basis. The row and adjacent report pages 10–12 were rendered
and visually reviewed; no clipping, overlap or readability issue was found.
Registration, unpaid release and pre-release download controls remained
blocked as expected. The run used no real company data, external AI, payment or
email. Its owner-only synthetic artifacts and test operator credential are at
`/private/tmp/accountiq-pilot-verification-20261128-full-replay-r2/`; keep that
folder private and do not commit it.

## Re-run production acceptance, model-to-report and narrative-source checks — 28 November 2026

The deterministic credit cash-budget downside assumption is now recognised by
the narrative checker only when a complete budget reproduces the model; an
unsupported percentage still fails. The management-supplied sources-and-uses
schedule is retained alongside the compiled facility schedule, validated
against the saved intake and rendered as a separate report table. The previous
adaptive-credit browser failure now passes in both development and standalone
production.

Credit narrative validation now checks every monetary claim in a clause
against its nearest labelled statement metric and explicit annual period. A
new regression first reproduced a loophole where a second unsupported amount
was accepted after a correctly supported amount; the claim-by-claim binding
now rejects it. The same source-line check covers historical valuation
financial-performance, ratio and balance-sheet commentary. It keeps
normalised EBITDA separate from reported EBITDA and excludes forward DCF
claims. These checks cover named claims with explicit annual periods; claims
without an explicit annual period remain subject to the reports' other
evidence and quality validations.

Removed the prompt's “Historical DSCR by year” series: it divided each
historical EBITDA amount by debt service for the current proposed facility,
which did not establish historical coverage. The report prompt now says
historical DSCR is unavailable unless both historical cash available for debt
service and scheduled principal/interest are supported. The proposed-facility
table labels its EBITDA / modeled debt-service figure as a screening proxy,
and narrative validation blocks a numeric historical-DSCR claim even when
the same ratio appears in the proposed-facility table.

The full backend suite passed (**1,064 passed, 1 skipped**) and was rerun from
the current checkout on 28 November (**1,064 passed, 1 skipped**, one existing
Starlette/httpx deprecation warning). Development and
standalone-production browser suites each passed (**75 passed, 4 skipped**);
the scenario verifies statement review, cash-flow and balance-sheet modeling,
valuation and credit report generation, with PDF download. Frontend lint,
typecheck and production build passed. The standalone build was made in an
isolated copy with the local `NEXT_PUBLIC_PILOT_ENQUIRY_EMAIL` unset, and a
bundle scan found no test address. The workspace production output was also
rebuilt with that public setting empty. A subsequent two-test local browser
rerun used the configured contact and recreated `.next/dev` cache files that
contain it. The production build was then rebuilt with the setting blank; a
scan of 2,219 files under `.next/server` and `.next/standalone` found no test
address. The ignored local `web/.env.local` and current `.next/dev` cache are
for local enquiry testing only; no email was sent. Any build with the public
setting populated exposes the address on the site.

The quarterly index still points to immutable snapshot
`nz-market-intelligence-2026-q4-2026-11-27-r2`; no later scheduled source
release was due on 28 November. The sector review HTML was regenerated from
that snapshot and the market-intelligence/sector-library tests passed (**23
passed**). The latest full source-to-report verifier
(`/private/tmp/accountiq-pilot-verification-20261128-credit-coverage-labels`) also
passed with fictional accounts, matching 78/78 expected rows, reconciling the
source statements, balancing the projected year-one balance sheet, and passing
valuation and credit HTML/PDF audits.

Independent owner/adviser sessions, professional review authority, approved
service terms, privacy decisions, retention and deletion, encrypted backup,
provider due diligence and secure hosted operation remain open. These checks
support private-pilot preparation; they do not approve client intake or
commercial release.

## Map privacy and data-handling decisions — 27 November 2026

Added [`PRIVACY-DECISION-SHEET.md`](PRIVACY-DECISION-SHEET.md) as an owner
review draft based on the current private-pilot launcher, database schema,
research mode and operator runbook. It records the local data categories and
controls, the optional OpenAI extraction flow, server-side retrieval of
approved public URLs, limitations of local permissions/backup/erasure, and the
test-only public email field without publishing the address.

The sheet also flags IPP 3A: OPC guidance says it took effect on 1 May 2026 and
generally requires reasonable steps to notify people when their information is
collected indirectly, subject to exceptions. This may matter for personal
information within owner/adviser-supplied business records; applicability and
lawful collection require case-specific review. Official Privacy Commissioner
sources are linked in the sheet. It sets no retention duration and is not a
public privacy notice or legal advice.

Owner/entity and privacy-contact details, lawful purpose/authority, notices,
provider/location due diligence, device encryption, approved retention,
encrypted backups, incident handling and legal/privacy review remain open.
No application behavior changed and no tests were run for this documentation
update.

## Verify enquiry contact and company-erasure boundaries — 27 November 2026

The earlier `VERIFICATION-RESULTS-2026-11-27.json` is retained unchanged as an
earlier same-day snapshot; its test count and scenario balances are superseded.
The current summary is
[`VERIFICATION-RESULTS-2026-11-27-r2.json`](VERIFICATION-RESULTS-2026-11-27-r2.json).

The user-provided test contact is configured only in ignored
`web/.env.local`. A focused Chromium check verified the exact configured
email-draft link and the accompanying safety instructions on the homepage and
pilot offer. It did not open an email app or send a message; no production
deployment was changed. An isolated private-pilot browser run passed (**11
passed, 1 expected skip**), covering the offer, sample PDFs, closed intake and
checkout, the exact enquiry destination, and the pilot-mode sign-in route.

The current signed annual-account replay still has no extracted cash-flow
period and an incomplete total-debt schedule, so it produced a credit report
but no valuation. Focused owner-browser checks passed (**2 passed**): the debt
flow requests explicit debt and cash confirmation before equity value is
calculated, and the financial review explains that historical cash generation
is unavailable without a cash-flow statement or supported budget. These UX
checks used synthetic fixtures; the real-account limitations remain unresolved.
Focused credit-paper tests passed (**2 passed**) and verify that, without cash-
flow periods, the report marks historical cash-flow analysis unavailable,
leaves the repayment source unconfirmed and asks for a supported cash budget.

The erasure audit found that a same-user confirmed statement mapping could be
removed by matching a target company's label even when the mapping's source
document belonged to a different retained company. The operator now counts and
deletes only mappings whose recorded source document belongs to the target
company. A regression covers two companies under one account. Mappings without
source-document provenance are counted when their statement and label match
the target and erasure stops until the operator explicitly chooses their
disposition. The `--delete-unlinked-mappings` opt-in records deletion of these
reusable rules in the audit log without deleting other companies' records. The
focused operator suite passed (**9 passed**) and the full backend suite passed
(**1,052 passed, 1 skipped**) with one existing Starlette/httpx deprecation
warning.

Independent owner/adviser sessions, approved retention and encrypted backup
arrangements, professional review authority, service/legal terms and secure
hosted-pilot operation remain open.

## Label the report example as a sample — 27 November 2026

The homepage now calls its report link a “sample report format” so the call to
action agrees with the synthetic-only businesses and figures at the destination.
A regression asserts the link target and fictional-data notice. The isolated
production build and marketing journey passed; desktop marketing/responsive
checks were **12 passed, 1 pilot-mode-only skip**, and the mobile project was
**3 passed**. Typecheck and lint passed. The locally configured enquiry target
was asserted without sending an email.

The wording is now consistent, but automated tests cannot establish that a
first-time owner or adviser understands the whole offer. Independent sessions,
professional review, approved service terms and hosted-pilot controls remain
open.

## Re-run source-to-report and visually review both report types — 27 November 2026

Two fictional annual accounts completed upload, extraction, statement review,
reconciliation, scenario, valuation and bank-credit generation, release, and
download. The verifier matched **78/78** expected source period/key rows within
one cent, resolved six conflicts, reconciled all statement checks, and passed
the 37-page valuation and 22-page credit artifact audits. The year-one scenario
balance sheet tied at NZ$807,564; closing cash was NZ$171,204 and modelled cash
available for debt service coverage was 3.9373x. Release controls and the
synthetic watermark passed.

Eight representative PDF pages were rendered and visually checked; no clipping
or overlap was found. The owner-only evidence folder is
`/private/tmp/accountiq-pilot-verification-20261127-owner-market-readiness/`.
Provider, SMTP, payment and external messages were disabled. This remains
fictional verification; first-time owner/adviser comprehension, unseen source
formats and professional acceptance are open.

## Recheck owner scenario model and report flow — 27 November 2026

The source-aligned scenario inputs and model outputs passed a 10-case focused
browser set. The full owner wizard and report viewer passed (**43 passed, 1
intentional skip**); the selected backend model suites passed (**52 passed**),
and frontend typecheck and lint passed. A clean standalone production build
from `/private/tmp` succeeded; production E2E checks for the scenario and
report viewer passed (**2 passed**). The local pilot-enquiry test address was
absent from generated production server and static assets.

No defect surfaced in these automated paths. This is not evidence of
independent user comprehension or lender/professional acceptance. The four
owner/adviser usability sessions, provider-backed operation, authorised human
review, secure hosted intake and storage, retention/deletion, backups, legal
terms and commercial approvals remain open.

## Check figures and selected labels in credit narratives — 27 November 2026

Report validation now checks explicit dollar amounts, rates and coverage
multiples in credit-paper narratives against the relevant compiled
schedules, source statement values, supplied intake details and retained
research. Selected labels including requested facility, gross debt ceiling,
DSCR, interest cover, security value and debt service are also tied to their
exact calculated values and scenario. Tests reject invented values, a
cash-flow sign reversal and two wrong-label cases; a correctly labeled
rate-stress case passes. If a draft is held, the customer message preserves
saved uploads and answers and explains what to review. The full backend suite
passed (**1,050 passed, 1 skipped**) and the synthetic upload-to-report replay
passed with both PDFs and HTML audits.

Label binding covers selected metrics only; it does not fully establish that
every supported number in arbitrary prose is attached to the correct
description. Reports still require an authorised human review. First-time
owner/adviser testing, professional/lender acceptance and hosted-pilot controls
remain open. Latest synthetic evidence is under
`/private/tmp/accountiq-pilot-verification-20261127-credit-case-audit/`.

## Compile credit-paper calculation tables deterministically — 27 November 2026

A report-generation audit found that most Python-computed credit schedules
were requested verbatim in the prompt but were not checked against their
calculated values before saving. The compiler now replaces generated tables
with the corresponding deterministic schedules and validates them, including
facility terms, financial trend, cash flow, coverage, balance sheet,
debt-capacity, covenant, risk and conditions tables. Tests altered every
mapped table, verified the altered version fails validation, then verified the
compiler restores the Python result.

Focused report/reconciliation/viewer suites passed (**195 passed**) and the
full backend suite passed (**1,044 passed, 1 skipped**). A fresh isolated
fictional-PDF replay matched 78/78 source rows, resolved six overlaps and
passed both report HTML/PDF audits. This reduces generated-table drift; it does
not establish provider-backed generation or professional review. Independent
owner/adviser sessions and hosted-pilot gates remain open.

## Reconcile reported debt to maturity components — 27 November 2026

Credit-paper review now compares a reported total-debt figure with current and
non-current debt components when exact source dates and currencies match. A
material variance is visible in the compiled balance-sheet table while the
reported figure remains attributed to its source. Date and currency mismatches
are shown as “Not compared” with the reason; missing components do not produce
an inferred comparison. Regression coverage verifies both the reconciliation
signal and its appearance in the compiled credit paper.

The targeted metrics/reconciliation/report tests passed (**112 passed**) and
the full backend suite passed (**1,043 passed, 1 skipped**). The existing
Starlette/httpx deprecation warning remains. This was synthetic-data testing;
independent owner/adviser review and hosted-pilot gates remain open.

## Rerun statement-to-report and pilot journey acceptance — 27 November 2026

A fresh isolated `scripts/verify_pilot.py` run processed two fictional annual
account PDFs through the actual upload, extraction, reconciliation, model,
valuation, credit, release, and download routes. All **78 of 78** expected
statement/period/key rows matched within one cent; six source conflicts were
reviewed and resolved; balance-sheet and cash-flow checks reconciled. The
three-year scenario produced a first-year balance sheet of NZ$807,564, balanced
to zero, and preserved NZ$171,204 closing cash. The 37-page valuation and
22-page credit paper passed content, HTML, and PDF audits. The credit report
showed NZ$120,000 operating working capital and NZ$480,000 NTOA from the
reconciled synthetic FY2026 balance sheet.

The regular-access marketing/pilot browser journeys passed (**16 passed, 1
expected skip**); the separate pilot-mode sign-in, offer, and enquiry checks
passed (**4 passed**). The enquiry address was passed to the test process to
assert the exact `mailto:` target. No mail client opened and no message was
sent. The synthetic evidence is isolated under
`/private/tmp/accountiq-pilot-verification-20261127-r3/`; payment was disabled,
pre-release access stayed blocked, and no customer data or production service
was used. This confirms local flows; first-time owner/adviser feedback, provider
operation, hosted security, and professional/lender acceptance remain open.
Frontend TypeScript and ESLint checks also passed.

## Withhold credit working capital when balance-sheet components conflict — 27 November 2026

A report-input edge case allowed identified trade payables and short-term debt
to exceed reported total current liabilities. The residual “other current
liabilities” was silently clamped to zero, so unsupported operating working
capital and NTOA could still appear in the credit paper. The same failure was
possible when identified current assets exceeded reported total current assets.

Credit-paper calculations now apply the existing 1% reconciliation tolerance
to the aggregate current-asset and current-liability totals. If identified
components conflict with a reported total beyond tolerance, operating working
capital and NTOA are withheld and the balance-sheet table explains the mismatch
and calls for reconciliation. Both cases are tested through deterministic
calculation and report compilation.

Verification: report-prompt and financial-reconciliation suites **84 passed**;
quarterly market-intelligence and sector-library suites **23 passed**; full
backend suite **1,039 passed, 1 skipped** (one existing Starlette/httpx
deprecation warning). The compiled credit-paper section was checked to carry
the unavailable values and reconciliation explanation.

## Refresh the New Zealand quarterly intelligence snapshot — 27 November 2026

Created immutable snapshot
`nz-market-intelligence-2026-q4-2026-11-27-r2`; the previous 27 November file
was retained and the index now points to the revision. The source audit
rechecked CPI (September quarter), GDP (June quarter), labour market and LCI
(September quarter), population (30 September), provisional migration (year
ended September), the 28 October OCR decision, goods trade (October), BFD
(June), and ECE structural factsheets (2025 census week). Annual LCI wage
inflation of 2.1% and its chart-ready history were added to the macro table,
economy narrative, valuation context and credit context. All eight sector
entries retain their exact series references, observed periods, boundaries,
turnover/scale-proxy language and verification notes. The broad Education and
Training sales measure remains a low-fit ECE comparator.

Stats NZ scheduled September BFD for 8 December, October migration for 10
December, September-quarter GDP for 17 December, and November goods trade for
18 December. Education Counts still lists the 2025 ECE factsheets as the latest
sector-specific structural release; 2026 factsheets and a publication date
were not available on 27 November. No unsupported values were filled in. The
generated sector-review HTML was refreshed. Market-intelligence and sector
library tests passed (**23 passed**), and the complete backend suite passed
(**1,039 passed, 1 skipped**).

## Withhold selected balances when the scenario has negative cash — 27 November 2026

A high-stress case projected closing cash of negative NZ$280,000 after weak
earnings, high capex and a NZ$300,000 principal repayment. The model flagged
the funding shortfall but still presented a “balanced” selected balance sheet:
the arithmetic tied only because negative cash was carried as an asset, which
implicitly treated the unfunded deficit as an overdraft even though borrowing
is not modelled.

The selected balance-sheet roll-forward is now withheld if any forecast year
has negative closing cash. The income statement, cash-flow projection and
funding alert remain available, with an explanation that overdrafts and new
borrowing are outside the model. A regression proves that the stressed totals
would otherwise tie despite the invalid cash treatment.

Verification: **28** deterministic scenario tests; **137** scenario and wizard
endpoint tests; full backend suite **1,035 passed, 1 skipped**; focused
development and standalone-production owner scenarios **1 passed each**; and
TypeScript and ESLint passed. The model remains an illustrative planning tool,
not a lender forecast or covenant calculation.

## Reconcile gross working-capital balances in scenario projections — 27 November 2026

A scenario review found that the selected balance sheet had used the movement
in net operating working capital as if it were a gross asset movement while
holding gross operating liabilities constant. That could produce plausible
but materially misclassified projected assets and liabilities even when the
accounting identity still balanced.

The model now collects opening operating current assets (excluding cash) and
operating current liabilities, validates their difference against opening net
working capital, and requires separate forecast percentages of revenue. It
checks that the gross balance movements reconcile to the net working-capital
cash-flow movement. The projected balance sheet is withheld if the component
split is missing or inconsistent; the income and cash-flow projections remain
available. The browser table shows the gross components and labels net working
capital as a memo balance. Older saved scenario results without these gross
components are marked incomplete so owners can rerun them.

Verification: deterministic scenario tests passed (**27 passed**); scenario
and wizard endpoint suites passed (**136 passed**); the full backend suite
passed (**1,034 passed, 1 skipped**); TypeScript and ESLint passed; the focused
owner browser scenario passed in development and standalone production (**1
pass each**); and full development E2E passed (**75 passed, 3 intentional
skips**) with the supplied local enquiry contact. The full standalone-production
E2E suite passed (**74 passed, 4 intentional skips**) from an isolated build
without ignored `.env.local`; its contact-dependent layout check was therefore
skipped as designed. The configured private-pilot enquiry link and
desktop/mobile instructions separately passed (**2 passed**). The optimized
production build passed from an isolated source copy after the synced workspace's generated
`.next` tree stalled file tracing. Synthetic figures were used. This improves
the selected planning schedule; it remains illustrative and does not feed
valuation or credit report conclusions. The statement-to-report verifier was
also updated to derive opening gross operating assets and liabilities from its
synthetic FY2026 balance sheet. A fresh run matched all **78 of 78** expected
source rows, passed the statement, cash-flow, valuation and credit audits, and
balanced the revised scenario at NZ$807,564 assets and NZ$807,564 liabilities
plus equity. Evidence is in
`/private/tmp/accountiq-pilot-verify-11MYku/run/`. The full dev browser run used
the supplied test contact; the production build omitted ignored `.env.local`.
Hosted pilot, reviewer and legal gates remain open.

## Restrict pilot data and verified backups — 27 November 2026

The private-pilot launcher now applies `umask 077`, sets its data store and
database parent to owner-only permissions, and rejects a database path outside
the store or a symlinked database file. The offline backup utility uses the
same restrictive umask and normalises completed backup folders to `0700` and
files to `0600`, including copied source files that were more permissive. The
launcher and backup regressions passed under a deliberately permissive umask;
all seven pilot-operator tests passed. The full backend suite passed (**1,032
passed, 1 skipped**) with one existing Starlette/httpx deprecation warning.
These controls reduce local account exposure, but do not encrypt data or verify
a hosted/off-device backup. Keep encrypted independent backup approval and
secure hosted operation as launch gates.

## Keep real-account acceptance artifacts private and rerun signed accounts — 27 November 2026

The real-account replay utility now restricts generated evidence at creation:
the evidence directory is `0700` and its files are `0600`, independent of the
caller's umask. Its regression passed. A fresh upload of three signed Wayne
Scott annual statements (years ended 31 March 2023, 2024 and 2025) stopped
until the statement-note currency and unit declarations were confirmed from
the original pages. The confirmed replay completed both reports with 158
financial-review rows, no unresolved row conflicts and 18 reused
classifications. HTML checks passed and the valuation / credit bridge pages
were visually reviewed. All records and reports were local, owner-only and
isolated; the run used no AI provider, SMTP or external message. See
`docs/accounts-to-report-acceptance.md` for exact source pages and evidence.

## Format valuation forecast schedules consistently — 27 November 2026

Visual review of the synthetic valuation PDF found that the mid-case forecast
schedule showed raw decimal figures while other report tables used formatted
currency. The deterministic schedule builder now formats each amount with a
dollar sign, thousands separators and whole dollars. The regenerated 37-page
valuation PDF displays the forecast and terminal-year cash-flow tables
consistently. Valuation, report validation/rendering and PDF delivery suites
passed (**202 passed**); the complete backend suite passed (**1,030 passed,
1 skipped**) with one existing Starlette/httpx deprecation warning. A fresh
upload-to-report replay again matched all 78 expected rows, reconciled the
balance sheet and passed valuation and credit artifact audits. Evidence is in
`/private/tmp/accountiq-pilot-verification-20261127-finalformat/`. Inputs are
fictional; this does not validate unseen client statement layouts.

## Reverify synthetic statements through both report routes — 27 November 2026

A new run of the isolated pilot verifier processed two fictional PDFs through
upload, extraction, reconciliation, valuation and credit generation, scenario
model review, release controls and download. It matched all **78 of 78**
unique statement/period/key rows across FY2024–FY2026 to their source fixture
within one cent. Balance-sheet and component reconciliations passed. The
interactive year-one balance sheet balanced to zero, with NZ$171,204 closing
cash and 3.9373x cash available for modelled debt service.

The valuation report (37 pages) and credit paper (22 pages) passed their
content, HTML and PDF audits. Pre-review download and unpaid release stayed
blocked; the synthetic preview watermark was present. The evidence folder was
owner-only (`0700`) and generated operator credentials were `0600`. The run
used no client files, live provider, payment or external message; SMTP was not
configured and the synthetic report email was suppressed. Evidence and detail
are recorded in `docs/accounts-to-report-acceptance.md`.

This is a fresh synthetic regression, not validation on unseen business
statements or evidence of professional or first-time-user acceptance.

## Rerun full financial-product browser acceptance — 27 November 2026

The first complete production-browser run exposed two incorrect test
assumptions. The marketing check queried an absent optional enquiry link before
checking whether it existed, causing a 45-second timeout when no contact was
configured. The admin settings check expected local extraction while the
ordinary E2E environment was explicitly outside pilot mode and correctly
disclosed provider use. The no-contact assertion now checks absence first; E2E
mode defaults are explicit, and the settings check follows the selected mode.

Verification passed: full backend suite (**1,030 passed, 1 skipped**, one
existing Starlette/httpx deprecation warning), frontend ESLint and TypeScript,
full development browser suite (**74 passed, 4 intentional skips**), and full
standalone-production build/browser suite (**74 passed, 4 intentional skips**).
The production build ran from an isolated source copy because duplicate
generated `.next` folders in the synced working directory stalled Next's file
walk; the source and dependency versions were unchanged. That build omitted
ignored local `web/.env.local`. Separate focused checks with the configured
test contact passed for the exact mailto target and the mobile/desktop layout
(**2 passed**). They did not open a mail client or send a message. Browser data
was synthetic and isolated under `/private/tmp`; no deployment occurred.

The complete local suites exercise extraction review, statement-period and
currency warnings, owner/adviser workspaces, valuation and credit intake,
scenario calculations, report review, responsive layouts and pilot-release
gates. They do not substitute for independent owner/adviser sessions or verify
provider-backed quality, secure hosted operation, professional approval, lender
acceptance, approved commercial terms or live payment/delivery.

## Fix pilot-enquiry layout at mobile and desktop widths — 27 November 2026

A visual review found that the safety note beside the optional enquiry link
could wrap into the call-to-action area on the pilot page. The link and note now
use a vertical layout, and a browser regression checks that the note remains
below the button at 390px and 1,280px viewport widths. The isolated Playwright
checks passed (**2 passed**), including an exact check of the configured
`mailto:` target. The supplied address is configured only in ignored local
`web/.env.local` for testing; the browser inspected the link without clicking
it, so no email was sent. The production build was regenerated without that
local file, and its rendered pages and JavaScript bundles were checked to
contain no test contact. Nothing was deployed.

## Add account recovery and isolate backend test databases — 27 November 2026

Added a recovery flow for account-access problems. It returns the same response
for known and unknown addresses, stores only a hash of a single-use token,
expires links after one hour, limits repeat requests, and revokes existing
sessions after a successful password change. The sign-in link is shown only
when SMTP credentials and a safe app URL are configured. The token is carried
in the URL fragment and removed from the page after use.

The full backend run exposed a test harness flaw: importing `conftest` inside a
test executed it a second time, creating a second temporary database and
splitting API writes from test reads. The auth tests now use the application's
database path, and the already-loaded conftest is reused for helper imports.
Auth, pilot, registration and E2E gates are fixed for tests so developer-local
settings cannot change the authenticated test identity.

Focused auth/admin/extraction/payment/pilot verification passed (**93
passed**); the full backend suite passed (**1,028 passed, 1 skipped**), with the
existing Starlette/httpx test-client deprecation warning. ESLint, TypeScript and
the standalone production build passed. A focused production-browser run passed
recovery, enquiry-link and report-viewer checks (**3 passed**), and the complete
standalone production browser suite passed (**75 passed, 2 intentional skips**).
The private-pilot sign-in route also passed with pilot mode enabled (**1
passed**).

The E2E backend launcher now clears inherited SMTP configuration. It uses an
unreachable loopback-only SMTP sink when the recovery UI check is enabled and
disables SMTP in other E2E runs, so local suites cannot use developer mail
credentials. The enquiry target used the supplied address from ignored local
`web/.env.local`; tests inspected but did not click the link, and no email was
sent. Recovery browser requests were intercepted; backend integration tests
used a mocked mail sender. Report-ready email attempts were refused at the local
sink. No production SMTP, customer statements, payment, deployment or external
delivery was involved.

This closes an account-access usability gap for a configured private pilot; it
does not establish public-market readiness. Hosted intake, retention and
encrypted backup, independent owner/adviser feedback, professional review
authority and commercial terms remain outstanding.

## Clarify net operating working capital in the scenario output — 27 November 2026

The selected balance-sheet table showed operating working capital alongside
cash and fixed assets without saying it is current operating assets less
current operating liabilities. That could make a reader add the net amount to
total assets as if it were another gross asset line. The output now labels it
“Net operating working capital” and explains that it is not an extra asset to
add to total assets; the model-method note uses the same distinction.

ESLint, TypeScript and the production build passed. The production browser
journey passed (**1 passed**) using fictional statement data and an isolated
`/private/tmp` database. It checks the explanation, new row label, previous
balance-sheet consistency gate and continued availability of the income and
cash-flow scenario. No backend logic or client records changed in this copy
clarification.

## Withhold impossible opening balance-sheet component combinations — 27 November 2026

A targeted scenario replay found that cash and net fixed assets could each be
below total assets while their combined amount exceeded the reported total. The
model accepted this impossible opening composition and produced a balanced
roll-forward. The selected balance-sheet schedule now requires cash plus net
fixed assets to fit within total assets, allowing the existing 0.5% review
tolerance. A regression covers the case and keeps the income and cash-flow
scenario available while withholding the selected balance-sheet projection.

This correction applies to the editable planning scenario only; it does not
change historical statement extraction or report compilation. Focused and full
verification passed: scenario and wizard endpoint suites **133 passed**; full
backend suite **1,023 passed, 1 skipped**; frontend ESLint and TypeScript passed;
production build passed; and the repaired browser journey passed in development
and standalone production (**1 passed each**). The full backend run has the
existing Starlette/httpx test-client deprecation warning. Both browser runs used
fictional data with isolated databases and files under `/private/tmp`. No client
statements were used, and nothing was deployed.

## Prepare first-time owner/adviser usability sessions — 27 November 2026

Added a facilitator protocol and anonymous observation sheet for four proposed
first-time sessions (two owners and two advisers). It tests whether visitors
understand the private-pilot route, synthetic sample status, enterprise versus
equity value, the limits of the credit screen, and safe next steps. It uses only
the public fictional reports, avoids collection of real company records and
credentials, and defines severity-based retest criteria for material or critical
misunderstandings.

This is a prepared test method, not completed user research: no participants
were recruited or contacted and no results are claimed. The existing approvals
for contracting and review authority, secure intake, access, retention and
encrypted backup, commercial terms, and any prospect outreach remain open.

## Publish the sample-reading guide and align report figures — 27 November 2026

Comparing the marketing preview and sample guide with the linked valuation PDF
found mismatched figures. The preview showed a NZ$1.65m–NZ$2.29m DCF equity
range, while the report shows NZ$689,978–NZ$796,654. The guide also used stale
FY2025 revenue, EBITDA and net-profit values. The shared sample data now drives
the preview and a new public `/sample-guide` route. The guide is linked from the
homepage and pilot proposal, uses the verified report figures and explains the
enterprise-to-equity bridge, credit limits, cash-flow history and review order.

Focused artifact/generator tests passed (**4 passed**) and the production build
and ESLint passed. The full standalone production browser suite passed (**74
passed, 2 intentional closed-access skips**). A focused private-pilot
production run passed (**15 passed, 1 intentional skip**) across desktop and
mobile. Regression checks verify shared figures against the PDF text and reject
the previous guide values. Sample businesses and numbers are fictional; no
customer records were used.

## Align credit sample reading guide with the report — 27 November 2026

Artifact review found that the public credit sample had the corrected gross
screening debt-ceiling label, but the accompanying guide still called it a
“supportable amount.” Updated the guide to explain that the figure is before
existing obligations, does not establish additional borrowing capacity, and
is not approval or commitment. The guide now also says a complete debt and cash
schedule is required before concluding on additional borrowing headroom.

The focused public-sample and deterministic-generator checks passed (**4
passed**). A regression now checks the guide against the public report wording
and prevents the old label returning.

## Reverify owner/adviser production journeys and pilot mode — 27 November 2026

The current standalone production build passed the complete browser suite:
**72 passed, 2 intentional closed-access skips** across desktop and mobile.
It exercised account creation and login, owner/adviser workspaces, multiple
businesses, statement source review, valuation and credit intake, scenario
modelling, report review, recovery paths, upload limits, public disclosures and
responsive layouts.

A separate production run with private-pilot mode enabled passed **9 focused
marketing and pilot tests**, with one intentional skip. It confirmed that
registration remains closed, owners can reach the pilot proposal, the local
test contact renders as an enquiry link, the offer has no checkout or intake,
and the fictional samples open. The skipped ordinary-user authorization test
creates an account, which private-pilot mode correctly prevents; the same
authorization test passed in the full regular-access run. The E2E harness now
classifies that pilot-mode case as a skip instead of waiting 45 seconds for a
registration button that should not appear.

The full backend suite on the same checkout passed **1,023 tests with 1
skip**; frontend ESLint passed and the production build's TypeScript check
passed. The sole test warning is the existing Starlette/httpx test-client
deprecation.

The builds and tests used synthetic data and isolated `/private/tmp` stores.
The test contact was embedded only in the local build; no email was sent.
This does not establish independent first-time-user comprehension, approved
engagement terms or reviewer authority, secure hosted intake/retention/backup,
live fulfilment or commercial launch readiness.

## Separate gross screening ceilings from additional borrowing headroom — 27 November 2026

A real annual-statement credit replay showed that “supportable debt” could be
read as available new borrowing even though the calculation is a gross
screening ceiling before existing obligations. Report tables and narratives now
call it a **gross screening debt ceiling**, state that it is not additional
borrowing capacity or credit approval, and keep incremental headroom separate.
The report-quality audit now requires this language. Both evidence-mode output
and the deterministic demonstration generator were updated.

The updated real-statement replay passed its content, HTML and PDF expectations
through the actual report route. Its debt schedule remains incomplete and its
cash-flow statement is absent, so additional headroom and historical cash
conversion remain unavailable. The synthetic statement-to-report replay also
passed with a 37-page valuation and 22-page credit paper; all five artifact
audits passed, and release/download controls and the three-year scenario still
passed. The public fictional credit sample was regenerated at 22 pages and no
longer uses the ambiguous “supportable debt” label.

Verification: focused credit prompt/quality/rendering/generation tests passed
(**288 passed**); public and deterministic sample artifact tests passed (**4
passed**); the full backend suite passed (**1023 passed, 1 skipped**). The
production build and production marketing journey passed (**8 passed**),
including the private-pilot sign-in → offer → enquiry route with the supplied
local test contact. No email was sent and no deployment occurred. The pilot
still requires approved contracting/review arrangements and secure hosted
intake, retention and backup before customer financial records can be accepted.

## Real annual-statement period correction and local enquiry check — 27 November 2026

A real annual-statement replay exposed two deterministic-reader issues: a
balance-sheet continuation page printed compact dates that were reduced to
year-only labels, and a P&L continuation page omitted the repeated annual
heading. The parser now recognizes printed compact balance-sheet dates and
carries an explicit P&L period only across an adjacent page with identical
ordered period columns. PDF-level and parser-level regressions cover these
cases.

The current-code no-provider replay passed with 68 financial rows, five reviewed
classifications reused, three balance-sheet tie-outs, and zero HTML audit
issues. It generated a 21-page credit paper. The exact annual period now flows
through both P&L pages and the balance-sheet continuation. The model withheld
gross/net debt ratios because a complete debt maturity schedule was not
established. No cash-flow statement was supplied, so historical cash
conversion remains unavailable. The report keeps additional debt headroom
unavailable and identifies the need to reconcile existing obligations. No
valuation was generated from an unconfirmed debt balance.

The marketing browser check passed (**7 passed, 1 skipped**) with the supplied
pilot contact in the local enquiry link. The link was checked without launching
an email app; no message was sent. The full backend suite passed (**1023 passed,
1 skipped**) with the existing Starlette/httpx test-client deprecation warning.
No deployment or external delivery occurred. Detailed replay artifacts remain
in `/private/tmp/accountiq-towing-period-label-20261127-r1/output-r2/`.

## Synthetic statement-to-report replay — 27 November 2026

A fresh synthetic replay exercised the actual upload, extraction, reconciliation,
financial-model, valuation and credit-report routes using two fictional annual
statement PDFs. Each PDF yielded 23 rows; six overlaps were resolved, and every
expected profit-and-loss, balance-sheet and cash-flow value was checked. The
balance-sheet and cash-flow identities reconciled. The app generated a 37-page
valuation report and a 22-page credit report; content, HTML and PDF audits found
zero issues. Release and download gates remained held, and the operator preview
watermark was verified.

The illustrative year-one model balanced at NZ$800,564 of assets against
NZ$260,000 of liabilities and NZ$540,564 of equity, with a zero balance check;
closing cash was NZ$171,204 and proxy CFADS/service coverage was 3.94x. These are
synthetic test results, and the coverage measure remains an EBITDA-based proxy.
No customer records, external message, payment or deployment were involved.
Evidence is in `/private/tmp/accountiq-pilot-market-20261127-r5/`.

## Production retest: scenario bridge and pilot enquiry — 27 November 2026

The complete same-file PBT-to-EBITDA bridge was exercised through the editable
cash-flow scenario in both the development app and a fresh standalone
production build. The scenario used reported PBT, depreciation, finance costs
and same-statement interest income, then showed the derived EBITDA in the
scenario cash-flow result. The test enquiry link was also checked on the
homepage and pilot offer against the supplied test address. The address remains
in ignored local configuration and was embedded only in this local build; the
test checked the `mailto:` link without opening an email app or sending a
message. Production build passed and the two focused production browser tests
passed. No deploy, client records, provider call or payment was involved.

## Block EBITDA review across conflicting year-ends — 27 November 2026

The financial-review reconciliation could previously offer a calculated
EBITDA choice when the PBT, finance-cost, depreciation or reported EBITDA line
used a different annual cut-off under the same normalized fiscal-year key. The
bridge is now withheld unless its source lines (including the reported EBITDA
being compared) have compatible annual periods and currencies. A selected
calculated bridge retains the exact source period label. Regression coverage
includes the reconciliation function and the authenticated financial-review
endpoint; zero-valued source lines remain valid inputs. The historical model
now tells users when a PBT bridge or reported EBITDA cross-check was withheld,
including the conflicting source period labels. The financial snapshot renders
that warning. The focused browser warning check passed, as did ESLint and
TypeScript. The full backend suite passed (**1021 passed, 1 skipped**) after
these changes. This prevents an unsupported choice from entering report
preparation and gives users a reason they can act on; human source review and
report approval gates still apply.

## Source-matched EBITDA prefill for scenario modelling — 27 November 2026

The optional three-year scenario now pre-fills EBITDA from either a reported
annual EBITDA line or a complete same-file annual earnings bridge. It uses EBIT
plus depreciation and amortisation, or PBT plus depreciation and amortisation
plus finance costs less reported interest income. The form labels derived
amounts for source checking and withholds them if required inputs do not match
the revenue's source file, period and currency. The change is limited to the
editable scenario starting value and does not feed report compilation.

ESLint and TypeScript passed. Six focused development browser regressions and
four focused standalone-production journeys passed. This improves scenario
setup for businesses whose statements do not present an EBITDA line; the owner
or adviser still checks the bridge and enters the operating and financing
assumptions. The scenario remains illustrative, not a complete set of
prospective financial statements or a lender forecast.

## Statement upload limits and regression checks — 27 November 2026

The wizard and operator upload routes now accept up to eight files per batch,
with a maximum of 25 MB per file and 100 MB total. The browser explains the
limits, blocks oversized selections before submission, and reports the selected
pack size. ASGI middleware rejects upload requests over 101 MiB from their
declared length or streamed byte count before multipart parsing. Per-file and
100 MB aggregate checks then return HTTP 413 before company/document records or
extraction are created. The operator upload screen shows the same per-file
limit.

Focused upload, admin-route and account-isolation checks passed (**134 tests
across two runs**). Four body-guard cases passed across both upload routes,
covering declared-length and chunked requests. The full backend suite passed
(**1014 passed, 1 skipped**);
ESLint and TypeScript passed. The targeted upload-limit browser journey passed
in both development and the standalone production app (**1 passed in each**),
and the production build passed. Playwright registration helpers now wait for client
hydration before toggling account creation, which prevents a dev-mode click from
being lost before the page becomes interactive.

With that helper change, the complete standalone production browser suite passed
**69 tests with 2 intentional closed-access skips** (71 total, 4.9 minutes),
including registration/login, valuation and credit flows, statement uploads,
financial models, report review and mobile layouts.

After the streamed-body guard was added, the standalone production browser
journey passed for both a normal multi-file pack and the oversized-file
rejection (**2 passed**).

The app-level request guard bounds parsing and the later checks prevent file
saves or extraction. A hosting/reverse-proxy request-body limit should also be
configured to reject large transfers before they reach the app. No real client
file was used. This does not change the private pilot gate or resolve secure
hosted intake, retention, backup or commercial approval decisions.

## Production login and pilot enquiry retest — 27 November 2026

A production end-to-end run exposed a login/registration race: after the API
successfully created the account and set its session cookie, the UI immediately
called both `router.replace()` and `router.refresh()`. The refresh cancelled the
workspace route transition. The redundant refresh was removed, and the
registration journeys now land reliably in the workspace. A browser regression
also covers the guest sign-in → pilot proposal → enquiry-draft path, including
the operator-only gate and the instruction not to email statements.
The mailto test now validates the link rendered by Next directly, since Next
loads ignored `.env.local` independently of Playwright's test-process
environment; it still checks the exact configured address when supplied.

Production build, typecheck and ESLint passed. Targeted account, registration
and configured-email checks passed (**3 passed**); the private-pilot production
route passed (**1 passed**); the rendered-mailto test passed with the app's
local address baked into the build but absent from the Playwright process
(**1 passed**); and the three additional cases that timed out in
the full run passed in isolation (**3 passed**), followed by the two remaining
isolated timeout cases (**2 passed**). After the registration helper began
waiting for client hydration, a full standalone production run passed **69 tests
with 2 intentional skips out of 71**. Earlier runs had timeouts in adaptive
interview submission and account registration, plus a transient Chromium launch
timeout and backend connection reset. This is one clean full run; repeat-run
stability is not yet established.

The test enquiry address exists only in ignored local `web/.env.local` and the
local build/test environment; it is not in tracked files or a deployed build.
The browser checked the `mailto:` target without opening an email client, and
no message was sent. No customer upload, provider call, payment or delivery was
used. The pilot remains closed to public registration, uploads and checkout;
commercial approvals, reviewer authority, secure intake/retention/backup,
hosted operation and independent first-time-user review remain open.

## Current backend and statement-to-report acceptance — 27 November 2026

The latest full backend suite passed (**1014 passed, 1 skipped**) in 108.16
seconds. The only warning was the existing Starlette/httpx test-client
deprecation.

The isolated synthetic acceptance replay passed after adding the pre-parser
request-body guard in
`/private/tmp/accountiq-market-readiness-20261127-r2`. It extracted 23 rows
from each of two fictional three-page account PDFs, verified the financial
rows, resolved six source overlaps, checked balance-sheet and cash-flow
identities, and generated both reports through application routes. Valuation
output was 37 pages and credit output 22 pages. All five content/HTML/PDF
artifact audits passed with zero issues. Unpaid release and ordinary download
were blocked, operator preview watermarking passed, and the editable three-year
scenario balanced its first projected year to zero. The scenario remains
illustrative, not a complete forecast.

This replay used evidence mode and fictional files only. No client records,
live provider, payment or external delivery were used; the unconfigured SMTP
path sent no email. These results verify a deterministic route and calculation
path, not provider-backed quality, professional approval, hosted operation or
independent first-time owner/adviser usability.

## Owner/adviser access and production-browser retest — 26 November 2026

The full production build, TypeScript check and ESLint check passed. The
production browser suite passed **68 tests with 1 intentional skip** for closed
checkout, including the adviser workspace, multi-business switching, statement
unit/currency and conflict review, valuation and credit intake, the scenario
model, report review gates, mobile layouts and marketing disclosures. The
focused production marketing/pilot run passed **9 tests**.

A usability review found that a signed-in non-operator reaching `/workspace` or
`/wizard` during the private pilot received an access-closed message with no
next step. Both pages now link to the pilot proposal. A temporary local API
stub verified both pages, the proposal link and the absence of a customer file
upload form while pilot mode is enabled. The owner-supplied enquiry address is
set only in ignored local `web/.env.local` for this test; it is not committed
or deployed. The CTA opens a mail draft and sent no message.

No payment, customer record, provider call or live delivery was used in these
checks. The local evidence does not approve the proposed offer, public address,
reviewer credentials, engagement terms, secure intake/retention/backup setup,
hosted service or independent first-time-user usability. The pilot remains
closed to customer uploads and checkout.

## Route selected — 15 November 2026

The selected next release route is a private, manually reviewed pilot. The
initial offer remains valuation-only and operator-run. Public registration,
customer uploads, online checkout and hosted customer access stay closed.
Credit-paper work remains outside this pilot and needs separate agreement.

Customer-facing homepage copy and the pilot enquiry FAQ now explain the
operator-arranged secure intake, source review, human report review and
findings discussion. Prospective customers are told not to email statements or
credentials. The site describes the proposed fees as non-binding until the
reviewer, scope, final total and timing are agreed. The email route appears only
when an approved address is configured; no public address is currently
configured.

After the copy update, frontend lint, typecheck and production build passed.
The focused marketing suite passed (**7 tests**); full development and
standalone-production browser suites each passed (**68 passed, 1 skipped**).
The full backend suite remains at **1003 passed, 1 skipped** from the preceding
pilot-operator verification. These are local checks, not hosted operation,
provider-backed report quality, independent owner/adviser usability or
professional approval.

## Quarterly NZ market-intelligence refresh — 26 November 2026

Created immutable snapshot
`nz-market-intelligence-2026-q4-2026-11-26` and pointed
`sector_reports/quarterly/index.json` to it. The prior 15 November snapshot was
left byte-for-byte unchanged. The Stats NZ population row now uses 5,372,400 at
30 September 2026, published 17 November; the trade row and 13-point chart now
use October 2026, published 19 November. The October monthly balance is
NZ$2,771.697m in deficit; annual goods imports were NZ$93.710bn in the year
ended October.

The [population release](https://www.stats.govt.nz/information-releases/national-population-estimates-at-30-september-2026/)
reports provisional population growth of 0.8% over the year. The
[October goods-trade release](https://www.stats.govt.nz/information-releases/overseas-merchandise-trade-october-2026/)
reports exports up 7.9%, imports up 21%, and a large aircraft-and-parts import
movement; the snapshot notes the independently rounded export/import/balance
components can differ by NZ$1.

All eight sector-scale entries carry a 26 November data-check date and retain
the latest June 2026 Business Financial Data period pending the scheduled
8 December update. They remain nominal turnover proxies with industry-boundary
and inter-industry-sales caveats. ECE retains its structural 2025 census
measures and labels broad Education and Training turnover as a low-fit
comparator. [Education Counts still lists the 2025 factsheets as the latest
published ECE census factsheets](https://www.educationcounts.govt.nz/publications/ECE/annual-early-childhood-education-census);
2026 factsheets and a publication date were unavailable as at 26 November.

The snapshot also records upcoming source releases: RBNZ decision 9 December,
October migration 10 December, September-quarter GDP 17 December, and November
goods trade 18 December. The June BFD, September migration and September GDP
observations remain current until their scheduled updates. The sector-library
review HTML was regenerated. Focused market-intelligence and sector-library
tests passed (**21 passed**); the full backend suite passed (**1003 passed, 1
skipped**). The only warning was the existing Starlette/httpx test-client
deprecation.

After the refresh, the isolated pilot route replay passed in
`/private/tmp/accountiq-market-snapshot-20261126-r4`. Both generated reports
carried the new snapshot ID and the population/trade reference periods. The
replay tied 78 fictional statement values, resolved six overlaps, checked the
balance-sheet and cash-flow identities and scenario roll-forward, and passed
all five valuation/credit content, HTML and PDF audits. It generated a
37-page valuation and 22-page credit paper. No client data, provider call,
payment or external delivery was used.

## Fresh end-to-end artifact audit — 26 November 2026

The synthetic pilot verifier now saves the actual credit-paper browser HTML and
runs the report-quality audits over both final report types. In an isolated
store at `/private/tmp/accountiq-pilot-followup-20261126-r3`, it extracted two
fictional statement PDFs, tied all 78 expected P&L, balance-sheet and cash-flow
values, checked the financial identities and scenario roll-forward, generated
both reports, and confirmed the unpaid-release and pre-release download gates.
It produced a 37-page valuation and a 21-page credit paper.

All five rendered/content audits passed: valuation content, HTML and PDF; and
credit HTML and PDF. They reported no issues. The full backend suite passed
again (**1003 passed, 1 skipped**); frontend lint and typecheck passed. The
existing Starlette/httpx test-client deprecation warning remains. This run
used deterministic evidence mode with fictional records only; it did not
exercise provider-backed generation, client data, real payment, external
delivery, hosted operation or professional review. The current balance-sheet
projection remains an illustrative scenario, not a complete forecast.

## Previous local verification — 15 November 2026

The current backend suite passed (**1003 passed, 1 skipped**), including six
isolated operator tests for company-scoped erasure, source-label provenance,
dry-run and exact-ID confirmation, shared-label retention, and unsafe source
path refusal. The operator tool now removes company-scoped database rows and
files from the active pilot store, with a minimal audit record. Retention timing
and backup expiry still need owner approval; the tool does not erase backups,
delivered files or guarantee forensic sanitisation. No real client data was
erased. The runbook documents the command and its limits.

Frontend lint,
TypeScript, and production build passed. The full development and standalone
production Playwright suites each passed (**68 passed, 1 skipped**); the skip
is the closed-checkout case. Both suites exercised account switching,
statement review and source conflicts, valuation and credit intake, the
operator review gate, mobile layouts, and the three-year financial scenario.
The focused deterministic scenario suite passed (**24 passed**). The full
browser suites include three source-ambiguity cases: duplicate same-date
balance-sheet values and recognized cash/receivables aliases are withheld and
named for review; conflicting latest-period revenue/EBITDA pairs are withheld;
and revenue/EBITDA from different uploaded files are left blank pending source
review. A focused four-case rerun passed in both browser modes (**4 passed in
each**), including the saved version-1 scenario-draft migration: prior inputs
restore, while an incomplete old result is withheld for recalculation.

A real-statement valuation review found that the readiness panel said no debt
line was identified even when the accounts contained a long-term borrowing
line but no complete debt total. Both readiness and valuation intake now
distinguish an absent debt line from an incomplete interest-bearing debt total,
and tell the owner to check the debt schedule before confirming the equity
bridge input. Frontend lint, TypeScript and production build passed. The full
development and standalone production browser suites each passed (**67 passed,
1 skipped**); focused browser checks for both debt states passed (**2 passed**).

A follow-up period-matching audit found that a balance-sheet line labelled only
“FY2025” could be combined with another line carrying an exact date. Exact-dated
snapshots now omit undated lines from combined calculations; credit-paper ratios
are marked not comparable where the source periods cannot be confirmed, and
valuation generation asks the owner to confirm missing debt before compiling
the equity bridge. DCF working capital also requires a confirmed revenue
cutoff; otherwise its zero-ratio fallback is disclosed in the assumptions. The
focused reconciliation, metrics, valuation, credit and wizard suites passed
(**296 passed**) after both changes. The latest full backend suite passed
(**999 passed, 1 skipped**).

The synthetic pilot verifier was rerun against the current backend in
`/private/tmp/accountiq-pilot-market-20261115-r6`. It extracted two fictional
PDF statements, compared all 78 expected P&L, balance-sheet and cash-flow rows,
resolved six overlaps, checked the financial identities, and generated the
37-page valuation and 21-page evidence-mode credit paper through application
routes. The valuation stayed behind the review gate; unpaid release and normal
download were blocked before the verifier used its explicit zero-fee test
waiver. No real client, payment, external message or live AI provider was used.

The same replay sourced the scenario's FY2026 opening balances from the
reviewed statement: NZD $700,000 assets, $280,000 liabilities, $420,000 equity
and $360,000 net fixed assets. Year one projected $800,564 assets against
$260,000 liabilities and $540,564 equity; the balance check was zero. Closing
cash was $171,204 and indicative cash available / modelled debt service was
3.94x. All three years passed the model's selected-balance identity. This is
synthetic arithmetic and route evidence, not a client forecast or professional
approval. The selected roll-forward holds other assets and liabilities
constant, remains separate from valuation and credit report compilation, and
does not constitute a complete set of prospective financial statements.

A source-scale acceptance replay found a real PDF text-layer edge case. The
signed annual accounts state that they are presented in New Zealand dollars
and rounded to the nearest NZ dollar, but their extracted text concatenates
words without spaces. Extraction now recognizes that narrow declaration as
source-identified NZD and whole dollars. The separate scanned YTD profit and
loss page contains no currency or scale declaration; its amounts therefore
remain unavailable for analysis until that exact file is reviewed and
confirmed. The real-route replay correctly stops at this gate instead of
reporting the revenue row as missing or generating a report from unverified
units. The verifier now accepts only filename-specific, explicit source
confirmations and checks them against existing source identification. Focused
verifier and extraction tests passed (**37 passed**); the latest full backend
suite passed (**999 passed, 1 skipped**). The synthetic report replay passed
again. Original-file replay evidence is in
`/private/tmp/accountiq-towing-ocr-market-20261115-r2/`.

To exercise real-source compilation without supplying an unverified YTD unit, a
separate replay used only the signed annual accounts. It identified NZD / whole
dollars, tied the three source values retained in the acceptance spec for
FY2024-FY2025, reused five reviewed classifications, and generated a 22-page
bank credit paper through the customer routes. Browser HTML and PDF delivery
passed; the HTML audit reported zero issues. No website facts were used. A
valuation attempt correctly stopped because the source review did not establish
a complete interest-bearing debt balance at the valuation date. The owner or
appointed adviser must confirm total debt from the source statements or a debt
schedule before an equity bridge is calculated. Replay artifacts are in
`/private/tmp/accountiq-towing-annual-only-20261115-r3/`.

These local checks do not verify hosted service operation, provider-backed
output quality, independent first-time owner/adviser usability, professional
approval, lender acceptance, approved commercial terms or live payment
fulfilment. Registration and checkout remain closed by default. One existing
Starlette/httpx test-client deprecation warning remains.

## Earlier verification record — 15 November 2026

The latest full backend suite passed (**986 passed, 1 skipped**). A new
same-file duplicate-line regression withholds conflicting extracted values
from analysis, blocks interview/report progression, and guides the owner to
the highlighted source lines; its focused development and standalone
production browser checks each passed (**1 passed**). A separate extraction
review regression confirmed that reclassifying a duplicate as supporting
information clears the conflict (**1 passed**). After the
statement-mapping and scale-provenance fixes, both the development and
standalone production browser suites passed (**61 passed, 1 skipped each**),
including mobile, financial review, credit and valuation intake, and pilot
access gates. The production run rebuilt the frontend. Lint and TypeScript
checks passed. After refreshing the public samples, the production marketing
suite passed all six tests, including both sample links and the displayed page
counts. The public-sample artifact checks passed (**2 passed**), and the full
production build completed. The isolated private-pilot verifier also passed against the real
upload, extraction review, reconciliation, report generation, admin release
and delivery routes using fictional accounts; it generated a 37-page reviewed
valuation sample. A follow-up in the same disposable database generated a
21-page evidence-mode bank credit paper outside pilot mode, because the product
gate still limits the private pilot offer to valuation. The synthetic FY2026
checks confirmed $140,000 gross debt, $60,000 net debt, 0.67x gross debt / EBITDA,
2.95x proposed-facility DSCR, and a reconciled $15,000 net cash movement. The
financial-review model also matched current assets less current liabilities to
$180,000 and operating cash flow less investing cash flow to $105,000. No live
provider, client data, payment or message was used. The separate deterministic
credit demonstration HTML/PDF were regenerated and audited (17 PDF pages); the
current marketing samples are the 37-page valuation and 21-page evidence-mode
credit paper generated through the synthetic application route. The skipped
browser case exercises checkout, which remains closed. One existing
Starlette/httpx deprecation warning remains in the backend suite.

On 15 November, the isolated verifier was rerun against the current workspace
in `/private/tmp/accountiq-pilot-verification-27f613e796ff`. It completed the
real upload, extraction, owner scale/mapping review, conflict resolution,
financial analysis, valuation and credit generation, preview, release and
download routes. The synthetic release required the unpaid-release gate to
block first, then used the verifier's zero-value fixture waiver and automated
checklist; it was not a professional approval or a client delivery. It
produced a 37-page valuation and a 21-page credit paper, with report status
`awaiting_review` before the test release. Focused cash-flow scenario,
historical metrics, reconciliation, wizard and credit-intake tests passed
(**210 passed**). The only warning was the existing Starlette/httpx test-client
deprecation. SMTP and live AI providers were not configured, and no real client
files or external messages were used.
The same run called the authenticated three-year scenario endpoint using
FY2026 statement inputs. Opening operating working capital was derived as
$120,000 from receivables, inventory, other current assets, trade creditors and
other current liabilities, matching the reviewed balance sheet. Year-one
projected closing cash was $171,204 and cash available / modelled debt service
was 3.94x. The response retained the
screening-model limitations. This verifies scenario arithmetic and route
integration against fictional values, not the client's assumptions or a full
projected balance sheet.
The expanded verifier compared all 78 expected P&L, balance-sheet and cash-flow
period values with reviewed rows, checked balance-sheet identities and
cash-flow reconciliations, and tied the historical financial and balance-sheet
tables in both generated reports back to those fixture values.
An audit of the generated valuation content then found that the Normalised
EBITDA source claimed management-confirmed adjustments even though the review
was empty. The source trail now distinguishes recorded adjustments, an empty
confirmed review and an omitted adjustment list. The end-to-end verifier checks
the actual valuation content for the empty-review case and passed in
`/private/tmp/accountiq-pilot-verification-27f613e796ff`. Focused source-trail
tests passed (**3 passed**); the full backend suite passed (**986 passed, 1
skipped**) with the existing Starlette/httpx test-client warning.
After adding that scenario call to the verifier, the pilot and scenario test
modules passed (**34 passed**), and the scoped documentation/source whitespace
check was clean. The full backend suite then passed (**985 passed, 1 skipped**)
with the existing Starlette/httpx test-client deprecation warning.

The opening operating-working-capital scenario field also explains its prefill
formula and asks owners to review other current balances for tax, financing or
non-operating items. The isolated owner browser flow passed (**1 passed**), as
did frontend lint and typecheck. Owners must still tie any prefilled amount to
the original accounts.

The balance-sheet identity check now handles reports that retain liabilities
as negative credit balances. It keeps the extracted values, calculates the
identity using the liability magnitude, and explains that presentation in the
financial review. A genuinely unbalanced statement remains flagged. The full
backend suite passed (**984 passed, 1 skipped**); frontend lint and typecheck
passed; and the full standalone production browser suite passed (**63 passed,
1 skipped**) after a production build. Regression values are synthetic and do
not replace source-page review during a pilot.

Credit-paper recommendation wording now distinguishes a repayment shortfall,
no cash cushion at the table's whole-dollar precision, and a positive cash
surplus. A break-even budget no longer receives surplus language or retains a
positive recommendation. The focused adaptive-intake suite passed (**27
passed**), the full backend suite passed (**985 passed, 1 skipped**), and the
standalone production credit-intake journey passed (**1 passed**) using a
synthetic cash budget.

Statement scale is now carried with its provenance. Explicit source headers can
identify whole, thousands or millions; extraction does not default an
unidentified unit to whole. In the source-line review, an owner can confirm an
unidentified scale after inspecting the uploaded original. Mixed explicit
scales remain blocked and cannot be overridden with one file-level choice.
Unknown/conflicting scale suppresses normalized numeric rows and derived
financial calculations and prevents report generation. Existing legacy rows
without explicit scale evidence are held for review without changing stored
amounts. Focused backend and browser coverage includes owner confirmation,
conflict refusal and report gating. These checks cover deterministic review and
normalization behavior; they do not establish that OCR or a provider always
recognizes scale correctly.

An additional extraction replay found and corrected tax direction in the EBITDA
bridge. When PBT is absent, the app requires the source to distinguish a tax
expense from a benefit: it subtracts an explicitly labelled benefit from net
profit before adding depreciation and interest, adds an explicit expense, and
withholds EBITDA for a generic positive tax amount or a label that says both
expense and benefit. A negative signed tax amount is treated as an expense. The
exact source label is now retained from the stored statement text through
reconciliation, valuation readiness and the credit/valuation calculation
inputs. In the regression example, $110,000 net profit already
includes a $10,000 tax benefit and $10,000 depreciation, so EBITDA is $110,000;
on $220,000 debt the credit table shows 2.00x gross leverage. Before the fix,
the derived EBITDA would have been $130,000 and leverage 1.69x.

Relevant financial, reconciliation, valuation, prompt and wizard suites passed
(**278 passed**); the full backend suite passed (**965 passed, 1 skipped**);
and the post-change credit-paper browser journey passed (**1 passed**). An
additional readiness-copy browser regression passed (**1 passed**). An existing
Starlette/httpx deprecation warning remains. This handles explicit direction;
positive generic tax labels and unclear aggregate tax amounts still need source
review.

The proposed-facility report previously called EBITDA divided by proposed cash
interest “ICR.” The Reserve Bank of New Zealand defines interest cover as EBIT
divided by interest payments in its [May 2016 Financial Stability Report](https://www.rbnz.govt.nz/-/media/project/sites/rbnz/files/publications/financial-stability-reports/2016/fsr-may2016.pdf?sc_lang=en). The calculation is now consistently labelled
“EBITDA interest cover” and described as an AccountIQ screening proxy. Intake,
credit tables, proposed covenants, risk text and generated sample HTML/PDF state
that the lender must confirm its contractual ratio definition and EBITDA
adjustments. The calculation itself remains the disclosed EBITDA / cash
interest proxy; it is not presented as a standard EBIT-based ICR or a binding
covenant.

The focused report-prompt, report-viewer, report-quality and sample-generator
suite passed (**237 passed**). The full backend suite passed (**966 passed, 1
skipped**); frontend lint and typecheck passed; full development and standalone
production browser suites each passed (**61 passed, 1 skipped**). The standalone
production run rebuilt the frontend. Sample credit HTML and PDF were regenerated
and audited; the PDF contains 17 pages. The skipped browser case covers closed
checkout.

The quarterly NZ market-intelligence index now points to
`nz-market-intelligence-2026-q4-2026-11-15`. It incorporates Stats NZ's
12 November provisional migration release: 22,611 for the year ended September
(headline 22,600; 95% model interval ±1,500), with a chart series sourced from
the September release. Population remains at 30 June pending the scheduled
17 November national update; October merchandise trade is due 19 November and
September-quarter Business Financial Data is due 8 December. Education Counts
still lists the 2025 ECE census factsheets as latest; no 2026 factsheet
publication date is listed. Eight sector-scale entries carry forward with
their stated industry boundaries and turnover-proxy limitations. The
market-intelligence and sector-library tests passed (**21 passed**); the
library review HTML was regenerated. The next snapshot review is 11 December
2026.

The focused deterministic cash-flow scenario suite passed (**20 passed**),
including cash, debt and debt-service roll-forward invariants in every forecast
year. It also blocks interim P&L periods and recognized mismatches between the
P&L year-end and opening balance-sheet date. When source labels do not prove
alignment, it warns the owner to check the original statements. The updated
scenario passed in the full development and production browser suites. The model
no longer lets users relabel sourced amounts with a manually entered currency
code. Its result currency comes from the matched statements; an unidentified
source stays unlabelled. Focused currency-source browser cases passed in
development and standalone production (**2 passed in each**). Historical
analysis also labels withheld measures as “Currency mismatch” or “Currency not
identified” and explains the affected inputs. The focused metrics suite passed
(**20 passed**), and the mismatch explanation passed in development and
production (**1 passed in each**). After
adding forecast gross/net debt-to-EBITDA and EBIT-to-modelled-interest
indicators, the focused scenario owner journey passed in development and
standalone production (**1 passed each**). It checks zero-EBITDA N/M handling,
saved-result restoration, and withholding an older saved result that lacks the
new indicators. The browser suite also exercises running, shortfall warnings,
saving/restoring, and withholding a result when its statement basis changes.
The real Turners FY2026 report replay also passed through report JSON, browser
HTML and PDF; the credit paper now includes source-period gross/net leverage and
cash-conversion ratios. The conversion row explicitly says it is not DSCR or
free cash flow, and its rendered HTML audit passed with zero issues.
The separate synthetic pilot verifier also passed from two newly generated
fictional PDF statements in a disposable `/private/tmp` store. Both periods
were extracted, six reconciliation conflicts were resolved, and a 37-page
valuation was produced. Pre-release customer downloads and unpaid release were
blocked, and the operator preview watermark was checked on every page. The
simulated waiver and delivery were identified as tests; no client file, live
payment or message was involved. Test runs used isolated temporary stores.
The operator CLI and launcher were exercised with an isolated pilot database
and separate loopback port: account creation, backend health, login and the
admin review queue succeeded. Its focused regression suite passed (**2 passed**)
and protects duplicate account creation from changing the original password.
This follow-up also reran frontend lint and typecheck, the full development
browser suite (**58 passed, 1 skipped**), the Webpack production build and
production browser suite (**58 passed, 1 skipped**), and the checkout-closed
private-pilot route separately against the production build (**1 passed**).
Browser runs used fresh stores under `/private/tmp` and alternate loopback ports;
the existing local backend on port 8765 was left running and untouched.
Next.js development and standalone production defaults now bind to
`127.0.0.1`; `lsof` confirmed both listeners on their loopback addresses, and
both were stopped after the checks. The runbook explains alternate loopback
ports and matching API proxy settings. A browser smoke test with the normal
`COOKIE_SECURE=true` setting also logged in through the loopback URL, retained
the Secure session cookie and opened `/admin/pilot`.

The follow-up period and currency scenario retests used separate temporary
stores and alternate loopback ports. They did not target the local API on 8765.
At the final environment check, no listener remained on the test ports and the
API on 8765 was not responding.

The latest statement-integrity retest closes a currency-provenance gap.
Currency now comes from explicit statement evidence; a currency symbol alone,
New Zealand locale, or an FX-rate note is insufficient. Existing records without
that evidence are marked `legacy_unverified` without changing their stored
monetary values. Reports with unknown or mixed currencies are held until the
owner reviews the source and, for an unidentified file, explicitly confirms
NZD. Source conflicts and identified non-NZD files cannot be overridden. The
report records an owner-confirmed NZD basis. Focused currency and report
regressions passed (**171 passed**). The current private-pilot verifier passed
with two synthetic statements whose source text explicitly identifies NZD.
The scenario also now blocks a recognized interim P&L or a recognized P&L /
opening-balance-sheet cutoff mismatch. If source labels cannot prove period
alignment or full-year coverage, the result carries a warning. Its focused
calculation tests passed (**20 passed**), and the scenario owner flow passed
inside both full browser suites.

This is local technical evidence for a private, manually reviewed pilot. It does
not verify hosted service operation, provider-backed output quality, independent
first-time owner/adviser usability, professional approval, lender acceptance,
approved commercial terms or live payment fulfilment. The service remains closed
to public application and checkout. The remaining owner decisions are listed in
the infrastructure table below.

The owner model presents historical balance-sheet ratios and reconciliations,
source-period cash-flow totals, and an editable three-year financial scenario.
It flags modelled debt-service or negative-cash shortfalls, persists scenarios
against their statement basis, and only prefills same-date, same-currency values.
When the opening totals balance and fit their source components, the scenario
also rolls cash, operating working capital, net fixed assets, total liabilities
and equity. Other asset and liability balances remain constant. Gross and net
leverage, EBIT / modelled interest, and cash available / modelled debt service
are scenario indicators, not covenant tests. The model does not feed valuation
or credit report compilation and is not a complete set of prospective financial
statements. See `docs/financial-modeling.md` and
`docs/usability-acceptance.md` before describing it to pilot participants.

## Financial statement and credit-paper verification — 15 November 2026

The deterministic extractor now promotes current and non-current amounts from
a numbered borrowings note only when both amounts reconcile to its explicit
total and that total uniquely matches an unclassified balance-sheet debt line.
Other debt, including separately presented leases, remains in the
maturity-unspecified category. Ambiguous, mismatched, already-classified, or
non-reconciling cases retain the source classification. Extracted maturity
rows use the tied balance-sheet source period to avoid unrelated dates on the
notes page triggering a false period warning.

On Turners Automotive Group's FY2026 annual report (balance sheet, printed
page 47; Borrowings Note 8.2, printed page 62), the credit-paper calculations
show current borrowings of NZD $79.692m / $16.343m, non-current borrowings of
$506.630m / $429.716m, and separate lease liabilities of $20.065m / $22.120m.
Gross debt remains $606.387m / $468.179m. The report-period check now identifies
the FY2026 balance sheet and P&L as aligned. This listed diversified group is
an extraction/compilation stress test, not a representative SME assessment.

At the time of this statement replay, the full backend suite had **930 passed,
1 skipped**; focused parser, valuation and credit-paper integration checks
**146 passed**; frontend lint and typecheck passed, as did the standalone
Webpack production build. A
bare `next build` using Turbopack did not complete in the shared workspace, so
the standard build script in `web/package.json` selects Next.js's documented
Webpack option. The latest standalone production Playwright suite passed
(**57 passed, 1 skipped**); the closed-checkout journey passed separately
(**1 passed**). The two amount-basis review regressions passed against production.
Test databases and uploads were isolated under `/private/tmp`.

The official Turners annual report also passed an evidence-mode application
replay through upload, extraction, financial review, credit generation, HTML
and PDF delivery. The 20-page output retained the current/non-current debt
split, separate maturity-unspecified lease liabilities, and historical cash
flow. The replay used no AI provider or website facts; it is a listed-company
parser and compilation fixture, not SME accuracy evidence. These local checks
do not verify a hosted service, independent customer usability, provider-backed
report quality, professional approval, lender acceptance, or live payment
fulfilment.

## Private pilot workflow retest — 15 November 2026

The current application also passed `scripts/verify_pilot.py` with two newly
generated fictional statement PDFs and a disposable SQLite store under
`/private/tmp`. It extracted both years, required six conflict resolutions,
generated a 37-page valuation, blocked regular download and release without
payment evidence, retained the unreleased watermark on all preview pages, and
recorded only the harness's labelled zero-fee waiver and simulated delivery.
No client data, live payment, or external message was used. Structured content,
HTML, and PDF audits passed with zero issues. This confirms the technical
operator review path; it is not professional approval or a commercial pilot.
The backup command also passed on the synthetic store, creating a five-file
manifest and passing SQLite integrity. This temporary test copy is not an
encrypted or off-device backup for client work. At the time of that workflow
retest, the full backend suite passed (**930 passed, 1 skipped**) and the
owner/adviser production browser suite passed (**57 passed, 1 skipped**); the
closed-checkout pilot route passed separately (**1 passed**).

## Source-matched SME statement-to-report replay — 15 November 2026

The previous cross-entity replay input lacked the explicit valuation bridge
fields required by the current readiness gate. The follow-up used the same
statement PDF hashes and historical debt, cash, valuation-date and
beta-industry choices from a successful prior run against those exact files.
Those saved choices tie to the earlier reviewed statement rows and are
regression inputs only, not fresh client confirmations. Website and public
market research were disabled for this statement-compilation check.

Two valuation drafts and three credit papers were produced through the current
application path, including browser HTML and PDF. Beta source rows and discount
rates tied to the imported dated dataset and calculation; DCF enterprise-to-
equity bridges and marketability adjustments tied to report totals. The third
case's newer P&L than balance sheet was shown as a staleness warning.

One valuation was correctly blocked because the extracted P&L had neither an
explicit operating-profit nor interest-expense line to support EBITDA. The
source's “Net Profit Before Depreciation” subtotal is now captured as “Reported
profit before depreciation (not EBITDA)” and is excluded from the valuation
EBITDA calculation. The readiness explanation clarifies why and describes the
supported earnings bridges. The affected extraction, ingestion,
financial-metric, valuation, line-review and readiness tests passed (**153
passed**, one Starlette deprecation warning). A post-change real-file replay
captured the subtotal in four annual periods, derived no EBITDA, kept valuation
blocked at the EBITDA-basis gate, and generated a credit PDF that showed
EBITDA and related coverage metrics as unavailable; its HTML audit had zero
issues. None of these three statement sets included a cash-flow statement, and
the reports did not claim historical cash-flow periods. The multi-case
verifier stops at the first readiness failure, so two additional credit
reports and the third valuation were run separately. This is real-file
regression evidence, not an all-case valuation pass, newly confirmed client
inputs, professional approval or lender acceptance.

## Current local verification — 14 November 2026

The current worktree was rechecked after qualifying the valuation report
description so it does not promise industry benchmarks when independent market
support may be unavailable. Backend tests passed (**921 passed, 1 skipped**);
frontend lint, typecheck, and production build passed. Full development and
standalone-production Playwright each passed (**55 passed, 1 skipped**), and
the closed-checkout owner journey passed separately in production (**1 passed**).
The focused valuation-copy regression also passed. Browser databases and files
were isolated under `/private/tmp`.

These are local synthetic journeys. They do not validate provider-backed report
generation, a hosted production service, independent first-time-user usability,
professional approval, lender acceptance, approved commercial terms, or live
payment fulfilment. Registration and checkout remain closed by default.

Earlier same-day verification after the financial source-page navigation change
is retained below for its historical focused test counts.

After the financial source-page navigation change, the complete backend suite
passed (**909 passed, 1 skipped**) and the focused ingestion/reconciliation/
wizard checks passed (**127 passed**). The full development and standalone
production browser suites each passed (**55 passed, 1 skipped**); the
closed-checkout route passed separately in both modes (**1 passed each**).
The production browser run completed a fresh Next.js build. E2E databases and
uploads were isolated under `/private/tmp`.

These checks cover synthetic owner and adviser journeys, extraction warnings,
financial review and scenario modelling, report access, report rendering,
mobile layouts and the draft pilot offer. They do not validate provider-backed
generation, a hosted production service, real customer records in the current
runtime, independent first-time-user usability, professional approval, lender
acceptance, approved commercial terms or payment fulfilment. Registration and
checkout remain closed by default.

## Infrastructure and delivery plan

| Area | Narrow first-pilot route | Current boundary |
|---|---|---|
| Offer | Draft-only /pilot page and fictional sample; an optional email enquiry link appears only when a public contact address is configured | No live checkout, application form, credentials claim or delivery guarantee |
| Intake | Existing approved secure business channel; operator uploads locally | William must select/approve the channel and confirm client authority |
| Application | Next + FastAPI on loopback; separate data/pilot store | Local operation only; no internet exposure or public production deployment verified |
| Files and database | SQLite plus local PDFs/exports, with passphrase-encrypted and authenticated backup archives | Device encryption, approved off-device destination, provider/volume encryption and retention decisions require owner confirmation |
| Report engine | Evidence mode with deterministic schedules and supported website context | Live provider output and independently verified market inputs are separate; not established by this pilot test |
| Review | Persistent gate, operator-only previews, content-bound release and audit history | An appointed human must review actual client work; tests cannot supply professional approval |
| Payment | Existing invoice/bank or authorised hosted-link process, manually reconciled | No live payment product, charge, webhook, subscription or processor account created |
| Delivery | Released PDF plus reviewed practical summary via approved secure channel | No automatic pilot emails; actual recipient and delivery must be checked and recorded |
| Domain | Optional for two privately introduced engagements | No domain purchase or DNS change required or performed |
| Public hosting later | Persistent Python service and storage, HTTPS, protected access, backup/restore, monitoring and delivery checks | A static/Next offer preview alone does not host the Python application or persist its files |

No new paid infrastructure purchase is needed merely to operate two reports locally.
Do not put the SQLite/file backend on ephemeral frontend hosting or expose the local
server through a public tunnel. If later opening customer access, agree the supported
hosting/storage design, strengthen abuse controls and account onboarding, establish
backup/restore and email delivery, then verify the complete hosted flow separately.
No existing live deployment or payment state has been asserted as inspected.

The marketing site can show an optional `mailto` link when
`NEXT_PUBLIC_PILOT_ENQUIRY_EMAIL` is set at build time. The address is public on the
page; the link opens the visitor's own email app and sends nothing from AccountIQ.
Do not configure it until the address and enquiry wording are approved. The page
asks visitors not to email financial statements or account credentials; agree a
secure intake channel separately before receiving client records.

## Baseline pilot verification — 13 September 2026

Current local technical verification passed on 13 September 2026:

- Backend: 623 passed, 1 skipped. Release regressions include stale content,
  research, intake, company name, report type/date, concurrent changes, permissions,
  payment records and the delivery audit trail.
- Frontend: lint, typecheck and build passed. Dev and standalone production
  Playwright each passed 19 tests using isolated local databases.
- Fictional pilot: actual PDF ingestion, six reconciliation choices, report/PDF
  generation, blocked unpaid/unreviewed download, watermarked preview, recorded
  test waiver, version-bound release and manual delivery record passed.
- Backup: all five manifest files verified after process exit; a copied database
  passed SQLite integrity and retained reports, documents and review history.
  A full application restore to the original production path was not exercised.
- Operator production browser: closed registration, login, hold, blocked download,
  test waiver, review/release, PDF download and manual delivery record passed with
  no page errors, using only the fictional sample.
- Original-account acceptance: four reports plus both customer browser journeys
  passed using real ingestion and live company website retrieval. Those artifacts
  stay private and are separate from the public fictional sample.

Pilot evidence: `output/verification/20260913-pilot-current-proof/`.
Real-account evidence: `output/verification/20260913-accounts-goal/` and
`output/verification/20260913-accounts-browser/`. Commands, artifacts and boundaries
are recorded in IMPLEMENTATION-LOG.md. The shareable sample is linked in README.md.
A generated PDF and green regression suite do not replace review of real client
evidence or prove commercial/production readiness.

## Current local code verification — 7 November 2026

The current backend suite passed (**846 passed, 1 skipped**). Frontend ESLint
and typecheck passed; the standalone production build and browser suite passed
(**43 Playwright cases**) using a disposable SQLite database and file directory
under `/private/tmp`. Browser coverage includes owner and adviser workspaces,
multi-business switching, saved-statement reuse, valuation/credit intake,
financial-review warnings, mobile layouts, report access wording, and the
operator review/release path. A fresh no-provider real-account run also
generated and delivered valuation and credit PDFs from three signed annual
statements and verified reuse of 18 confirmed classifications.

These are local product checks only. The run did not use provider-backed report
generation, retrieve website facts in this restricted environment, or test live
payment, hosted production infrastructure, backup restoration to the intended
production path, an independent first-time-user study, professional review or
lender acceptance. Registration and checkout remain closed by default.

## Public enquiry route and latest local checks — 8 November 2026

The homepage and draft `/pilot` page now offer an optional email enquiry link for
the private valuation pilot. Configure `NEXT_PUBLIC_PILOT_ENQUIRY_EMAIL` at build
time only after approving the public address. The value is visible on the public
site. The link opens the visitor's mail app and sends no message automatically;
visitors are told not to email financial statements or credentials. Secure intake
must be agreed separately. The example value remains blank, and no real public
address was added in this change.

The latest backend suite passed (**881 passed, 1 skipped**). Frontend lint,
typecheck and production build passed. The standalone production browser suite
passed **47 cases** after the statement-period work; focused marketing browser
checks passed **6 cases** in production with a test-only `.invalid` address, and
responsive production checks passed **2 cases** including small-phone widths.
Separate invalid-address and blank-address checks passed (**1 each**), and the
blank production build contains no test address. These are local checks. No
email, client records or real contact address were used in the enquiry test.
They do not establish provider-backed report quality, independent usability,
professional approval, lender acceptance, live payment or hosted production
readiness.

The latest financial-statement regression reads a generated multi-statement
text PDF with the real PDF extraction path and an image-only cash-flow PDF with
Tesseract. It verifies persisted source periods, cash-flow reconciliation,
balance-sheet / cash-flow model values and the compiled credit history table.
The inputs are synthetic; complete real-business cash-flow extraction remains
unverified.

## Actions requiring William, in order

1. Approve the contracting entity/reviewer authority and the scoped offer, including
   price/GST, engagement/reliance wording, payment/cancellation terms and timing.
2. Establish the authorised local operator login and approve the existing secure
   intake/delivery channel, device access, retention and encrypted backup location.
3. Select suitable contacts and conduct or explicitly authorise outreach. Agree an
   engagement and issue the approved invoice; confirm actual funds independently.
4. Professionally review each client's mappings, adjustments, assumptions, full PDF
   and practical summary; explicitly release, deliver and conduct the conversation.

Everything above requiring identity, funds, professional judgment or third-party
contact remains a human/account-owner step. None has been silently completed.

## Proposed seven-day experiment

- Day 1: approve the offer and operational terms, inspect the fictional sample,
  create the private operator account and verify the chosen backup channel.
- Day 2: William approaches a small number of appropriate existing contacts.
- Day 3: qualify and agree up to two engagements; obtain records and payment under
  the approved terms. Decline/re-scope unsuitable or incomplete cases.
- Days 4–5: reconcile inputs, generate, professionally review and manually deliver.
- Day 6: hold the review conversations and record usefulness, issues and rework.
- Day 7: compare actual revenue, direct costs and human time; decide whether to
  repeat, change scope/price or stop. Two paid pilots are a target, not a promise.

| Private engagement measure | Pilot 1 | Pilot 2 |
|---|---|---|
| Qualified / agreed / paid / delivered | Pending | Pending |
| Actual invoice total, GST treatment and net revenue | Pending | Pending |
| Intake / correction / review / delivery / rework time | Pending | Pending |
| Direct provider/payment/other costs | Pending | Pending |
| Useful decision clarified and client feedback | Pending | Pending |
| Follow-up or scope change | Pending | Pending |

Calculate contribution after confirmed tax treatment and direct costs, then divide
by actual human hours. Decide an acceptable return and review burden after observing
real work; no demand, time-saving or margin claim is verified yet.

## Pilot statement data-flow gate — 27 November 2026

A configuration review found that pilot report generation was pinned to evidence
mode, while statement extraction could still call OpenAI whenever a key was
available in the project environment. The pilot launcher now clears inherited
OpenAI credentials by default, and the extraction code independently requires the
operator-only `ACCOUNTIQ_PILOT_OPENAI_EXTRACTION_ENABLED=true` opt-in before any
statement text can be sent to OpenAI. The admin Settings page reports whether
statement text is processed locally or sent to the provider. The runbook records
the data flow and client-disclosure requirement; with explicit opt-in, up to
60,000 characters of extracted statement text may be sent.

A synthetic PDF ingestion regression ran with a fake OpenAI key configured and
the provider function replaced by a failure sentinel. Extraction completed
locally and the existing reconciliation and financial-model assertions passed.
The settings endpoint also reports local processing by default in pilot mode,
reports provider use after explicit opt-in, and preserves the normal non-pilot
provider path. No client files or live provider calls were used.

`venv/bin/python -m pytest tests -q` passed (**1,029 passed, 1 skipped**; one
existing Starlette/httpx deprecation warning). Frontend lint, typecheck and
production build passed; the pilot launcher passed `bash -n`. No deployment,
commit or push was made. This closes the local pilot extraction data-flow gap;
hosted storage, retention, backup and the remaining commercial/operational gates
are still unresolved. A Playwright assertion was added for the Settings
disclosure, but the focused browser run could not start its synthetic backend:
the sandbox denied loopback binds on ports 8765 and 8766. The API-level settings
and ingestion regressions passed.

## Financial scenario roll-forward audit — 27 November 2026

The deterministic three-year scenario already had example-based checks for
cash, debt, working-capital and selected balance-sheet roll-forwards. To test
the accounting identity across more than one hand-picked case, the scenario
suite now runs 40 reproducible combinations of revenue growth, margin,
depreciation, cash tax, capital expenditure, working capital, interest,
principal repayment and owner distributions. Every available year must
reconcile total assets to liabilities plus equity within one cent. A separate
local probe of 500 seeded synthetic combinations also kept all three projected
years balanced. The test uses no customer data and makes no report conclusions.

`venv/bin/python -m pytest tests/test_financial_scenario.py tests/test_financial_metrics.py -q`
passed (**49 passed**); the full backend suite passed (**1,030 passed, 1 skipped**).
The model remains an illustrative owner-planning scenario; it is not a complete
forecast, lender covenant test, or professional opinion. Real-account value
accuracy and independent user comprehension still require separate review.

## Fresh synthetic accounts-to-report replay — 27 November 2026

The isolated pilot verifier created two new fictional annual PDFs and exercised
real upload, extraction, reconciliation, report generation, review/release and
download routes. Its source-key check now requires the exact expected period/key
set: all 78 source rows matched, with no unexpected, omitted or duplicated
period/key rows. Source amounts, balance-sheet identities, cash-flow checks,
historical ratios and scenario outputs were checked against the generated
statements.

The 37-page valuation output passed content, HTML and PDF audits; the 22-page
credit paper passed HTML and PDF audits. Unpaid release and regular downloads
were blocked until the synthetic review/release step. SMTP and live providers
were disabled, and the synthetic delivery record sent no external message.
Verifier output now uses an owner-only directory and credential file; both modes
were checked. Targeted verifier/operator tests passed (**12 passed**). Full
details and the protected temporary evidence path are in
`docs/accounts-to-report-acceptance.md`.

This strengthens the synthetic pipeline evidence. It does not establish OCR
accuracy on unseen statement formats, live-provider quality, professional
approval or user suitability. The hosted and owner-approved pilot gates remain.

## Private-pilot enquiry and credit coverage verification — 28 November 2026

The configured local enquiry address was used for two focused Playwright checks.
The homepage and `/pilot` mail links resolve to the expected draft subject, the
visitor warning remains visible, and the instructions stay below the call to
action at phone and desktop widths. No message was sent. The address remains in
the ignored local `web/.env.local` test configuration; do not treat this local
test as approval to publish it. The production build was run with
`NEXT_PUBLIC_PILOT_ENQUIRY_EMAIL` blank, and a scan of its server and standalone
artifacts found no copy of the test address. The local development cache from
the browser test does contain it.

Frontend production build, ESLint and TypeScript checks passed. The credit prompt
and report validation no longer present proposed-facility EBITDA divided by the
current facility schedule as historical DSCR; the output labels it as a
proposed-facility EBITDA debt-service proxy and marks historical DSCR unavailable
without supported historical cash available and historical principal and
interest. The full backend suite passed (**1,064 passed, 1 skipped**) after this
change, and the fresh synthetic statement-to-report replay passed with 78 source
rows, reconciled statements, balanced scenario output, and valuation/credit
artifact audits. These checks use synthetic statements and do not replace
owner/adviser usability sessions or independent professional review.

## Preserve confirmed scale through remapping; separate combined trade captions — 15 November 2026

An isolated private-pilot run confirmed that an owner could confirm statement
scale, then lose that confirmation when applying a source-line classification.
Reclassification reruns extraction; the rule-based path had not copied the
owner-confirmed scale back into the refreshed extraction, and selected-report
queries read only the row-level scale. The confirmed scale is now preserved
through remapping, and reconciliation/report queries fall back to the document's
confirmed or source-identified scale when older rows lack it. A regression
confirms, remaps, and reconciles the same statement, including compatibility
with older rows where the row-level unit is absent.

The same statement-mapping review found combined “trade and other receivables”
and “trade and other payables” captions were being collapsed into pure trade
AR/AP. They now have separate canonical categories and review choices. Reports
show the exact combined caption and source period; those amounts do not feed
pure AR/AP, borrowing-base, operating-working-capital or NTOA measures until a
breakdown is confirmed. Reconciliation still includes the combined rows when
checking reported current-asset and current-liability totals.

`venv/bin/python -m pytest tests -q` passed (**974 passed, 1 skipped**). The
synthetic private-pilot verifier passed with six source overlaps resolved,
regular download blocked before release, unpaid release blocked, and watermark
checks passed. It sent no client messages and used no external payment. The
sample credit HTML and 17-page PDF passed their built-in audits and were checked
for both combined-caption rows and absence of the old “ICR” label. The full
development and standalone production browser suites were rerun after the
backend-only change and each passed (**61 passed, 1 skipped**); lint and
typecheck passed. No commit, push or deployment was made.

## Block report drafting on a gross-profit arithmetic mismatch — 29 November 2026

A degraded synthetic scan reproduced a severe OCR error: revenue was read as
NZ$440 while cost of sales and reported gross profit were NZ$720,000. AccountIQ
now compares same-period, same-currency revenue, absolute cost of sales and
reported gross profit with a 0.5% revenue tolerance. A material difference
blocks valuation and credit report generation before queueing and again in the
report worker; the UI links the original source lines and asks for a clearer or
corrected statement. Partial line sets disclose when the check could not be
made. No amount is corrected or inferred.

Verification: full backend suite **1,108 passed, 1 skipped**; frontend
typecheck and lint passed; focused OCR-review and private-pilot enquiry browser
checks **2 passed**. The local enquiry link matched the supplied test address;
it was inspected but no email was sent. See
[`VERIFICATION-RESULTS-2026-11-29-pnl-arithmetic-guard-r1.json`](VERIFICATION-RESULTS-2026-11-29-pnl-arithmetic-guard-r1.json).

The arithmetic check does not establish that all extracted lines are accurate,
and a wrong figure that still balances may pass it. Real-statement owner and
adviser acceptance, approved service terms, professional review and hosted
storage controls remain open; no production build or deployment was performed
for this change.

## Current worktree statement-to-report and regression verification — 30 November 2026

A fresh synthetic upload-to-report replay exercised the current extraction,
source review, reconciliation, historical model, base/downside scenario,
valuation and bank-credit routes. The two text PDFs and image-only cash-flow
page matched all **84 expected period/key rows**; six overlaps were resolved;
the three scanned FX effects reconciled; and the intermediate cash-generated
subtotal remained excluded from reported operating cash flow. The app generated
a 41-page valuation and 26-page credit PDF; content/HTML/PDF audits passed.
Both server-recomputed scenario appendices matched the submitted inputs, and
base/downside selected balance sheets tied. The reports used market snapshot
`nz-market-intelligence-2026-q4-2026-11-29-r3`. The verifier blocked unreleased
downloads and unpaid release and confirmed the synthetic watermark. It used no
live provider, payment or external message. The run directory is owner-only
under `/private/tmp/accountiq-pilot-verification-20261130-financial-r1/`.

The complete backend suite passed (**1,153 passed, 1 skipped**), and frontend
TypeScript typechecking and the Next.js 16.2.9 production build passed. The
build used private-pilot mode with the public enquiry contact blank; its
artifact audit found no unapproved contact address. The full and
source-directory ESLint runs did not finish: each remained active without
diagnostics and was stopped, so lint is not counted as passed. A focused
development-mode enquiry Playwright run did not reach the Next dev server
within the 60-second startup limit. The standalone production pilot browser
journey then passed (**1 passed**) with a test-only `.invalid` address: customer
registration remained closed and the sign-in → proposal → enquiry route and
warning rendered correctly. The real local contact remained blank in the
production build; no email was sent.

The first full production browser run exposed a stale E2E assertion that
expected OpenAI processing whenever pilot mode was off. The E2E backend uses a
placeholder key and always disables provider extraction for fixture statements;
the settings UI correctly showed local extraction. The assertion now checks
that E2E behavior. A fresh standalone production build and full browser rerun
passed (**90 passed, 5 configuration-gated skips**) across report intake,
statement review, scenario modeling, admin, accessibility, mobile layout,
pilot disclosures and the production contact audit. Full details are in
[`VERIFICATION-RESULTS-2026-11-30-current-worktree-r1.json`](VERIFICATION-RESULTS-2026-11-30-current-worktree-r1.json).

This verifies deterministic, fictional test cases only. OCR on unseen source
formats, independent owner/adviser usability, professional review, approved
service terms, secure hosted storage and live production operation remain open.

## Recheck valuation bridge signs in a complete generated report — 30 November 2026

After correcting the net-debt/net-cash presentation, a fresh synthetic
upload-to-report replay matched all **84 expected source-period rows**, resolved
six source overlaps, and reconciled scanned cash-flow exchange effects for
FY2024–FY2026. The 41-page valuation and 26-page credit paper passed their
content, HTML and PDF audits using market snapshot
`nz-market-intelligence-2026-q4-2026-11-29-r3`.

The same midpoint bridge amounts appeared in the executive summary, balance
sheet section and DCF table: NZ$879,589 enterprise value less NZ$60,000 net
debt gives NZ$819,589 equity value before the NZ$79,657 marketability
adjustment, and NZ$739,932 after it. Visual inspection of generated PDF pages
19 and 29 confirmed the graphical bridge operator and DCF table signs. Base
and downside model appendices were server-recomputed, selected balance sheets
tied, and unreleased downloads/unpaid report release remained blocked. Evidence:
[valuation bridge replay r1](VERIFICATION-RESULTS-2026-11-30-valuation-bridge-replay-r1.json).

The backend suite passed (**1,164 passed, 1 skipped**); frontend lint,
typecheck and production build passed. Across default and isolated gated
standalone production runs, all **96 unique browser cases** passed. The local
development-server browser startup still times out. This replay uses synthetic
accounts only; owner/adviser acceptance, service terms and reviewer authority,
privacy and retention decisions, secure hosted intake/storage, backup and
production operations remain open. No email, payment, customer intake,
commit, push or deployment occurred.

## Make private-pilot enquiry copy match contact availability — 30 November 2026

A blank-contact production build omitted the enquiry link but still told
visitors to ask about the pilot. The homepage closing text now says enquiry
details are not available on the site when no contact is configured; the
invitation remains when a contact is configured. The focused production
browser test passed in both states (one pass each), both build/contact audits
passed, and frontend lint passed. A localhost-only preview with the supplied
test address rendered the homepage and proposal links with the instruction not
to email statements or credentials. No email was sent. Evidence:
[pilot contact copy r1](VERIFICATION-RESULTS-2026-11-30-pilot-contact-copy-r1.json).

The contact link is an email draft and does not provide secure intake. Public
service terms, reviewer authority, privacy/retention decisions, hosting,
backups and production operations remain open.

## Re-run the complete public marketing and responsive journeys — 30 November 2026

The standalone production marketing and responsive browser run passed **19 of
21 cases**, with two configuration-gated skips and no failures. All five
responsive checks passed in both Chromium and the mobile project (**10
passes**). Coverage included the blank-contact message, scope/pricing
disclosures, sample report links, keyboard/pointer report previews, FAQs,
navigation and the operator-run statement-handling explanation. The production
build, TypeScript check and no-contact artifact audit passed; frontend lint
passed.

The first run caught a stale assertion that expected the previous enquiry
sentence even when the contact gate removed the link. The test now checks the
configured and unconfigured states, and the rerun passed. A separate configured
contact production test passed with a reserved `.invalid` address; the
loopback-only preview was also rechecked with the supplied test address. No
email or payment occurred. Evidence:
[marketing responsive r1](VERIFICATION-RESULTS-2026-11-30-marketing-responsive-r1.json).

Two skips are limited to the configured-contact layout and private-pilot
sign-in configuration; the former passed in the separate configured-contact
run. Independent owner/adviser sessions, commercial/privacy decisions and
hosted service readiness remain open.

## Clarify the no-contact first-screen action — 30 November 2026

The no-contact build previously labelled its hero action “Find your report,”
although registration and report requests are closed. It now says “Explore
report options” and links to the report descriptions. When contact is
configured, the hero remains an enquiry action. The production marketing and
responsive suite passed (**19 passed, 2 configuration skips; 10 responsive
passes**), and the configured-contact browser case passed separately (**1
passed**). Build, TypeScript, contact audit and lint passed. Evidence:
[marketing CTA r1](VERIFICATION-RESULTS-2026-11-30-marketing-cta-r1.json).

The local preview still uses the supplied email only at runtime on loopback;
no message was sent. Registration, uploads and checkout remain closed.

## Targeted account, source-review and scenario checks — 14 December 2026

The full backend suite passed (**1,286 passed, 1 skipped, 1 deprecation
warning**). Frontend lint and typecheck passed. In standalone production
browser runs, registration → workspace → logout → sign-in passed; the bundled
fictional conflicting-P&L PDF was uploaded, its contradictory captions stayed
withheld, and continuation became available only after the owner classified
the alternate line. Separate scenario cases passed for editable three-year
cash flow and selected balance-sheet outputs, including the explicit opening
residual, and for EBITDA derived from a complete same-file PBT bridge.

A temporary loopback-only build with the user-supplied address passed the
configured `mailto:` link and mobile/desktop instruction checks. The mail app
was not opened and no message was sent. The final local standalone build was
rebuilt with contact approval off; its build artifact audit and the production
check that omits the enquiry link on `/` and `/pilot` both passed. Development
auth also passed on a clean rerun. Evidence:
[`user-flow verification r1`](VERIFICATION-RESULTS-2026-12-14-user-flow-r1.json).

The model UI tests used synthetic mocked statement rows; the source-reader
case used the bundled fictional PDF. These tests do not establish accuracy on
unseen SME records. Four independent owner/adviser sessions, reviewer and
commercial approvals, privacy/retention terms, secure intake and delivery,
hosted operations, backup/recovery, and independent professional acceptance
remain open. The service stays a closed private-pilot preparation; no customer
records were accepted and no production deployment was made.

## Intake checks and scanner integration — 18 December 2026

Both upload routes now validate file signatures and bound Office archive
structure before storage. Production intake requires explicit operator
approval and a clean response from a configured local ClamD socket. Scanner
failures, detections and capacity exhaustion fail closed. The local fictional
preview remains available without a scanner.

The full backend suite passed **1,571 with 2 skipped**, and the standalone
production browser suite passed **145 with 11 configuration-gated skips**.
Four real local PDF/OCR browser cases passed separately. The scanner protocol
was tested against a simulated Unix-socket peer. A real ClamD service,
signature updates and hosted operational controls remain unverified.
See [intake security](INTAKE-SECURITY.md) and
[verification evidence](VERIFICATION-RESULTS-2026-12-18-intake-security-r1.json).

## Statement arithmetic gates — 18 December 2026

Failed balance-sheet identities and cash-flow activity totals now pause
valuation and credit report preparation at review, submission and generation.
Missing-line and cash-perimeter cautions remain visible for review. The full
backend passed **1,577 with 2 skipped**. The standalone production browser
suite passed **146 with 11 configuration-gated skips**. Typecheck, lint,
build and contact audit passed. See
[verification evidence](VERIFICATION-RESULTS-2026-12-18-statement-arithmetic-gate-r1.json).

## Scenario source links — 18 December 2026

Prefilled scenario fields now show their initial values and links to the
contributing statement lines. Edits are marked when they differ from the
prefill. The full production browser suite passed **146 with 11 gated skips**.
Typecheck, lint, build and contact audit passed. See
[verification evidence](VERIFICATION-RESULTS-2026-12-18-scenario-field-sources-r1.json).

## Valuation working-capital completeness — 18 December 2026

Partial operating lines no longer establish a forecast working-capital ratio.
The valuation review opens the assumption section when a ratio cannot be
established and explains the disclosed zero-ratio fallback and adviser option.
The full backend passed **1,587 with 2 skipped**. The production browser suite
passed **146 with 11 gated skips**. Typecheck, lint and build/contact audit
passed. See
[verification evidence](VERIFICATION-RESULTS-2026-12-18-working-capital-completeness-r1.json).

## DCF numeric validation — 18 December 2026

DCF inputs now require finite numbers, a positive integer forecast horizon,
valid rate domains and nonnegative revenue, capex and depreciation. Working-
capital forecasts require revenue. Non-finite calculated results are withheld.
Focused tests passed **267** and the full backend passed **1,649 with 2 skipped**.
A fictional upload replay passed valuation and credit HTML/PDF audits, including
the working-capital forecast and sensitivity checks. Independent acceptance
and unseen-SME validation remain open. See
[verification evidence](VERIFICATION-RESULTS-2026-12-18-dcf-validation-r1.json).

## Scenario appendix editing — 18 December 2026

Editing or recalculating an attached scenario now explains that the previous
appendix was removed and how to attach the new result. The focused development
and production browser journeys passed, along with typecheck, lint and the
isolated production build/contact audit. See
[verification evidence](VERIFICATION-RESULTS-2026-12-18-appendix-edit-warning-r1.json).

## Backup upload integrity — 18 December 2026

Backup, read-back verification and restore compare statement bytes against
recorded upload hashes when available. A mismatch blocks publication or restore.
The focused recovery tests passed **40**, and the full backend passed **1,652
with 2 skipped**. Legacy uploads without a recorded digest cannot be checked
against their original bytes. Off-device and hosted recovery remain unverified.
See [verification evidence](VERIFICATION-RESULTS-2026-12-18-backup-upload-integrity-r1.json).

## PaySauce public statement replay — 18 December 2026

The FY2025 annual report exposed plural thousands notation, a signing date
misread as a comparative column, and narrative prose misread as a legal name.
The parser now handles those cases and recognises the reported tax benefit.
An isolated upload generated a 25-page credit draft and tied 18 selected values
across the two years. Cash-perimeter differences remain flagged. The full backend
passed **1,654 with 2 skipped**. This listed-company case uses hypothetical
facility assumptions and does not establish unseen-SME accuracy. See
[verification evidence](VERIFICATION-RESULTS-2026-12-18-paysauce-public-replay-r1.json).

## Customer-funds separation — 18 December 2026

The PaySauce FY2025 replay now ties 27 selected values, including corporate
cash, customer deposits by maturity and amounts due to customers and IRD.
Separately identified customer funds trigger review before operating working
capital or NTOA is used. The scenario screen leaves working-capital prefill
blank and explains the review. The cash-flow perimeter warning remains visible.

The full backend passed **1,655 with 2 skipped**. Focused development and
production browser checks, typecheck, lint and the isolated production build
and contact audit passed. Independent owner/adviser acceptance and unseen-SME
accuracy remain unverified. See
[verification evidence](VERIFICATION-RESULTS-2026-12-18-customer-funds-r1.json).

## Customer-funds scenario context — 18 December 2026

The scenario carries identified customer-funds context into the result
limitations, report appendix and Excel forecast. It explains that customer-funds
movements are not forecast and asks for confirmation of segregated balances.
Older saved results without this context require a fresh calculation when
customer funds are identified.

Focused backend tests passed **116** and the full suite passed **1,660 with 2
skipped**. Focused development and production browser checks, typecheck, lint,
and the isolated build/contact audit passed. See
[verification evidence](VERIFICATION-RESULTS-2026-12-18-customer-funds-scenario-context-r1.json).

## Self-guided review collection — 18 December 2026

The local usability page imports self-guided review downloads, checks task
coverage and anonymous role codes, prevents duplicate participant/area entries,
and exports separate clarity summaries with role breakdowns. Facilitator
observations remain separate. No independent participant sessions were conducted.

The final isolated production browser checks passed **3**, along with
typecheck, lint, build and contact audit. See
[verification evidence](VERIFICATION-RESULTS-2026-12-18-self-guided-collection-r1.json).

## Searchable report history — 18 December 2026

My reports now pages through the account's history, with business or report
number search and report-type filters. Review and payment states remain visible.
Search supports Unicode case folding and equivalent macron spellings. Failed
refreshes retain the previous results and offer a retry.

The full backend passed **1,661 with 2 skipped**. Focused development and
production browser checks passed **2 each**, along with typecheck, lint and the
isolated build/contact audit. Backend tests cover pagination and account
isolation. See [verification evidence](VERIFICATION-RESULTS-2026-12-18-report-history-r1.json).

## Align forecast working capital — 18 December 2026

The selected balance sheet is withheld when forecast gross operating assets
less liabilities differs from the net working capital used in cash flow beyond
arithmetic precision. The scenario screen explains how to align the inputs.
The full backend passed **1,663 with 2 skipped** and the production browser
suite passed **150 with 11 skipped**. Focused development and production checks,
typecheck, lint and the build/contact audit passed. See
[verification evidence](VERIFICATION-RESULTS-2026-12-18-gross-net-working-capital-r1.json).

## Review negative and conflicting cash — 18 December 2026

Negative reported bank balances retain their sign. Cash ratios and net debt
are withheld pending review, and valuation requires confirmed cash and debt
including any overdraft once. Scenario cash and debt prefills are withheld
when cash is negative or conflicting. Exact amounts can be entered in the
valuation bridge fields.

The full backend passed **1,667 with 2 skipped**, with two additional parser
cases tested separately. The final production browser suite passed **151 with
11 skipped** after updating the conflict-review test. Typecheck, lint, build
and contact audit passed. See
[verification evidence](VERIFICATION-RESULTS-2026-12-18-overdraft-review-r1.json).

## Compare valuation reports — 18 December 2026

My reports supports selecting two available valuation reports for the same
business. The comparison shows stored scenario values, requested valuation
dates, purposes and demonstration status. It does not convert currencies or
calculate changes. Incomplete or incompatible summaries are withheld. Account
ownership and pilot release are checked on each request.

The full backend passed **1,754 with 3 skipped**. Focused API and browser
checks, typecheck, lint and the isolated build/contact audit passed. Browser
comparison responses were mocked; API tests used model-generated tables.
Independent owner/adviser acceptance remains unverified. See
[verification evidence](VERIFICATION-RESULTS-2026-12-18-report-comparison-r1.json).

## Mixed statement selection — 18 December 2026

The upload form retains valid files from a mixed selection and names each file
excluded by browser validation. Server content validation and scanning still
apply to the submitted batch. Three focused browser cases passed in development
and production, along with typecheck, lint and the isolated build/contact audit.
See [verification evidence](VERIFICATION-RESULTS-2026-12-18-mixed-upload-r1.json).

## Independent model arithmetic — 18 December 2026

Independent calculations checked 100 seeded three-year base/downside
cash-flow and balance-sheet cases, 150 DCF cases and three equity bridges.
The fictional statement-to-report replay also passed source correction,
financing, working-capital and release checks. Temporary replay credentials
were removed. The full backend passed **1,759 with 3 skipped**.
These checks verify arithmetic under the model assumptions. Unseen-SME
accuracy and independent user acceptance remain unverified. See
[verification evidence](VERIFICATION-RESULTS-2026-12-18-independent-model-checks-r1.json).
## Local owner and adviser walkthrough — 21 December 2026

Open the [local walkthrough](http://127.0.0.1:3562/) while the sandbox launcher
is running. Use fictional information and the supplied sample statements only.
The sandbox uses disposable storage and deterministic report generation.
It cannot send email or accept real client records for a live engagement.

To restart from the project root after the launcher stops, use the following
command with the prepared standalone build and available ports.

```bash
ACCOUNTIQ_USABILITY_STANDALONE=true \
ACCOUNTIQ_USABILITY_DIST_DIR=.next-release-current-walkthrough-r1 \
ACCOUNTIQ_USABILITY_FRONTEND_PORT=3562 \
ACCOUNTIQ_USABILITY_BACKEND_PORT=18769 \
scripts/start-usability-sandbox.sh
```

The launcher removes its temporary test data on exit. The walkthrough passed
fictional statement ingestion, forecasting, valuation and credit report checks,
report comparison, mobile checks and unsent enquiry drafts. Independent user
acceptance and hosted release readiness remain unverified. See the
[verification evidence](VERIFICATION-RESULTS-2026-12-21-current-walkthrough-r1.json).

The updated [local walkthrough](http://127.0.0.1:3563/) shows calendar months
in reserve and reverse stress results when the statement dates support them.
Development and standalone browser regressions passed, along with typecheck,
lint and the build contact audit. See
[calendar verification](VERIFICATION-RESULTS-2026-12-21-reserve-calendar-r1.json).
To restart it after stopping, use the command above with
`.next-release-reserve-calendar-r1`, frontend port `3563` and backend port `18781`.
