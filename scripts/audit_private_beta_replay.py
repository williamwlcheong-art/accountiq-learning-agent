"""Check a saved valuation report against its private-beta evidence.

Usage: python scripts/audit_private_beta_replay.py REPORT.json RESEARCH.json
"""
from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path


def _number(cell: str) -> float:
    match = re.fullmatch(r"\s*\(?\s*(?:NZD\s*|NZ\$|\$)?\s*([\d,]+(?:\.\d+)?)\s*%?\s*\)?\s*", str(cell))
    if not match:
        raise ValueError(f"Expected a numeric report cell, got {cell!r}")
    value = float(match.group(1).replace(",", ""))
    return -value if "(" in cell else value


def audit_report_bridge(content: dict, research: dict) -> dict:
    """Reconcile displayed, rounded report cells to the sourced rate and bridges."""
    def rows(section):
        return {row[0]: row[1:] for row in content[section]["table"]["rows"]}

    def close(actual, expected, tolerance, label):
        if not math.isfinite(actual) or not math.isfinite(expected) or abs(actual - expected) > tolerance:
            raise ValueError(f"{label} does not reconcile")

    beta = research["private_beta"]["total_unlevered_beta"]
    discount = research["private_discount"]
    wacc = rows("wacc_assumptions")
    for index, scenario in enumerate(("high", "mid", "low")):
        case = discount["valuation_scenarios"][scenario]
        close(_number(wacc["Industry total unlevered beta (source)"][index]), beta, 0.000001, "Source beta")
        levered = case["total_unlevered_beta"] * (1 + (1 - discount["tax_rate"]) * discount["target_debt_to_equity"])
        close(case["total_levered_beta"], levered, 1e-10, "Relevered beta")
        equity_cost = research["risk_free_rate"] + levered * research["erp"] + case["scenario_adjustment_pct"]
        rate = equity_cost * discount["equity_weight"] + (discount["cost_of_debt_pct"] or 0) * (1 - discount["tax_rate"]) * discount["debt_weight"]
        close(case["discount_rate_pct"], rate, 1e-9, "Model discount rate")
        close(_number(wacc["Cost of equity"][index]), equity_cost, 0.0051, "Reported equity cost")
        rate_label = "Private-company WACC" if discount["debt_weight"] else "Unlevered required return (all-equity basis)"
        close(_number(wacc[rate_label][index]), rate, 0.0051, "Reported discount rate")

    dcf = rows("dcf_analysis")
    summary = rows("valuation_summary")
    ebitda = _number(rows("multiples_crosscheck")["Normalised EBITDA"][1])
    if ebitda <= 0:
        raise ValueError("Positive normalised EBITDA is required for implied multiples")
    implied = []
    for index, label in enumerate(("DCF - high valuation", "DCF - midpoint", "DCF - low valuation")):
        _, ev, equity, discount_amount, final_equity = summary[label]
        ev, equity, discount_amount, final_equity = map(_number, (ev, equity, discount_amount, final_equity))
        close(equity, ev + _number(dcf["Less: net debt"][index]) + _number(dcf["Add: surplus assets"][index]), 2, "Enterprise-to-equity bridge")
        close(final_equity, equity - discount_amount, 2, "Marketability bridge")
        implied.append(ev / ebitda)
    multiples = rows("multiples_crosscheck")
    for multiple, earnings, ev in zip(multiples["EV/EBITDA multiple"], multiples["Normalised EBITDA"], multiples["Indicated enterprise value"], strict=True):
        close(_number(ev), _number(multiple.removesuffix("x")) * _number(earnings), 2, "Multiple cross-check")
    return {"dcf_implied_ev_ebitda": implied, "discount_rates_pct": discount["wacc_scenarios_pct"]}


def audit_dcf_cash_flows(content: dict, research: dict, source_basis: dict) -> dict:
    """Rebuild the displayed midpoint FCFF and terminal EV from the stated inputs."""
    section = content["dcf_analysis"]

    def rows(table):
        result = {}
        for row in table["rows"]:
            if row[0] in result:
                raise ValueError(f"Duplicate DCF row: {row[0]}")
            result[row[0]] = row[1:]
        return result

    def close(cell, expected, tolerance, label):
        observed = _number(cell)
        if not math.isfinite(expected) or abs(observed - expected) > tolerance:
            raise ValueError(f"{label}: report {observed} differs from independently calculated {expected}")

    inputs = rows(section["table"])
    forecast = rows(section["cash_flow_schedule"])
    terminal = rows(section["terminal_cash_flow_schedule"])
    revenue = _number(inputs["Base revenue"][1])
    ebitda = _number(inputs["Normalised EBITDA"][1])
    depreciation = _number(inputs["Base depreciation"][1])
    capex = _number(inputs["Maintenance capex"][1])
    if abs(revenue - float(source_basis["revenue"])) > 0.51 or abs(ebitda - float(source_basis["ebitda"])) > 0.51:
        raise ValueError("DCF base revenue or unadjusted EBITDA differs from the reviewed source")
    source_da = abs(float(source_basis["depreciation"]))
    if abs(depreciation - source_da) > 0.51 or abs(capex - source_da) > 0.51:
        raise ValueError("DCF depreciation or maintenance-capex proxy differs from the reviewed source")
    working_capital_ratio = round(float(source_basis["operating_working_capital"]) / revenue, 6) if revenue else float("nan")
    rate = float(research["private_discount"]["valuation_scenarios"]["mid"]["discount_rate_pct"]) / 100
    tax_rate = float(research["private_discount"]["tax_rate"])
    if revenue <= 0 or not forecast.get("Revenue"):
        raise ValueError("A positive base revenue and forecast are required")
    growth = _number(forecast["Revenue"][0]) / revenue - 1
    terminal_growth = min(float(research["inflation_rate"]),
                          float(research["private_discount"]["wacc_scenarios_pct"]["low"]) - 0.5) / 100
    years = len(forecast["Revenue"])
    if not years or not 0 <= tax_rate <= 1 or rate <= terminal_growth or not math.isfinite(working_capital_ratio):
        raise ValueError("Invalid DCF audit assumptions")
    discounted_total = 0.0
    for year in range(1, years + 1):
        prior_revenue = revenue
        revenue *= 1 + growth
        ebitda *= 1 + growth
        depreciation *= 1 + growth
        capex *= 1 + growth
        ebit = ebitda - depreciation
        tax = max(ebit, 0) * tax_rate
        change_wc = (revenue - prior_revenue) * working_capital_ratio
        fcff = ebit - tax + depreciation - capex - change_wc
        discounted = fcff / (1 + rate) ** year
        for label, expected in (
            ("Revenue", revenue), ("EBITDA", ebitda), ("EBIT", ebit), ("Tax", tax),
            ("Maintenance capex", capex), ("Change in operating working capital", change_wc),
            ("Free cash flow to firm", fcff), ("Discounted free cash flow", discounted),
        ):
            close(forecast[label][year - 1], expected, 0.75 + year * 2, f"Year {year} {label}")
        discounted_total += discounted

    terminal_revenue = revenue * (1 + terminal_growth)
    terminal_ebitda = ebitda * (1 + terminal_growth)
    terminal_da = depreciation * (1 + terminal_growth)
    terminal_ebit = terminal_ebitda - terminal_da
    terminal_tax = max(terminal_ebit, 0) * tax_rate
    nopat = terminal_ebit - terminal_tax
    terminal_wc = revenue * terminal_growth * working_capital_ratio
    floor = capex * (1 + terminal_growth)
    target = nopat * terminal_growth / rate if terminal_growth > 0 and nopat > 0 and rate > 0 else None
    terminal_capex = max(floor, terminal_da + target - terminal_wc) if target is not None else floor
    reinvestment = terminal_capex - terminal_da + terminal_wc
    terminal_fcff = nopat - reinvestment
    for label, expected in (
        ("Revenue", terminal_revenue), ("EBITDA", terminal_ebitda), ("Depreciation", terminal_da),
        ("EBIT", terminal_ebit), ("Tax", terminal_tax), ("Net operating profit after tax", nopat),
        ("Maintenance capex floor", floor), ("Additional growth capex", terminal_capex - floor),
        ("Total capital expenditure", terminal_capex), ("Additional operating working capital", terminal_wc),
        ("Net reinvestment", reinvestment), ("Free cash flow to firm", terminal_fcff),
    ):
        close(terminal[label][0], expected, 0.75 + years * 2, "Terminal " + label)
    ev = discounted_total + terminal_fcff / (rate - terminal_growth) / (1 + rate) ** years
    close(inputs["Enterprise value"][1], ev, 1.0 + years * 3, "Midpoint DCF enterprise value")
    return {"forecast_years_checked": years, "midpoint_enterprise_value": ev,
            "terminal_fcff": terminal_fcff, "discount_rate_pct": rate * 100}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("research", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit_report_bridge(json.loads(args.report.read_text()), json.loads(args.research.read_text())), indent=2))
