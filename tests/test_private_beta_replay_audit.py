import copy

import pytest

from scripts.audit_private_beta_replay import audit_dcf_cash_flows, audit_report_bridge
from valuation import build_wacc_assumptions_table, compute_private_company_discount_rates


@pytest.mark.parametrize("debt_ratio", [0, 0.4])
def test_report_bridge_checks_financing_and_detects_tampering(debt_ratio):
    discount = compute_private_company_discount_rates(
        risk_free_rate=4, erp=5.5, total_unlevered_beta=2.5,
        target_debt_to_equity=debt_ratio, cost_of_debt_pct=8 if debt_ratio else None,
    )
    wacc = build_wacc_assumptions_table(
        risk_free_rate=4, erp=5.5, industry_beta=2.5,
        wacc_by_valuation_scenario_pct=discount["wacc_scenarios_pct"],
        illiquidity_discount=0.1, private_discount=discount,
    )
    def table(*rows):
        return {"table": {"rows": rows}}
    content = {
        "wacc_assumptions": {"table": wacc},
        "dcf_analysis": table(["Less: net debt", "($20)", "($20)", "($20)"],
                              ["Add: surplus assets", "$5", "$5", "$5"]),
        "valuation_summary": table(*[[label, "rate", "$100", "$85", "$8", "$77"]
                                      for label in ("DCF - high valuation", "DCF - midpoint", "DCF - low valuation")]),
        "multiples_crosscheck": table(["Normalised EBITDA", "$25", "$25", "$25"],
                                      ["EV/EBITDA multiple", "3.00x", "4.00x", "5.00x"],
                                      ["Indicated enterprise value", "$75", "$100", "$125"]),
    }
    research = {"private_beta": {"total_unlevered_beta": 2.5}, "private_discount": discount,
                "risk_free_rate": 4, "erp": 5.5}
    assert audit_report_bridge(content, research)["dcf_implied_ev_ebitda"] == [4, 4, 4]
    bad = copy.deepcopy(content)
    bad["valuation_summary"]["table"]["rows"][0][3] = "$90"
    with pytest.raises(ValueError, match="Enterprise-to-equity"):
        audit_report_bridge(bad, research)


def test_dcf_cash_flow_audit_detects_schedule_terminal_and_source_errors():
    from valuation import (
        build_dcf_analysis_table, build_forecast_cash_flow_schedule,
        build_terminal_cash_flow_schedule, compute_dcf,
    )

    basis = {"revenue": 1_000_000, "ebitda": 200_000,
             "depreciation": -20_000, "operating_working_capital": 100_000}
    model = compute_dcf(200000, 0.15, 0.05, 0.28, 5, 0.025,
                        capex_per_year=20000, revenue=1000000,
                        depreciation_per_year=20000, working_capital_ratio=0.1)
    cases = dict.fromkeys(("high", "mid", "low"), model)
    section = {
        "table": build_dcf_analysis_table(
            dcf_scenarios=cases, enterprise_values=dict.fromkeys(cases, model["enterprise_value_dcf"]),
            wacc_by_valuation_scenario_pct=dict.fromkeys(cases, 15), terminal_growth_pct=2.5,
            revenue=1000000, normalised_ebitda=200000, depreciation_base=20000,
            maintenance_capex=20000, working_capital_ratio_pct=10, illiquidity_discount=0,
        ),
        "cash_flow_schedule": build_forecast_cash_flow_schedule(model),
        "terminal_cash_flow_schedule": build_terminal_cash_flow_schedule(model),
    }
    research = {"inflation_rate": 2.5, "private_discount": {
        "tax_rate": 0.28, "wacc_scenarios_pct": {"low": 15},
        "valuation_scenarios": {"mid": {"discount_rate_pct": 15}},
    }}
    assert audit_dcf_cash_flows({"dcf_analysis": section}, research, basis)["forecast_years_checked"] == 5
    for table, label in (("cash_flow_schedule", "Free cash flow to firm"),
                         ("terminal_cash_flow_schedule", "Free cash flow to firm"),
                         ("table", "Enterprise value")):
        changed = copy.deepcopy(section)
        row = next(row for row in changed[table]["rows"] if row[0] == label)
        row[2 if table == "table" else 1] = "$1"
        with pytest.raises(ValueError, match="independently calculated"):
            audit_dcf_cash_flows({"dcf_analysis": changed}, research, basis)
    with pytest.raises(ValueError, match="reviewed source"):
        audit_dcf_cash_flows({"dcf_analysis": section}, research, {**basis, "ebitda": 1})
