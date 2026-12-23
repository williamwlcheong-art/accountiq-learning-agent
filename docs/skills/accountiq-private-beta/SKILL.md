---
name: accountiq-private-beta
description: Source, map, implement and verify Damodaran total unlevered beta for AccountIQ private-business valuation reports. Use for AccountIQ beta or discount-rate changes and source refreshes, not general public-equity recommendations.
---

# AccountIQ private-business beta

Keep a traceable chain from the supplied dataset, through business classification and discount-rate calculation, to the generated report. Treat this as an AccountIQ valuation workflow; do not generalize its default owner-investor premise to every private-company transaction.

## Source and classification

- Use the approved Damodaran **Total Unlevered Beta** column. Distinguish it from average market unlevered beta and total levered beta. Do not divide a published total beta by correlation again.
- Preserve dataset version, effective date, stated region, industry, published sample count, full-precision value, source filename, SHA-256, worksheet and cell. Read the workbook's metadata; a folder named FY26 is not sufficient evidence of its date or population. Keep retrieval date separate from effective date.
- Match `indname.xls` to the beta snapshot's date and region. Join by industry and preserve company/ticker/region and source rows. Investigate date or count mismatches; do not silently substitute a current catalogue for an historical one.
- Determine the client's activities from its accounts, answers and reviewed website. Use listed members' own descriptions to support industry mapping. Similar words in a sector name do not establish comparability: collision repair, vehicle manufacturing and vehicle retail are different activities.
- Describe a broad industry proxy as such. `indname` establishes catalogue membership, not each firm's beta eligibility or contribution weight. Do not label two relevant members as the complete beta sample or recompute a custom beta from their names.
- For an unsupported or ambiguous activity, expose the unresolved mapping for review. Never silently use 1.0, a generic market row, or an invented sector. Reuse reviewed mappings for equivalent activities without hardcoding a client's identity.

## Discount-rate basis

- For AccountIQ's default undiversified private owner/buyer premise, start with sourced total unlevered beta. Listing status alone does not prove the investor's diversification. A diversified-acquirer or IPO premise needs an explicit, supported alternative; explain it rather than silently changing beta.
- Do not force beta above one or tune it to a desired multiple. Validate finite inputs and meaningful source provenance; a public-company-style discount-rate ceiling is not a validity test for total beta.
- Unless reviewed market-value leverage and current cost of debt are available, use an explicitly disclosed **all-equity/unlevered operating valuation**, with no financing tax shield. This is a modelling convention, not a claim that the client has no actual debt. With financing inputs, calculate levered total beta, cost of equity and WACC using consistent debt weights and tax assumptions. See [methodology and sources](references/methodology.md).
- Match the rate to FCFF. Retain the total-risk premise in terminal value unless an evidenced investor transition changes it. Do not mechanically revert total beta to one. Make terminal reinvestment and growth consistent; label maintenance-capex proxies as assumptions.
- Separate total-risk compensation, marketability adjustments and the enterprise-to-equity debt/cash bridge. Explain any illiquidity adjustment without charging the same risk twice. Actual debt still belongs in the equity bridge when the operating valuation uses an all-equity convention.

## Application integration and proof

Work within the repository's `AGENTS.md` and conventions. Follow the current `resolve_private_beta` source resolver and `compute_private_company_discount_rates` calculation APIs; locate their definitions before editing. Check `backend/evidence_research.py`, `backend/research_loop.py`, `backend/main.py`, `backend/valuation.py`, and report prompt/rendering paths so evidence and live-research modes use the same authoritative beta. The model must not replace a verified source value with prose-generated estimates.

Report the selected industry/region/date, source beta and correlation, mapping rationale, relevant listed members and their activity sources, investor/financing premise, scenario arithmetic and implied **EV/EBITDA**. Keep market observations, calculated figures and model assumptions distinct. Show unresolved comparability limits; do not present a source-supported beta as independently proving the whole valuation.

Verify the source cell and hash, correct column/region/date, mapping for an unseen equivalent business, rejection of unsupported mappings, and full-precision propagation through forecast and terminal rates. Test the all-equity case and any implemented financed case. Run affected calculation/research/report tests; then regenerate the real uploaded-accounts valuation through the application. Tie reported beta, rates, enterprise/equity values and implied multiple back to calculations and inspect the resulting report. Preserve the earlier report as superseded evidence. A passing parser test or updated skill alone does not prove the application's valuation is corrected.
