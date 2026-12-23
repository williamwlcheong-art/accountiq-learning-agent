"""Deterministic source disclosure for private-owner discount rates."""
from __future__ import annotations

import re


_SELECTED_INDUSTRY_METHODS = {
    "user-selected published industry",
    "explicit published industry",
    "reviewed published industry selection",  # Older saved report inputs.
}


def beta_source_rows(beta: dict) -> list[list[str]]:
    source = beta["source_provenance"]["beta"]
    members = beta["source_provenance"]["constituents"]
    rows = [
        [source["filename"], source["url"],
         f"Supplied workbook snapshot dated {beta['as_of_date']}; {beta['geography']}; "
         f"{source['sheet']}!{source['cells']['total_unlevered_beta']}. Total unlevered beta, not market beta."],
        [members["filename"], members["url"],
         f"Supplied companion industry list: {members['sheet']}; {beta['constituent_count']} regional industry members. "
         "Original snapshot and source-row references retained; current downloads may differ."],
    ]
    for evidence in beta.get("selection_evidence", []):
        if evidence.get("url"):
            rows.append([
                evidence.get("title") or "Subject activity evidence",
                evidence["url"],
                f"Retrieved company-website evidence used for the activity mapping: {evidence.get('excerpt', '')}",
            ])
    for peer in beta["relevant_peers"]:
        for evidence in peer.get("evidence_sources", []):
            rows.append([evidence["title"], evidence["url"],
                         f"Published {evidence['published_date']}; {evidence['source_location']}. "
                         f"Activity cross-check for {peer['ticker']}: {peer['activity_summary']}"])
    return rows


def attach_private_beta_disclosure(content: dict, result: dict, generation_mode: str) -> None:
    """Override the source-critical section after any prose generator runs."""
    dcf_section = content.get("dcf_analysis")
    terminal_schedule = result.get("terminal_cash_flow_schedule") or {}
    terminal = (result.get("dcf_scenarios") or {}).get("mid", {}).get("terminal_reinvestment") or {}
    if isinstance(dcf_section, dict) and terminal_schedule.get("rows"):
        dcf_section["terminal_cash_flow_schedule"] = terminal_schedule
        basis = terminal.get("basis")
        if basis == "discount_rate_hurdle_with_maintenance_floor":
            disclosure = (
                "The first terminal-year cash flow includes net reinvestment for growth. "
                "The scenario discount rate is used as the growth-reinvestment return hurdle, "
                "with scaled maintenance capex as a floor. Additional growth capex is modelled when "
                "needed after operating working capital. This is a model assumption requiring review; "
                "the maintenance estimate and terminal return are not independently verified."
            )
        elif basis == "scaled_capex_proxy_no_positive_nopat_or_discount_rate":
            disclosure = (
                "Positive terminal growth is assumed, but a positive terminal operating profit "
                "and discount rate are required to estimate growth reinvestment from a return on capital. "
                "The scaled capex estimate is retained as a proxy. Sustainable reinvestment "
                "requires explicit review before relying on the terminal value."
            )
        else:
            disclosure = (
                "The first terminal-year cash flow uses scaled capex and the change in operating "
                "working capital. No positive-growth return-on-capital assumption is applied. "
                "The terminal reinvestment assumption requires review."
            )
        narrative = str(dcf_section.get("narrative") or "")
        if disclosure not in narrative:
            dcf_section["narrative"] = narrative.rstrip() + "\n\n" + disclosure
    beta = result.get("private_beta")
    if not beta:
        return
    rates = result["private_discount"]
    source = beta["source_provenance"]["beta"]
    market_assumptions = (
        "Risk-free rate, equity risk premium, growth and the multiples cross-check remain model assumptions in this evidence-mode draft; "
        "the supplied beta workbook does not verify those inputs."
        if generation_mode == "evidence" else
        "Risk-free rate and equity risk premium are separate research inputs; the supplied beta workbook does not verify those inputs."
    )
    financing_premise = (
        "No target market-value capital structure or supported cost of debt has been supplied. The model therefore uses an explicit "
        "all-equity operating valuation basis: required return = risk-free rate + total unlevered beta × equity risk premium. "
        "It assumes no financing tax-shield benefit; this does not mean the company has no actual debt. Actual net debt is deducted "
        "separately in the enterprise-to-equity bridge. A financed WACC requires beta to be relevered at a supported target market-value "
        "D/E ratio and cost of equity to be weighted with after-tax cost of debt."
        if rates["basis"] == "unlevered_all_equity" else
        f"The model relevers total unlevered beta at the supported target market-value debt/equity ratio of {rates['target_debt_to_equity']:.4f} "
        f"using betaL = betaU × [1 + (1 - tax rate) × D/E]. Cost of equity is weighted at {rates['equity_weight']:.2%} and "
        f"the {rates['cost_of_debt_pct']:.2f}% pre-tax cost of debt at {rates['debt_weight']:.2%}, after the {rates['tax_rate']:.2%} tax allowance. "
        "Actual net debt is deducted separately in the enterprise-to-equity bridge."
    )
    financing_evidence = rates.get("financing_evidence")
    if financing_evidence:
        financing_premise += (
            f" The account user confirmed a market-value financing premise dated {financing_evidence['as_of']}. "
            f"Supplied basis: {financing_evidence['source']}. These inputs have not been independently verified. "
            "The same tax rate is used in forecast cash flows. Target leverage is distinct from the actual debt deducted in the equity bridge."
        )
    website_activity_evidence = next(
        (item for item in beta.get("selection_evidence", []) if item.get("url")),
        None,
    )
    selection_rationale = beta["selection_rationale"]
    if beta.get("selection_method") in _SELECTED_INDUSTRY_METHODS:
        selection_rationale = (
            f"The published industry '{beta['industry']}' was selected as a broad proxy. "
            "The selection has not been independently verified. A reviewer should confirm its fit to the business activity and the scope of the regional cohort."
        )
        user_reason = str(beta.get("user_selection_rationale") or "").strip()
        selection_rationale += (
            f" The account user supplied this reason: {user_reason}"
            if user_reason else " The account user supplied no selection reason."
        )
    researched_peers = [
        peer for peer in beta.get("relevant_peers", []) if peer.get("evidence_sources")
    ]
    if beta.get("selection_method") in _SELECTED_INDUSTRY_METHODS:
        if researched_peers:
            peer_context = (
                f"Public sources describe {len(researched_peers)} of the {beta['constituent_count']} listed regional cohort members. "
                "These descriptions help a reviewer assess the breadth and fit of the selected industry; they do not establish which "
                "companies or returns entered Damodaran's regression, how they were weighted, or that the cohort is a close proxy for the subject. "
            )
        else:
            peer_context = (
                "The companion list identifies the regional cohort members, but independently sourced activity descriptions were not available "
                "for this selection. Their industry-list membership does not establish regression inclusion, weighting, or close comparability to the subject. "
            )
    elif researched_peers:
        peer_context = (
            "Published activity evidence for the highlighted members supports the activity mapping; their individual betas have not been averaged into a bespoke sample. "
        )
    else:
        peer_context = (
            "The highlighted regional members match the reviewed SIC mapping in the supplied list; independently sourced activity descriptions were not available for them. "
        )
    narrative = (
        f"The valuation uses Damodaran's total unlevered beta of {beta['total_unlevered_beta']:.6f} for "
        f"{beta['industry']}, {beta['geography']}, dated {beta['as_of_date']}. "
        f"The source is {source['filename']}, {source['sheet']}!{source['cells']['total_unlevered_beta']}. "
        f"Its market unlevered beta of {beta['market_unlevered_beta']:.6f} divided by market correlation "
        f"{beta['market_correlation']:.6f} produces the selected total-risk beta. "
        "This adopts a completely undiversified private-owner perspective. Private ownership alone does not imply a beta above 1. "
        f"{selection_rationale} "
        + (
            "The activity mapping is supported by the retained company website, which describes "
            f"{website_activity_evidence.get('activity_summary', 'the business activity reviewed for classification')} "
            "(full source link in Sources and References). "
            if website_activity_evidence else ""
        ) +
        f"The companion industry list contains {beta['constituent_count']} members against {beta['source_firm_count']} firms in the beta table. "
        + peer_context +
        "The complete regional industry list is provided below.\n\n"
        f"{financing_premise}\n\n"
        "The high and low valuations use the displayed beta sensitivities and return adjustments, which are model scenario assumptions. "
        "The same private-owner risk basis continues into terminal value; beta does not automatically revert to 1. "
        "Illiquidity remains a separate model adjustment requiring review for overlap with other risks. "
        f"{market_assumptions} " + " ".join(beta["limitations"])
    )
    source_table = {"headers": ["Evidence", "Source / selected value"], "rows": [
        ["Industry and region", f"{beta['industry']} - {beta['geography']}"],
        ["Total unlevered beta used", f"{beta['total_unlevered_beta']:.9f}"],
        ["Market unlevered beta (not selected)", f"{beta['market_unlevered_beta']:.9f}"],
        ["Market correlation", f"{beta['market_correlation']:.9f}"],
        ["Dataset / source date", f"{beta['dataset_id']} / {beta['as_of_date']}"],
        ["Valuation date for source validation", beta["valuation_date"]],
        ["Workbook cell", f"{source['filename']} / {source['sheet']}!{source['cells']['total_unlevered_beta']}"],
        ["Beta workbook SHA-256", source["sha256"]],
        ["Industry list SHA-256", beta["source_provenance"]["constituents"]["sha256"]],
        ["Industry selection", beta["selection_method"]],
        ["Discount-rate basis", rates["rate_label"]],
    ]}
    if financing_evidence:
        source_table["rows"].extend([
            ["Financing source date", financing_evidence["as_of"]],
            ["Account-supplied financing basis", financing_evidence["source"]],
            ["Financing verification", "Account user confirmed; independent review required"],
        ])
    members_table = {"headers": ["Listed industry member", "Ticker", "Country", "indname.xls row"],
                     "rows": [[p["name"], p["ticker"], p["country"], str(p["source_row"])] for p in beta["constituents"]]}
    peer_table_title = (
        "Listed cohort member activity context"
        if beta.get("selection_method") in _SELECTED_INDUSTRY_METHODS
        else "Activity cross-check"
    )
    peer_table = {"headers": [peer_table_title, "Published activities / scope", "Source and scope note"], "rows": []}
    for peer in beta["relevant_peers"]:
        source_note = "; ".join(
            f"{s['title']} ({s['published_date']}), {s['source_location']}; full URL in Sources and References"
            for s in peer.get("evidence_sources", [])
        ) or "indname.xls only; activity not independently researched"
        limitations = peer.get("activity_limitations") or peer.get("limitations") or []
        if limitations:
            source_note += f" Scope: {limitations[0]}"
        peer_table["rows"].append([
            peer["name"] if peer["ticker"] in peer["name"] else f"{peer['name']} ({peer['ticker']})",
            peer.get("activity_summary", f"Industry catalogue classification: SIC {peer['sic']}; specific activities require further research."),
            source_note,
        ])
    section = {"narrative": narrative, "table": result["wacc_assumptions_table"],
               "beta_source_table": source_table, "industry_constituents_table": members_table}
    if peer_table["rows"]:
        section["peer_activity_table"] = peer_table
    content["wacc_assumptions"] = section

    market_position = content.get("market_position")
    if isinstance(market_position, dict):
        existing = str(market_position.get("narrative") or "").strip()
        if beta.get("selection_method") in _SELECTED_INDUSTRY_METHODS:
            existing = re.sub(
                r"The report treats .+? as operating in General SME(?: in [^.]+)?\.",
                "The profile uses General SME as a broad category label; it does not determine the discount-rate beta.",
                existing,
                flags=re.IGNORECASE,
            )
            clarification = (
                "Industry context and beta selection serve different purposes. The published Damodaran "
                f"industry '{beta['industry']}' was selected as a broad proxy. "
                "The selection requires independent review of its fit to the subject's activities. "
                "The published regional cohort is a risk proxy; its members are not transaction comparables or a bespoke beta sample."
            )
        else:
            clarification = (
                f"Industry context and beta selection serve different purposes. A broad profile label such as “General SME” "
                f"does not determine the beta: the discount-rate beta is classified by the subject's operating activity as {beta['industry']}, "
                "using the retained website and business-activity evidence documented in this report. "
                "The published regional industry cohort is a broad risk proxy; highlighted members corroborate the activity mapping but do not form transaction comparables or a bespoke beta sample."
            )
        if clarification not in existing:
            market_position["narrative"] = f"{existing}\n\n{clarification}" if existing else clarification

