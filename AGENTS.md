# AccountIQ - Agent Guide

## Project Snapshot

AccountIQ is an SME financial intelligence SaaS platform. Users upload financial statements, answer business-profile questions, and generate first-draft professional reports: valuation advisory, bank credit paper, financial forecast, capital raising document, and information memorandum.

## Current Architecture

- Backend: Python FastAPI in `backend/`, SQLite via `aiosqlite`, local files under `data/`.
- Frontend: Next.js App Router in `web/`.
- Legacy UI: `frontend/index.html` is rollback/reference only. It is served at `/app` only when `ACCOUNTIQ_SERVE_LEGACY_FRONTEND=true`.
- API proxy: browser calls use `/api/backend`; Next proxies through `web/app/api/backend/[...path]/route.ts` to `FASTAPI_ORIGIN`.
- AI: OpenAI Responses API with structured output, hosted web research, and deterministic no-key fallbacks.

## Run Locally

Backend:

```bash
source venv/bin/activate
cd backend
uvicorn main:app --reload --port 8765
```

In linked git worktrees that do not have their own `venv/`, use the parent checkout virtualenv, for example `source ../../venv/bin/activate`.

Frontend:

```bash
cd web
npm install
npm run dev
```

Open `http://localhost:3000`.

For one-off test commands in those worktrees, call the parent interpreter directly, for example `../../venv/bin/python -m pytest tests -q`.

## Verification Commands

Backend:

```bash
python -m pytest tests -q
```

Frontend:

```bash
cd web
npm run typecheck
npm run lint
npm run build
npm run test:e2e
npm run test:e2e:prod
```

Playwright starts FastAPI through `scripts/start-e2e-backend.sh` with a temporary database and PDF directory outside the repository, then removes that generated E2E root at teardown. It sets `ACCOUNTIQ_E2E_MODE=true`. Explicit `ACCOUNTIQ_E2E_DB_PATH` or `ACCOUNTIQ_E2E_DATA_DIR` overrides are destructive to those exact test paths because the launcher resets them; do not point them at local or pilot data.

## Planning And Codebase Docs

- `.planning/PROJECT.md` - living product context
- `.planning/STATE.md` - current status and decision log
- `.planning/codebase/` - architecture, stack, conventions, concerns
- `docs/superpowers/plans/2026-07-01-nextjs-refactor-final.md` - final Next.js migration plan
- `docs/superpowers/plans/2026-07-01-paid-valuation-mvp.md` - paid Valuation Advisory MVP implementation plan
- `web/AGENTS.md` - Next.js version warning for agents working under `web/`

Read `.planning/codebase/CONVENTIONS.md` before larger backend/frontend changes.

## Important Conventions

- Keep FastAPI as the backend of record for auth cookies, SQLite writes, uploads, extraction, valuation, report generation, and email.
- Keep new product UI in `web/`; do not add features to `frontend/index.html` unless explicitly restoring the legacy app.
- Use async `aiosqlite`; do not introduce sync DB calls in async routes.
- Wrap synchronous document-processing libraries in `asyncio.get_running_loop().run_in_executor(None, ...)`.
- Save uploads with `Path(file.filename).name`; never trust raw upload filenames.
- Render user/AI-influenced text as text in React; do not inject unsanitized HTML.
- Browser API calls should go through `web/lib/api-client.ts`; server-side auth checks should go through `web/lib/auth.ts` / `web/lib/server-api.ts`.
- Admin pages belong under `web/app/admin/*`; regular-user report flow belongs under `web/app/wizard/page.tsx` and `web/components/wizard/*`.

## Current Pilot Status — 2026-12-15

Scenario depreciation prefill now requires the matched annual P&L file;
another file's depreciation is withheld with a review warning. Reported
revenue and EBITDA also require matching document IDs and filenames. Four
focused development browser cases, typecheck, lint, optimized build/contact
audit, and the standalone production suite (**106 passed, 7 gated skips**)
passed. Market/sector tests passed **25** and the full backend suite passed
**1,314 with 1 skipped**. The owner-supplied enquiry address is in ignored local
settings only; two draft checks passed and no email was sent. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-15-scenario-depreciation-source-r1.json`.

**Official-source credit replay:** current-code upload replays of Comvita
Limited's FY2026 Annual Report matched 56 selected source values and their
provenance, reconciled balance-sheet identities and cash-flow movements, and
generated a 24-page credit paper. The latest replay passed focused extraction,
reconciliation, model and report tests (**487**) and the full backend suite
(**1,314 passed, 1 skipped**). The paper retains the source's combined
loan/lease and trade-and-other-payables limitations. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-15-comvita-current-credit-replay-r2.json`;
the earlier replay remains in r1. This listed-company example does not
establish unseen-SME accuracy or owner/adviser acceptance.

**15 December verification:** the full development and standalone production
browser suites each passed 105 tests with 7 configuration-gated skips (112
discovered) before the final period-copy refinement. After that refinement,
the period and interim-P&L cases passed in development (2), and all three
EBITDA/period/interim readiness cases passed against a fresh standalone
production build. Its contact audit, frontend lint and typecheck passed. The
full backend suite passed 1,298 tests with 1 skipped before these frontend-only
changes. The report-viewer accessibility regression uses a full structural
scan and representative colour-contrast checks on desktop and phone widths.
Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-15-period-readiness-guidance-r1.json`,
`docs/pilot/VERIFICATION-RESULTS-2026-12-15-ebitda-readiness-guidance-r1.json`
and `docs/pilot/VERIFICATION-RESULTS-2026-12-15-current-browser-backend-r1.json`.
The loopback owner walkthrough uses fictional statements only and remains open
for user feedback. Independent owner/adviser acceptance and unseen-SME accuracy
are still unverified; secure intake, service terms, reviewer authority,
privacy/retention, hosted recovery/operations and other market gates remain
open. Public registration, customer uploads, checkout and deployment remain
closed.

The historical financial-analysis table now defines its “Net working capital”
subtotal as total current assets less total current liabilities and separates
it from operating working capital used in forecasts and NTOA. Frontend
typecheck, lint, the focused scanned-statement browser journey and a targeted
production assertion passed. The current optimized build/contact audit passed,
and the full production browser run passed 105 tests with 7 configuration-
gated skips. See
`docs/pilot/VERIFICATION-RESULTS-2026-12-15-working-capital-basis-r2.json`.

The same financial-analysis screen now spells out the current-ratio and
quick-ratio numerators and denominators, and identifies the assets excluded
from quick ratio. The calculation is unchanged. Frontend typecheck/lint, the
isolated production build/contact audit and the targeted production browser
check passed. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-15-liquidity-ratio-definitions-r1.json`.

The same-day official Turners FY2026 annual-report replay exercised the current
100-page upload, extraction, credit-model, HTML and PDF paths. It exposed an
implicit non-current classification from a generic liabilities heading and a
missed lease-note maturity split; both are corrected. Thirteen selected FY2026
rows tied to the published statements, including cash-flow and balance-sheet
checks. The 23-page credit PDF passed text/content audits and visual review of
the financial trend, cash-flow, ratios and debt pages. The final full backend
suite passed **1,299 tests with 1 skipped**. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-15-turners-current-credit-replay-r1.json`.
This remains one listed-company replay; unseen-SME accuracy and owner/adviser
acceptance are not established.

The revision-1 replay's page-1 identity limitation was resolved by a current
code full-PDF replay: the legal entity now matches from the first consolidated
financial statement on PDF page 45, while the auditor-report mention on page 40
is ignored. A fresh 23-page credit paper contains no identity warning. The
owner identity browser flow passed, focused backend checks passed 40, and the
full backend suite passed **1,303 tests with 1 skipped**; frontend lint,
TypeScript and the optimized build/contact audit passed. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-15-turners-current-credit-replay-r2.json`.

A fresh fictional upload-to-report replay on current code tied 84 FY2024–FY2026
rows, reconciled balance-sheet/cash-flow/FX checks, recomputed base and downside
models, and passed valuation (41 pages) and credit (26 pages) content/HTML/PDF
audits against the 15 December snapshot. The intentional NZ$3,000 opening
balance difference and tolerance stayed visible in both reports. The verifier
now asserts that FY2025 ratios and a derived PBT bridge are withheld when the
comparative year-only source label cannot be aligned exactly with dated inputs.
Three owner-facing browser checks passed, including accessibility across 14
desktop/mobile page combinations. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-15-source-to-report-r1.json`.

The latest 14 December verification passed **104 development and 104
standalone-production browser tests**, with 7 configuration-gated skips in
each run (111 discovered). It adds a valid fictional scanned-statement path
that withholds ratio/report access until the owner confirms source scale, then
shows source-linked balance-sheet, cash-flow and ratio measures. The mobile
login contrast regression now passes. Three isolated production ingestion
checks passed, including conflicting captions and degraded/valid scanned PDFs.
The focused market/sector tests passed 25 and the full backend suite passed
1,297 with 1 skipped. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-14-status-recovery-r3.json`.

A fresh fictional statement-to-report replay matched 84 source-period rows,
reconciled six source conflicts and the FY2024–FY2026 scanned FX lines, and
passed valuation/credit content, HTML and PDF audits. Both 41-page valuation
and 26-page credit output were visually checked for clipping. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-14-source-to-report-r1.json`.

The user-supplied contact is present only in the ignored local test setting and
was checked as an unsent enquiry draft. The production build audit confirmed
no unapproved address was embedded. No email was sent.

The quarterly market index selects immutable snapshot
`sector_reports/quarterly/2026-q4-2026-12-14.json`. Stats NZ's provisional
October-year net-migration estimate is 22,501; the snapshot also retains exact
source periods and boundaries for all eight sector-scale entries, the ECE
structural-data lag warning, and the low-fit Education and Training comparator.
The 14 December review replay matched 84 synthetic financial rows and audited
both the 41-page valuation and 26-page credit report against that snapshot.
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-14-market-refresh-source-to-report-r1.json`.

At the 14 December frontend checkpoint, lint and typecheck passed, and the full
development and standalone production browser suites each passed 102 tests
with 5 configuration-gated skips. All five gated paths then passed against the
same isolated production build, covering 107 unique browser cases. The
production contact-artifact audit passed with the user-supplied enquiry address
absent. That address was used only for a local unsent draft check; no email was
opened or sent. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-14-full-browser-r1.json`.

The follow-up frontend lint, typecheck and optimized production build passed.
The contact-artifact audit again found no unapproved address in the build. A
full current development browser rerun passed 104 tests with 6
configuration-gated skips and no failures after the accessibility audit
replaced `networkidle` navigation waits with page-heading checks. The extraction
status poller now clears a transient error after a successful retry; its browser
regression passed. The exact degraded image-only OCR backend integration also
passed and confirms that inconsistent extracted amounts block both report
routes. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-14-status-recovery-r1.json`.

The full standalone production browser suite subsequently passed 104 tests with
6 configuration-gated skips and no failures after the same changes. Its
contact-artifact audit confirmed the unapproved test address was absent from
the optimized output.

The initial shared-environment scanned-PDF browser replay exceeded its
90-second local test limit, but the isolated follow-up completed the same
fictional degraded-scan journey against the standalone production build. It
showed the mismatched income figures and reconciliation warning, kept the
continue action disabled and withheld report choices. The focused browser test,
frontend lint and typecheck passed. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-14-status-recovery-r2.json`. This
single layout does not establish OCR accuracy on unseen SME statements or
first-time owner/adviser comprehension. The current full backend suite also
passed 1,297 tests with 1 skipped; the existing Starlette/httpx TestClient
deprecation warning remains.

A scenario stress probe found that finite but extreme opening or forecast
values could overflow balance-sheet arithmetic. A `NaN` comparison could
bypass the review tolerance and expose an invalid balance sheet as available;
`Infinity` could also break API JSON serialization. The model now withholds
balance-sheet results outside the supported numeric range with explicit
statuses and report explanations, while preserving finite income and
cash-flow projections. The focused scenario/report suite passed 376 tests,
the API regression passed, and the full backend suite passed 1,289 tests with
1 skipped. A 1,500-case randomized model audit, synthetic valuation/credit
report replay and three targeted production-browser checks passed. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-14-scenario-numeric-range-r1.json`.

The owner-facing scenario UI now explains why a selected balance sheet is
unavailable and gives a focused next check for that status. It also uses
readable labels in the base/downside summary. Three focused E2E model paths
passed, including a real extreme-input run that withholds only balance-sheet
outputs. Frontend lint and typecheck passed. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-14-scenario-status-guidance-r1.json`.

An additional public-source replay used Comvita Limited's official FY2026
annual report (published 28 August 2026; NZD thousands; years ended / balance
dates 30 June 2026 and 2025). It found and fixed interleaved columns on wide
two-page statement spreads and a legal-name detector edge case that rejected
single-word issuers such as Comvita. The full upload-to-credit-paper replay
matched the cover entity, extracted 36 canonical row types across two periods,
reconciled P&L gross profit, balance-sheet identities and subtotals, and both
cash-flow activity totals. A 23-page credit PDF and HTML audit passed. The
combined trade-and-other receivables/payables warning remains visible and
excluded from pure AR/AP, working-capital, NTOA and borrowing-base measures;
FY2024 cash is unavailable to bridge FY2025 closing cash. A false period-label
mismatch warning was corrected by comparing the parsed statement dates; PDF
pages 3, 11 and 13 were reviewed with no clipping. The unconfirmed sector is
labelled as a broad profile category, not an industry classification. Focused
parser, identity, credit-period and evidence-research suites passed 124, 36, 64
and 10 tests; the latest full backend suite passed 1,297 tests with 1 skipped.
This listed-company case uses fictional credit
assumptions and does not establish unseen-SME accuracy. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-14-comvita-public-source-replay-r1.json`.

The December 14 market refresh focused suite passed 25 tests, sample-archive
checks passed 9, and the full backend suite passed 1,286 tests with 1 skipped.
These checks are synthetic; unseen-SME accuracy, independent owner/adviser
acceptance, approved service terms and reviewer authority, privacy and
retention, secure intake and delivery, and hosted recovery/operations remain
open. Public registration, customer uploads, checkout and deployment remain
closed or unverified. The following 9 December notes are retained as history.

## Prior Pilot Status — 2026-12-09

An additional public-source upload-to-credit-paper replay on AFT
Pharmaceuticals' FY2025 annual report matched 47 specified normalized rows
across FY2025/FY2024 P&L, balance-sheet and cash-flow statements. It found and
corrected reversed annual-report columns, an NPAT/comprehensive-income alias,
missing cash-flow labels, merged right-of-use/fixed assets, and an omitted
singular current related-party loan. The credit report now shows right-of-use
assets separately and excludes their book value from NTOA and collateral
proxies; classified debt includes current related-party borrowing. The follow-up
replay reads the explicitly headed cash-flow reconciliation note, derives
FY2025/FY2024 EBITDA using D&A addbacks of NZ$2,669k/NZ$2,013k, and preserves
the three source captions, source periods, and PDF page in the credit report.
This supporting schedule is not relabeled as a P&L or cash-flow activity. The
24-page credit PDF and HTML audit passed, and the full backend suite passed
1,284 tests with 1 skipped. A valuation report was not produced for this listed
issuer. This case does not establish unseen-SME accuracy. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-09-aft-public-report-replay-r2.json`.

The latest complete development and standalone production browser runs each
passed **101 tests with 5 configuration-gated skips** (106 discovered). The new
derived-EBITDA source-link regression passed in both runs. The production
contact-omission check passed with public contact approval off, and the
optimized build/contact-artifact audit passed. The preceding production run
also passed all five isolated configuration gates for the previously collected
105 cases. The full backend suite passed 1,286 tests with 1 skipped. A fresh
synthetic source-to-report replay matched 84 rows and audited both report
routes. Visual QA then fixed long company-name truncation in
repeated PDF headers; the 41-page valuation and 26-page credit PDFs passed fresh audits
and representative visual review. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-09-full-development-browser-r1.json`,
`docs/pilot/VERIFICATION-RESULTS-2026-12-09-full-production-browser-r1.json`,
`docs/pilot/VERIFICATION-RESULTS-2026-12-09-full-development-browser-r2.json`,
`docs/pilot/VERIFICATION-RESULTS-2026-12-09-full-production-browser-r2.json`,
`docs/pilot/VERIFICATION-RESULTS-2026-12-09-credit-period-label-r1.json`,
`docs/pilot/VERIFICATION-RESULTS-2026-12-09-pdf-header-rendering-r1.json` and
`docs/pilot/VERIFICATION-RESULTS-2026-12-09-market-snapshot-r1.json`.

The quarterly index now selects immutable snapshot
`2026-q4-2026-12-09.json`. Its 08:02 NZDT cut-off predates today's scheduled
OCR and population-measures releases, so the prior OCR and population period
are explicitly retained with availability notes. The Dec 8 r3 snapshot remains
unchanged. The four independent first-time owner/adviser sessions, unseen-SME
accuracy, approved service terms, reviewer authority, privacy/retention,
secure intake/delivery, resilient hosted storage and recovery remain open.

The active release path is a private, manually reviewed valuation pilot. The
Next.js app and FastAPI backend remain the primary application; public
registration, customer uploads and checkout are closed. Credit papers are a
separate report route and are not included in the current valuation pilot
offer. The homepage, proposal and sample guide now state that no secure
financial-record intake channel is approved and no records can be accepted;
enquiries are scope-only until channel, privacy, retention, backup and
engagement arrangements are approved. Current market-facing sample PDFs are
versioned under `web/public/` and linked from the homepage, `/pilot` and
`/sample-guide`.

The workspace has an exact-business-name deletion flow for the signed-in
account. During the closed private pilot, only an admin/operator can use it;
processing, paid or released work is held for review. It removes active-store
records and files, retains a minimal erasure log, and does not remove backups or
copies previously downloaded or delivered. This capability does not replace
the still-open privacy/legal approval of retention and deletion terms.

The active worktree contains source-reviewed owner/adviser workspaces,
statement extraction and reconciliation, balance-sheet/cash-flow analysis,
editable three-year scenarios, valuation and credit screening drafts,
operator review and controlled report release. Payment and release code paths
are present but disabled for customer use; no internet-facing production service
or live payment fulfilment has been verified.

After the workspace-deletion, staged-repayment and hosted-configuration guard
changes, the full backend suite passed **1,242 tests, with 1 skipped**. Focused
auth/configuration regressions passed (**54**). Production startup requires explicit absolute
data and SQLite paths outside the source tree, with the database beneath the
data directory. A positive production-mode lifespan smoke test started against
a disposable synthetic database; unsafe-cookie and missing-storage startup
were rejected before database initialization. The complete standalone
production browser suite passed **99 tests with 5 gated skips**; all five gates
passed in isolated configurations, giving current-build evidence for **104
unique browser cases**. The production workspace-deletion confirmation check
also passed. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-workspace-deletion-r1.json`.
The latest standalone production rerun passed **99 tests**, and all five
configuration-gated cases passed against the same build, again covering **104
unique browser cases**. The production-mode build-audit and pilot-contact
routes were separately verified with E2E mode off. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-full-production-browser-r4.json`,
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-contact-audit-production-mode-r1.json`
and `docs/pilot/VERIFICATION-RESULTS-2026-12-07-private-pilot-enquiry-prod-r1.json`.

The full development browser suite passed **99 tests with 5 gated skips**;
four applicable gates then passed separately in development. An explicit
`ACCOUNTIQ_E2E_DIST_DIR` now isolates the checkout gate even when
`ACCOUNTIQ_E2E_MODE=false`; its regression passed alongside an existing dev
server. The production-only contact-omission gate remains covered separately.
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-07-development-browser-r1.json`.
The optimized standalone production suite was also rerun after the config fix:
99 passed, 5 gated skips, no failures; its no-contact page check and contact-
artifact audit passed. See
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-standalone-production-current-r1.json`.
All five gated paths then passed against that same build in their isolated
configurations, covering 104 unique production browser cases.

The current synthetic PDF-to-report verifier also passed: 84 expected rows,
six resolved source conflicts, reconciled scanned FX, and audited valuation
and credit HTML/PDF output. See
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-current-code-source-to-report-r2.json`.
The production-mode isolated build contact audit now follows an explicit
`ACCOUNTIQ_E2E_DIST_DIR` with E2E mode disabled; a negative audit regression,
production build, and no-contact `/` and `/pilot` browser check passed. See
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-contact-audit-production-mode-r1.json`.
A separate production build with a reserved `.invalid` approved contact also
passed the contact audit and the operator-only sign-in-to-proposal browser
journey; its mail draft was inspected without opening an email app. See
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-private-pilot-enquiry-prod-r1.json`.

A second audited-report replay exposed split-year headers, a note reference
misread as blank-period inventory, and an unmapped interest-bearing borrowing
caption. The full OCR ingestion replay now matches the Ryman FY2025/FY2024
restated income and cash flow plus FY2025/FY2024/FY2023 restated balance sheet
in `$000`; currency remains unknown because the source headers use a bare `$`.
The full backend suite passed 1,242 tests with 1 skipped. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-ryman-statement-parser-r2.json`.
The follow-up 8 December P&L review mapped previously missing PBT, tax and NPAT
captions, separated `Total expenses` from `Operating expenses`, recognized
the explicit NZD presentation basis in Note 1, and withheld derived EBITDA for
periods with separately reported fair-value movements or imputed-interest
income/charges. The full 93-page PDF ingestion replay, against the previously
verified SHA-256, recovered those wrapped P&L lines along with the expected
balance-sheet and cash-flow values. The focused financial suite passed 293
tests and the full backend suite passed 1,243 with 1 skipped. See
`docs/pilot/VERIFICATION-RESULTS-2026-12-08-ryman-statement-parser-r3.json`
and `docs/pilot/VERIFICATION-RESULTS-2026-12-08-full-backend-r5.json`.
This report-specific review does not establish accuracy on unseen business
statements.

A further Ryman source replay checked balance-sheet and cash-flow identities
and found that the statement's aggregate borrowing balance has no extracted
current/non-current principal split. Its contractual maturity schedule includes
interest and other liabilities, so those cash flows are not treated as debt
principal. Credit readiness and the compiled credit-paper table now identify
the missing split and ask the reviewer to check the notes and current lender
schedule. The source replay and full suite passed (**1,245 passed, 1 skipped**).
Evidence: `docs/pilot/VERIFICATION-RESULTS-2026-12-08-ryman-credit-maturity-r1.json`.
This remains a single listed-company case; unseen-SME accuracy is not established.

The current frontend release checks also pass: TypeScript typecheck, lint,
standalone build/contact-artifact audit, and the full development and production
browser suites (**100 passed, 5 configuration-gated skips each**). The
operator-only pilot sign-in-to-proposal gate passed separately. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-08-current-frontend-readiness-r1.json`.
These are synthetic automated checks and do not replace independent
owner/adviser acceptance or establish unseen-statement accuracy.

The public sample-guide model was manually checked in a local browser with the
disposable E2E backend. Base and downside projections changed as expected and
all six selected balance-sheet checks were NZ$0; evidence is in
`docs/pilot/VERIFICATION-RESULTS-2026-12-08-sample-model-browser-r1.json`.
The admin settings API now returns only whether a live key is configured and no
key prefix/suffix. Its focused suite passed 25 tests, the current full backend
suite passed 1,249 with 1 skipped, and frontend typecheck/lint passed. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-08-admin-key-scrubbing-r1.json`.
The admin Playwright workflow also passed with the E2E placeholder absent from
the rendered page.
Non-pilot settings persistence remains limited to local development; the
private-pilot write endpoint remains blocked.

Hosted startup now validates an explicit `ACCOUNTIQ_DEPLOYMENT_ENV=production`
contract: secure cookies, a non-placeholder signing key, HTTPS app URL, private
operator mode, explicit hosted storage paths, and disabled demo, E2E, public
registration, checkout and legacy frontend. E2E and local pilot launchers
identify themselves as `test` and `local`. This preflight does not create or
verify a hosted service or prove persistent/encrypted storage. The current
release remains a closed, manually reviewed valuation pilot; customer uploads
and checkout remain closed. Local synthetic tests do not establish unseen-
statement accuracy, independent owner/adviser acceptance, or hosted production
readiness.

The full synthetic source-to-report verifier was rerun on the current code
after the debt reconciliation fixes. It matched 84 FY2024–FY2026 rows, resolved
six overlaps, reconciled three scanned FX effects, server-recomputed base and
downside scenarios, and passed the 41-page valuation and 26-page credit
artifact audits. The NZ$3,000 scenario residual and tolerance were retained in
both reports; release/download controls remained closed. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-current-code-source-to-report-r1.json`.

On 2026-12-07, a fresh synthetic source-to-report replay matched 84 expected
FY2024–FY2026 source-period rows, reconciled image-only FX movements, balanced
base/downside scenario sheets, and passed valuation and credit artifact audits.
Two local enquiry-link browser checks also passed. The supplied contact remains
in ignored local settings, with public-contact approval off. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-source-to-report-r1.json`.

The full local marketing browser run then passed 9 cases with 2 expected
configuration-gated skips. A fresh isolated production build passed its
contact-artifact audit without embedding the local test address, and the
production no-contact browser gate passed. The operator-only pilot sign-in
and enquiry-proposal route also passed against that build with a reserved
`.invalid` contact. See
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-marketing-contact-r2.json`.

A further synthetic review found that a non-zero balance-sheet residual
within the existing 0.5% tolerance could still be presented as balanced and
ready. The calculation tolerance is unchanged, but exact and in-tolerance
differences now have separate statuses; the source review shows the residual
and threshold, and scenario UI/report tables carry the residual through with
an explicit `within_review_tolerance` label. Focused regressions passed, the
full backend suite passed 1,184 tests with 1 skipped, and frontend typecheck,
lint, isolated production build/contact audit, and two targeted browser checks
passed. Details:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-balance-sheet-tolerance-r1.json`.
This is synthetic verification; statement accuracy on unseen client records and
independent owner/adviser acceptance remain unverified.

A fresh complete synthetic PDF-to-report replay then matched 84 expected
FY2024–FY2026 rows, resolved six overlaps, recognized and reconciled an
image-only FX schedule, and passed the valuation (41 pages) and credit (26
pages) content/HTML/PDF audits. Scenario appendix checks now select rows by
label and verify balance status, difference and tolerance through HTML and PDF;
the run passed with both unpaid/unreleased download controls enforced. A stale
positional assertion was the only first-run failure and was corrected in the
verifier. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-source-to-report-balance-appendix-r1.json`.

An additional end-to-end run introduced a NZ$3,000 difference only in editable
scenario equity against NZ$700,000 opening assets. The NZ$3,500 opening review
tolerance was retained, the base/downside forecasts remained explicitly
`within_review_tolerance`, and their differences and forecast tolerances were
visible in valuation HTML/PDF. Both the 41-page valuation and separate 26-page
credit report passed artifact audits. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-source-to-report-balance-tolerance-r1.json`.
The source statements were fictional and exactly balanced; this does not
establish performance on unseen client statements.

The final synthetic regression now asserts the same status/difference/tolerance
rows in both valuation and credit scenario appendices, HTML and PDFs. The
fresh run passed; visual checks of valuation page 40 and credit pages 24–25
found no clipping or overlap. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-balance-tolerance-both-reports-r1.json`.

Visual review then found and fixed a merged financial-period/reporting-currency
caveat in both report routes. The regenerated synthetic statements now match
the selected entity; new 7 December versioned sample PDFs passed report audits
and visual review. Two refreshed sample-route browser checks, frontend build,
contact audit, typecheck and lint passed. Prior 5 December sample PDFs remain
unchanged. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-report-caveat-r1.json` and
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-sample-parity-r1.json` and
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-sample-browser-r1.json`,
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-sample-production-browser-r1.json`
and `docs/pilot/VERIFICATION-RESULTS-2026-12-07-full-backend-r1.json`.

An earlier production browser run passed 95 of 100 cases; the later r3 run and
separate gated runs provide passing evidence for all 101 unique browser cases.
The real PDF conflict-review flow passed against the production build, and 147
focused financial metrics, reconciliation, scanned-OCR and credit-report
calculation tests passed. See `docs/pilot/READINESS.md` and
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-production-real-ingestion-conflict-r1.json`.

Latest relevant evidence is in `docs/pilot/READINESS.md`,
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-market-readiness-r1.json`,
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-report-caveat-r1.json`,
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-sample-parity-r1.json`,
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-sample-browser-r1.json`,
`docs/pilot/VERIFICATION-RESULTS-2026-12-05-sample-parity-r1.json` and
`docs/pilot/VERIFICATION-RESULTS-2026-12-05-full-production-browser-r1.json`,
`docs/pilot/VERIFICATION-RESULTS-2026-12-05-sample-model-error-r1.json` and
`docs/pilot/VERIFICATION-RESULTS-2026-12-05-api-error-handling-r1.json`,
`docs/pilot/VERIFICATION-RESULTS-2026-12-05-full-development-browser-r2.json`,
`docs/pilot/VERIFICATION-RESULTS-2026-12-05-full-backend-suite-r2.json` and
`docs/pilot/VERIFICATION-RESULTS-2026-12-05-local-enquiry-contact-r1.json`,
`docs/pilot/VERIFICATION-RESULTS-2026-12-05-local-preview-contact-r1.json` and
`docs/pilot/READINESS.md`.
On 2026-12-05, the latest backend pytest run passed 1,169 tests with 1 skipped;
fresh focused
model/reconciliation tests passed 99 and valuation/report-generation/quality/
readiness/rendering/prompt tests passed 437. The default standalone production
suite passed 93 of 98 tests with 5 configuration-gated skips, and prior
isolated production runs passed all 5 gates. Build, contact-artifact audit,
typecheck and lint passed. The full development browser suite also passed 93
of 98 tests with five gated skips. The owner's supplied email is only a local
test destination for an enquiry draft; public-contact approval remains off and
no email was sent. Evidence is listed above.

On 2026-12-06, a synthetic mismatch between the selected business and the legal
name on a statement now blocks intake and report generation. Owner confirmation
is limited to the same business under another legal or trading name; group and
related-entity accounts cannot be cleared through it. Unreadable names and
confirmed differences carry visible source limitations into reports. The full
backend suite passed 1,178 tests with 1 skipped; frontend typecheck and lint
passed. The targeted mismatch-confirmation browser case passed in an isolated
Next.js output directory on loopback. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-06-document-identity-gate-r1.json`.

sector_reports/quarterly/index.json now points to the immutable
2026-q4-2026-12-08-r3.json snapshot. Revision 3 rechecks the official source
pages and release calendar without changing numeric values from the same-day
revision 2; revision 2 remains byte-for-byte unchanged. The latest Stats NZ
Business Financial Data vintage is September 2026, published 8 December. All
eight sector-scale entries, exact source periods, series identifiers and chart
histories are retained. The ECE structural measures remain from the 2025 census
week with an explicit stale-period warning, and the Education and Training
turnover series remains a low-fit comparator. Release timing for the 9 December
OCR decision and upcoming October migration, September GDP and November trade
releases is recorded. The HTML sector-library review was regenerated. The
focused market/sector suite passed 25 tests and the full backend suite passed
1,249 tests with 1 skipped. Evidence:
docs/pilot/VERIFICATION-RESULTS-2026-12-08-market-snapshot-r3.json.

Before real customer records or public launch, resolve the contracting entity,
reviewer authority and credentials, approved fees/GST and service terms,
privacy/legal notice, secure intake and delivery channel, retention/deletion,
encrypted backup/recovery, hosted operations and independent owner/adviser
acceptance. The local pilot email address is test-only. Do not deploy, open
registration/uploads/checkout, or accept client records until the relevant
owner decisions are recorded.

The earlier staged credit-repayment verification passed **1,200 backend
tests, with 1 skipped**, and its production-mode intake/report browser
regression. See `docs/pilot/VERIFICATION-RESULTS-2026-12-07-credit-repayment-r1.json`.
That production browser build passed **98 of 103 cases**, with five
configuration-gated skips and no failures. Focused financial/report suites
passed **456**, the owner-wizard browser regression passed **1**, and frontend
lint and typecheck passed. The five gated cases were also passed against that
build in isolated configurations. Evidence:
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-debt-alias-conflict-aggregation-r1.json`.
The latest-build gated run details are in
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-latest-build-gated-paths-r1.json`.
The rule-based statement reader now inspects every financial-statement header
on a page and flags conflicting currencies/scales instead of accepting the
first header silently. Currency conflicts remain visible when scale conflicts
withhold normalized rows, and both valuation and credit generation remain
blocked. Parser, owner-review and report-gate regressions are included in the
latest backend run; see `docs/pilot/VERIFICATION-RESULTS-2026-12-07-financial-scale-detection-r1.json` and
`docs/pilot/VERIFICATION-RESULTS-2026-12-07-financial-source-conflict-gates-r1.json`.
The encrypted local backup/restore operator suite passed 12 synthetic tests;
off-device storage, host recovery, retention and expiry approvals remain open.
This remains synthetic coverage; it does not replace first-time owner/adviser
sessions, unseen-statement validation or hosted-production checks.

## Historical Status — 2026-07-02

As of 2026-07-02, the Next.js refactor has been merged into `main` via PR #2. The primary app is the Next.js frontend in `web/`; `frontend/index.html` is legacy rollback/reference only.

The next commercial workstream is the paid Valuation Advisory MVP. The plan is in `docs/superpowers/plans/2026-07-01-paid-valuation-mvp.md`. Payment, admin review, PDF delivery, and purchase history are not implemented yet.

Preferred workflow for the commercial MVP:

- Start feature slices from the latest `main`.
- Keep `main` deployable.
- Use small PRs for each slice: valuation-only picker, payment model, checkout/webhook, admin review, PDF delivery, and account/public offer surfaces.
- Rebase or merge latest `main` before starting a new slice if another contributor has landed changes.

Latest verified checks from the merged refactor:

- Backend pytest: 116 passed, 1 skipped, 1 xpassed
- `npm run lint`
- `npm run typecheck`
- `npm run build`
- Dev Playwright: 10 passed
- Standalone production Playwright: 10 passed
