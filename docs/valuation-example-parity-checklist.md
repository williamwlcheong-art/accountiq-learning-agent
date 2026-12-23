# AccountIQ valuation example-report parity checklist

Started: 2026-07-07; refreshed: 2026-10-10

## Purpose

This checklist records structural parity for the deterministic sample and a fresh visual comparison of a real-account Barakat report against the user-provided Venture Build valuation example.

Available reference material in the current workspace:

- `tmp/pdfs/marina.txt` — usable extracted text for the Marina Terrace indicative company valuation report.
- `tmp/pdfs/reference-examples/venture-build/DRAFT_Venture Build (APS Homes Limited) - Bayleys Business Indicative Valuation Report.pdf` — original 29-page valuation example.
- `output/verification/20261010-readiness/barakat-valuation-owner-pay-r4/barakat-valuation-owner-pay-final-r5.pdf` — latest original-account Barakat valuation, 43 pages, including the owner-pay bridge and disclosed reused website evidence.
- `output/html/barakat-venture-build-valuation-parity-review.html` — generated side-by-side visual review pack with nine mapped reference pages.
- `tmp/pdfs/propellerhead.txt` — sparse extracted headings only; useful for confirming broad section spine, not page-level presentation or detailed wording.
- `output/html/accountiq-demo-sample-indicative-valuation.html` and `output/pdf/accountiq-demo-sample-indicative-valuation.pdf` — current AccountIQ deterministic demo artifacts.
- `output/html/valuation-visual-parity-review.html` — generated visual review pack linking the current rendered AccountIQ PDF pages to the parity criteria in this checklist.

This is a structural and content-parity checklist. A visual comparison now exists for the Venture Build valuation and Barakat report. The files are private local QA artifacts under `tmp/` and `output/`; they are not checked into the repository. The comparison is about report structure and presentation, not valuation accuracy across different businesses.

## Reference spine observed

The Marina Terrace extract shows a professional indicative valuation pack with:

- Cover/title page and prepared-for party.
- Contents.
- Formal introductory letter and reliance wording.
- Introduction covering client, instructing party, purpose, valuation date, sources of information, basis of valuation, liability/confidentiality and compliance.
- Overview.
- About business valuations.
- Valuation methodology adopted.
- Financial performance and normalisations.
- Valuation approach and assumptions.
- Weighted average cost of capital.
- Sensitivity analysis.
- Multiples cross-check and observed comparable transaction discussion.
- Appendix.
- Disclaimer.
- General principles.
- Glossary.

The Propellerhead extract is thin, but its headings corroborate the same broad report shape: contents, introduction, executive summary, overview, about business valuations, valuation methodology, financial performance, valuation approach and assumptions, key differences, disclaimer, general principles and glossary.

## Parity checklist

| Reference expectation | AccountIQ current sample | Verdict | Notes / next improvement |
|---|---|---:|---|
| Professional cover/title page | Browser and PDF cover include report title, prepared for, prepared by, report type, reference, valuation date, purpose, basis of value, reliance and valuation snapshot. | Pass | AccountIQ also includes a report-basis strip explaining uploaded financials, five private inputs, public-source trail and valuation model. |
| Contents | AccountIQ includes a contents page with numbered sections 01-21. | Pass | Stronger than the reference extract because section numbering is explicit and validated in browser/PDF audits. |
| Formal introduction and reliance framing | AccountIQ now includes report-letter front matter with prepared-for, prepared-by, preparer role, organisation, report channel, report type, reference, purpose/reliance, information relied upon, work performed and important limitation rows. Section 01 then covers client/report purpose, valuation date/basis, sources of information, liability/confidentiality/compliance-style reliance wording. | Pass | AccountIQ includes a default AccountIQ valuation-team identity; optional named adviser/contact-person letterhead remains a branding/product decision rather than a report-logic gap. |
| Scope, sources and information basis | AccountIQ adds basis-of-preparation front matter before section 01, with report letter, scope exclusions, information basis, management input trail, evidence/model basis and derived technical assumptions. | Pass | This is a deliberate adaptation for self-serve use: it makes the short questionnaire and evidence hierarchy visible before the report body. |
| Overview | AccountIQ section 03 covers business overview and includes “Business context at a glance”. | Pass | Uses five private answers rather than asking a long business-description questionnaire. |
| Market/business context | AccountIQ adds section 04 Market Position with “Market context at a glance”. | Pass | Reference examples include market/context discussion; AccountIQ makes public-source evidence traceable. |
| About business valuations | AccountIQ section 05 explains business value, enterprise/equity value and why a range is used. | Pass | Matches the educational purpose of the examples. |
| Valuation methodology adopted | AccountIQ section 06 states DCF as primary and EV/EBITDA as cross-check, with methodology-at-a-glance and approach-selection panels. | Pass | Stronger guardrail than examples because it rejects customer-selected scoring mechanics. |
| Financial performance | AccountIQ section 07 includes a financial table, trading performance panel and financial trend visual. | Pass | Reference has financial-performance schedules; AccountIQ adds compact reader guidance to reduce table-dump feel. |
| Ratio/margin analysis | AccountIQ section 08 includes historical ratio analysis and margin/growth panel. | Pass | This expands the reference spine in a useful professional-report direction. |
| Normalisations | AccountIQ section 09 includes normalisation schedule, impact panel and normalised EBITDA bridge. | Pass | Aligns with reference normalisation discussion while keeping the customer interaction to a separate earnings review. |
| Balance sheet and equity bridge | AccountIQ section 10 includes balance-sheet summary and enterprise-to-equity bridge/visual. | Pass | Reference examples discuss valuation value and assumptions; AccountIQ makes debt/cash/surplus bridge explicit. |
| Valuation approach and assumptions | AccountIQ section 11 includes forecast assumptions, long-term/reinvestment assumptions, management context and a detailed assumption/source trail. | Pass | Strong improvement for auditability: uploaded data, management private inputs, public research and model conventions are separated. |
| Weighted average cost of capital | AccountIQ section 12 includes WACC assumptions and WACC build visual. | Pass | Mirrors the Marina Terrace WACC topic while deriving inputs from public research/model assumptions instead of customer entry. |
| Discounted cash flow analysis | AccountIQ section 13 includes DCF detail, DCF bridge, DCF value build and mid-case cash-flow schedule. | Pass | This is more explicit than the reference extract and is computed in Python. |
| Indicative valuation conclusion | AccountIQ executive summary and section 14 show high/mid/low enterprise and equity value. | Pass | The cover also shows the valuation snapshot before the detailed sections. |
| Multiples cross-check | AccountIQ section 15 includes market cross-check, implied multiple reconciliation and detailed multiples table. | Pass | AccountIQ requires source URLs and frames multiples as a reasonableness cross-check, not a direct private-company price. |
| Specific comparable evidence | AccountIQ section 17 includes comparable evidence appendix and source-backed rows. | Partial pass | The sample uses broad public benchmark evidence. It intentionally avoids named transaction claims unless supported; live reports should include named transaction evidence only when the research/source trail supports it. |
| Sensitivity | AccountIQ section 16 includes a Python-computed sensitivity matrix, sensitivity takeaway, sensitivity spread visual and specific risk factors. | Pass | The risk table uses the short intake answers, so sensitivity is professional without adding more user questions. |
| Appendix/source trail | AccountIQ has section 17 Comparable Evidence Appendix and section 18 Sources and References with URLs and support descriptions. | Pass | This directly supports the user’s point that business information can come from online avenues. |
| Disclaimer | AccountIQ section 19 has reliance-at-a-glance plus disclaimer wording. | Pass | The audit rejects live reports missing reliance context or demo reports without demo labels. |
| General principles | AccountIQ section 20 covers basis of value and timing/information principles. | Pass | Matches the professional-report close of the examples. |
| Glossary | AccountIQ section 21 defines DCF, enterprise value, equity value, EBITDA, maintainable earnings, normalisation, terminal value, WACC, illiquidity discount and FMCA. | Pass | Matches the examples’ glossary pattern. |
| Professional visual polish | The deterministic sample PDF has 29 pages and passed its artifact audit. The fresh Barakat report has 43 pages and passed its HTML/PDF audits. `output/html/barakat-venture-build-valuation-parity-review.html` compares 20 AccountIQ report targets with nine mapped Venture Build pages. | Partial pass | AccountIQ is clean and traceable but longer and denser than the 29-page reference. Its cover and business-specific narrative can be made more concise and visually distinctive. |

## Real-account comparison — 2026-10-10

The 43-page Barakat report was compared with the 29-page Venture Build (APS Homes Limited) report using the generated review pack. The cover is clear and information-rich but lacks the reference's custom photographic identity. AccountIQ's valuation summary and methods pages are more table-dense; the reference gives more room to a concise narrative and visual method explanation. AccountIQ's financial trends and source detail are useful for audit, but the report is 14 pages longer. The businesses and valuation dates differ, so the comparison does not validate the numeric value or multiples. Barakat's unanswered management and forecast questions also limit how tailored its narrative can be.

## Compact-layout recheck — 2026-10-15

After changing the PDF renderer so short neighboring sections can share a page, the same
saved Barakat valuation content re-renders in 34 pages (down from 43) and the credit paper
in 18 pages (down from 25). No report sections or calculations were removed. The valuation
now sits five pages above the Venture Build example, including the requested private-beta
source and regional-constituent evidence; the credit paper sits one page above Avon. Both
updated PDFs pass the content audits. Representative pages were rendered and inspected,
including the valuation conclusion, beta-source table, credit conditions and recommendation.

The refreshed visual comparison pack is
`output/html/barakat-venture-build-valuation-parity-review-compact-20261015.html`. It maps
the condensed valuation against nine Venture Build pages. The visual comparison remains
about report structure and presentation; it does not compare values across different
businesses or establish independent valuation accuracy.

## Towing dated-balance-sheet recheck — 2026-10-15

The new Towing valuation includes a visible source-period row on page 19: its
FY2025 debt/cash bridge is marked provisional beside FY2026 earnings. The
33-page output remains four pages longer than the 29-page Venture Build
example. This page-level check verifies that the new disclosure fits and reads
cleanly in the existing report structure; it is not a side-by-side numerical
valuation comparison. The combined report, which also contains reused website
evidence, is in
`output/verification/20261015-towing-combined-website-period/valuation_advisory.pdf`.

## Product adaptations from the examples

AccountIQ should not copy the examples one-for-one. The current implementation makes three useful product adaptations:

1. It adds report-letter and basis-of-preparation front matter showing why five private answers are enough.
2. It retains online/public source URLs and describes what each source supports.
3. It uses Python-computed valuation outputs, with the language model limited to narrative around those outputs.

Those adaptations are aligned with the user objective: make the report feel professional like the examples, while reducing customer questionnaire burden.

## Remaining parity recommendations

1. Reduce the report page count and table density while preserving its source trail, key calculations and risk disclosures.
2. Consider optional adviser branding if the product should resemble a Bayleys/adviser report rather than an AccountIQ-branded self-serve report.
3. Re-run this comparison when report rendering or section structure changes.

Latest generated pack: `output/html/barakat-venture-build-valuation-parity-review.html`
(20 AccountIQ page targets and nine mapped Venture Build reference pages).

## Three-entity final output comparison — 2026-10-18

The latest original-account outputs contain 35 pages for Barakat's valuation
and 18 for each of the three credit papers. Against the supplied Venture Build
valuation (29 pages) and Avon credit paper (17 pages), Barakat is six pages
longer and the credit paper is one page longer. These are different businesses
and intake scenarios, so the comparison covers structure, disclosures and
presentation rather than headline values. The latest generated PDFs and visual
checks are under `output/verification/20261018-current-three-entity/`.

The page-7 valuation range graphic now uses a concise equity label and note so
the midpoint marker and range band remain readable. The valuation reports keep
the full debt/cash/surplus-asset and marketability bridge in the adjacent table.
This fixes the overlap identified during final visual review without removing
the explanatory detail from the report.
