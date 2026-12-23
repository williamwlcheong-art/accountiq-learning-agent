# Private-company beta correction — 2 October 2026

The previous evidence-mode valuation defaulted to beta 1.0 and described a cost-of-equity formula as WACC. Report delivery and financial reconciliation tests did not establish valuation-methodology correctness. The earlier real-account valuation acceptance is superseded by this correction; the original report is retained as evidence.

## Authoritative data and selection

`backend/reference_data/damodaran-2026-rest.json` is a read-only import of the supplied `totalbetaRest.xls` and `indname.xls`. The beta workbook is dated 5 January 2026 and covers Australia, New Zealand and Canada. The snapshot has 94 industries, two aggregates, and 4,278 regional company records. All 94 industry membership counts reconcile in this supplied pair. The companion industry workbook has no embedded date; a matching count does not independently establish each firm's inclusion or weighting in the return regressions.

On 7 December 2026, the official beta workbook was downloaded again from the source URL below for a read-only source check. Its file SHA-256 (`91670aedf4fd7a396672186853bb4418044c0f1ff767ca2cec2e34d47067fef7`) differs from the imported workbook hash retained in the snapshot (`8de3265a64941b40cd6bdc498764a844e4736ac07f0e6fa971fb19613ef6b766`). The downloaded workbook still identifies 5 January 2026 in `Industry Averages!B1` and Australia, New Zealand and Canada in `F3`; all 96 industry and aggregate rows match the JSON snapshot's counts and beta values after XLS-to-XLSX conversion (maximum absolute floating-point representation difference `4.3e-14`). No snapshot values were changed. The original imported XLS bytes are not retained in this checkout, so the original file hash itself cannot be independently rechecked here.

Official source: <https://pages.stern.nyu.edu/~adamodar/pc/datasets/totalbetaRest.xls>

The official companion membership workbook was also downloaded for a read-only check. Its SHA-256 (`a1f4d70aa2cff728d846ca0b2fbdf7ea94030d2df6e140418920d3addb22c363`) differs from the imported workbook hash (`d6fa94e5745f6afeaad25ab7281d5b3b5a797b31d628c7846b4be34e35ce1c81`). The workbook has no embedded as-of date. After converting XLS to XLSX, all 4,278 regional records matched the pinned snapshot by source row and all eight imported fields, with no missing, extra or changed members. Four of those regional records have blank tickers; matching by row and company name avoids incorrectly treating them as absent. The original imported XLS bytes are not retained, so its pinned file hash cannot be independently reproduced.

Official source: <https://pages.stern.nyu.edu/~adamodar/pc/datasets/indname.xls>

Use `resolve_private_beta` for every non-demo valuation. It selects column F, **Total Unlevered Beta**, retains full precision, and records source hash, date, worksheet, cell, industry and constituents. The published total beta must reconcile to market unlevered beta divided by market correlation. Do not divide the published total beta again or select column G's total levered beta.

Collision-repair activity maps to Business & Consumer Services, supported by AMA and Boyd membership and their dated annual reports. The reviewed matcher recognizes “collision and panel repair” alongside collision-repair, panel-beating and vehicle-body-repair wording. It rejects customer-only and software-only mentions. This is a broad industry proxy, not a two-company bespoke beta. Reviewed auto-parts manufacturing activity has a separate mapping. Other published industries can be selected through the optional **Reviewed valuation industry** field, populated from the configured dataset. Broad, unsupported, conflicting and customer-industry-only descriptions do not receive an automatic scalar fallback. A provider-proposed category is a hint, not source evidence; provider mode retains actual client website passages for activity matching too.

The resolver blocks unavailable, invalid, future-dated and over-18-month-old sources, missing/nonpositive selected values, invalid reviewed selections and unsupported aggregate selections. A beta below one remains valid where supported by the source. Listing status alone does not mathematically require beta above one.

## Calculation and disclosure

The default premise is a completely undiversified private owner and an **all-equity operating valuation**. No financing tax shield is assumed without supported target market-value leverage and cost of debt. Actual net debt remains in the enterprise-to-equity bridge.

`compute_private_company_discount_rates` supports both this default and an explicit financed case:

- `beta_L = total_beta_U × [1 + (1 − tax) × market_value_D/E]`
- `cost_of_equity = risk_free_rate + beta_L × ERP`
- `WACC = equity_weight × cost_of_equity + debt_weight × cost_of_debt × (1 − tax)`

The relevering expression uses the conventional negligible-debt-beta approximation. Rates passed to the helper are percentages; tax and D/E are ratios. The current app does not infer market-value leverage from book equity. Scenario beta and return adjustments are displayed separately and are labelled model sensitivities. No 8–20% return band or beta-above-one floor is imposed. Terminal value retains the private-owner risk premise.

The first terminal-year cash flow is rebuilt at terminal growth, including working capital at that growth rate. The previous implementation scaled the final forecast cash flow and inadvertently carried its forecast-growth working-capital charge into perpetuity. Capital expenditure remains a scaled depreciation proxy; the report identifies the absence of an independently supported expansion-capex or terminal-ROIC plan.

The generated report deterministically includes the selected source, full regional industry membership, relevant activity research, scenario arithmetic and investor/financing premise. AI prose cannot replace the source beta. Evidence-mode risk-free rate, ERP, growth, marketability adjustment and multiple range remain model assumptions. A source-supported beta does not verify the whole valuation.

## Constituent activity research

`indname.xls` is a regional membership list, not proof of the companies or returns
included in Damodaran's regression or their weights. For an explicitly reviewed
industry selection, the report can attach published activity profiles for cohort
members that have separately reviewed evidence in
`backend/reference_data/industry-activity-peer-evidence.json`. It labels these as
context for reviewing the choice, not proof that the subject is comparable or that
the listed companies formed the beta sample. If member research is missing, the
report says so rather than inferring activity from a name or ticker.

Peer summaries and sources are filtered to the report's valuation date. A later
filing or later change in a member's business is excluded from an earlier-dated
report; curated summaries can carry dated versions when the activity changes.
New industry profiles require matching the exact regional ticker to `indname.xls`,
reviewing primary company or filing sources, recording limitations and dates, and
testing the result in a generated report. The application does not yet perform
automatic open-web research for every member of every published industry.

For the reviewed 2026-10 Towing case, the selected regional Trucking cohort has
four listed members. The source descriptions show a mixed group: three large
transport/logistics operators and Mobio, whose disclosed business is moving
services; its You Move Me franchise acquisition completed on 12 August 2026,
after the 5 January 2026 beta snapshot. The selection remains a broad proxy
requiring adviser review. The full cohort list and cited activity notes are in the
report; they do not justify changing the source beta to fit the multiple
cross-check.

## Updating and verifying

Use `scripts/import_damodaran_beta.py --help` to import a new supplied XLS pair offline with `xlrd>=2.0.2`. The application itself reads JSON and has no xlrd runtime dependency. Set `ACCOUNTIQ_BETA_DATA_PATH` to the reviewed snapshot when changing versions. Preserve historical snapshots for historical valuation dates. Update reviewed activity mappings only with actual constituent and business-activity evidence; do not hardcode client names.

The reusable `accountiq-private-beta` skill is staged in `docs/skills/accountiq-private-beta/` and installed in the user's personal Codex skills directory. It includes primary Damodaran methodology references.

Verification includes source hashes and cell arithmetic, rejection cases, beta below one, financed/unfinanced formulas, provider and evidence integration, terminal working-capital arithmetic, report source tables and actual browser delivery from the previously uploaded multi-year accounts. Private inputs, report PDFs and independent before/after arithmetic are retained under `output/verification/20261002-private-beta/`. No external AI response was exercised in this no-key acceptance run; provider integration was tested with controlled responses and real calculation code.
