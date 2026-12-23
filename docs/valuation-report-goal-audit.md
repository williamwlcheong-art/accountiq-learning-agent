# AccountIQ valuation-report goal audit

Date: 2026-07-07

## User objective

Make the app output look and feel like the provided indicative valuation report examples, while asking the user the minimum practical number of valuation questions. The flow should feel user-friendly, use uploaded financials and online/public information where possible, and still capture enough private information to produce a professional valuation report.

This audit uses the current worktree as authoritative. It does not mark the goal complete; it identifies what is currently proven, what is partially proven, and what still needs stronger evidence before completion.

## Current completion verdict

Status: substantially implemented, but not yet completion-proven.

The current worktree strongly proves the valuation-first intake, five-answer private-fact flow, separate earnings review, public-source trail, Python-computed valuation tables, browser/PDF report pack, formal report-letter front matter, demo-mode safeguards, artifact quality gates, structural parity against the available example-report extracts, and a generated visual review pack for the current AccountIQ sample. The remaining evidence gaps are narrower but important:

- `docs/valuation-example-parity-checklist.md` records structural parity against the Marina Terrace and Propellerhead extracts and a fresh side-by-side review of the 43-page Barakat valuation against nine mapped pages of the original 29-page Venture Build valuation. The private visual pack is `output/html/barakat-venture-build-valuation-parity-review.html`. The output is cleaner and more source-traceable but longer and denser; numerical comparability cannot be inferred across different businesses.
- A live provider-backed research/report smoke test has a harness, but has not been run in this environment because there is no real OpenAI API key configured.
- The latest original-account Barakat output now separates shareholder employee salaries from the other-income scope reconciliation and keeps salary in reported EBITDA. If a new website fetch fails, the evidence engine can reuse source-backed facts from a completed report for the same user, company and website host for up to 30 days; the original retrieval date is preserved and disclosed.
- The full current frontend Playwright suite has now been rerun on alternate port 3001 and passed.
- Commercial launch pieces such as payment, admin review-before-release, purchase history, and public offer pages remain outside the proven report-output slice.

## Requirement-by-requirement audit

| Requirement | Current evidence | Status | Remaining caveat / next check |
|---|---|---:|---|
| Output should resemble the provided professional indicative valuation examples | `docs/valuation-report-input-spec.md` translates the examples into a formal target structure. The Barakat original-account PDF is visually compared against nine pages of the supplied Venture Build PDF in `output/html/barakat-venture-build-valuation-parity-review.html`; both original and generated report pages are local QA evidence. | Partially proven | Report styling is professional, but the Barakat output is 14 pages longer and denser. This comparison is visual and structural, not a cross-company valuation check. |
| User should not face a long expert questionnaire | `web/components/wizard/intake-form.tsx` shows “Only five answers are required”, a 5-answer checklist, “Not sure is an acceptable answer”, collapsed optional source/private fields, and collapsed advanced valuation overrides. `web/e2e/wizard.spec.ts` verifies this flow and asserts legacy risk/technical questions are absent. | Proven | Keep protecting this in E2E when adding paid/admin surfaces. |
| Ask enough information to support the valuation | Required intake is limited to purpose, owner/key-person dependency, customer concentration, revenue predictability, and revenue outlook in `docs/valuation-report-input-spec.md`; the UI maps each answer to its report use, and the report basis page includes a management input trail. | Proven | The live-model prompt still depends on the report validators to prevent drift. |
| Research first, ask second | The spec requires uploaded extraction and public research before asking only private facts. The intake UI says AccountIQ researches the business, sector, comparable transactions, discount-rate inputs, and NZ inflation. | Proven for UX and deterministic flow | Live online research is not proven without a real OpenAI key and live smoke run. |
| Business information can be sourced from online avenues | The real-account Barakat report retained five website facts with source passages, URLs and timestamps. A guarded fallback reuses a recent same-user, same-company, same-host source record when fresh retrieval fails, preserves its original date, and labels the report accordingly. | Proven for retained evidence and local report adaptation | Fresh retrieval availability varies by environment; validate across more sites and after the 30-day cache window. Provider-backed search remains unverified. |
| Wizard waits for extraction before valuation questions | `docs/valuation-report-input-spec.md` requires the “Reading your financial statements” state; `tests/test_wizard_endpoints.py` covers extraction/report-generation readiness, selected-upload readiness, and live core-financial-row checks. The full current frontend E2E suite also passed on alternate port 3001. | Proven | None currently for deterministic/demo flow. |
| Moving backward preserves required and optional answers | `web/e2e/wizard.spec.ts` verifies moving back preserves the five answers, optional public links, private context, normalisation rows, and optional expert overrides. | Proven | None currently. |
| Earnings adjustment review is separate and reassuring | `web/components/wizard/intake-form.tsx` has a separate earnings review stage with “This is a review, not a finance test”, “No extra required answers”, adjustment examples, non-zero amount/rationale validation, and “No more required answers after this check”. | Proven | None currently. |
| Keep technical valuation assumptions out of normal flow | The UI does not ask for WACC, terminal growth, or forecast horizon. Advanced overrides are collapsed and limited to replacement manager cost, debt, surplus assets, and supported growth. E2E asserts terminal-growth inputs are absent and advanced fields are hidden by default. | Proven | None currently. |
| Derive conservative growth when revenue outlook is “Not sure” | `backend/valuation.py` implements the not-sure revenue-growth route and tests in `tests/test_valuation.py` cover conservative-history, sparse-history, fallback, and override behaviour. | Proven | None currently. |
| Python computes DCF, WACC, valuation bridge, sensitivity, and risk tables | `backend/valuation.py` computes WACC scenarios, DCF, sensitivity matrix, assumptions/source trail, and specific risk factors. `backend/main.py` wires these computed outputs into report generation. `tests/test_report_generation_validation.py` rejects reports that drop or drift from core Python-computed rows. | Proven | Continue treating the model as narrative-only around computed values. |
| Report includes the requested professional structure | `backend/report_quality.py` requires cover, contents, report-letter/basis-of-preparation front matter, numbered sections 01-21, valuation snapshot, at-a-glance panels, WACC, DCF, multiples cross-check, sensitivity, specific risks, sources, disclaimer, principles, and glossary. The final original-account Barakat PDF passed the production audit at 43 pages. | Proven for the evidence-mode artifact | The report remains longer than the 29-page reference and needs first-time-user review. |
| Browser report and PDF are first-class review/delivery surfaces | `backend/main.py` exposes the browser report review route and PDF download. `tests/test_report_viewer.py` and `tests/test_pdf_delivery.py` cover browser/PDF delivery, audit failures, report framing, download action, and A4 print CSS. | Proven | Production paid delivery is not complete. |
| Source hierarchy is visible | The report quality audit requires uploaded financials, management-confirmed private inputs, public research, and AccountIQ calculations to be distinguished. The generated sample basis page and assumptions table show management input trail and assumption/source trail. | Proven | None currently. |
| Management-input trail appears before report body | Browser/PDF tests and `backend/report_quality.py` require report letter, scope exclusions, management input trail, evidence/model basis, derived technical assumptions, and questions intentionally not asked before section 01. | Proven | None currently. |
| No invented facts, figures, URLs, or unfinished-questionnaire report language | `backend/report_quality.py` rejects placeholder text, draft language, raw intake keys, unsafe markup, unfinished follow-up language, non-public URLs, thin source descriptions, demo leakage into live reports, and live reports missing reliance wording. `tests/test_report_generation_validation.py` rejects unsupported figures and claims. | Proven for deterministic/report-validation paths | Live provider smoke still needed to prove the real model obeys these gates end-to-end. |
| Demo/no-key usage is safe and explicit | `.env.example`, `scripts/start-demo-backend.sh`, `backend/main.py`, `README.md`, and tests under `tests/test_local_demo_config.py`, `tests/test_admin_gate.py`, and `tests/test_wizard_endpoints.py` require explicit demo mode and reject silent simulated reports in live mode without a key. | Proven | None currently for local/no-key operation. |
| Generated artifacts pass current quality audits | Fresh commands run on 2026-07-07: `venv/bin/python scripts/generate_sample_valuation_html.py` and `venv/bin/python scripts/generate_sample_valuation_pdf.py` regenerated the deterministic artifacts and passed their built-in structured/rendered audits. The PDF audit passed with 29 pages, 6 URLs, 0 non-public URLs, and 29/29 demo-labelled pages. The sample generators audit structured report content before rendering and rendered HTML/PDF after writing, so a broken sample build fails before being accepted as valid output. | Proven | These are deterministic demo artifacts, not live-provider artifacts. |
| Browser flow still works end-to-end | Focused wizard command passed with 4 tests, and the full frontend E2E command passed: `PLAYWRIGHT_BASE_URL=http://localhost:3001 PLAYWRIGHT_FRONTEND_URL=http://localhost:3001 PLAYWRIGHT_FRONTEND_COMMAND='npx next dev --port 3001' npm run test:e2e` -> 12 passed. | Proven for current frontend E2E suite | Production/live-provider smoke remains separate. |
| Visual parity review pack is reproducible | `scripts/render_valuation_pdf_preview.py`, `scripts/render_reference_pdf_pages.py`, and `scripts/build_valuation_visual_parity_pack.py` produce `output/html/barakat-venture-build-valuation-parity-review.html` with 20 AccountIQ targets and nine mapped Venture Build pages. | Proven for visual comparison | The review is structural; it cannot validate valuation numbers across different businesses. |

## Fresh command evidence

```text
venv/bin/python -m pytest tests/test_report_rendering.py tests/test_report_viewer.py tests/test_report_quality.py tests/test_sample_html_generator.py tests/test_sample_pdf_generator.py -q --tb=short
219 passed
```

```text
venv/bin/python scripts/audit_valuation_report.py --html output/html/accountiq-demo-sample-indicative-valuation.html --demo-mode
passed: true
artifact: valuation_report_html
issues: []
metadata: url_count 4; non_public_source_url_count 0; demo_mode true; text_length 41217
```

```text
venv/bin/python scripts/audit_valuation_report.py --pdf output/pdf/accountiq-demo-sample-indicative-valuation.pdf --demo-mode
passed: true
artifact: valuation_report_pdf
issues: []
metadata: page_count 29; url_count 6; non_public_source_url_count 0; demo_mode true; demo_labelled_page_count 29
```

```text
venv/bin/python scripts/render_valuation_pdf_preview.py --pdf output/pdf/accountiq-demo-sample-indicative-valuation.pdf --pages auto
selection_mode: auto
rendered_pages: 20
matched_targets: 20
```

```text
venv/bin/python scripts/render_reference_pdf_pages.py --write-template
template_path: tmp/pdfs/reference-examples/reference-pdf-map.template.json
reference_page_rows: 20
```

```text
venv/bin/python scripts/build_valuation_visual_parity_pack.py --write-reference-template
template_path: tmp/pdfs/reference-examples/reference-manifest.template.json
reference_rows: 20
```

```text
venv/bin/python scripts/build_valuation_visual_parity_pack.py
output_path: output/html/valuation-visual-parity-review.html
page_count: 20
target_count: 20
reference_count: 0
```

```text
venv/bin/python -m pytest tests/test_pdf_preview_renderer.py -q --tb=short
11 passed
```

```text
cd web
PLAYWRIGHT_BASE_URL=http://localhost:3001 PLAYWRIGHT_FRONTEND_URL=http://localhost:3001 PLAYWRIGHT_FRONTEND_COMMAND='npx next dev --port 3001' npm run test:e2e
12 passed
```

## Recommended next work

1. Store or reattach the original example PDFs as durable QA inputs, copy `tmp/pdfs/reference-examples/reference-pdf-map.template.json` to `reference-pdf-map.json`, fill in the PDF paths/page numbers, run `python scripts/render_reference_pdf_pages.py --spec tmp/pdfs/reference-examples/reference-pdf-map.json`, then regenerate `output/html/valuation-visual-parity-review.html` with `--reference-manifest tmp/pdfs/reference-examples/reference-manifest.json` for a true side-by-side review.
2. Once a real OpenAI API key is available, run `python scripts/run_live_valuation_smoke.py` with `ACCOUNTIQ_DEMO_MODE=false` and audit the resulting JSON/HTML/PDF.
3. Keep commercial launch work separate from this report-output goal: payment, admin review, purchase history and public offer surfaces remain launch gaps, not proof that the report-output experience is complete.

## Financial source coherence and equity-bridge recheck — 2026-10-15

Fresh evidence-mode original-account runs completed Valuation Advisory and Bank
Credit Paper for Wayne Scott Panelbeaters and Barakat Contractors. A separate
Towing tax-bridge run also completed both outputs. The Wayne and Barakat runs used
three years of statements per business, no demo/E2E data, and retained repeated
upload checks for 18 and six reviewed account mappings, respectively.

The independent review found a false-tieout risk in Barakat's FY2025 comparatives:
COGS differed by $12,138 between the FY2025 accounts and the FY2026 comparative.
The prior 0.5% row tolerance treated the cost figures as equivalent, while other
selected P&L rows came from the FY2026 comparative. The source-row threshold is
now 0.1%; the separately derived EBITDA bridge keeps its 0.5% tolerance. This
surfaces COGS for source selection. In this acceptance case, the reviewed FY2026
comparative was selected and the FY2025 gross-profit and after-tax bridges now
tie. Across the three entities, supported gross-profit and aggregate-tax/NPAT
bridges differ from arithmetic by no more than $1, and all financial reviews have
zero unresolved conflicts and no balance-sheet identity issues. Evidence:
`output/verification/20261015-strict-source-coherence-cash-confirmation/financial-bridge-audit.json`.

Valuation readiness now requires explicit debt or cash confirmation when the
latest reviewed balance sheet lacks either classified row. The user can enter the
amount or confirm zero. Both the wizard and API block an unanswered confirmation,
so missing balances cannot silently become zero in the equity bridge. The
corresponding UI journey passed: it shows both prompts, rejects blank submissions
and continues after explicit zeros. Confirmed cash is carried into the equity
bridge and identified as management-confirmed in the report source trail. The Barakat output shows total unlevered
beta **3.785669393** from the supplied `totalbetaRest.xls` Industry Averages!F38;
market unlevered beta **0.751520449** is marked not selected. The report includes
the `indname.xls` listed-member cohort and its source references.

Validation after these changes: **755 backend tests passed, 1 skipped**; frontend
typecheck and lint passed; the focused wizard browser regression passed. Fresh
Wayne and Barakat PDFs are 34 pages for valuation and 18 for credit. Towing PDFs
are 33 and 18 pages. The current isolated replay used original statements, reused
18 Wayne and six Barakat mappings, and passed report-to-PDF delivery checks. It
disabled website fact collection and made
no live provider call; earlier sections in this audit and
`docs/accounts-to-report-acceptance.md` hold the separate website-source evidence.

The goal remains open. The remaining evidence gaps include provider-backed
generation, independent first-time-user testing, fresh website retrieval across
more sites and environments, case-specific credit debt/cash evidence, and
independent professional/lender review before any market reliance.

The commercial price comparison now supports the existing proposed valuation
tiers: NZ$1,995 / NZ$2,995 / from NZ$3,995, about 11%–12% below Bizval NZ's
published turnover bands. That is a modest discount for a different, non-signed
indicative report service with human review. Credit-paper pricing remains
provisional. The current public fee is still a proposal, and checkout is not
enabled. Details and source links are in
`docs/market-pricing-benchmark-2026-10-15.md`.

## Fresh browser acceptance with public website evidence — 2026-10-15

The current Next.js and FastAPI application was exercised through the browser with
the original three multi-year Wayne Scott statements. The run used an isolated
database and storage, evidence mode, no demo/E2E data, no route mocks and no live
AI-provider call. It uploaded the statements, extracted 84 statement rows, confirmed
18 account classifications, reviewed conflicting source periods, completed the
valuation interview, generated and opened the valuation report, then reused the same
accounts and confirmed mappings for the credit paper. Both report-history links and
PDF downloads worked, with no browser page errors.

The report collector retrieved the supplied company website. Each report retained
two adapted background facts with source text, URL and retrieval time, and both facts
were present in the delivered PDF. The valuation used Damodaran total unlevered beta
**2.8827750467** from `totalbetaRest.xls` / Industry Averages!F22. Market unlevered
beta **0.4248656765** was explicitly marked not selected. The report included the
60-member `indname.xls` cohort and activity evidence used to review the industry
mapping.

The valuation PDF is 34 A4 pages (119,428 bytes); the credit paper is 18 A4 pages
(64,476 bytes). Covers, contents, information-gap schedules, client background,
normalisations, beta and constituent pages, credit executive summary, coverage,
conditions and recommendation pages were rendered and visually inspected. No clipping,
overlap or unreadable text was observed. The outputs are a meaningful demo of the
report-production workflow, but remain expressly preliminary: management interview
answers were unknown, the facility terms were labelled as local acceptance-test
assumptions, and the credit report requires current debt, repayment and security
evidence. These reports are not client-ready advice or a lending decision.

Artifacts: `output/verification/20261015-browser-real-accounts/browser/` and
`output/verification/20261015-browser-real-accounts/browser-output-audit.json`.
This fresh browser run covers one website and one business. Barakat and Towing still
have multi-entity report and financial-bridge evidence in the preceding section; a
fresh browser website run across multiple businesses remains open, as do independent
first-time-user usability and reviewer sign-off.


## Fresh real-browser acceptance across Barakat and Towing — 2026-10-15

Two additional businesses were run through the Next.js and FastAPI application using
original financial statements, an isolated database and storage, evidence mode, no
mocked routes, no demo/E2E data and no commercial AI-provider call. Both the valuation
and credit journeys completed, account history and PDF downloads worked, the financial
review fit a phone-width viewport without horizontal overflow, and the browser recorded
no page errors. Barakat used three original statement files and six reviewer-confirmed
classifications. Towing used two original account files and four confirmed lender-debt
classifications; the same saved accounts and mappings were reused for its credit paper.

The website collector retained five client-background facts for each business in both
reports, with source passages, URL, page title and retrieval time. All five adapted facts
per report were found in the delivered PDF. Barakat's 34-page valuation and 18-page
credit paper use Damodaran total unlevered beta **3.785669393**, from
`totalbetaRest.xls` / Industry Averages!F38; market unlevered beta **0.751520449** is
explicitly not selected. The report includes the 30-member `indname.xls` cohort.

Towing's valuation uses total unlevered beta **2.440310821** from `totalbetaRest.xls` /
Industry Averages!F100; market unlevered beta **0.823438134** is explicitly not selected.
The selected Trucking cohort has four `indname.xls` members, and the report shows their
published activity context and warns that this is a small, broad risk proxy rather than a
set of close transaction comparables. The valuation output is 34 A4 pages and shows
enterprise value of **$1.525m–$1.745m**, midpoint **$1.627m**, and indicative equity
value of **$10,484–$230,341** after **$1.515m** of net debt.

The Towing browser run also exercised the app's learning behaviour on a new upload.
`TotalUDCLoans`, `Loan-ANZ`, `Loan-InsuranceFunding` and
`SmallBusinessCashflowScheme` were each confirmed once. On a subsequent upload of the
original FY2025 statement under the same user, all four were automatically classified as
long-term debt. Their values summed to **$2,018,130 for FY2024** and **$1,582,742 for
FY2025**, matching the persisted debt rows. The credit paper reports at least **$1.583m**
of existing classified borrowings and says additional headroom is not established until
current balances, repayments, refinancing and priority are reconciled. It labels the
$500,000 facility as a verification scenario, calculates coverage for that proposed
facility only and remains explicitly screening-only.

Rendered cover, valuation bridge, background, beta source, cohort, multiple cross-check,
management-gap, credit-capacity and recommendation pages were visually checked; no
clipping or overlap was observed. Detailed browser and output audits are in
`output/verification/20261015-browser-barakat/` and
`output/verification/20261015-browser-towing-reviewed-debt/`.

These runs establish that original accounts can be reviewed, classifications learned on
later uploads, website context adapted with provenance, and both reports delivered for
multiple businesses. They do not establish provider-backed generation, client-ready
professional advice or lender approval. The Towing reports remain preliminary because
management answers and a current debt-service schedule are outstanding; independent
first-time-user testing and professional/lender review remain open. The prior Wayne-only
browser note's cross-entity website-coverage gap is closed by these additional runs.

## Balance-sheet source dates in report output — 2026-10-15

The Towing cross-check found that the latest earnings were FY2026 while the
uploaded balance sheet was FY2025. The valuation and credit tables previously
showed extracted cash and debt without making that date visible. Both reports
now disclose the balance-sheet period against the latest earnings period. The
credit schedule also shows the source period for each extracted balance-sheet
figure and flags when the debt/cash evidence is older or when line-item periods
are mixed. The valuation disclosure says the debt/equity bridge is provisional
when the uploaded balance sheet predates earnings; management overrides are
identified as unverified and do not inherit the uploaded statement's date.

A fresh evidence-mode run from the original Towing accounts produced valuation
and credit PDFs through the application routes with demo, E2E and pilot modes
off and no AI provider call. FY2025 cash of $67,967 and long-term debt of
$1,582,742 are visibly dated FY2025 beside FY2026 earnings. The valuation
disclosure appears on page 19; the credit source-period schedule appears on
page 10. The PDFs are in
`output/verification/20261015-towing-period-disclosure-r2/`. Website retrieval
returned no facts in this period-only replay; the earlier Towing browser run in
`output/verification/20261015-browser-towing-reviewed-debt/` remains the
separate acceptance evidence for website facts and provenance.

The complete backend suite passed **756 tests, 1 skipped** after the period and
management-override wording changes. This source-date improvement does not
verify a management-supplied override; it still needs reconciliation to a
current balance sheet or lender statement.

## Integrated website and period-disclosure replay — 2026-10-15

The next replay closed the evidence gap above by copying the completed Towing
browser account and its source documents into an isolated database, then
generating new valuation and credit reports through the current FastAPI report,
HTML-view and PDF endpoints. The report path could not fetch the company site,
so the same-user, same-company cache was exercised. Each report retained all
five website facts, disclosed that they were reused, preserved their original
15 October 2026 retrieval timestamp, and included every fact in its PDF.

The same outputs disclose the financial date gap. The source reconciliation
selected FY2026 revenue of $4,423,903 and EBITDA of $886,245 from the March 2026
P&L, with FY2025 cash of $67,967 and long-term debt of $1,582,742 from the
signed FY2025 accounts. The figures match the selected source rows. The
valuation reports midpoint enterprise value of $1,627,404 and midpoint equity
value of $112,629 after the disclosed net-debt bridge. It continues to use
Damodaran total unlevered beta **2.440311** from `totalbetaRest.xls`,
Industry Averages!F100. The credit paper labels its $500,000 facility as a
verification scenario, tests proposed-facility coverage only, and says total
borrowing headroom is not established.

All four current HTML/PDF quality audits passed with zero issues. The valuation
is 33 pages and its date disclosure is on page 19. The credit paper is 19 pages;
its four-column balance-sheet table starts on page 10 and continues on page 11
with a repeated header. Both pages were visually checked for readability,
clipping and overlap. Against the supplied examples, these are four pages
longer than the 29-page Venture Build valuation and two pages longer than the
17-page Avon credit paper. The added source dates and website reuse provenance
improve traceability; the longer credit pagination remains a presentation
tradeoff. These are structural comparisons, not cross-business valuation
comparisons.

The combined run and supporting records are in
`output/verification/20261015-towing-combined-website-period/`. This is a
report-generation replay over the original account rather than a second fresh
browser upload; the original browser journey, responsive review, upload and
classification learning remain evidenced in
`output/verification/20261015-browser-towing-reviewed-debt/`. No commercial AI
provider was called. Provider-backed research and generation, independent
first-time-user testing, professional valuation sign-off and lender acceptance
remain unproven, so the market-readiness goal remains active.
