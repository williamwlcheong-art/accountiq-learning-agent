# Customer journey and real-account acceptance — 2 October 2026

## Define current and quick ratios — 15 December 2026

The statement-review screen now explains that the current ratio is total
current assets divided by total current liabilities, and the quick ratio is
cash plus trade receivables divided by total current liabilities. It identifies
inventory and other current assets as excluded from the quick-ratio numerator,
and distinguishes both point-in-time measures from cash-flow coverage and
lender covenants. No calculation changed.

Typecheck and lint passed. The optimized production build/contact audit and a
targeted production browser regression passed. The test confirmed the formulas
appear while a mixed-currency ratio remains withheld. See the [verification
record](pilot/VERIFICATION-RESULTS-2026-12-15-liquidity-ratio-definitions-r1.json).
Independent owner and adviser comprehension remains untested.

## Explain historical working capital in the statement analysis — 15 December 2026

The financial-analysis table now defines “Net working capital” as total
current assets less total current liabilities and explains that it includes
cash, current debt and grouped current balances. It distinguishes this
historical subtotal from operating working capital used in forecasts, valuation
and NTOA. The calculation did not change.

TypeScript and lint passed. The focused real-scan browser journey passed and
checked the definition, source-linked inputs, scale-confirmation gate and
mobile overflow. The optimized production build/contact audit and browser
suite passed (**105 passed, 7 configuration-gated skips**); a targeted
production check verified the definition beside source-linked inputs. See the
[verification record](pilot/VERIFICATION-RESULTS-2026-12-15-working-capital-basis-r2.json).
The earlier scan-only record remains in r1.
This test uses one fictional statement layout. The four independent owner and
adviser sessions in [the session protocol](pilot/FIRST-TIME-USER-SESSIONS.md)
remain unrun, so comprehension is not established.

## Align homepage copy with scope-only pilot access — 15 December 2026

The public hero previously said to start with existing accounts although no
secure intake channel is approved and the pilot cannot accept financial
records. Search metadata also implied visitors could already turn statements
into reports; the social preview retained the old description. The hero now
describes the valuation and funding story for owners and advisers. The page and
social descriptions share a 159-character summary that says the pilot is by
arrangement and financial records are not accepted.

The targeted homepage and metadata checks passed in development and in an
isolated optimized production build (**2 passed in each**). The hero action and
scope status also stayed visible without scrolling across desktop and mobile
in both modes (**2 cases passed in each**). The optimized build,
contact-artifact audit, typecheck and lint passed. See the [verification
record](pilot/VERIFICATION-RESULTS-2026-12-15-marketing-scope-copy-r1.json).
This does not replace the four independent first-time owner/adviser sessions;
they remain unrun.

## Put the fictional statement file in the local walkthrough — 15 December 2026

The loopback-only usability homepage now provides a clear download for the
fictional statement PDF that testers need for extraction and financial
analysis. The route is hidden and returns 404 outside the dedicated local
sandbox configuration. The ordinary-mode browser check passed (**1 test**);
the sandbox banner, mobile layout, unsent enquiry draft and exact fixture
download passed (**2 tests**). A further browser replay downloaded the same
file from the homepage, uploaded it, confirmed reporting scale and verified
source-linked income, working-capital, liquidity and operating cash-flow
analysis (**1 test**). Lint and typecheck passed. The local test email was used
only to inspect the `mailto:` draft; no mail app opened and no message was
sent. An optimized build and one built-server browser check also confirmed the
sample link remains hidden and the route returns 404 in ordinary runtime.
The sandbox banner explicitly guides testers to download the fictional PDF,
create a disposable account, then upload it; this sequence and its local links
passed at 320px and 390px.
The dedicated sandbox banner and owner pages passed the existing axe audit
across 14 desktop/phone page combinations (**1 test**).
The full development and standalone production browser suites each passed
**105 tests with 7 gated skips and no failures** (112 discovered). Evidence:
[`full browser regression r1`](pilot/VERIFICATION-RESULTS-2026-12-15-full-browser-regression-r1.json)
and [`local sample download r1`](pilot/VERIFICATION-RESULTS-2026-12-15-sandbox-sample-download-r1.json).

This does not establish statement-reading accuracy on unseen businesses or
independent owner/adviser acceptance.

## Current full browser and backend verification — 14 December 2026

The full development and standalone production browser suites each passed
**104 tests, with 7 configuration-gated skips and no failures** (111
discovered). Coverage included accessibility on desktop and mobile, marketing,
owner/adviser workspaces, statement review, balance-sheet and cash-flow
modeling, valuation and credit report flows, and retry behavior. Frontend lint
and typecheck passed; the optimized build and contact-artifact audit passed.
The focused market/sector suite passed **25 tests** and the full backend suite
passed **1,297 tests with 1 skipped**.

Three real-ingestion browser cases passed separately against the same
standalone production build: conflicting P&L captions, a degraded image-only
scan, and a valid financial-statement scan. The valid scan released
source-linked financial analysis only after the owner confirmed the statement
scale. The fictional image-only degraded-scan journey displayed mismatched
figures and its reconciliation warning, kept continuation disabled, and
withheld report choices. Evidence:
[`current user-friendly state r3`](pilot/VERIFICATION-RESULTS-2026-12-14-status-recovery-r3.json).

This verifies fictional test records and one scanned layout. It does not prove
accuracy on unseen SME statements, other scan formats, independent owner or
adviser comprehension, or market readiness.

## Current user-friendly checks and fictional sample — 9 December 2026

The latest development and standalone production browser suites each passed
**101 tests, with 5 configuration-gated skips** (106 discovered per suite).
They exercised the owner/adviser workspaces,
desktop/mobile navigation, accessibility, document source review, period and
currency conflicts, editable cash-flow and balance-sheet scenarios, valuation
and credit intake, report status/release controls and recovery states. The
focused closed-pilot marketing run passed **11 tests, with 2 gated skips** and
confirmed the local enquiry draft, operator-only proposal path, sample PDF
links and closed intake/checkout. The isolated optimized build and
unapproved-contact artifact audit passed; frontend typecheck and lint passed.
The new derived-EBITDA source-link regression passed in development and
production. Evidence:
[`full development browser r2`](pilot/VERIFICATION-RESULTS-2026-12-09-full-development-browser-r2.json),
[`full production browser r2`](pilot/VERIFICATION-RESULTS-2026-12-09-full-production-browser-r2.json)
and [`sample disclosure and current browser checks r1`](pilot/VERIFICATION-RESULTS-2026-12-09-sample-disclosure-r1.json).

The new public valuation sample was generated only after a fictional
source-to-report replay matched **84** expected rows, reconciled six source
conflicts and three scanned FX effects, and passed valuation/credit content,
HTML and PDF audits. It labels the business and management answers fictional,
states that no customer engagement is represented, and shows the NZ$3,000
scenario balance difference within review tolerance. No confidential-client or
unsupported secure-workspace claim appears on the sample cover. Pages 1, 4, 23,
38, 40 and 41 were visually checked. A regenerated sample produced identical
extracted report text; its PDF metadata timestamps and document identifiers
vary by generation, so its byte hash differs. The generator, output and hashes
are recorded in the evidence file.

The local email destination was used only to test the draft link. Public
contact approval remained off; no mail app was opened and no email was sent.
The standalone build also passed the contact-off marketing/sample checks (10
passed, 3 configuration-gated skips). Its operator sign-in proposal case
passed separately with a reserved `.invalid` address, and the E2E test now
skips that case when the deployed configuration deliberately has no approved
public contact.
The pilot still cannot receive financial records. These automated synthetic
checks do not replace independent first-time owner/adviser sessions, validation
on unseen SME statements, professional review or hosted-operation approval.

## Disposable authenticated workflow and local enquiry test — 9 December 2026

The new loopback-only usability sandbox started successfully with temporary
storage and local extraction/OCR. The API health check and login page returned
200. Its browser smoke registered a disposable user, uploaded the bundled
fictional conflicting-P&L PDF, and completed the source conflict-review task
(**1 passed**); the scanned-statement OCR regression passed **3 tests**. Ctrl-C
removed the sandbox database and uploaded files, and the loopback ports closed.

The owner-supplied email was used only as a local `mailto:` test destination.
The homepage and `/pilot` draft-link checks passed (**2 passed**), including
desktop/mobile placement. No mail app opened and no message was sent. Public
contact approval remains off. Evidence:
[`authenticated usability sandbox r1`](pilot/VERIFICATION-RESULTS-2026-12-09-authenticated-usability-sandbox-r1.json).

No independent owner/adviser session has run. The local fictional workflow
does not accept or validate real client records and does not establish
accuracy on unseen statements or hosted readiness.

## Verify all current standalone production browser paths — 9 December 2026

The isolated production build/contact audit passed. The default browser suite
passed **100 tests with 5 gated skips**; all five skipped cases then passed in
their required isolated configurations against the same build. The unapproved
contact-omission test passed with public contact approval off. Together the
runs cover all **105 unique browser cases**, including accessibility, mobile,
owner/adviser workspaces, statement review, modeling, report flows, pilot
sign-in and closed checkout. Evidence:
[`full production browser r1`](pilot/VERIFICATION-RESULTS-2026-12-09-full-production-browser-r1.json).

The test contact used a reserved `.invalid` destination and no email was sent.
Automated runs remain synthetic; first-time owner/adviser acceptance and
accuracy on unseen SME statements remain open.

## Rerun the full development browser suite — 9 December 2026

The current worktree passed **100** development browser tests with **5
configuration-gated skips** and no failures. The suite covered the owner and
adviser workspaces, mobile and desktop layouts, statement-source review,
balance-sheet and cash-flow scenarios, valuation and credit intake, report
viewing and private-pilot operator controls. Frontend typecheck and lint passed;
the isolated production build and contact audit also passed. Evidence:
[`full development browser r1`](pilot/VERIFICATION-RESULTS-2026-12-09-full-development-browser-r1.json).

The skipped paths need separate isolated configurations. These synthetic
browser checks are not first-time owner/adviser sessions or validation against
unseen financial statements.

## Clarify that private-pilot record intake is not available — 9 December 2026

The public site previously implied that the operator could arrange or
coordinate secure financial-record intake, while approved intake, access,
privacy, retention and backup arrangements remain open. The homepage, FAQ,
private-pilot proposal and sample guide now state that the pilot cannot accept
records yet. A visitor can make a scope enquiry only, with a clear instruction
not to email or attach statements, client information or credentials. Later
report steps are conditional on an approved intake channel and engagement.

The focused marketing and pilot browser runs passed (**11 tests, 2
configuration-gated skips**); frontend typecheck and lint passed. No email was
sent and no customer records were used. Evidence:
[`secure-intake copy r1`](pilot/VERIFICATION-RESULTS-2026-12-09-secure-intake-copy-r1.json).

This remains internal usability verification, not first-time owner/adviser
acceptance or approval to receive financial records.

## Current complete browser regression — 9 December 2026

The current development and standalone production suites each passed **100
browser tests**, with **5 configuration-gated skips** and no failures. The
development suite covered the local enquiry draft with the owner-supplied test
address; the standalone production contact audit confirmed that this
unapproved address was absent from production artifacts. Separate current
build gates passed for synthetic conflicting-P&L PDF review, production
operator-only pilot sign-in using a reserved `.invalid` destination, fake-SMTP
password recovery, and the closed-checkout route. No real mail was delivered.
See [`current browser readiness r1`](pilot/VERIFICATION-RESULTS-2026-12-09-current-browser-readiness-r1.json).

These automated and internal checks do not replace the four independent
first-time owner/adviser sessions in
[`FIRST-TIME-USER-SESSIONS.md`](pilot/FIRST-TIME-USER-SESSIONS.md). Those
sessions remain unrun; no participant feedback is represented here.

## Explain source-period and caption conflicts in financial ratios — 8 December 2026

Reviewing the statement-analysis calculation exposed a false liquidity ratio:
figures with different balance-sheet dates could be combined under the same
fiscal-year key, and disagreeing aliases such as `total_current_assets` and
`current_assets` could be accepted silently. The ratio builder now checks
source captions, dates, annual cutoffs and currencies before calculating. It
shows `Review source lines`, `Not comparable` or a currency warning where the
inputs cannot safely be combined. The statement-review screen explains these
statuses, and valuation-report instructions preserve them instead of narrating
an unsupported ratio.

Synthetic regressions cover the reproduced date and caption conflicts, period-
mismatched profit margins, annual revenue growth across different cutoffs,
currency mismatches, statement review and valuation-report compilation. The
targeted browser regression, frontend typecheck/lint, optimized production
build and production contact-artifact audit passed. The standalone production
browser suite passed 100 tests, with 5 expected configuration-gated skips and
no failures. Full results are in
[`financial ratio source-alignment r1`](pilot/VERIFICATION-RESULTS-2026-12-08-financial-ratio-source-alignment-r1.json).

This guards the tested ratio paths only; it does not establish accuracy on
unseen business statements or replace owner/adviser acceptance.

## Explain the scenario coverage proxy — 8 December 2026

The owner model and public fictional walkthrough now say that the coverage
proxy uses the entered interest and principal assumptions and may omit other
facilities, fees, lease payments or lender-specific EBITDA adjustments. They
direct users to check the complete debt schedule and lender definitions before
using it in a funding discussion. The calculation did not change.

The two targeted Chromium browser regressions passed: the editable owner
scenario and the public sample model (**2 passed**). The sample-model case also
checked its narrow-screen table interaction and axe accessibility scan.
Frontend typecheck, lint and an optimized production build passed; the build
contact audit confirmed no unapproved enquiry address was embedded. Evidence:
[`coverage proxy clarity r1`](pilot/VERIFICATION-RESULTS-2026-12-08-coverage-proxy-clarity-r1.json).

This is wording and local-build verification using synthetic inputs. It does
not validate real lender definitions or replace independent owner/adviser
sessions and hosted-operation review.

## Recheck current financial regressions and private-pilot build — 8 December 2026

The current statement-reading, financial-metric, scenario-model and report-
validation regressions passed (**189 tests**). Frontend typecheck and lint
passed. The contact-audit regression passed (**1 test**), and an optimized
production build completed with its artifact audit confirming that no
unapproved enquiry address was embedded. The local test address remains
unapproved for public use and is omitted from this evidence record. See
[`financial and frontend checks r1`](pilot/VERIFICATION-RESULTS-2026-12-08-financial-frontend-checks-r1.json).

These checks use synthetic regressions and a local production build. They do
not replace a fresh browser run, independent first-time owner/adviser sessions,
real-account validation or hosted-operation review.

## Interactive sample-model browser walkthrough — 8 December 2026

The public sample guide was opened in a local browser. With the disposable E2E
backend available, the fictional base and downside schedules loaded and could
be switched. The downside assumptions changed the forecast; all six displayed
selected balance-sheet checks (three years per case) were NZ$0. Opening dates
and the synthetic-data limitation were visible. See
[`sample-model browser r1`](pilot/VERIFICATION-RESULTS-2026-12-08-sample-model-browser-r1.json).

The frontend-only first attempt displayed the unavailable/retry message until
FastAPI was started. This internal browser walkthrough does not replace the
four first-time owner/adviser sessions or establish accuracy on real business
records.

## Current evidence and outstanding first-time sessions — 8 December 2026

On 8 December, Ryman's source-transcribed P&L regression caught and fixed
missing PBT/tax/NPAT mappings, an operating-expense subtotal overwritten by a
broader total, a missed explicit NZD presentation note, and unsafe EBITDA
derivation in periods with a separately reported fair-value movement. The
focused financial suite passed 293 tests and the full backend suite passed
1,243 with 1 skipped. A current 93-page OCR ingestion replay confirmed the
P&L, balance-sheet and cash-flow values, including imputed-interest lines
whose source labels span multiple PDF rows. See [`Ryman parser r3`](pilot/VERIFICATION-RESULTS-2026-12-08-ryman-statement-parser-r3.json)
and [`full backend r5`](pilot/VERIFICATION-RESULTS-2026-12-08-full-backend-r5.json).
The local private-pilot enquiry browser check also passed using the owner's
test address; it only inspected the draft link and sent no email. See
[`local enquiry test r1`](pilot/VERIFICATION-RESULTS-2026-12-08-private-pilot-enquiry-local-r1.json).

The 7 December backend run passed **1,242 tests, with 1 skipped**. Its
focused rerun of scenario, financial-metric, scanned-statement and public
fictional-scenario regressions passed **74 tests**, including the deterministic
500-case scenario-boundary stress test. Evidence:
[`scenario review r1`](pilot/VERIFICATION-RESULTS-2026-12-07-scenario-review-r1.json)
and [`full backend r4`](pilot/VERIFICATION-RESULTS-2026-12-07-full-backend-r4.json).
The earlier focused UX and financial regression passed 166 checks and 11
accessibility/responsive tests, with axe across 14 page/viewport combinations;
see [`current UX regression r1`](pilot/VERIFICATION-RESULTS-2026-12-07-current-ux-financial-regression-r1.json).
Independent first-time owner/adviser sessions remain unrun.

The previous standalone production build has passing evidence for all
**104 unique browser cases**: 99 in the default suite and 5 configuration-gated
cases in isolated runs. This includes statement review, scenario modeling,
operator release controls and small-screen use. See
[`full production browser r4`](pilot/VERIFICATION-RESULTS-2026-12-07-full-production-browser-r4.json).

The production-mode isolated build also passed with public contact approval
off. Its artifact audit and a browser check confirmed the local test address
is absent from the homepage and pilot proposal; the explicit-build-directory
audit regression passed. Evidence:
[`production-mode contact audit`](pilot/VERIFICATION-RESULTS-2026-12-07-contact-audit-production-mode-r1.json).

The approved-contact production route was also checked with a reserved
`.invalid` address. Operator-only sign-in hid registration and led to the pilot
proposal; its prefilled scope enquiry included the instruction not to attach
records or credentials. No email app was opened or message sent. See
[`private-pilot production enquiry`](pilot/VERIFICATION-RESULTS-2026-12-07-private-pilot-enquiry-prod-r1.json).

An earlier full backend regression passed **1,234 tests, with 1 skipped**;
frontend lint and typecheck passed. The default standalone production browser
suite passed **99 tests**, with five gated skips and no failures. All five
gated cases then passed in isolated configurations against the same build, so
all **104 unique browser cases** have passing evidence on that build. Coverage
includes owner/adviser workspaces, statement source review, scenario modeling,
workspace deletion safeguards, report access controls, accessibility and
mobile layouts. Evidence is recorded in [`workspace deletion r1`](pilot/VERIFICATION-RESULTS-2026-12-07-workspace-deletion-r1.json).

The full local development browser suite also passed **99 tests with five
gated skips**. Four applicable gates passed separately in development; the
production-only contact-omission gate is covered by the production run. The
checkout test exposed a shared Next.js output-directory collision when E2E
route behavior was disabled. The E2E output override now isolates that test,
and the regression passed without stopping the existing dev server. See
[`development browser r1`](pilot/VERIFICATION-RESULTS-2026-12-07-development-browser-r1.json).

The optimized standalone build then passed the full production browser suite
(**99 passed, 5 gated skips, 0 failures**). Its no-contact page test passed and
the supplied local test address was absent from production artifacts. See
[`standalone production current r1`](pilot/VERIFICATION-RESULTS-2026-12-07-standalone-production-current-r1.json).
All five configuration-gated routes then passed against that same standalone
build in isolated settings, covering 104 unique production browser cases.

A fresh PDF-to-report rerun matched 84 FY2024–FY2026 source-period rows,
resolved six overlaps, reconciled the scanned FX lines, and passed valuation
and credit HTML/PDF audits. The intentional NZ$3,000 scenario difference was
shown with its tolerance in both reports. Evidence:
[`current-code source-to-report replay r2`](pilot/VERIFICATION-RESULTS-2026-12-07-current-code-source-to-report-r2.json).

In the earlier staged-repayment verification on 7 December, a standalone build passed the default
production browser suite (**98 passed, 5 configuration-gated skips**). The
credit intake browser case opens the generated report and verifies the
interest-only coverage row and amortisation schedule. It passed (**1 test**);
the build/contact audit, frontend lint and typecheck passed. All five gated
cases then passed in isolated configurations on this same build, giving
current-build passing evidence for all **103 unique browser cases**. Evidence:
[`credit repayment report output r2`](pilot/VERIFICATION-RESULTS-2026-12-07-credit-repayment-r2.json) and
[`current-build gated paths r2`](pilot/VERIFICATION-RESULTS-2026-12-07-latest-build-gated-paths-r2.json).

A fresh synthetic replay processed two annual PDFs and a scanned FX schedule
through extraction, source review, reconciliation, scenario modeling, valuation
and credit. All 84 expected rows matched, six source overlaps were resolved,
and both reports passed their content, HTML and PDF audits. The deliberate
NZ$3,000 balance residual and tolerance were shown in each report. Valuation
pages 40–41 and credit pages 25–26 were visually checked; the tables and
caveats were readable with no clipping or overlap. Evidence:
[`current-code source-to-report replay`](pilot/VERIFICATION-RESULTS-2026-12-07-current-code-source-to-report-r1.json).

A separate local-development browser smoke test verified the owner-supplied
address is the destination in the homepage and pilot-page mailto draft and that
the no-sensitive-attachments warning is present. The link was inspected without
opening an email app. No message was sent; public-contact approval remains off,
and the address is not embedded in the production build. The five gated route
results are recorded in [`current-build gated paths r2`](pilot/VERIFICATION-RESULTS-2026-12-07-latest-build-gated-paths-r2.json).

Automated tests and internal document review do not count as owner/adviser
acceptance. The four independent first-time sessions in
[`FIRST-TIME-USER-SESSIONS.md`](pilot/FIRST-TIME-USER-SESSIONS.md) remain
unrun; no participant feedback is represented here. All report examples and
amounts used in this verification were fictional. No real business statements,
outbound message, payment or deployment were used.

## Re-run the standalone production browser suite — 5 December 2026

The current optimized build and contact-artifact audit passed with the local
test contact configured; the address did not appear in production artifacts.
The standalone suite passed **91 of 96** browser cases, with five
configuration-gated skips and no failures. It exercised accessibility,
owner/adviser navigation, source review, statement-to-report flows, cash-flow
and balance-sheet modeling, report controls, and responsive layouts. Evidence:
[`production browser r2`](pilot/VERIFICATION-RESULTS-2026-12-05-production-browser-r2.json).

The development-mode E2E attempt timed out waiting for the frontend server
before tests began. The five gated cases were not repeated in this run; their
separate prior passing evidence remains in
[`production browser r1`](pilot/VERIFICATION-RESULTS-2026-12-05-full-production-browser-r1.json).
Neither result substitutes for the four independent owner/adviser sessions.

## Recheck the local sample journey and editable model — 7 December 2026

In a local browser session, I reviewed the homepage and sample guide. The
homepage distinguishes the by-arrangement valuation pilot from the separate
credit-paper route, says registration/uploads/checkout are closed, labels the
displayed fees as proposed and says no records are needed for a scope enquiry.
The guide labels the reports fictional and explains the valuation, credit
screen and model limits. Loading the sample model produced base-case cash-flow
and balance-sheet tables; switching to downside changed the forecast values
and displayed the downside assumptions. The balance checks remained zero in
both views. Expanding “Model limitations” showed the tax, working-capital,
capex, debt and classification constraints.

This was an internal heuristic check on localhost, not an independent
owner/adviser session. No account was created, no business record was uploaded,
and no email link was opened. The four planned first-time sessions remain
necessary before claiming target users understand the journey.

## Internal live-browser walkthrough — 5 December 2026

On the current local preview, I followed the homepage to the sample guide and
pilot proposal. The homepage states that registration, uploads and checkout
are closed; the offer page labels pricing as proposed and warns against emailing
records or credentials. The sample guide clearly labels the businesses as
fictional and lets a visitor switch between the base case and downside; the
forecast and selected balance-sheet tables changed with the scenario. The
enquiry links used the configured local test contact and prefilled a scope-only
message. No email app was opened and nothing was sent.

This was an internal heuristic walkthrough, not a first-time owner/adviser
session, independent calculation review or validation on unseen accounts. The
four independent sessions remain open; invitation drafts are ready in
[`USER-TEST-INVITATIONS.md`](pilot/USER-TEST-INVITATIONS.md).

## Fresh statement-to-report replay on the current market snapshot — 5 December 2026

A new private synthetic replay exercised statement upload, extraction, source
review, valuation and credit generation, server-recomputed scenario appendices,
report release controls, and HTML/PDF output against the 5 December market
snapshot. All **84 expected source-period rows** matched; six overlapping values
were explicitly resolved. The image-only FX schedule reconciled NZ$1,250,
NZ$1,000 and NZ$4,000 effects for FY2024–FY2026, and the selected balance-sheet
and cash-flow checks passed. Both reports passed artifact audits. The base and
downside year-one balance sheets each balanced to NZ$0. Focused extraction,
statement, valuation, credit, rendering and scenario tests passed (**570 passed**).
Evidence: [`production and financial replay r2`](pilot/VERIFICATION-RESULTS-2026-12-05-production-and-financial-replay-r2.json).

This replay uses fictional statements and is not independent user acceptance
or evidence of accuracy on unseen company records. The four owner/adviser
sessions remain open.

## Cover all current production browser cases — 5 December 2026

The full standalone production run passed **91 of 96** default cases, with five
configuration-gated skips and no failures. The five gated cases then passed in
isolated production runs, bringing current-worktree automation coverage to
**96 of 96 unique cases**. This includes the versioned marketing samples, mobile
table navigation, owner/adviser workspace, financial statement review,
cash-flow and balance-sheet models, report readiness/release controls, the
closed-checkout path and a real local parser-to-review conflict fixture.
Evidence: [`full production browser r1`](pilot/VERIFICATION-RESULTS-2026-12-05-full-production-browser-r1.json).

These are automated synthetic journeys. They do not replace the four
independent first-time sessions in `docs/pilot/FIRST-TIME-USER-SESSIONS.md`,
and do not establish accuracy on unseen records or professional acceptance.

## Retest current samples and interactive model — 5 December 2026

The homepage, private-pilot proposal and guide now link to immutable 5 December
synthetic PDFs: a 41-page valuation (printed basis date 28 November) and a
26-page credit paper (prepared 5 December). The sample guide separates the
FY2026 +NZ$4,000 FX effect from NZ$94,000 financing cash flow and NZ$15,000 net
movement. Its base/downside model was loaded in the local preview; the scenario
tables updated and all six projected balance checks were zero.

The focused production marketing/pilot/responsive suite passed **21 tests with
2 configuration-gated skips**, and the sample artifact tests passed (**3**).
The broader backend suite passed **1,165 tests, 1 skipped**. Evidence:
[`sample parity r1`](pilot/VERIFICATION-RESULTS-2026-12-05-sample-parity-r1.json).

These were synthetic examples and scripted/browser checks. No first-time
business-owner or adviser session has been conducted, and no client records
were used. Independent sessions remain necessary before claiming owner/adviser
acceptance or opening real intake.

## Start a private-pilot enquiry with a safe draft — 30 November 2026

Configured enquiry links on the homepage and pilot proposal now prefill a
short optional template for role, broad business size and a time to discuss
scope. It warns against attaching statements, client information or account
credentials and says secure intake and engagement terms must be agreed first.
The same warning appears in the homepage hero, FAQ, process steps, pilot
proposal and sample guide. With contact absent, the enquiry link remains
hidden.

The standalone-production browser checks passed in both configurations: **2
passed** with contact absent and **3 passed** with a reserved `.invalid`
destination. The sample-guide safety-copy and PDF-link check passed separately
(**1 passed**). All builds and contact-artifact audits, frontend typecheck,
lint and diff check passed. The tests inspected the generated `mailto:` URL
without opening an email app or sending a message. Evidence:
[`pilot enquiry template r1`](pilot/VERIFICATION-RESULTS-2026-11-30-pilot-enquiry-template-r1.json).

This is not an independent owner/adviser usability session. The public pilot
still needs the service, reviewer, privacy, secure-intake and operating gates
listed in the pilot readiness record.

## Cover all current production browser gates — 30 November 2026

The standalone production browser suite passed **91 tests and skipped 5
configuration-gated cases**. Separate isolated production runs passed those
five cases: password recovery with fake SMTP and browser-stubbed endpoints;
pilot contact layout and pilot sign-in; closed checkout; and conflicting P&L
caption ingestion through source review. Current aggregate coverage is **96
of 96 unique browser cases**. The build, TypeScript and pilot-contact artifact
audit passed, as did the frontend lint command. Evidence is recorded in
[`production browser gates r1`](pilot/VERIFICATION-RESULTS-2026-11-30-production-browser-gates-r1.json).

The backend suite passed (**1,164 passed, 1 skipped**). A rendered valuation
PDF was also rechecked after the debt/net-cash presentation correction. All
inputs were synthetic; no email was sent, payment taken, customer record
accepted or deployment made. The default development-server browser startup
still times out locally. Independent owner/adviser sessions and hosted-service,
privacy, reviewer-authority and service-term decisions remain outstanding.

## Verify page links after actual PDF ingestion — 30 November 2026

The repeated-page provenance fix now passes through a generated two-page PDF,
the deterministic extractor, persistence and the authenticated owner review
API. Identical source text on page 1 and page 2 is linked to each correct page.
The full backend suite passed (**1,160 passed, 1 skipped**). Evidence:
[`source-page provenance r2`](pilot/VERIFICATION-RESULTS-2026-11-30-source-page-provenance-r2.json).

## Preserve source-page references on repeated PDF pages — 30 November 2026

The extractor previously used the first matching page-text index. On two
identical synthetic statement pages that returned page 1 for both source
lines, so an owner could be directed to the wrong page. It now retains the
actual page index. Parser and line-items API regressions pass, and the full
backend suite passed (**1,158 passed, 1 skipped**). Evidence:
[`source-page provenance r1`](pilot/VERIFICATION-RESULTS-2026-11-30-source-page-provenance-r1.json).

## Recheck statement-quality regressions and frontend lint — 30 November 2026

Financial extraction, owner source review, credit report readiness and
reconciliation passed **126 focused tests**; scanned statement OCR and column
layout passed **5 tests**. The frontend lint command now targets every one of
the **76** discovered TypeScript/JavaScript source, config and script files,
after the root-wide ESLint scan stalled without output. `npm run lint` and
`npm run typecheck` both passed. Evidence:
[`lint and financial regression r1`](pilot/VERIFICATION-RESULTS-2026-11-30-lint-and-financial-regression-r1.json).

These are automated checks with synthetic inputs. Independent owner/adviser
acceptance and hosted, privacy, retention, professional-review and service-term
decisions remain outstanding.

## Refresh current standalone production acceptance — 30 November 2026

After aligning credit-readiness debt aliases and withholding malformed
extraction amounts, the current standalone production build passed the full
browser suite (**91 passed, 5 configuration-gated skips**). The new owner
warning regression passed and confirms the original statement can be opened.
The pilot enquiry destination, phone/desktop CTA layout, and sign-in-to-proposal
route passed separately (**3 tests**), with the supplied test address scoped to
local processes. The production build passed TypeScript and the private-contact
artifact audit; the full backend suite passed (**1,156 passed, 1 skipped**).
Evidence: [`readiness follow-up revision 1`](pilot/VERIFICATION-RESULTS-2026-11-30-readiness-follow-up-r1.json).

No email, payment or deployment occurred. The five gated cases were not all
rerun in this pass. Independent first-time owner/adviser sessions and the
privacy, professional-review and hosted-service gates remain open.

## Current production verification and pilot contact check — 30 November 2026

The standalone production browser suite on the current worktree passed **90
tests with 5 configuration-gated skips** (**95 collected**). A separate
production browser check passed (**1 test**) for the private-pilot sign-in to
enquiry proposal using the owner's supplied address. It asserted the rendered
`mailto:` destination; it did not open an email app or send a message. The
subsequent 18-route production build used a blank contact and passed its
private-contact artifact audit. Frontend TypeScript passed, and the latest full
backend run passed (**1,153 passed, 1 skipped**). Current evidence:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-30-current-worktree-r1.json`](pilot/VERIFICATION-RESULTS-2026-11-30-current-worktree-r1.json).

ESLint has not been verified on this worktree. Under Node 25, loading the Next
config did not complete within 120 seconds. Under Node 24, `typescript-eslint`
loaded in 76.6 seconds, but the full lint run produced no diagnostics before
being stopped after 180 seconds. The standalone development-server browser
attempt also did not report ready within 60 seconds. These synthetic checks do not
replace the four first-time owner/adviser sessions in
[`docs/pilot/FIRST-TIME-USER-SESSIONS.md`](pilot/FIRST-TIME-USER-SESSIONS.md),
and no customer financial records, outbound email, payment or deployment were
used.

## Pause report preparation on competing P&L captions — 30 November 2026

When two extracted captions that AccountIQ uses as alternatives disagree, the
financial-review screen now lists each file, source caption, amount, period and
page where available. Valuation and credit report preparation stays paused
until the statements are clarified. Backend regressions cover PBT and EBIT
conflicts, EBITDA withholding, financial-review readiness and report blocking;
the focused suite passed (**208 passed**) and the full backend suite passed
(**1,149 passed, 1 skipped**). Frontend lint, typecheck, production build and
contact-artifact audit passed. The default production browser suite passed
**91 cases with 4 configuration-gated skips**; those four routes then passed
in separate configurations, covering all **95 unique cases**. Two focused
development browser regressions also passed for the conflict warning and local
enquiry draft link. A separate production build with the local test address
configured passed its artifact scan and confirmed the address was not embedded.
Evidence:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-30-pnl-alias-bridge-r1.json`](pilot/VERIFICATION-RESULTS-2026-11-30-pnl-alias-bridge-r1.json).

## Re-run the standalone production browser suite — 29 November 2026

The current production build passed **90 browser cases with 4
configuration-gated skips** (**94 collected, no failures**). This includes the
balance-sheet alias-conflict owner warning and covers owner/adviser workspace
separation, statement review, historical analysis and scenarios,
valuation/credit intake, report access, accessibility and responsive layouts.
The production build's pilot-contact artifact audit passed. The four skipped
routes have separate passing configuration-specific evidence. The run used an
isolated temporary project and E2E database; no customer records, external
email, payment or deployment were involved. Evidence:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-29-owner-adviser-production-browser-r3.json`](pilot/VERIFICATION-RESULTS-2026-11-29-owner-adviser-production-browser-r3.json).

This is synthetic browser coverage. Independent first-time owner/adviser
sessions and hosted-pilot, legal/privacy, reviewer-authority, retention,
backup and production-operation decisions remain open.

## Re-run standalone production browser acceptance — 29 November 2026

The current standalone production build passed **88 browser cases with 4
configuration-gated skips** (**92 collected, no failures**). The run covered
the owner workspace, adviser client separation, source review, financial
analysis and scenarios, valuation and credit interviews, report delivery,
operator review, marketing, accessibility and phone layouts. Lint, typecheck,
production build and the pilot-contact artifact audit passed. The 4 skipped
routes—password recovery, enquiry instructions, pilot sign-in and closed
checkout—have separate passing production-configuration evidence, so all 92
unique browser cases have recorded coverage. No message, payment or deployment
occurred. Evidence:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-29-owner-adviser-production-browser-r2.json`](pilot/VERIFICATION-RESULTS-2026-11-29-owner-adviser-production-browser-r2.json).

These automated cases use synthetic information. They do not replace
independent sessions with first-time business owners and advisers or establish
accuracy on unseen real statements. Hosted-pilot, legal/privacy, reviewer
authority, retention, backup and production-operation gates remain open.

## Explain how to reach the remaining forecast columns — 29 November 2026

The wide fictional scenario table already supported horizontal scrolling, but
visual inspection found no instruction that additional columns were available.
The sample guide now tells visitors to scroll or swipe and tells keyboard
users to focus the table and use arrow keys. The guidance is associated with
both scenario tables; the focused standalone-production regression passed,
including the accessibility scan and mobile overflow assertion. Lint,
typecheck, production build and contact-artifact audit passed. Evidence:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-29-sample-table-scroll-r1.json`](pilot/VERIFICATION-RESULTS-2026-11-29-sample-table-scroll-r1.json).

The full owner/adviser browser suite above predates this UI change; the
modified scenario flow passed in its focused production run. Independent
first-time owner/adviser sessions remain open.

## Let visitors explore the fictional scenario model — 29 November 2026

The sample reports guide now has an optional three-year cash-flow and
balance-sheet walkthrough with a fixed base and predefined downside. Visitors
can switch views without logging in or supplying financial data. Forecast
periods, opening assumptions, currency, cash/debt outcomes, selected balance
sheets and model limitations remain visible. The full production browser suite
passed (**88 passed, 4 configuration-gated skips**), including desktop/mobile
keyboard order, no horizontal page overflow and an axe scan after loading the
model. A production regression passed after the final wording clarification.
Evidence:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-29-public-sample-model-r1.json`](pilot/VERIFICATION-RESULTS-2026-11-29-public-sample-model-r1.json).

This is a fixed synthetic example, not an unlocked user account or an analysis
of visitor-specific financials. It does not replace owner/adviser acceptance or
hosted-pilot approval.

## Reverify the production owner/adviser journey — 29 November 2026

The current standalone production build passed **87 browser cases with 4
configuration-gated skips** across accessibility, public marketing, owner and
adviser workspaces, statement review, currency/period guards, balance-sheet and
cash-flow modeling, valuation/credit intake, report access and mobile layouts.
The optimized build's pilot-contact audit passed. The four skipped routes are
password recovery, enquiry instructions, private-pilot sign-in and closed
checkout; their isolated configuration runs are recorded in the pilot
readiness evidence. Frontend lint and typecheck passed. Evidence:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-29-current-workspace-regression-r1.json`](pilot/VERIFICATION-RESULTS-2026-11-29-current-workspace-regression-r1.json).

These synthetic journeys do not replace first-time owner/adviser sessions or a
review of the deployed service. Hosted-pilot and commercial approvals remain
open.

## Cover the production routes behind test configuration gates — 29 November 2026

Re-ran the four routes skipped in the default production browser suite under
isolated configurations. Password recovery passed with a loopback-only mail
sink and browser-stubbed reset APIs; private-pilot sign-in and enquiry layout
passed with a reserved `.invalid` test contact; and the closed-checkout
journey passed with registration enabled only in the synthetic E2E database
and payment credentials removed. Combined with the default run, all **90
unique browser cases** are covered. No external email or payment occurred.

The offer page is statically rendered and must be built with an approved
public contact if that link is to appear in a deployed build. The final local
production build has contact disabled, and the artifact audit passed. Evidence:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-29-production-gated-paths-r1.json`](pilot/VERIFICATION-RESULTS-2026-11-29-production-gated-paths-r1.json).
Automated synthetic-data cases do not replace the four planned independent
owner/adviser sessions.

## Run the standalone production browser suite — 29 November 2026

The current production build passed **86 browser cases with 4
configuration-gated skips** across public pages, owner/adviser workspaces,
financial statement review, historical analysis and scenario modeling,
valuation and credit intake, report access, accessibility and responsive
layouts. The new OCR gross-profit check blocked the synthetic bad-scan report
flow as expected. A local enquiry-link test used the supplied address as a
mailto draft destination; the production build audit confirmed the local
address was not embedded without approval.

The first development run had two stale positional table selectors after the
arithmetic check table was added. Both assertions now use the accessible name
of the reported-figures table, and the affected development cases passed on
rerun (**2 passed**). Evidence:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-29-production-browser-regression-r1.json`](pilot/VERIFICATION-RESULTS-2026-11-29-production-browser-regression-r1.json).
The four conditional skips are not covered by this run. These browser results
are synthetic and do not replace independent owner/adviser sessions.

## Make the three-year financial scenario comparable — 29 November 2026

The owner can enable a downside sensitivity and enter three percentage-point
changes: reduced revenue growth, reduced EBITDA margin and increased interest
rate. The scenario screen explains these are user stress assumptions and that
all other assumptions stay at their current values. A side-by-side table
compares cash, interest-bearing debt, net debt, cash available for debt service
and indicative coverage across all forecast years. Downside funding alerts and
the selected balance-sheet status are visible alongside the comparison.

The browser regression entered -5pp growth, -2pp margin and +2pp interest-rate
changes, checked the first-year base and downside values, and restored the
saved inputs/results after reload. It passed (**1 passed**). Focused backend
scenario/API tests passed (**142 passed**); TypeScript and ESLint passed; and
an isolated production build plus pilot-contact audit passed. Evidence:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-29-downside-sensitivity-r1.json`](pilot/VERIFICATION-RESULTS-2026-11-29-downside-sensitivity-r1.json).
The full backend suite passed (**1,101 passed, 1 skipped**) with the existing
Starlette/httpx TestClient deprecation warning.

The stress test uses owner-entered changes and is not a probability-weighted
forecast, covenant test or report conclusion. Independent owner/adviser
feedback remains open.

## Verify dated forecast labels in the production workflow — 28 November 2026

The scenario now labels forecast years from an exact annual P&L cutoff and
falls back to relative “Forecast year” headings where the source has no exact
period end. Leap-day cutoffs remain valid. The focused scenario browser flow
passed; the complete isolated production browser suite passed **85 tests with
4 configuration-gated skips**. The production build and private-contact audit
passed. Evidence:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-28-forecast-period-labels-r1.json`](pilot/VERIFICATION-RESULTS-2026-11-28-forecast-period-labels-r1.json).
All account fixtures were synthetic; no email was sent. This automated review
does not replace independent owner/adviser sessions.

## Recheck tax-sign behavior in the full statement-to-report path — 28 November 2026

The updated synthetic source-to-report replay confirms that financial review
retains the source sign for a positively printed `Income tax expense` line and
that the valuation P&L schedule presents it as a deduction. All 81 expected
statement-period rows matched; the valuation and credit report audits passed;
the cash-flow analysis and selected balance-sheet scenario reconciled. The
focused pilot suite passed (**15 passed**) and the full backend suite passed
(**1,095 passed, 1 skipped**). Evidence:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-28-tax-direction-source-to-report-r1.json`](pilot/VERIFICATION-RESULTS-2026-11-28-tax-direction-source-to-report-r1.json).

I also reviewed the local homepage, pilot offer and fictional credit report.
The pages identify the closed, by-arrangement pilot, label fees as proposals,
and state that sample reports are fictional; the credit example labels
proposed-facility coverage as a proxy and historical DSCR unavailable. The
configured enquiry link is a local test value and must not be included in a
public build without owner approval. This visual check is not an independent
owner/adviser session; those sessions remain open.

## Preserve tax direction before EBITDA compilation — 28 November 2026

A synthetic pipeline probe found that a positive tax line with the generic
label `Tax` was changed to a negative expense before the earnings-bridge logic
read its source label. With net profit of NZ$110,000, tax of NZ$10,000,
depreciation of NZ$10,000 and no interest, this unsupported assumption derived
EBITDA of NZ$130,000. Tax and aggregate taxation-adjustment values now retain
their source signs; explicit benefits remain benefits, and a generic positive
tax line leaves derived EBITDA unavailable. The valuation P&L table shows an
explicit benefit as a positive amount, preserves explicit expense treatment,
uses period-specific labels and marks an ambiguous direction as unavailable.
The provider prompt now preserves the tax sign and caption.

The focused extraction, metrics, valuation, ingestion, prompt and reconciliation
suites passed (**255 passed**). The full backend suite passed (**1,094 passed,
1 skipped**) with the existing Starlette/httpx TestClient deprecation warning.
Evidence: [`docs/pilot/VERIFICATION-RESULTS-2026-11-28-tax-direction-r1.json`](pilot/VERIFICATION-RESULTS-2026-11-28-tax-direction-r1.json).
Fixtures were synthetic; no live provider or client data was used.

## Revalidate statements through valuation, credit and scenarios — 28 November 2026

The current synthetic upload-to-report replay matched **81/81 expected
statement-period rows**, resolved six overlaps, reconciled the historical
balance-sheet and cash-flow checks, and kept the cash-generated subtotal out of
operating cash flow. Valuation (37 pages) and credit (22 pages) passed their
HTML/PDF artifact audits; valuation content audit also passed. The projected
balance sheet balanced at NZ$807,564 with zero difference; closing cash was
NZ$171,204 and cash-available debt-service coverage was 3.9373x. Report access
remained blocked until release. The full backend suite passed (**1,086 passed,
1 skipped**). Evidence:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-28-fresh-synthetic-accounts-to-report-r3.json`](pilot/VERIFICATION-RESULTS-2026-11-28-fresh-synthetic-accounts-to-report-r3.json).
All accounts were fabricated; independent owner/adviser acceptance remains
open.

## Complete production browser coverage including gated routes — 28 November 2026

The full production suite passed **83 tests**. The three cases that are
conditional in the default run were also exercised separately in their
production configurations: password recovery with fake loopback email,
private-pilot sign-in, and checkout-disabled access. All **86 unique browser
cases passed** across the full and opt-in runs. No email or payment was sent.
Evidence:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-28-production-gated-paths-r1.json`](pilot/VERIFICATION-RESULTS-2026-11-28-production-gated-paths-r1.json).
Independent owner/adviser usability sessions remain open.

## Full production suite after homepage clarity fix — 28 November 2026

The current standalone build passed the complete browser suite: **83 passed,
3 configuration-gated skips** across desktop and mobile. This run includes the
updated scope-first call to action and operator sign-in labels, plus owner and
adviser workspaces, statement review, source-linked financial analysis,
balance-sheet/cash-flow scenarios, valuation and credit flows, report access,
accessibility and responsive checks. The configured enquiry link passed; no
email was sent. Evidence:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-28-production-browser-regression-r2.json`](pilot/VERIFICATION-RESULTS-2026-11-28-production-browser-regression-r2.json).
Independent owner/adviser sessions remain open.

## Make the closed-pilot call to action clear — 28 November 2026

Visual review found a mismatch: the homepage asked visitors to prepare
statements while customer uploads were closed, and the generic sign-in label
did not identify operator-only access. The closing text now says no documents
are needed for the initial scope discussion, and homepage sign-in links are
labeled for the operator. The targeted production browser checks passed (**16
passed, 2 configuration-gated skips**); lint and typecheck passed. Evidence:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-28-scope-first-copy-r1.json`](pilot/VERIFICATION-RESULTS-2026-11-28-scope-first-copy-r1.json).
No message was sent. Independent owner/adviser sessions remain open.

## Production build and browser acceptance — 28 November 2026

The standalone production build succeeded; the complete production-browser
suite passed **83 tests with 3 configuration-gated skips** across desktop and
mobile. It covered financial statement review and source traceability,
balance-sheet/cash-flow models, valuation and credit flows, report access,
marketing and the configured enquiry link, accessibility and responsive
behavior. Password recovery, pilot sign-in routing and the checkout-disabled
entry route need opt-in test configurations. No email was sent. Evidence:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-28-production-browser-regression-r1.json`](pilot/VERIFICATION-RESULTS-2026-11-28-production-browser-regression-r1.json).
The run used synthetic records in an isolated temporary copy. Independent
owner/adviser acceptance and hosted-pilot approvals remain open.

## Full desktop and mobile browser acceptance — 28 November 2026

The complete Playwright suite passed **83 tests with 3 conditional skips**.
It covered marketing and the configured pilot enquiry link, owner/adviser
workspaces, financial statement review and source traceability, balance-sheet
and cash-flow modeling, valuation and credit intake, report viewing, release
controls, accessibility and mobile layouts. Password recovery, pilot sign-in
routing and the checkout-disabled entry route were skipped because their opt-in
E2E configurations were disabled. The enquiry test checked the prepared link
only; no email was sent.
Evidence:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-28-full-browser-regression-r1.json`](pilot/VERIFICATION-RESULTS-2026-11-28-full-browser-regression-r1.json).
All data and services were isolated and synthetic. Independent owner/adviser
acceptance and hosted-pilot approvals remain open.

## Trace historical model calculations to selected statement lines — 28 November 2026

The historical analysis table now lets owners expand source inputs for
working-capital, debt and cash-flow metrics and open the selected statement at
the relevant page. The aliases shown match calculation precedence. When a
source choice changes but has not been rechecked, input links are hidden until
the analysis refreshes. Both the source-link and stale-link browser checks
passed (**2 passed**); lint and TypeScript checks passed. Evidence:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-28-financial-metric-source-traceability-r1.json`](pilot/VERIFICATION-RESULTS-2026-11-28-financial-metric-source-traceability-r1.json).

## Explain when overlapping-source choices refresh the analysis — 28 November 2026

In the source-review step, changing a source dropdown did not update derived
ratios until the owner pressed Continue and the server reran reconciliation.
The screen now identifies the displayed figures as the last checked values,
explains when they refresh, and says the review will remain open if a related
difference appears. Both the restored-review and conflicting-source browser
regressions passed (**2 passed**); frontend lint and TypeScript checks passed.
Evidence:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-28-review-source-choice-clarity-r1.json`](pilot/VERIFICATION-RESULTS-2026-11-28-review-source-choice-clarity-r1.json).

## Keep ambiguous provider mappings for review — 28 November 2026

The provider mapping regression now also checks for source amount mismatches
and conflicting confirmed sections. Saved owner choices apply only when one
deterministic source line matches the provider row by statement, section,
caption, period/date and amount; ambiguous or unreproduced rows are left for
review. The extraction-review suite passed (**23 passed**) and the full
backend suite passed (**1,086 passed, 1 skipped**). Evidence:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-28-provider-confirmed-mappings-r2.json`](pilot/VERIFICATION-RESULTS-2026-11-28-provider-confirmed-mappings-r2.json).

## Reuse owner corrections during provider-backed extraction — 28 November 2026

The later provider extraction could reintroduce a supporting line or undo an
owner's saved category correction. The ingestion path now applies a confirmed
classification only after its source caption, section, period and amount match
the deterministic source reader. A synthetic provider regression verified
that a confirmed custom revenue caption is corrected from other income to
revenue, an ignored duplicate is omitted, and the resulting financial review
has no unresolved source-line conflict (**1 passed**). The extraction-review
suite passed (**22 passed**) and the full backend suite passed (**1,085 passed,
1 skipped**). Evidence:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-28-provider-confirmed-mappings-r1.json`](pilot/VERIFICATION-RESULTS-2026-11-28-provider-confirmed-mappings-r1.json).

## Reveal all cash-flow lines needed to resolve a provider conflict — 28 November 2026

When a provider-extracted cash-flow category could not be safely replaced from
the source-text re-read, the error asked the owner to classify all contributing
lines but the already-classified line remained hidden. The review now
automatically shows classified lines after this response and keeps the owner's
existing selections, allowing a complete retry without guessing where the
missing line is. The targeted Playwright test passed (**1 passed**) and the full
isolated browser suite passed (**81 passed, 4 conditional skips**). Frontend
ESLint, TypeScript and an isolated production build passed. Evidence:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-28-cash-flow-review-recovery-r1.json`](pilot/VERIFICATION-RESULTS-2026-11-28-cash-flow-review-recovery-r1.json).

## Block incomplete provider cash-flow corrections — 28 November 2026

The API previously allowed a local source-text re-read to replace a provider
category even when it could not reproduce every provider-classified source
line contributing to that figure. A synthetic case showed this could turn a
reported NZ$200,000 subtotal into a partial NZ$130,000 final total. The API now
blocks the partial correction and tells the owner to classify all category
contributors together. A rejected request preserves the financial row and
does not save the proposed mapping; classifying the subtotal as ignored and
the final total as operating cash flow succeeds.

The extraction-review suite passed (**21 passed**), the full backend suite
passed (**1,084 passed, 1 skipped**) with the existing Starlette/httpx
deprecation warning, and `git diff --check` passed. The regression used
fictional data only. Details:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-28-provider-cash-flow-safeguard-r1.json`](pilot/VERIFICATION-RESULTS-2026-11-28-provider-cash-flow-safeguard-r1.json).

## Respect liability maturity in statement review — 28 November 2026

Synthetic statements showed that generic provisions, accrued liabilities and
expenses, employee entitlements, deferred revenue, contract liabilities and
other liabilities do not establish when a balance is due. Extraction now
follows explicit current/non-current liability sections and leaves generic
captions unmapped for review when the section is absent. Directly stated
current/non-current captions retain their classification. Focused
extractor/prompt tests passed (**62 passed**), the full backend suite passed
(**1,080 passed, 1 skipped**) with one existing Starlette/httpx deprecation
warning, and `git diff --check` passed. All regression data was fictional.

## Verify liability classifications in generated owner/adviser reports — 28 November 2026

The isolated synthetic upload-to-report run confirmed current provisions and
contract liabilities remain current and a second provisions line remains
non-current through reconciliation and valuation compilation. It matched all
81 expected statement-period rows, resolved six overlapping-year conflicts,
and reconciled balance-sheet and cash-flow checks. The valuation summary
showed NZ$40,000 other current and NZ$20,000 other non-current liabilities;
the credit report's operating working capital was NZ$120,000. Valuation (37
pages) and credit (22 pages) passed content/HTML/PDF audits. The interactive
balance-sheet projection balanced at NZ$807,564. No real accounts, payment or
message were used. Full evidence is in
[`docs/pilot/VERIFICATION-RESULTS-2026-11-28-liability-r1.json`](pilot/VERIFICATION-RESULTS-2026-11-28-liability-r1.json).

## Prevent cash-flow subtotal from overstating reported operating cash — 28 November 2026

The cash-flow extractor now leaves “Cash generated from operations” as an
unmapped review item because it can precede interest and tax payments. The
provider prompt follows the same rule. Only the explicitly reported final net
operating cash-flow total feeds the historical cash-flow model. The isolated
synthetic upload-to-credit run matched all 81 expected statement-period rows;
the FY2026 credit paper used NZ$155,000 net operating cash flow rather than
the NZ$180,000 subtotal. Valuation (37 pages) and credit (22 pages) passed
their artifact audits. Focused tests passed (**64 passed**) and the full
backend suite passed (**1,082 passed, 1 skipped**). All statement data was
fictional; no payment or message was sent. Evidence is in
[`docs/pilot/VERIFICATION-RESULTS-2026-11-28-cash-flow-r1.json`](pilot/VERIFICATION-RESULTS-2026-11-28-cash-flow-r1.json).

## Let owners classify unfamiliar cash-flow lines — 28 November 2026

The source-line review now offers cash-flow categories as well as P&L and
balance-sheet categories. An API regression confirms an owner can map an
unrecognized final operating cash-flow line and have it update the saved
statement. “Cash generated from operations” remains unmapped, with a clear note
that it may be an intermediate subtotal before interest and tax; the panel
opens automatically to expose that explanation. The targeted desktop browser
test passed (**1 passed**); frontend lint, TypeScript, and the isolated
production build passed. The full backend suite passed (**1,083 passed, 1
skipped**). All test records were synthetic. Evidence:
[`docs/pilot/VERIFICATION-RESULTS-2026-11-28-cash-flow-review-r1.json`](pilot/VERIFICATION-RESULTS-2026-11-28-cash-flow-review-r1.json).

## Respect current versus non-current asset headings — 28 November 2026

Synthetic balance-sheet testing found that “Other assets” could be classified
as current even when shown in the non-current section. Generic prepayments,
other receivables, accrued income, contract assets and investments are now
assigned only when their current/non-current section is explicit; otherwise
they stay available for owner review. Explicit current investments remain
classified as current. The provider prompt follows the same convention. This
keeps those values from silently affecting liquidity and working-capital
checks. Focused extractor/prompt tests passed (**58 passed**) and the full
backend suite passed (**1,076 passed, 1 skipped**). The test statements contain
fictional data.

## Distinguish owner drawings from operating expenses — 28 November 2026

Synthetic statement testing found that the rule-based reader treated both
“Owners drawings” and “Directors fees” as the total operating-expense line. A
later detail line could therefore replace the actual reported expense subtotal
in the compiled valuation P&L. Drawings are now left for human classification
because they are equity withdrawals, not P&L expenses. Director fees remain
visible as other operating expense detail and cannot overwrite the total. The
provider extraction prompt uses the same rule. The compiled-P&L regression and
the extraction suite passed (**55 passed**); the full backend suite passed
(**1,072 passed, 1 skipped**). All records in these tests were fictional.

## Full owner/adviser browser acceptance after source-choice fix — 28 November 2026

The complete development-browser suite passed on a disposable app copy and
synthetic backend: **80 passed, 4 conditional skips** across desktop Chromium
and mobile. It covered owner/adviser workspaces, admin controls, marketing and
pilot disclosures, statement extraction review, source and currency conflicts,
scenario modeling, valuation and credit intake, report viewing, and mobile
layout. The restored-review regression is included. The full backend suite
passed (**1,070 passed, 1 skipped**); frontend ESLint and TypeScript checks
passed. The temporary database, backend and frontend were isolated under
`/private/tmp` and stopped after the run. No real statements, live provider,
payment or email were used. Four skipped cases depend on optional mail or
closed-pilot configuration and were reported by Playwright as conditional.
An isolated standalone production build and the restored-review regression
also passed (**1 passed**).

## Confirm suggested sources in a restored review — 28 November 2026

A restored financial review could display a suggested source in each dropdown
while its saved override map was empty. The first Continue click then sent no
choice to reconciliation, leaving the owner on the same review despite the
visible selections. The submit handler now includes any displayed suggested
source that is not already in the saved map. A Playwright regression restored
a synthetic review with no overrides and confirmed that the first click sends
the displayed choice and advances (**1 passed**). Frontend ESLint and
TypeScript checks passed. The pilot enquiry address remains a local test
setting; the page opens a prepared email draft and no message was sent.

## Separate full report-generation verification — 28 November 2026

Following the parser fix, `scripts/verify_pilot.py` processed two synthetic
annual account packs from upload through valuation, credit and scenario
generation. It matched all 78 expected statement-period rows, resolved six
overlapping-period conflicts, reconciled the historical checks, and passed
valuation (37 pages) and credit (22 pages) content/HTML/PDF audits. The year-one
balance sheet tied at NZ$807,564 with NZ$171,204 closing cash and 3.9373x
modeled cash-available debt service coverage. The mobile browser review below
covered source review and model visibility only; it did not generate a report.
The separate verifier run completed that report path. No real client data,
provider, payment or email was used.

## Exercise synthetic account review in the mobile owner wizard — 28 November 2026

Uploading two fictional annual statements through the local evidence-mode app
found a year-end heading offered for classification and unmapped “service
receipts” / “operating expenses” P&L lines. The extractor now filters the date
heading and maps both labels; the focused extractor/upload tests passed (**41
passed**) and the full backend suite passed (**1,070 passed, 1 skipped**). A
390px browser replay showed source review, required scale confirmation, the
balance-sheet/cash-flow model and explicit source choices for an overlapping
year. No report was generated. No real business data, AI provider, payment or
email was used. This remains synthetic acceptance; independent owner/adviser
sessions are still needed.

For a facilitator-led first-time review of the public owner/adviser journey and
fictional report samples, use the [pilot usability session protocol](pilot/FIRST-TIME-USER-SESSIONS.md).
It is a proposed method only; no independent sessions or participant findings
are claimed until those sessions have actually been run.

## Accessibility findings across public and owner-entry pages — 28 November 2026

An axe scan found that the sample guide's horizontally scrolling financial
history and cash-flow tables were not keyboard-focusable, and the wizard's
workspace/report links had **3.02:1** contrast against the dark header. The
scroll regions now have caption-based names, tab stops and visible focus
outlines. Wizard navigation links now have **4.5:1+** text contrast and a
visible keyboard focus state.

A persistent axe-core Playwright test now scans `/`, `/pilot`, `/sample-guide`,
`/login`, `/account`, `/workspace` and `/wizard` at desktop and phone widths.
The accessibility and responsive production checks passed (**9 passed**) and
reported **0 violations** under WCAG 2.0/2.1/2.2 A/AA and best-practice rules.
The explicit wizard-link contrast regression also passed (**1 passed**). Lint,
TypeScript and production build passed. The complete standalone-production
browser suite, including the accessibility and contrast checks, passed (**79
passed, 4 conditional skips**). This scoped automated check is
not a full WCAG conformance audit or a test with assistive-technology users.

Extending the scan to generated valuation and credit reports found invalid
description-list notes in 17 valuation panels, mobile report tables without
keyboard focus, low-contrast labels over blue revenue bars, and inline source
links without underlines. Notes now render as `dd` items; wide report,
method-selection and cover-snapshot tables have labelled, keyboard-focusable
scroll areas with visible focus. Bar values sit on a white contrast chip and
report links are underlined at rest. Both regenerated reports from the
source-confirmed annual statements passed axe with **0 violations** at desktop
and 390px; the credit report also passed the mobile no-page-overflow check.
Report viewer/rendering/quality tests passed (**241 passed**), frontend lint
and typecheck passed, and the complete standalone-production browser suite
passed with both report scans (**79 passed, 4 conditional skips**). This
remains scoped automated evidence, not a conformance audit or independent user
test.

## Make the owner forecast easier to discover — 28 November 2026

The collapsed scenario control previously said only “3-year financial
scenario,” which did not tell owners that it includes indicative income and
cash-flow projections and a selected balance-sheet roll-forward. The visible
control now names all three outputs before it is expanded.

The owner-wizard scenario browser set passed (**9 passed**), including the
editable model, saved-result restoration, source-file and period safeguards,
and missing or conflicting input cases. A mobile browser check expanded the
scenario at phone width and found no horizontal page overflow (**1 passed**).
Frontend TypeScript and lint checks passed. This improves in-product
signposting; it does not establish that a first-time owner or adviser
understands the model without help. The planned independent sessions are still
outstanding.

## Verify standalone production owner and private-pilot routes — 28 November 2026

The standalone Next.js production build and full browser suite passed from a
disposable source copy with `web/.env.local` excluded and the public enquiry
setting blank (**75 passed, 4 conditionally skipped**). Coverage included the
financial review and three-year model, the new scenario label, owner/adviser
workspaces, report flows and the mobile model expansion. The pilot-mode
production build was then tested separately with the supplied local test
contact and pilot-only backend settings; the marketing/pilot route suite passed
(**10 passed**), including closed customer registration, the proposal route,
the exact email-draft target and phone/desktop layout. Tests inspected the
`mailto:` destination only; they sent no email. The temporary build was
removed after verification.

This verifies the current production route behavior with synthetic data. It
does not approve publication of the test contact or establish independent
owner/adviser comprehension.

## Recheck the private-pilot marketing journey — 28 November 2026

The focused Chromium marketing and pilot suites passed (**11 passed, 1
expected pilot-mode skip**) against a fresh temporary E2E database. The checks
covered the proposed offer, closed application/payment controls, the locally
configured enquiry link and its safety instructions, CTA layout at desktop and
mobile widths, fictional sample disclosures, and ordinary-user access to the
pilot review area. The test email was read from the ignored local environment
file; the `mailto:` link was inspected without opening an email app or sending
a message. The first attempt timed out before tests because Playwright did not
reach the frontend readiness URL; running the test server on port 3001 resolved
readiness. No user-comprehension or product defect surfaced in this automated
retest. Independent owner/adviser sessions remain outstanding.

The owner financial-scenario browser subset also passed (**10 passed**) on a
fresh temporary E2E database. It exercised the editable three-year cash-flow
and selected balance-sheet outputs, same-file EBITDA bridges, and withholding
of prefilled figures when source periods, currencies, files or balance-sheet
rows conflict. This confirms the tested synthetic browser paths, not the
accuracy of an unseen customer's extracted accounts.

## Describe the fictional report example clearly — 27 November 2026

The homepage previously said “See a real report format” for a destination
containing entirely fictional sample businesses and figures. The link now says
“See a sample report format.” A production-browser regression confirms the
link target and the synthetic-sample disclosure together.

Desktop marketing and responsive checks passed (**12 passed, 1 pilot-mode-only
skip**); the actual mobile-browser project passed (**3 passed**). Typecheck and
lint passed. The configured enquiry address appeared in the tested `mailto:`
destination only; no email app opened and no message was sent.

This fixes a copy ambiguity. It does not replace observing how first-time
owners and advisers interpret the samples and pilot offer in a moderated
session.

## Visual check of synthetic valuation and credit PDFs — 27 November 2026

After the latest synthetic statement-to-report replay, eight representative
pages were rendered across the valuation and credit PDFs: both covers, the
valuation earnings bridge and DCF schedule, credit debt-service and
balance-sheet tables, and ending disclosures. Tables were legible, page
breaks and footers were aligned, and no clipping or overlapping text was
observed.

This was a visual quality check on fictional artifacts, not a comprehension
test. The four planned first-time owner/adviser sessions remain necessary to
find terminology and navigation misunderstandings.

## Automated owner-model and report-flow recheck — 27 November 2026

The source-aligned scenario model passed 10 focused browser cases. The broader
owner wizard and report-viewer tests passed (**43 passed, 1 intentional skip**);
backend scenario/metrics tests passed (**52 passed**), and frontend typecheck
and lint passed. An isolated standalone production build succeeded, and its
scenario and report-viewer checks passed (**2 passed**). The local test enquiry
address was not present in the generated production assets.

No defect surfaced in this automated pass. The checks do not replace the
planned four owner/adviser sessions or independent review of generated reports.
The in-workspace production build stalled while packaging the synced `.next`
tree; building from an isolated temporary copy completed successfully.

## Credit narrative figure and label checks — 27 November 2026

A controlled test showed that unsupported monetary and rate claims could pass
in generated credit-paper prose even though the compiled schedules were
correct. Validation now checks narrative amounts, percentages and coverage
multiples against section schedules, uploaded statement values, user-supplied
terms and retained research. Selected named claims are tied to their exact
metric and scenario; tests reject an invented facility/rate, a cash-flow sign
reversal, and supported values attached to the wrong debt-ceiling or coverage
label. A correctly labeled rate-stress case and a market figure retained in
research pass. Focused report checks passed (**238 passed**), the backend suite
passed (**1,050 passed, 1 skipped**), and the fictional upload-to-report replay
passed all content, HTML and PDF audits.

Label checks cover selected metrics; they do not establish that every number
in arbitrary narrative text is semantically attached to the right claim.
First-time owner/adviser sessions and independent professional review remain
necessary. Latest synthetic evidence is under
`/private/tmp/accountiq-pilot-verification-20261127-credit-case-audit/`.

## Deterministic credit tables in generated reports — 27 November 2026

Credit-report calculation tables are now recompiled from Python's schedules
after narrative generation and checked before the report is saved. This covers
the financial trend and cash-flow tables, coverage and leverage ratios,
balance-sheet debt checks, capacity, facility and security terms, covenants,
risks and conditions. Regression tests tamper with each table and verify the
compiler restores the exact schedule before report validation.

The focused report/reconciliation/viewer suites passed (**195 passed**); full
backend tests passed (**1,044 passed, 1 skipped**). The synthetic
upload-to-report run passed valuation and credit content, HTML and PDF audits.
This confirms local compilation and rendering, not first-time-user
comprehension or adviser/lender acceptance.

## Full local owner/adviser browser acceptance — 27 November 2026

The complete development and standalone-production browser suites each passed
**74 tests with 4 intentional skips**. Coverage includes account and adviser
workspaces, source-line review, financial analysis, valuation/credit intake,
scenario modelling, report viewing, access controls, pilot-offer disclosures
and mobile layouts. The no-contact marketing route was exercised in both
builds; the configured-contact route and responsive CTA layout also passed
separately (**2 focused tests**). Full backend verification passed **1,030
tests, 1 skipped**; ESLint and TypeScript passed. Production compilation and
browser tests used an isolated temporary copy without the ignored local test
contact. Synthetic data only; no email was sent or deployment made.

These are automated local checks, not independent user research. The prepared
four-session owner/adviser protocol remains to be run before claiming that
first-time business owners and advisers can complete and correctly interpret
the service without facilitation.

## Private pilot enquiry layout — 27 November 2026

A visual check found the warning beside the enquiry link could wrap into the
button area at the pilot page's rendered width. The link and warning now appear
in a vertical stack. A Playwright regression confirmed the warning stays below
the link at 390px and 1,280px viewport widths, and a second check verified the
exact `mailto:` target (**2 passed**). The browser inspected the user-supplied
address without clicking it or sending a message. A production build made
without the local setting contains no test contact in its rendered pages or
JavaScript bundles. The contact remains a local testing setting. This does not
establish independent first-time-user comprehension; sessions are still
pending.

## Private-pilot customer journey and scope — 15 November 2026

The selected release route is a private, manually reviewed valuation pilot.
The public homepage and FAQ now state that the operator coordinates secure
intake, checks extracted figures against the supplied statements, prepares the
draft, and arranges human review and a findings discussion. They direct owners
not to email statements or credentials, and say customer registration, public
uploads and checkout are closed. Credit-paper work is outside the valuation
pilot and requires separate agreement. Proposed prices are described as
non-binding pending agreement on reviewer, scope, final total and timing.

The focused marketing browser suite passed (**7 passed**). Full development
and standalone-production browser suites each passed (**68 passed, 1 skipped**);
frontend lint, typecheck and production build passed. The checkout skip is
intentional because checkout is closed. These checks cover local browser
behavior, not independent first-time-user comprehension or hosted service
operation. No public enquiry address is configured, and no customer records
were received or changed.

## Linked three-year selected balance-sheet scenario — 15 November 2026

The owner scenario now presents indicative income and operating, investing and
financing cash flows, cash and debt roll-forwards, and a selected balance-sheet
schedule. The selected schedule is available only when total assets, total
liabilities, equity and net fixed assets are supplied for the matched period,
the opening identity balances within the 0.5% review tolerance, and cash, net
fixed assets and debt fit within the reported totals. It rolls cash, operating
working capital, net fixed assets, total liabilities and equity; other asset
and liability balances are held constant. It withholds the schedule for
incomplete or inconsistent opening data, negative projected fixed assets, or
an identity failure.

The model-method note is in `docs/financial-modeling.md`. It is an illustrative
scenario, not a complete set of prospective financial statements or a lender
covenant test, and its outputs do not feed valuation or credit report
compilation. The current full backend suite passed (**990 passed, 1 skipped**);
the focused scenario suite passed (**24 passed**); and development and
standalone-production browser suites each passed (**66 passed, 1 skipped**).
Three source-ambiguity cases are included: duplicate same-date assets and
conflicting cash/receivables aliases are withheld and named for review;
conflicting latest-period annual earnings are withheld; and revenue/EBITDA from
different uploaded files are not combined. A focused four-case scenario rerun
passed in both browser modes (**4 passed in each**), including migration of
saved version-1 inputs with incomplete prior results withheld for recalculation.
The private-pilot verifier also tied all three projected balance-sheet years
to a synthetic FY2026 opening statement and confirmed a zero year-one balance
check. No client statements were used for this scenario verification.

## Break-even cash coverage wording — 15 November 2026

A bank-credit report with a $0 whole-dollar cash surplus previously described
the result as a surplus after debt service. Report wording now distinguishes a
shortfall, no cash cushion at the displayed precision, and a positive surplus.
For a no-cushion result it replaces the recommendation text and asks for the
amounts and payment timing to be verified before a positive lending
recommendation.

The adaptive-intake suite passed (**27 passed**), the full backend suite passed
(**985 passed, 1 skipped**), and the generated owner credit journey passed in
standalone production (**1 passed**) using a synthetic break-even budget.

## Signed negative balance-sheet liabilities — 15 November 2026

Some statement exports retain liabilities as negative credit balances. The
balance-sheet identity check previously interpreted a negative reported total
as a negative obligation and displayed a false imbalance. It now checks assets
against the reported liability magnitude and signed equity while preserving the
source amounts. The financial review labels the negative-liability
presentation so owners can compare it with the source statement. A genuinely
unbalanced negative-liability example remains flagged.

The raw reconciliation and financial-review API regressions passed, as did the
owner-facing production browser case. The full backend suite passed (**984
passed, 1 skipped**), frontend lint and typecheck passed, and the production
browser suite passed (**63 passed, 1 skipped**). These checks use synthetic
statement rows; owners must still verify every value against the uploaded
source.

## Explain the scenario working-capital starting balance — 15 November 2026

The opening operating-working-capital field now shows the calculation used for
the prefilled balance: receivables, inventory and other operating current
assets, less trade creditors and other operating current liabilities. It tells
owners to exclude cash and interest-bearing debt, and to check whether other
current balances are tax, financing or non-operating items before using the
prefilled amount. This is input guidance. The linked selected-balance-sheet
scenario is documented above and in `docs/financial-modeling.md`; its other
asset and liability balances remain constant.

Frontend lint and typecheck passed. The isolated owner browser flow passed
(**1 passed**) with checks for the guidance, scenario calculations, shortfall
warnings and save/restore behavior.

## Conflicting duplicate lines within one uploaded statement — 15 November 2026

A source-reading replay found that two materially different extractions of the
same financial line and year inside one PDF were reduced to the higher-confidence
row. The reconciliation warning was not a blocking condition, so that chosen
value could enter the analysis without an owner selecting between the source
lines.

Reconciliation now returns an unresolved source-line conflict, removes that
line from normalized financial rows and derived analysis, and blocks interview
review and report generation. The wizard opens the source-line panel, expands
classified lines, highlights the conflicting rows with their page references,
and disables continuation until the owner reclassifies a duplicate or uploads
a clearer statement. Consistent repeated values remain deduplicated normally.

Regression coverage exercises the reconciliation result, the financial-review
API, the report-generation gate, and the owner browser flow. The focused backend
suite passed (**138 passed**). A separate extraction-review test confirmed that
classifying the duplicate as supporting information clears the conflict and
restores the uncontested figure (**1 passed**). The focused browser flow passed
in development and standalone production (**1 passed in each**), and the
production build completed. Frontend TypeScript and lint checks passed. The
final backend suite passed (**981 passed, 1 skipped**, one existing
Starlette/httpx deprecation warning). The browser evidence uses fictional
accounts; real statements still need owner review against their original pages.

## Tax-benefit direction in derived earnings and credit ratios — 15 November 2026

An uploaded statement's raw line label now survives database retrieval and
financial reconciliation into model calculations. If profit before tax is
missing but net profit, tax, finance cost and depreciation are available, an
explicitly labelled tax benefit is subtracted from net profit when deriving
pre-tax profit; an explicit expense is added by amount. A generic positive tax
amount or source that mixes expense and benefit leaves derived EBITDA
unavailable; negative signed tax amounts are treated as expenses.

The regression example has $110,000 net profit including a $10,000 benefit,
$10,000 depreciation and no interest. Correct EBITDA is $110,000. With
$220,000 debt, the credit-paper gross leverage row is 2.00x; the prior bridge
would have shown 1.69x. Tests cover raw extracted labels, grouped report inputs,
valuation readiness, reconciliation persistence, the owner financial-review
API and deterministic credit-paper calculations. Focused backend suites passed
(**278 passed**), the full backend suite passed (**965 passed, 1 skipped**),
and the credit-paper owner browser journey passed after the backend change
(**1 passed**). The readiness-copy browser regression passed after the copy
change (**1 passed**); lint, typecheck and production build passed. Full
dev/production browser suites passed before this latest backend-only correction.
These rules handle explicit source wording; generic positive tax amounts and
unclear aggregates still require review against the statement.

## Owner review for unidentified or conflicting statement scale — 15 November 2026

Statement amounts no longer move into calculations on the assumption that a
missing unit means whole dollars. The source-line panel displays the detected
scale and its provenance. When it cannot identify a scale, it asks the owner to
check the uploaded statement and choose whole, thousands or millions. Once the
owner confirms, the displayed amounts are labelled on that basis. Explicit
source evidence cannot be changed by the owner, and conflicting scale evidence
cannot be resolved by a single confirmation.

Unidentified or conflicting scale blocks normalized values, financial ratios,
balance-sheet/cash-flow calculations and report generation until review is
resolved. Legacy records with no reliable source basis are marked unverified;
their stored monetary values are left intact. The browser acceptance flow covers
the source review, owner confirmation and report gate in development and
standalone production (**61 passed, 1 skipped in each full suite**). Backend
regressions cover the confirmation API and refusal of mixed-scale override; the
full backend suite passed (**959 passed, 1 skipped**). These results verify the
product guardrail, not scale recognition across all scanned files or provider
responses. Private pilot participants still need to check every source value
against the original financial statement.

## Statement-scale propagation through financial review — 15 November 2026

A new API integration regression stores a P&L, balance sheet and cash-flow
statement using `thousands` units, then submits the selected source through the
owner's `/wizard/financial-review` endpoint. Reconciled values are converted to
whole currency units before the displayed liquidity ratios, working capital,
cash-flow conversion and cash-flow activity/cash-balance checks are calculated.
The adjacent-year balance-sheet cash change ties to the reported cash-flow
movement. This protects the deterministic normalization and modeling path; it
does not prove that extraction always identifies a source's scale correctly.

Verification: focused wizard endpoint tests passed (**96 passed**); the full
backend suite passed (**953 passed, 1 skipped**, one existing Starlette
deprecation warning). Frontend code was unchanged in this regression.

## Private pilot readiness retest — 15 November 2026

The complete local verification now passes: **939 backend tests passed, 1
skipped**; frontend lint and typecheck passed; the production build completed
through the standalone production E2E command; **57 development and 57
production browser tests passed, 1 skipped in each run**; and the closed-checkout
production case passed separately (**1 passed**). The fictional pilot verifier
passed again from two freshly generated statement PDFs in a disposable
`/private/tmp` store. It extracted two years,
resolved six source conflicts, generated a 37-page report, blocked unpaid
release and pre-release customer downloads, and verified the operator watermark
on every preview page. The release waiver and delivery record were test-only.
The documented operator setup also passed against isolated temporary data:
operator creation, backend health, login, and admin-queue access succeeded. Two
focused operator setup and backup tests passed, including duplicate-account
protection. The local service test used its own loopback port and was shut down
after verification.
The Next.js development and standalone production servers now bind to
`127.0.0.1` by default. `lsof` confirmed both listeners were bound only to
loopback, and both were stopped after the checks.
A browser check with the normal `COOKIE_SECURE=true` setting accepted the
Secure session cookie over the loopback URL and opened the private review queue.
The focused deterministic scenario suite passed (**15 passed**), including a
three-year invariant check that reconciles cash movement, closing cash, debt
repayment and modelled debt service in every forecast year. The scenario now
shows forecast closing gross/net debt-to-EBITDA and EBIT / modelled interest,
alongside cash available / modelled debt service. Leverage is N/M for zero or
negative EBITDA, and saved results without the new fields are withheld for
recalculation. Its focused owner journey passed against development and
standalone production (**1 passed each**).
The credit-paper ratio suite passed with period and currency mismatch cases
withheld; an evidence-mode replay of the official Turners FY2026 annual report
now carries historical gross/net debt-to-EBITDA and operating-CF-to-EBITDA in
the credit paper. Those indicators appeared in the report JSON, HTML and 21-page
PDF, and the rendered HTML audit passed with no issues. This listed group remains
a statement parser and compilation fixture, not SME lending acceptance.

This evidence does not establish first-time-user usability or suitability for a
real engagement. No live client, external payment or message was involved. A
hosted service, provider-backed report quality, professional approval, lender
acceptance, and owner approval of contracting, review, price/GST, terms, secure
intake and backup arrangements remain unverified. See
`docs/pilot/READINESS.md` for the ordered pilot gates.

## Borrowings-note extraction and credit-paper integration — 15 November 2026

The deterministic extractor now accepts a maturity split from a numbered
borrowings note only when its current and non-current values reconcile to an
explicit total and that total ties uniquely to an unclassified balance-sheet
debt line for the same period. It retains other debt lines such as lease
liabilities as maturity-unspecified. It does not apply the split when the note
is ambiguous, the amounts do not reconcile, a maturity bucket is already
classified, or periods do not align. Note rows inherit the source debt line's
period label, avoiding unrelated “as at” disclosures on the note page from
creating a false mixed-period warning.

The real-document replay used Turners Automotive Group's FY2026 annual report:
the balance sheet (printed page 47) reports borrowings of NZD $586.322m /
$446.059m and separate lease liabilities of $20.065m / $22.120m; Note 8.2
(printed page 62) supplies the current/non-current split. The compiled credit
figures show current borrowings of $79.692m / $16.343m, non-current borrowings
of $506.630m / $429.716m, and gross debt of $606.387m / $468.179m. FY2026
balance-sheet and P&L periods are reported as aligned. This listed, diversified
group is a parser and compilation fixture, not an SME lending assessment.

Regression tests cover tied and non-reconciling schedules, ambiguous source
lines, existing classified debt, separate leases and the credit-paper table.
Verification: full backend suite **928 passed, 1 skipped**; focused parser,
valuation and credit-paper integration tests **146 passed**; frontend lint and
typecheck passed. A bare `next build` using Turbopack did not complete in the
shared workspace, so the standard build script in `web/package.json` now uses
Next.js's documented Webpack option. The `npm run test:e2e:prod` command passed,
including its standalone build. Owner/adviser Playwright suites passed in
development and production (**55 passed, 1 skipped each**); the closed-checkout
route passed separately against both builds (**1 passed each**). A real application
replay also passed upload, extraction, review, credit generation, HTML and PDF
delivery from the official 100-page Turners FY2026 annual report. The
20-page credit paper carries the tested debt split and cash-flow history. The
replay used evidence mode without AI or website research and remains a listed
company parser/compilation fixture. These local checks do not establish
provider-backed output quality, independent user acceptance, lender suitability,
or hosted production readiness.

## Currency and unit disclosure in source-line review — 15 November 2026

An additional real-account replay exposed a review-screen ambiguity: source-line
amounts were displayed without the statement currency or scale. The line-items
API now returns the currency and unit recorded by extraction for each uploaded
file. The classification table labels amounts (for example, “USD, thousands”)
and tells owners to confirm the currency and scale on the linked original page
before saving a mapping. Values remain in the source unit so they can be
compared with the statement. Missing metadata stays labelled “currency not
identified” or “unit not identified.”

Verification: the extraction-review API suite passed (**11 passed**), including
an explicit no-currency/no-unit case; frontend ESLint and typecheck passed; the
full backend suite passed (**930 passed, 1 skipped**); the standalone production
build passed; and the full production browser suite passed (**57 passed, 1
skipped**). Both focused unit-label browser cases passed, and the closed-checkout
pilot journey passed separately (**1 passed**). Test databases and uploads used
`/private/tmp`. The production start script now accepts an inherited `PORT`;
the full suite ran on port 3002 with its isolated backend on 8881.

## Source-matched SME report replay — 15 November 2026

The older 15 October cross-entity spec omitted inputs now required by the
valuation readiness gate. A follow-up evidence-mode replay used the same PDF
hashes and reused debt, cash, valuation-date and beta-industry choices from a
previous successful run against those exact files. Tie-outs were checked
against that run's reviewed balance-sheet rows. These are historical regression
inputs, not new client confirmations. Website and public-market research were
disabled to isolate statement reading and report compilation.

Two valuation drafts and all three credit papers generated as browser HTML and
PDF. The valuation bridge checks tied the displayed beta to the dated
Australia/NZ/Canada source row, the discount rates to the scenario calculation,
and each DCF enterprise-to-equity bridge and marketability adjustment to the
reported values. The third case's FY2026 P&L and FY2025 balance sheet produced
a visible stale-balance-sheet warning.

The remaining valuation correctly stopped at readiness because the current
extraction had no supportable EBITDA bridge: it found no explicit operating
profit or interest-expense line. Its source page's “Net Profit Before
Depreciation” subtotal is now captured as “Reported profit before depreciation
(not EBITDA)” and remains outside the valuation EBITDA calculation. The
readiness explanation states that this subtotal is not automatically EBITDA
and describes the supported profit/finance-cost bridges. The affected
extraction, ingestion, financial-metric, valuation, line-review and readiness
tests passed (**153 passed**, one Starlette deprecation warning).
The post-change real-file replay then captured that subtotal in four annual
periods, derived no EBITDA, kept valuation blocked at the EBITDA-basis gate,
and generated a credit PDF with EBITDA and coverage marked unavailable; its
HTML audit passed with zero issues.
The corresponding credit paper rendered EBITDA, leverage, interest cover and
debt-service cover as unavailable rather than filling the gap. None of the
three accounts supplied a cash-flow statement, so no historical cash-flow
periods were claimed. This replay exercises the real statement path but does
not replace fresh client confirmations, source research, professional review
or lender review. The multi-case verifier stops at the first readiness
failure, so the remaining credit papers and third valuation were run
separately; no all-three valuation pass is claimed.

## Valuation method description and current-worktree browser recheck — 14 November 2026

The signed-in report picker said the valuation was based on “industry
benchmarks,” which could imply independent market evidence on every report. The
picker now describes the cash-flow model and multiple cross-check and tells
owners that assumptions and limitations appear in the report. A browser
regression asserts this qualified wording and rejects the unsupported promise.

Verification on the current worktree: backend **921 passed, 1 skipped**;
frontend lint, typecheck and production build passed; development and standalone
production browser suites each passed (**55 passed, 1 skipped**); the
closed-checkout route passed separately in production (**1 passed**). The
focused wording regression passed. Browser data stayed under `/private/tmp`.
This does not replace independent usability sessions, provider-backed report
reviews, or hosted-service verification.

## Unqualified borrowings and audited cash-flow statement replay — 14 November 2026

An evidence-mode replay of Turners Automotive Group's FY2026 annual report found
that the balance sheet's unqualified `Borrowings` line was being assigned to
long-term debt. The balance sheet uses a liquidity presentation and does not
state that line's maturity. Deterministic extraction now keeps generic debt
lines as `Debt component (maturity not stated)`; it classifies a generic line
as short-term or long-term only when an explicit statement section supplies
that context, and reserves `Reported total debt` for explicit source totals.
Credit and valuation tables show the separate component and calculate gross
debt from distinct extracted debt components. At the time of this 14 November
replay, the extraction path did not import the report's Note 8.2 maturity
schedule, so that generated credit paper asked the reviewer to reconcile
against the note and debt schedule. The 15 November follow-up above records
the subsequent implementation and compilation check.

The official report's balance sheet (printed page 47; authorised 25 June 2026)
shows borrowings of NZD $586.322m for FY2026 and $446.059m for FY2025, plus
separate lease liabilities of $20.065m and $22.120m. AccountIQ's extracted
debt-component proxy sums those separately extracted debt-related lines to
$606.387m and $468.179m.
The balance-sheet page itself prints “for the year ended 31 March 2026” under
its statement heading; AccountIQ preserves that source wording, while the
amounts are point-in-time balances at the year-end date.

Cash-flow rows tie to the audited statement (printed page 48): FY2026 operating
cash flow was NZD ($74.981m), investing cash flow ($38.521m), financing cash
flow $111.706m, and net cash movement ($1.796m). FY2025 figures were $33.457m,
($30.030m), $1.089m and $4.516m. Both years' three activity totals reconcile
to net cash movement; FY2026 also reconciles to the balance-sheet cash change
from $22.039m to $20.243m. The generated 20-page technical credit-paper PDF
includes the extracted historical cash-flow table and the unsplit debt caveat.
This is a listed, diversified group's report used only as an extraction and
compilation fixture, not an SME borrower assessment.

Focused parser, reconciliation, readiness, credit-prompt, financial-model and
valuation-table tests passed (**201 passed**). The evidence-mode report replay
passed source tie-outs, report-content checks, HTML quality checks, and
browser/PDF delivery. The full backend suite passed (**921 passed, 1 skipped**);
frontend typecheck, lint and production build passed. A focused browser test
confirmed the scenario pre-fills the maturity-unspecified debt component,
shows its warning and saves/reruns the cash-flow model (**1 passed**). Browser
test databases and uploads stayed under `/private/tmp`.

Source: [Turners Automotive Group FY2026 Annual Report](https://www.turnersautogroup.co.nz/wp-content/uploads/2026/06/Turners-Annual-Report-2026_electronic.pdf).

## Full owner/adviser browser regression — 14 November 2026

The complete Playwright suite passed in development and standalone production
(**55 passed, 1 skipped in each run**). The skipped closed-checkout journey was
run separately against production and passed (**1 passed**) with checkout
closed and test-only registration enabled. Coverage includes owner/adviser
workspaces, business switching, financial statement upload/reuse/review,
valuation and credit intake, scenario persistence, report review and recovery,
keyboard use, and mobile layouts. Test databases and uploads were isolated
under `/private/tmp`. These synthetic local runs do not establish behaviour on
the deployed service, first-time user acceptance, provider-backed output
quality, or lender suitability.

## Closing working-capital balance in scenario results — 14 November 2026

The editable three-year cash-flow scenario calculated a closing operating
working-capital balance for each year but showed only the year-on-year change.
Owners and advisers can now see the projected closing balance alongside that
cash-flow change, and the form explains that it carries into the following
year's calculation. Backend calculation and browser tests cover the first two
forecast years. The scenario remains separate from report compilation and is
still a selected-balance-sheet screening model. Older saved inputs remain
available; if their saved calculation lacks the new balance output, AccountIQ
asks the user to rerun it instead of silently showing incomplete results.
Full backend tests passed (**913 passed, 1 skipped**); focused scenario tests
passed (**12 passed**); the production browser scenario passed (**1 passed**),
and frontend lint, typecheck and production build passed.

## Debt-and-cash readiness wording — 14 November 2026

When both existing debt and cash need confirmation before the equity bridge,
the readiness panel previously said “One confirmation needed”. It now says
“Balance confirmation needed” while the heading names both balances. The
focused E2E checks that copy alongside the required debt and cash fields.

The Chromium regression passed against development and standalone production
(**1 passed each**). Frontend lint, typecheck and production build passed.

## Private-pilot verification refresh — 14 November 2026

The current pilot verifier had become stale as customer registration was
closed by default and valuation generation now requires current cash/debt
confirmation plus supported private-company beta evidence. Its test setup now
creates a fictional operator only inside an isolated verification database,
authenticates through the ordinary login route, keeps public registration
closed, supplies cash/debt from its own latest synthetic balance sheet, and
describes a specific fictional collision-repair activity. Secure cookies are
disabled only for the local HTTP TestClient process.

The current private-pilot flow passed with demo/E2E disabled: two synthetic
statement PDFs were extracted, six overlaps were resolved, and a 37-page
valuation was generated. Regular user downloads were blocked before release,
release was blocked without payment evidence, every operator-preview page had
the unreleased watermark, and the released fictional PDF retained its
synthetic label on every page. No live payment, client message or public access
was used. Evidence is retained in
`output/verification/20261114-pilot-market-readiness-retest-r7/`.

Structured-content, rendered-HTML and PDF audits passed with zero issues. The
cover, historical financial/ratio page and closing pages were visually
reviewed; no clipping or overlap was found.

Focused auth, pilot, operator and private-beta tests passed (**77 passed**);
the full backend suite passed earlier on this code version (**913 passed,
1 skipped**). This verifies private workflow controls and report-generation
plumbing with fictional accounts, not professional review, client usefulness,
live paid delivery or market readiness.

## Annual statement-period display and real-account replay — 14 November 2026

A replay of Wayne Scott Panelbeaters' original signed 2023–2025 statements
found that one annual P&L could be shown as “mixed source periods”. The 2025
P&L spans two pages: one has the exact year-end heading and continuation lines
retain only the year. The extractor also carries compatible headings in a
combined source label. Report display now expands that retained label and uses
the annual heading only when the source labels agree on period. It continues to
show a mixed-period warning for different year ends and annual/interim mixes.

The application-route replay completed upload, extraction, financial review,
valuation, credit paper, browser HTML and PDF delivery. Both the financial
performance and ratio tables display **For the year ended 31 March 2023/2024/
2025**. FY2025 EBITDA ties to the signed accounts at **NZD $407,518** (PBT
$288,028 + depreciation $119,481 + finance cost $19 − interest income $10);
the older **$407,499** amount does not appear. The balance-sheet identity ties
at **$1,383,690 assets = $1,101,599 liabilities + $282,091 equity**. The
generated valuation is 37 pages and the credit paper 20 pages; both rendered
HTML audits passed, and the changed historical statement/ratio page was
visually inspected.

No cash-flow statement periods were extracted from these statements. The
credit paper discloses that gap and does not claim historical cash generation.
AccountIQ's editable three-year cash-flow scenario remains a separate
assumption-driven screening model; it does not feed valuation or credit
compilation and is not a full three-statement forecast.

Focused valuation, financial-metric and report-validation tests passed (**164
passed**); the full backend suite passed (**913 passed, 1 skipped**). The fresh
evidence-mode report replay passed with status `passed`;
its artifacts and source PDFs are retained in
`output/verification/20261114-wayne-period-label-fix-r3/`. This validates the
period display and compilation against these statements, not unseen SME
formats, provider-backed output, independent user acceptance, or lender
readiness.

## Financial source-page navigation — 14 November 2026

Financial review links now jump to a PDF page when statement, exact source
label, and period identify one safely. When repeated labels remain ambiguous,
the value still opens its source document without guessing a page. Page
fragments are enabled only for PDFs; worksheet and Word extraction positions
are not PDF page numbers. Customer-confirmed reclassification keeps the PDF
source marker. Regression coverage exercises the three-statement PDF ingestion,
duplicate-label ambiguity, reconciliation source selection, and browser links.

Focused backend checks passed (**127 passed**), and the full backend suite
passed after the PDF-only page-link guard (**909 passed, 1 skipped**). The full
development and standalone-production browser suites both passed after the
guard (**55 passed, 1 skipped each**); the normally skipped closed-checkout
journey also passed separately in both modes (**1 passed each**). The
production run rebuilt the app successfully. E2E databases and uploads stayed
under `/private/tmp`. These local synthetic journeys do not substitute for
first-time owner/adviser feedback, provider-backed reports, or a deployed
service review.

## Report-status recovery after a service error — 14 November 2026

A failed status request previously left the owner seeing a normal preparation
message without knowing whether the report was still progressing. The status
page now says when it is checking for the first response, explains temporary
status outages, confirms the application remains saved, keeps retrying
automatically, and offers a manual status check. The same notice is shown while
a generated report awaits professional review.

Verification: focused outage/recovery browser regression passed (**1 passed**);
full development and standalone-production browser suites each passed (**55
passed, one skipped**). Frontend lint, typecheck and production build passed.
Browser data used isolated temporary databases and upload directories.

## Owner/adviser browser revalidation — 14 November 2026

The full frontend E2E suite passed against both the development frontend and the
standalone production build (**55 passed, 1 skipped in each run**). The
closed-checkout route that is skipped by default passed as a focused test in
both development and production (**1 passed each**). These journeys cover the
workspace, adviser use across multiple businesses, statement upload and reuse,
extraction/reconciliation warnings, valuation and credit intake, report view,
public offer/sample pages, keyboard navigation, and mobile layouts. Frontend
lint, typecheck, and the production build passed. Tests used isolated temporary
databases and upload directories.

This confirms automated local behaviour for the current worktree. It does not
provide first-time owner/adviser feedback, provider-backed generation, or
evidence from the deployed production service; those remain open before a broad
market launch.

## Evidence mode for businesses without public links — 14 November 2026

Owners using the no-provider evidence path can either supply a public business
link or explicitly confirm that none is available. The source field is
optional; an unacknowledged empty source scope remains blocked. When no link is
available, valuation and credit papers say that company background was not
independently researched and limit it to the uploaded statements and owner
answers. Evidence mode still does not perform open-web discovery.

An isolated replay of an original three-statement business pack completed
financial review, valuation and credit generation, browser rendering and PDF
delivery with no public business link. Neither paper retained company
background facts, and both disclosed that no public source was supplied.
Re-uploading the same statements reused 48 confirmed line classifications.
This replay validates this source-scope path and these statements; it does not
establish accuracy on unseen business accounts.

Verification: evidence research and wizard endpoint tests passed (**102
passed**); the full backend suite passed (**908 passed, 1 skipped**); full
development and standalone-production browser suites each passed (**54 passed,
1 skipped**); frontend lint, typecheck and production build passed. Real-account
replay files and E2E databases stayed under `/private/tmp`.

## Statement extraction stress test — 14 November 2026

A replay against a complete official NZ annual report exposed three reading
errors in the deterministic PDF fallback: a historical chart labelled in $M
could override financial-statement units in $'000; unrelated older years could
become the report's period list; and a statement page with a conflicting stale
PDF text layer was not OCR-replaced. The fallback now prioritizes a report-wide
rounding statement and financial-statement headings for units, derives period
metadata from extracted statement rows, and retries statement pages with OCR
when their headers contain conflicting years. Regression tests cover each
collision and the OCR replacement path.

The test source was Turners Auto Group's annual report for the year ended
31 March 2026, dated 25 June 2026 ([official report PDF](https://www.turnersautogroup.co.nz/wp-content/uploads/2026/06/Turners-Annual-Report-2026_electronic.pdf); [official annual and interim reports page](https://www.turnersautogroup.co.nz/annual-interim-reports/)). AccountIQ read the
statements as NZD thousands for FY2026 and FY2025, extracted 9 P&L, 10 balance
sheet, and 4 cash-flow rows, and passed the balance-sheet and cash-flow
movement tie-outs for both years. Focused parser/ingestion tests passed (**23
passed**); full backend suite passed (**906 passed, 1 skipped**).

This is one listed, multi-segment company's report and a parser/layout stress
test. It does not establish accuracy on unseen SME compilations, scanned packs,
or other statement layouts. Owners and advisers should still check extracted
figures against each source statement before using a valuation or credit draft.

## Cash-flow scenario shortfall warnings — 14 November 2026

The editable three-year cash-flow scenario now flags each projected year where
cash available for debt service is below entered interest and principal or
closing cash falls below zero. A scenario without these flags still states that
it does not confirm the business can meet actual obligations. Regression tests
cover both the calculation and owner-facing browser output. The scenario is
saved in the private application draft and separate from valuation and credit
report compilation. Focused
scenario/backend endpoint checks passed (**14 passed**); the full backend suite
passed (**904 passed, 1 skipped**); the browser scenario passed (**1 passed**);
frontend lint, typecheck and production build passed.

## Closed-access next step — 14 November 2026

When a signed-in owner reaches the wizard while checkout is closed, the page now
offers a direct route to the private pilot proposal. That page explains the
draft status and lets the owner inspect the fictional sample. Proposed fees are
still presented separately, and no account registration, intake, payment or
public offer was enabled. A focused Playwright regression exercises this route
with checkout disabled and test-only registration enabled.

## Duplicate-upload safety and statement replay — 14 November 2026

Uploading identical statement bytes now reuses the existing document and
extraction, including when the user selects a different filename. A revised
file with the same filename is saved as a separate version, preserving the
original source and its extracted rows. Failed and abandoned pending uploads
can be retried cleanly. Backend regressions cover duplicate, revised-file, and
retry cases; a partial unique index and insert-race recovery handle simultaneous
identical submissions. When a saved statement is reused, the wizard now names
the file and tells the owner to review the extracted figures before continuing.

An isolated local replay of original business statements passed source tie-outs,
valuation and credit generation, browser output, and PDF delivery. Re-uploading
the same files reused five confirmed classifications. A separate replay of
three real business packs passed all expected financial tie-outs and produced
three credit papers; repeat uploads reused 29 confirmed classifications across
the packs. Those packs yielded no extracted cash-flow statement rows. The
valuation path was not run for those three cases because they lack reviewed
industry selections. Website background was not asserted because no supported
facts were retained in these runs. The report-check script now decodes escaped
HTML punctuation and accepts format-specific PDF text expectations for
multi-column tables; the valuation page was visually checked.

AccountIQ already includes historical period-matched balance-sheet and cash-flow
indicators, plus an editable three-year cash-flow scenario with explicit
opening balances and assumptions. That scenario does not feed report
compilation. These three SME statement packs did not contain a complete
cash-flow statement, so extraction from comparable small-business packs remains
unverified. A later 15 November replay successfully extracted and tied cash-flow
totals from Turners Automotive Group's audited annual report through the credit
paper route. That listed-company fixture confirms a real source document path;
it does not establish coverage of typical SME cash-flow formats. Synthetic
text-PDF and OCR-PDF tests also cover cash-flow extraction.

Verification: upload endpoint regressions passed (**10 passed**); the full
backend suite passed (**902 passed, one skipped**); frontend lint, typecheck and
production build passed; development and standalone production browser suites
each passed (**53 passed**), including the duplicate-upload notice. This is
automated evidence from three real credit cases and one valuation case, not
broad customer accuracy or professional sign-off.

## Workspace navigation and report status — 8 November 2026

The owner/adviser workspace now links to **My reports**, making the account's
full report history reachable without going through the report wizard. It also
shows owner-facing status wording and a **View latest report status** link for
unfinished reports. Regressions follow the history link, return to a report
awaiting payment, and confirm no horizontal overflow at 320px.

Verification on the current worktree: backend **898 passed, 1 skipped**;
frontend lint, typecheck and production build passed. Full development and
standalone-production Playwright suites each passed **51 tests** before the
workspace changes. The account/workspace suite passed **7 tests** in both modes
afterward; the history click-through passed in both modes, and the new 320px
payment-status case passed against the standalone production build. These are
automated local checks with synthetic data. They do not establish independent
owner/adviser usability, professional sign-off, live payments, or hosted
production readiness. Public registration and checkout remain closed pending
the commercial and operating decisions in `docs/pilot/READINESS.md`.

## Exact-date report aggregation and quarterly NZ refresh — 8 November 2026

Testing exposed a remaining balance-sheet boundary flaw: two source dates can
normalize to the same fiscal year, so per-line "latest FY" selection could
still combine cash, debt and operating balances from different statements.
Valuation readiness, valuation balance-sheet tables and credit-paper debt/net-
debt calculations now share one latest exact-date snapshot. Values from older
dates or without a matching date stay unavailable, with an explicit warning in
the generated report and owner readiness checks.

The current immutable market snapshot is
`nz-market-intelligence-2026-q4-2026-11-08-r3`. Its migration indicator uses
the exact provisional estimate (20,503 people) and the revised Stats NZ
year-ended monthly chart through August 2026; that chart now includes June and
July and corrects revisions to the earlier displayed months. It adds a
September 2026 goods-trade balance and 12 months of actual exports, imports and
balance. The report retains the FOB/CIF distinction and identifies the series
as goods-only, actual and not seasonally adjusted. The eight BFD sector series,
rolling totals and changes were checked against the official June 2026 CSV.
ECE scale remains based on exact 2025 census measures; broad Education and
Training sales is explicitly a low-fit comparator. The prior snapshot files
remain unchanged, and `output/html/sector-research-library-review.html` was
regenerated from the new current snapshot.

The prompt context keeps only sources relevant to the included indicators and
matched sector to remain below its size bound; the full URLs and provenance
remain in the snapshot and report source table. Verification: the requested
market-intelligence and sector-library suite passed (**21 passed**), the full
backend suite passed (**898 passed, one skipped**), and `git diff --check`
passed. The only warning was Starlette's `httpx` test-client deprecation.
September migration, the national population estimate, October trade,
September BFD and September GDP were scheduled for 12 November, 17 November,
19 November, 8 December and 17 December respectively, all after this snapshot's
8 November as-of date. No 2026 ECE census factsheets or next publication date
were available. This source-layer refresh does not constitute an additional
browser run or fresh real-business statement replay.

## Mixed-currency statement integrity — 7 November 2026

The financial review could previously combine statement lines without confirming
that they used the same currency. EBITDA bridges, standard financial ratios,
balance-sheet checks and cash-flow tie-outs could therefore produce misleading
results for mixed-currency packs. AccountIQ now withholds calculations when their
inputs do not share a currency, rejects non-NZD or mixed-currency packs before
valuation or credit generation, and tells the owner to provide statements
translated into NZD. Original amounts remain visible with their source currency.

Verification on this worktree: **845 backend tests passed, one skipped**; the
standalone production browser suite passed (**43 passed**), including a mixed-
currency warning and disabled-continuation case. Frontend typecheck, ESLint and
production build passed. These checks validate the rules and owner flow; they do
not establish currency metadata extraction accuracy for new customer files.

## Offer and in-app access wording — 7 November 2026

The public offer says new work follows an agreed engagement, checkout is not
open, proposed website fees are not charges, and human review depends on the
agreed scope. The signed-in report picker previously called both valuation and
credit "Self-serve now". It now labels each "By arrangement" and shows an
accessible report-access note with a link to proposed scope and pricing. The
link opens in a new tab so the in-progress application remains available.

Verification on the current worktree: the targeted desktop/mobile browser check
passed (**3 passed**); the full development suite passed (**41 passed**) and the
full standalone-production suite passed (**41 passed**). Frontend typecheck,
ESLint and production build passed. E2E used temporary data and alternate local
ports. This reconciled the copy; it did not make payment or report generation
available to ordinary users.

## Closed-by-default valuation payment and review path — 7 November 2026

Valuation checkout now requires an explicit enable flag, Stripe API and webhook
keys, an operator-approved integer price, a public application URL, and a public
terms URL/version. No price or key defaults are embedded. The authenticated
wizard and report-generation API both fail closed while checkout is off; direct
generation remains available only to operators and isolated tests. Bank Credit
Paper remains an operator-arranged report.

Paid valuation fulfilment requires a verified webhook event for a Checkout
Session whose owner, report, amount, NZD currency, test/live mode and metadata
match the stored purchase. Completed-but-unpaid sessions do not generate
reports. Successful paid reports enter the existing human-review gate, so HTML
and PDF delivery stay blocked until the reviewed version is released. E2E mode
uses a labelled zero-price fake payment and never contacts Stripe.

Verification on this worktree: **821 backend tests passed, one skipped**; all
**42 development Playwright tests passed** on isolated ports with temporary DB
and data paths; TypeScript and ESLint passed. Checkout credentials were mocked
in backend tests; no Stripe API or live payment was exercised. Proposed offer
terms remain unapproved and checkout remains closed by default.

## Closed account creation and clearer report history — 7 November 2026

When checkout and customer intake are closed, account creation now defaults to
closed as well. The login page explains that existing users can sign in while
new access follows an agreed engagement; the registration API enforces the same
rule. Local demo and isolated E2E access remain available. The account report
history now distinguishes awaiting payment, payment not completed, paid and under
professional review, ready to read, and needs attention. Unsupported "affordable"
wording was removed from marketing metadata and the homepage.

Verification on this worktree: **824 backend tests passed, one skipped**; the
**42-test standalone production browser suite passed**; typecheck, ESLint and
production build passed. A separate closed-access browser smoke confirmed the
sign-in-only UI and direct registration rejection (403). A temporary synthetic
account also showed awaiting payment, payment failure, paid review, ready and
report failure states correctly. No live payment or provider-backed report was
tested.

## Current worktree regression — 7 November 2026

Production-mode browser testing found that a partial cash-flow extraction could be
labelled ready, allowing the wizard to say the cash movements reconciled even when
statement lines were missing. The review now treats missing lines and reconciliation
warnings as incomplete, displays both warnings and issues in the owner journey, and
keeps report preparation available with those gaps visible. A regression checks the
owner-facing message using an isolated browser fixture. Credit papers now also carry
a Python-computed historical cash-flow table with matched source periods, missing-line
labels, cash-conversion context and reconciliation variances; generated output is
checked against that table before completion.

The same audit found that balance-sheet completeness ignored missing core categories,
and component-total mismatches could appear as a clean review. The review now remains
incomplete while required classifications are missing, totals differ beyond tolerance,
or unclassified lines remain. Reported zero component values still receive reconciliation
checks. The report picker shows both warnings and accounting identity issues instead of
presenting the uploaded balance sheet as fully classified. Report preparation remains
available with the gaps disclosed.

The valuation financial-ratio schedule now includes same-period current and quick ratios
and total liabilities / equity alongside profitability and growth measures. It leaves
missing or mismatched-period inputs unavailable, marks leverage N/M for non-positive
equity, preserves a negative equity sign in the balance-sheet summary, and does not
calculate revenue growth across a missing fiscal year. The prompt defines these measures
and prohibits unsupported peer comparisons or treating them as lender covenants.

Verification on the current worktree: backend **774 passed, one skipped**; frontend
typecheck and production build passed; production-mode browser suite **34 passed**,
including the partial-cash-flow and balance-sheet cases and mobile checks. The
balance-sheet browser regression passed again after the zero-value check change. These
tests use the isolated E2E database and controlled fixtures; they do not establish OCR accuracy on
new customer documents. ESLint did not complete in this environment: the full and
targeted runs did not finish, and scoped debug output stopped during Next.js config
loading, so the lint gate is unverified. The independent
first-time-user study, provider-backed report quality, professional sign-off and
lender acceptance remain open.

## Credit balance-sheet period alignment — 7 November 2026

The credit model could disclose that extracted balance-sheet rows had different
dates while still combining the latest value for each row. Net debt, operating
working capital, NTOA and borrowing-base support could therefore mix reporting
periods. Combined balance-sheet measures now use only the latest dated snapshot;
individual source lines retain their own periods, and missing same-date inputs
remain unavailable. A regression reproduces the mixed-date case and confirms
that the affected calculations are withheld.

A fresh no-provider replay of the three signed Wayne Scott Panelbeaters annual
statements generated and delivered a 36-page valuation and 19-page credit paper.
All displayed balance-sheet measures used FY2025: cash NZD $234,089, receivables
$289,530, stock $5,000, fixed assets $583,672, payables $325,259 and short-term
debt $738,313. The derived FY2025 measures were operating working capital
NZD ($3,605), NTOA $580,067 and a $511,484 illustrative borrowing-base proxy.
These are screening proxies, not collateral valuations or additional borrowing
headroom. The papers used EBITDA of $407,518 and explicitly limited coverage to
the proposed facility. No cash-flow statement was extracted, so historical cash
generation and cash-flow coverage remain unavailable.

The run verified source tie-outs, report HTML/PDF delivery and reuse of 18
confirmed classifications on repeat upload. Website retrieval returned no facts
in this restricted environment. The standalone verifier now checks case-specific
expected and forbidden text in stored content, rendered HTML and extracted PDF
text; positive and negative controls passed against these retained artifacts.
Focused credit/report tests passed (**84 passed**); the full backend suite
passed (**846 passed, 1 skipped**). This real-account run used the deterministic
evidence engine with provider calls and email disabled; it does not establish
provider-backed output quality, unseen-document OCR accuracy, professional
sign-off or lender acceptance.

## Production owner/adviser journey regression — 7 November 2026

The standalone production build passed **43 Playwright cases** on isolated data.
Coverage included account onboarding, owner/adviser workspaces, switching
businesses while preserving answers, saved-statement reuse, mobile navigation,
report-access disclosure, extraction and reconciliation warnings, adaptive
valuation and credit intake, safe report viewing, and operator review/release.
The full backend suite passed (**846 passed, 1 skipped**); ESLint, TypeScript
typecheck and the production build passed. TypeScript is configured to ignore
only duplicate Next-generated ` 2.ts` conflict copies while keeping canonical
`.next/types` files in the check. A negative-control run reintroduced three
duplicate files and typecheck still passed. E2E storage used `/private/tmp` and
was removed after the run.

These are local checks. They do not establish a hosted production deployment,
live checkout, provider-backed report quality, independent first-time-user
usability, professional sign-off or lender acceptance.

## Follow-up assessment — 3 October 2026

The upload-to-report workflow has been exercised for valuation and credit. This establishes
working draft production, not unconditional client readiness or measured ease of use for
first-time users. No independent first-time-user usability study has been performed.

The valuation report 5 recorded below is **superseded** by corrected report 8 after the
private-company total-beta correction. The current valuation evidence is in
`output/verification/20261002-private-beta/` (40-page PDF and passing browser record).
That run reused the original ingested accounts; it was not a second fresh OCR run.
Credit report 6 remains the verified 23-page screening output. Both runs used evidence
mode, unknown private management facts and illustrative credit terms. They do not
establish live external AI-provider performance or actual borrower suitability.

Remaining information-sufficiency work:

- Valuation: confirm industry fit, normalisations, forecast support and relevant market
  assumptions. In evidence mode, the risk-free rate, equity risk premium, forecast and
  terminal assumptions, marketability adjustment and multiple range include disclosed
  model conventions; they are not all independently researched transaction evidence.
- Credit: collect and reconcile the full existing-debt repayment schedule, tax, capex,
  working-capital cash needs, current trading and security evidence before presenting a
  lending recommendation. Current coverage tests the proposed facility using EBITDA;
  it is a screening proxy, not all-debt cash-flow coverage.
- Both: add case-specific follow-up questions and an evidence-completeness review before
  reliance. Several missing documents are currently conditions listed in the output,
  rather than evidence collected before generation. A short initial form alone does not
  prove that sufficient information has been gathered.

This review found that failed valuations hid the safe backend failure reason and only
offered retrying the same inputs. The wizard now displays that reason and lets users
review details with their saved accounts and answers. It rechecks source conflicts before
returning to intake. Wording no longer promises that five answers always suffice; it
identifies the valuation as a draft with assumptions to review.

Verification for this correction: typecheck, lint and production build passed. All 11
wizard browser cases passed across the initial run (nine passes) and a targeted rerun
of two checks after fixing an ambiguous test selector. The new recovery check simulates
an unresolved-industry failure, then uses real saved drafts and financial review to
verify preserved answers, the same source IDs, a changed industry surviving refresh,
and submission of the correction. This regression uses E2E fixtures and controlled
failure responses; it is separate from the real-account evidence above. Logs are in
`output/verification/20261003-ux-recovery/`.

## Scope and environment

Test the application as a business owner, including real multi-year account ingestion,
financial review, business questions, report generation, PDF delivery and returning later.
Use an isolated SQLite database and storage; demo mode, E2E fixture mode, outgoing email
and commercial AI calls are disabled for the real-account acceptance run.

A fresh holdout from the authorised OneDrive contains three scanned annual statements
(70 pages, five overlapping financial years). Original files and source hashes are kept
under ignored `tmp/real-accounts-verification/ux-20261002/`. Private evidence and outputs
are under ignored `output/verification/20261002-ux-audit/`.

Management answers in this test are explicitly unknown. Credit terms are an illustrative
test scenario, not a client's borrowing instruction. Public business context is fetched
from the actual company website. No private financials are placed in the public sample.

## Defects found and changes

- The scanned profit-and-loss format combined money and percentage columns and used
  “Statement of Financial Performance”. Extraction now recognises this heading,
  separates percentage cells, handles wrapped pre-tax profit labels, and retains loss signs.
- OCR could read a thousands separator as a decimal point. Correction requires the
  exact comma-formatted amount elsewhere on the same source page.
- OCR could lose a dash or read it as `=`, shifting a value to the wrong year.
  The OCR reader now retains word positions and uses detected year/percentage column
  locations to keep unavailable cells in their original columns.
- Owners could not see a compact financial summary or open source statements from the
  allocation review. The review now shows key figures, with latest years first, and
  authenticated links to original files and source pages.
- Refreshing lost the application. Drafts now persist on the server within the user's
  account, including source IDs, source choices and intake answers. Save failures are
  visible and can be retried. Files not yet uploaded must be selected again.
- Generated reports were absent from the account page. “My reports” now lists owned
  reports, with preparation/review status and a route back to online/PDF delivery.
- Report links were buried below explanatory material. They now appear first when ready.
- Selecting an invalid additional file discarded valid selected files. Existing selections
  are now retained.
- The real five-year financial table overflowed mobile screens. Tables now scroll within
  their containers and financial guidance stacks on small screens.
- Same-named account lines in different sections had identical accessible labels.
  Allocation controls now identify their accounting context.
- Website-wide theme classes could hide the entire client page. Structural page containers
  now remain readable; explicit service lists are adapted into attributed background with
  retained source text and URLs.
- Preparing a second report required another upload. The completed-report screen now
  reopens the same owned accounts and retains confirmed classifications and answers.
- The credit model could imply spare borrowing capacity while testing only the proposed
  facility. It now withholds additional headroom when existing debt is present or unknown,
  shows extracted borrowings (including a lower bound for incomplete debt categories),
  and labels coverage as a facility-only EBITDA proxy before tax, capex and working capital.
- Customer screens exposed provider configuration and promised email even when it was
  unavailable. The journey now explains evidence and saved report access instead.

## Verification record

- Backend: 638 passed, one skipped after the final credit-scope correction. The 112
  focused report-generation/rendering checks also passed.
- Frontend: typecheck, lint and production build passed.
- Browser regression: all 28 cases passed across the final run and two targeted reruns.
  The initial run passed 26; one failure was an existing test-admin account in a reused
  database and one was a local timeout. Both passed using a fresh disposable database
  and the unchanged production build copied to a temporary local folder.
- Retained-source regression: key financial figures from the five earlier example files
  match the previous accepted extraction. This replay tests parsing, not a new OCR run.
- Real-account browser acceptance: the genuine uploaded and OCR-processed files were
  retained while defects were repaired, then the saved application was resumed through
  the browser to generate both report types. No mocked routes, seeded financial rows or
  simulated research are used for this run. Final output audit is recorded below.

## Final output audit

The final browser run passed with valuation report 5 (36 pages) and credit paper 6
(23 pages). Both were generated in evidence mode with demo and E2E fixtures disabled.
The run verified original statement access, financial summary values, mobile layout,
18 confirmed account mappings, saved valuation answers after refresh, reuse of the
same accounts for credit, report history, HTML viewing and actual PDF downloads.

A separate read-only audit compared all five years of valuation revenue and net profit,
seven balance-sheet/debt values, and the credit history against source-checked values.
It verified retained website fact/source pairs, explicit acceptance-test context, and
existing-debt qualifications in the credit summary, coverage and recommendation.
Both PDFs were visually inspected, including background, financial tables, valuation
cover, credit coverage and recommendation pages. No clipping was observed on those pages.

Private artifacts: `output/verification/20261002-ux-audit/browser-accepted/` contains
`valuation_advisory.pdf`, `bank_credit_paper.pdf`, screenshots and the passing browser
record. `final-output-audit.json` records report IDs, page counts and SHA-256 hashes.
Earlier unsuccessful output IDs are test history and are not the accepted artifacts.
The local runtime uses the verified standalone build copied outside the synced folder;
production deployment and checkout were not changed.

## Owner-facing balance-sheet and cash-flow model — 7 November 2026

The statement review now pairs source-linked reported figures with a deterministic
historical analysis model. The owner can review profitability, growth, current and
quick ratios, liabilities / equity, balance-sheet component reconciliations, extracted
operating / investing / financing cash flows and cash-flow reconciliation. Cash
conversion is labelled as operating cash flow / net profit, not debt-service coverage.
Missing or mismatched inputs remain unavailable, and the view does not present
historical indicators as a forecast, lender covenant or peer benchmark. When no
cash-flow statement period was extracted, it asks for a statement or supported cash
budget instead of inferring cash generation.

The model now also calculates net working capital, cash/current liabilities, gross and
net debt, debt/EBITDA, operating cash flow/EBITDA and operating plus investing cash
flow. It requires both short- and long-term debt lines (or a reported total debt line),
keeps periods separate, and withholds combined metrics when statement currencies do
not match. The operating-plus-investing subtotal is not labelled free cash flow. A
regression check found that the EBITDA bridge accepted grouped report rows but not
the flat reconciled rows used by the owner review; it now supports both formats while
preserving legacy period labels for the report pipeline.

Verification on 7 November 2026: **835 backend tests passed, one skipped**; focused
market-intelligence and sector-library tests passed (**18 passed**); production build,
typecheck and ESLint passed; and all **42 Chromium/mobile E2E checks passed** on isolated
temporary data. After adding per-metric source currency, the focused model/wizard
regressions passed (**93 passed**) and the targeted owner-view browser check passed.
OCR classification quality on new customer statements still requires review against
those source documents.

Authentication configuration was also tightened: authenticated startup requires a
32-character signing key, local demo sessions use a generated key, session cookies
default to Secure, and raw database errors, the local `.env` path and unsupported model
settings are no longer returned or persisted. The HTTP-only E2E/local demo scripts set
their local cookie mode explicitly. These changes are covered by auth/settings
regressions; live deployment configuration still needs its own HTTPS and secret setup.

## What the evidence supports

The application's learning data contains financial-label classifications, including
user-confirmed mappings scoped to the account and accounting context. This does not train the underlying AI model. The separate curated macroeconomic and
sector context is not a verified transaction-comparables database.

Evidence-mode reports use the uploaded accounts, supplied business answers and retrieved
public URLs. Valuation assumptions and unavailable independent market benchmarks remain
disclosed. A functioning report workflow is not independent professional sign-off or
a lending approval; the reports still require review before reliance.

## Credit cash-flow reporting follow-up — 2026-11-07

The credit paper previously described historical operating cash flow as if it had been
shown even when no cash-flow statement period was extracted. The report now includes an
exact two-column status table for this case, states that historical cash generation and
cash conversion cannot be analysed, and asks for statements or a supported cash budget.
The detailed historical table remains period-based when cash-flow data is available.
Generation validation requires either table to match the deterministic model output.
Evidence-mode and local-demo repayment wording now disclose the same source limitation.

The real-account replay used three years of scanned signed financial statements with
evidence mode enabled and demo mode disabled. Valuation and credit browser/PDF reports
completed (36 and 18 pages). The extracted source review contained no cash-flow statement
periods; the credit narrative, borrower repayment source and delivered PDF all showed the
unavailable status. Website background facts were not retained in this local run, so
business context remains limited to the uploaded statements and management intake.
The separate real-account rerun also confirmed reuse of 18 confirmed account mappings.

Verification after the correction: 161 focused report tests passed; the full backend
suite passed with 777 passed, one skipped and one Starlette/httpx deprecation warning.
Frontend typecheck and production build passed. Full ESLint passed against the matching
source and lockfile in an unsynced temporary copy, and lint of the added account tests
passed there. The production Playwright suite passed all 35 tests, including new checks
for a first-time user's empty account and the saved-report return path. `git diff --check`
passed. Real-account artifacts are in
`output/verification/20261107-wayne-cashflow-gap-final/`.

## Owner/adviser businesses workspace — 7 November 2026

The signed-in owner/adviser now has one account-scoped place to review businesses,
statement readiness, and each business's latest report. Ready statements can be
reused without upload; a new application can be started with the business name
prefilled; and a ready report can be reopened. Processing or failed uploads have
separate statuses and are excluded from the ready-statement action. Workspace and
document APIs filter by the authenticated account, and a cross-account document
lookup returns not found. Draft records now have a separate scope for each business,
so advisers can switch between client applications without replacing one another's
answers. Existing one-draft records migrate into the scoped store and the legacy
record remains available during migration.

Verification for the multi-business draft correction: the full backend suite passed
(**837 passed, one skipped**); the focused Chromium account/workspace suite passed
(**5 passed**) using isolated databases and local ports. Typecheck, lint and the
production build passed. This supports one adviser managing multiple businesses
with independent saved applications. Shared client/team access, independent adviser
usability, live provider-backed output and paid delivery remain unverified.

## EBITDA bridge completeness — 7 November 2026

A regression confirmed that net profit of $100,000 plus $10,000 depreciation and
$5,000 interest, with no tax input, was previously presented as $115,000 EBITDA.
That bridge was incomplete because net profit is after tax. The shared calculation
now leaves EBITDA unavailable when the source lacks required same-period inputs.
It also requires the depreciation and finance-cost lines when deriving from
operating or pre-tax profit. Explicit zero values remain valid inputs; missing
values are not treated as zero.

Valuation readiness now explains that a reported EBITDA figure or a complete
same-period bridge is needed before the DCF can proceed. The credit model displays
missing EBITDA and coverage as unavailable and does not present collateral-only
support as an overall borrowing-capacity result. This protects against false
precision when the statement pack is incomplete.

Verification: focused financial-metric, valuation, reconciliation, report-prompt
and wizard endpoint tests passed (**183 passed**); the full backend suite passed
(**786 passed, one skipped**). The production Chromium suite passed (**40 passed**),
including the new valuation-readiness explanation. Frontend typecheck, production
build and ESLint against an isolated source copy passed. The synced workspace ESLint
run stalled without diagnostics. These tests establish deterministic bridge and
presentation behavior; they do not establish OCR accuracy on unseen statements or
independent owner/adviser usability.

## Valuation period alignment and balance-sheet snapshot — 7 November 2026

Regression review found that a valuation could use revenue from a newer year than
its EBITDA, and combine balance-sheet lines from different reporting dates. A lone
current or non-current debt line could also be treated as the complete debt balance.
The model now selects the latest year with matching revenue and EBITDA, stops revenue
growth history at that base year, and blocks the report if no matching year exists.
The DCF shows its model year and working-capital source period. Balance-sheet details,
working capital and the debt/cash bridge use one dated snapshot; missing lines remain
unavailable. Debt needs a stated total or both debt components, otherwise the owner
must confirm the balance.

Verification: focused valuation, report and wizard tests passed (**232 passed**); the
full backend suite passed (**796 passed, one skipped**). The production Chromium and
mobile suite passed (**41 passed**), including the new readiness explanation and
owner/adviser flows. TypeScript, production build and ESLint against an isolated source
copy passed. One first browser run exposed a race in the admin test helper: it forced
the owner account from `/workspace` to `/wizard` before the server admin redirect
settled. The helper now waits for the admin destination; the admin case and full suite
pass. OCR accuracy on unseen statements and independent owner/adviser usability remain
open.

## Credit balance-sheet sign and disclosure — 7 November 2026

Credit report calculations and the compiled paper now preserve negative
shareholders' equity as a deficit and show period-labelled total assets, total
liabilities, equity, gross interest-bearing debt and net debt/net cash. A
regression checks the signed values in both deterministic model output and
compiled evidence-mode report content. The public synthetic credit sample was
regenerated and visually reviewed; it is clearly marked as fictional and not
for reliance.

Verification: the full backend suite passed (**847 passed, one skipped**); the
standalone production browser suite passed (**43 passed**); ESLint, TypeScript
typecheck, production build and `git diff --check` passed. These checks cover
calculation and presentation consistency for known cases; unseen statement
extraction, independent professional review and lender acceptance remain open.

## Cash-flow comparison period guard — 8 November 2026

The annual cash-flow review previously selected the nearest earlier balance
sheet cash even when that snapshot was more than one year old. It now compares
annual cash movement with the adjacent prior-year balance only. If that balance
is absent, it names the missing period. Explicit quarter/month source labels
are not treated as annual; the exact label is retained in the owner/adviser
tables and the annual balance comparison is skipped. The cash-flow statement's
own activity-total reconciliation continues independently. Backend regressions
cover a missing prior year and an explicitly quarterly period through both
reconciliation and the financial-review endpoint. The browser test checks that
the quarter label remains visible in source figures, calculated metrics and the
historical cash-flow table.

Verification: the full backend suite passed (**855 passed, one skipped**); the
full standalone production browser suite passed (**44 passed**). Frontend lint,
typecheck, production build and `git diff --check` passed. Period labels that
do not establish an annual duration remain un-compared to annual balance-sheet
cash and are explicitly warned.

## Interim P&L annualization guard — 8 November 2026

Explicit quarterly, monthly and year-to-date P&L figures are not annualized.
Valuation base selection and credit annual trend/debt-service readiness exclude
them. Report compilation removes these rows from annual schedules/calculations
while preserving source-period labels in the financial review, compiled cash-
flow table and report prompts. If interim figures are the only P&L evidence, the
financial review blocks both report types and requests annual accounts. If
annual figures are also present, readiness uses the annual figures and warns
about excluded interim results. The existing readiness panel displays the
warning and missing annual basis. Exact descriptive source periods remain
visible in valuation and credit schedules. When two statement periods normalize
to the same fiscal year but their source labels differ, the credit paper flags
the mismatch. Date-only P&L figures are excluded from annual readiness, ratios
and report models until the owner confirms the exact period label covers a
complete financial year. The confirmation is bound to the reconciled period and
label, saved with the application, and rechecked during report preflight. Once
confirmed, the report retains an owner-attestation caveat because the source
label alone does not prove full-year coverage. The wizard presents this choice
beside the extracted figures, with report continuation blocked while it remains
unconfirmed.

Verification at the time of the interim-period change: focused reconciliation,
valuation, credit-readiness, report-compilation and wizard-endpoint tests passed
(**224 passed**); the backend suite passed (**865 passed, one skipped**); and
the focused production browser suite passed (**20 passed**). After adding the
date-only confirmation flow, the focused backend suite passes (**228 passed**),
the full backend suite passes (**867 passed, one skipped**), frontend lint and
typecheck pass, and the full production browser suite passes (**46 passed**).
Broader unseen-statement extraction accuracy remains an open test area.

## Public pricing metadata consistency — 8 November 2026

The public page description said pricing was proposed and subject to agreement,
but its Open Graph description called the offering “Affordable”. The social
preview now uses the same qualified description as the page. A production
browser regression checks that both descriptions match and rejects unsupported
“affordable”, “low cost” or “best value” claims.

Verification: the focused production browser test passed (**1 passed**); the
full standalone production browser suite passed (**47 passed**); frontend lint,
typecheck and production build passed; and `git diff --check` passed. This fixes
the public claim inconsistency. Independent owner/adviser usability and an
approved public enquiry route remain open before wider acquisition.

## Financial-model source-period alignment — 8 November 2026

Testing found that quarterly operating cash flow and annual EBITDA could share
the same normalized fiscal-year key and produce a misleading cash-flow / EBITDA
ratio. Balance-sheet and P&L values with different statement end dates could
also be combined. Calculations now compare retained source-period labels and
explicit end dates before deriving EBITDA, working capital, debt, net debt,
leverage and cash-flow ratios. The credit-paper compiler now consumes the
checked cash-conversion result instead of rebuilding it from fiscal-year keys.
Source cash-flow amounts and valid same-quarter subtotals remain available;
mismatched calculations show “Not comparable” with their source periods in the
owner review and compiled credit table.

Exact statement headings such as “For the year ended 31 March 2025”, “For the
quarter ended 31 March 2025” and “As at 31 December 2025” now survive extraction,
database persistence and report-generation queries. Comparative periods without
their own printed dates are not assigned invented dates. A no-provider upload
integration fixture confirms that the quarterly cash-flow amounts remain visible
while quarterly operating cash flow is not divided by annual EBITDA, and that
leverage is withheld when the balance-sheet date does not match the annual P&L.

Verification: the ingestion, extraction, financial-metric, reconciliation,
wizard-endpoint and report-prompt suite passed (**178 passed**); market
intelligence and sector-library tests passed (**19 passed**); the full backend
suite passed (**880 passed, one skipped**); frontend lint, typecheck and
production build passed; and the full standalone production browser suite passed
(**47 passed**). These tests verify extraction handoff, period matching and
presentation on controlled cases. At this 8 November checkpoint, the supplied
Wayne Scott statements contained no cash-flow statement and one archived annual
report sampled was structurally unreadable. A later 15 November replay validated
cash-flow extraction and compilation against Turners Automotive Group's audited
FY2026 report; complete cash-flow coverage across small-business formats remains
unverified.

## Private pilot enquiry path — 8 November 2026

The public site previously explained that customer access was by arrangement,
but gave prospective owners and advisers no direct route to ask about the pilot.
The homepage and draft pilot page now show an enquiry link only when the
deployment is built with `NEXT_PUBLIC_PILOT_ENQUIRY_EMAIL`. The link opens the
visitor's email app with a scope-discussion subject; AccountIQ does not send or
store the enquiry. The page warns visitors not to email financial statements or
credentials and says secure intake is arranged separately. The example setting
is blank, and registration and checkout remain closed by default.

Verification: frontend lint, typecheck and production build passed. The public
marketing Playwright checks passed (**6 passed**) in production with a safe
`example.invalid` address configured. Production responsive checks passed
(**2 passed**) across 320, 390, 768 and 1,440 pixel widths. The enquiry
regression also passed with an invalid address (**1 passed**) and with an
explicitly blank address (**1 passed**); the blank production build was checked
to contain no test address. No email was sent. This provides a contact path once
an approved public address is configured; it does not open account creation,
accept records or approve the commercial offer.

## Scanned cash-flow statement integration — 8 November 2026

The no-provider upload integration now reads a generated three-page text PDF
through the actual `pdfplumber` extraction path, persists the P&L, quarterly
cash-flow and dated balance-sheet periods, and verifies the period-aware model
and compiled credit table. A separate image-only cash-flow PDF exercises the
actual Tesseract path: all four activity lines and the exact annual period are
persisted, the activity total reconciles, and the same amounts appear in the
credit paper's historical cash-flow table. Operating cash flow and operating
plus investing cash flow remain available in the financial model; the
cash-flow/EBITDA ratio remains unavailable when EBITDA was not supplied.

Verification: focused ingestion, OCR, extraction, model, reconciliation,
wizard and report tests passed (**181 passed**); the full backend suite passed
(**881 passed, one skipped**). These are synthetic statements rendered as PDFs;
they verify actual PDF/OCR plumbing and deterministic calculations, not accuracy
on unseen customer scans. The real-business sample accounts still do not
provide a complete readable cash-flow pack for a source-tied validation.

## Saved cash-flow scenario — 14 November 2026

The three-year scenario now saves its owner-entered assumptions and latest
calculated case in the private, resumable application draft. On restore, the
wizard checks the saved statement-basis signature against the currently
inferred P&L and balance-sheet basis. If those differ, it warns the owner and
does not apply the old assumptions or result. Editing an assumption clears
the prior result until the owner recalculates. The scenario remains separate
from valuation and credit report compilation.

Verification: private-draft ownership and scenario tests passed (**106
passed**); the full backend suite passed (**908 passed, one skipped**); the
browser regression confirmed round-trip after reload and withholding a case
when the statement basis changes; full development browser suite passed (**54
passed, one skipped); and full standalone-production browser suite passed (**54
passed, one skipped**). Frontend lint, typecheck, and production build passed.
These checks establish save/restore behavior and basis handling, not accuracy
on unseen businesses.

## Editable cash-flow scenario model — 8 November 2026

The wizard financial review now has a three-year scenario form for owners to
analyse possible cash and debt paths. It prefills revenue and EBITDA only from
an explicitly annual, same-period, same-currency P&L. Cash, interest-bearing
debt and operating working capital are prefilled only when balance-sheet rows
match the P&L's exact end date and currency. Opening operating working capital
uses receivables, inventory and other current assets less creditors and other
current liabilities; incomplete line-item sets remain blank. Any missing start
figure must be entered explicitly.

Revenue growth starts at zero and EBITDA margin starts at the selected
historical margin; both are editable. Depreciation and operating working capital
ratios are prefilled only if source lines are present and period-matched. Cash
tax, capital expenditure, interest rate and principal repayment require inputs.
The calculation rolls forward revenue, EBITDA, estimated tax, working capital,
cash flow before capex, capex, cash available for debt service, debt service,
closing cash, closing debt and net debt. Capital expenditure is never inferred
from investing cash flow.

The initial version did not save the scenario; the 14 November update now
persists assumptions and the latest result in the private application draft,
subject to a statement-basis match. It still does not feed valuation or credit
report compilation. It is a simplified screening model, not a full
three-statement forecast, covenant test or credit approval. It excludes tax
loss carryforwards, tax timing, dividends, acquisitions, new funding, other
assets and liabilities, and changes in non-cash balance-sheet items. The
calculated cash available /
modelled debt service ratio is not a lender covenant DSCR. To keep the main
financial review focused on reported history, the optional scenario inputs are
collapsed until a user opens them.

Verification: the deterministic model and authenticated endpoint are covered by
backend tests; the full backend suite passed (**893 passed, one skipped**). Two
full owner/adviser browser runs passed (**50 dev and 50 standalone production**)
before the disclosure refinement. After that refinement, the two scenario
regressions passed in dev and standalone production (**2 passed in each**),
including same-date prefill, calculated outputs, hidden-by-default inputs and
withholding balance-sheet values from a different date. Frontend lint, typecheck,
the updated production build and `git diff --check` passed. Browser tests used
isolated ports and temporary test data.

## Account return path and date consistency — 8 November 2026

The signed-in account page labelled its brand destination “Wizard” and sent
owners to `/wizard`, away from the business workspace that holds their
statements and client records. It now links back to `/workspace` with the label
“Workspace”; the duplicate workspace link in the account header was removed.
The account's member-since and report dates now use a consistent New Zealand
medium date format in the Pacific/Auckland timezone, matching the NZ-facing
workspace presentation instead of the server's default locale.

The workspace also pins its statement, report and saved-application timestamps
to Pacific/Auckland. A regression runs Chromium with its local timezone set to
America/Los_Angeles and verifies UTC timestamps that fall on 6 November there
still display as 7 November in the NZ-facing workspace.

Verification: the account-to-workspace browser regression passed in both dev
and standalone production (**1 passed in each**). ESLint, typecheck, production
build and standalone preparation passed. The test used an isolated database and
temporary files; no real accounts or reports were changed. The timezone-specific
workspace check also passed in both dev and standalone production (**1 passed in
each**).

## Stop on a damaged revenue OCR result — 29 November 2026

A new synthetic three-page scan has a localized blur over the FY2026 revenue
cell. Tesseract returned **NZ$440** for that line while it retained cost of
sales of NZ$720,000 and reported gross profit of NZ$720,000. The prior flow
could pass such figures into a draft because OCR confidence alone did not
identify the error.

Reconciliation now checks `revenue - abs(cost of sales) = reported gross
profit` when all three lines share a reconciled period and currency. The check
allows a 0.5% revenue rounding tolerance, never changes extracted values, and
blocks both valuation and credit report generation on a material difference.
It also rechecks inside the queued report worker. The wizard keeps the owner on
financial review, links each amount to its source page, and asks for a clearer
or corrected statement. When only part of the required line set is present, the
review says that the arithmetic check could not be completed for that period.

The degraded-scan and report-gating regressions passed. The full backend suite
passed (**1,108 passed, 1 skipped**); frontend typecheck and lint passed. Two
focused Chromium checks passed (**2 passed**) for the OCR review and local
private-pilot enquiry link. The supplied enquiry address matched the ignored
local test setting; the browser only inspected a prepared `mailto:` link and
sent no message.

This is one arithmetic cross-check, not proof that every statement amount is
correct. It cannot flag a wrong figure when the three lines still balance, and
it cannot run when required lines are absent or not comparable; those cases
remain visible as warnings or require human source review. Synthetic OCR
testing does not replace owner/adviser review of real statement formats.

## Recheck valuation bridge in generated statements and PDFs — 30 November 2026

A synthetic upload-to-report replay confirmed the midpoint enterprise-to-
equity calculation and signs agree in the executive summary, balance-sheet
table, DCF table and rendered PDF. Pages 19 and 29 were visually checked; the
full valuation and bank-credit artifacts passed their content, HTML and PDF
audits. The replay matched **84 of 84 expected source-period rows**, resolved
six overlaps and reconciled cash flow for FY2024–FY2026. Scenario appendices
were server-recomputed and selected balance sheets tied.

Backend pytest passed (**1,164 passed, 1 skipped**), frontend lint,
typecheck and production build passed, and all **96 unique standalone
production browser cases** passed across the default and isolated gated runs.
The development-server browser startup still times out locally. Evidence:
[`valuation bridge replay r1`](pilot/VERIFICATION-RESULTS-2026-11-30-valuation-bridge-replay-r1.json).

This is synthetic evidence. It does not replace independent business-owner
and adviser acceptance or establish performance on unseen statements. No
email, payment, customer intake or deployment occurred. Hosted production,
privacy and retention, reviewer authority and service terms remain open.

## Match pilot-enquiry copy to available contact — 30 November 2026

In the blank-contact production build, the homepage said visitors could ask
about the private pilot while no enquiry link existed. The no-contact message
now says the site's enquiry details are unavailable. With a configured
contact, the homepage and pilot proposal show the scope-enquiry action and
warn visitors not to email statements or credentials. The focused production
browser test passed for both contact states (**1 passed each**); both
production builds and contact artifact audits passed; frontend lint passed.
The user's address was checked only in a loopback-only local preview and is
omitted from build tests and this record. No email was sent. Evidence:
[`pilot contact copy r1`](pilot/VERIFICATION-RESULTS-2026-11-30-pilot-contact-copy-r1.json).

## Recheck public marketing and mobile journeys — 30 November 2026

The standalone production homepage, pilot, sample-guide and responsive
journeys passed **19 tests**, with two configuration-gated skips and no
failures. All five responsive checks passed in the desktop project and again
in the mobile project (**10 passes**). The no-contact message now matches the
disabled enquiry action, the report samples and guide load, and the public
pricing/scope disclosures remain visible. The first run found a stale test
expectation for the replaced copy; the corrected rerun passed. Production
build, TypeScript, contact-artifact audit and frontend lint passed. Evidence:
[`marketing responsive r1`](pilot/VERIFICATION-RESULTS-2026-11-30-marketing-responsive-r1.json).

The configured enquiry state was tested separately with a reserved
`.invalid` destination; the real test contact appeared only in a loopback
preview and no email was sent. Owner/adviser sessions, service terms and
secure hosted operation remain unverified.

## Use an accurate primary action when enquiries are closed — 30 November 2026

With no published enquiry contact, the homepage primary action now says
“Explore report options” and links to report descriptions instead of suggesting
that visitors can request a report. In the configured local pilot state, it
offers the scope enquiry. The full production marketing/responsive run passed
**19 tests with 2 configuration-gated skips**, including **10 responsive
passes**; the configured-contact test passed separately (**1 passed**).
Evidence:
[`marketing CTA r1`](pilot/VERIFICATION-RESULTS-2026-11-30-marketing-cta-r1.json).
