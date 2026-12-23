"""Terminal growth must be funded and disclosed consistently in valuation drafts."""
import copy

import pytest

from private_beta_reporting import attach_private_beta_disclosure
from valuation import (
    build_sensitivity_analysis_table, build_terminal_cash_flow_schedule,
    compute_dcf, compute_dcf_sensitivity_matrix,
)


def _dcf(**overrides):
    assumptions = dict(
        ebitda=200_000, revenue=1_000_000, depreciation_per_year=20_000,
        capex_per_year=20_000, working_capital_ratio=.10, wacc=.10,
        growth_rate=.10, tax_rate=.28, years=1, terminal_growth=.02,
    )
    return compute_dcf(**{**assumptions, **overrides})


@pytest.mark.parametrize("working_capital_ratio", [-.10, 0, .10, .80])
def test_terminal_growth_funds_capital_and_keeps_maintenance_floor(working_capital_ratio):
    result = _dcf(working_capital_ratio=working_capital_ratio)
    terminal = result["terminal_year"]
    investment = result["terminal_reinvestment"]
    nopat = (200_000 - 20_000) * 1.10 * 1.02 * .72
    target = nopat * .02 / .10
    assert investment["target_net_reinvestment"] == pytest.approx(target, abs=.01)
    assert investment["growth_return_hurdle_pct"] == 10
    assert terminal["capex"] >= investment["maintenance_capex_floor"]
    assert investment["net_reinvestment"] >= target - .01
    assert terminal["fcff"] == pytest.approx(nopat - investment["net_reinvestment"], abs=.02)
    assert terminal["capex"] - terminal["depreciation"] + terminal["change_nwc"] == pytest.approx(
        investment["net_reinvestment"], abs=.02
    )


def test_maintenance_floor_can_exceed_return_hurdle():
    result = _dcf(capex_per_year=100_000)
    investment = result["terminal_reinvestment"]
    assert investment["growth_capex"] == 0
    assert investment["net_reinvestment"] > investment["target_net_reinvestment"]


@pytest.mark.parametrize(("ebitda", "terminal_growth", "basis"), [
    (10_000, .02, "scaled_capex_proxy_no_positive_nopat_or_discount_rate"),
    (200_000, 0, "scaled_capex_proxy_nonpositive_growth"),
    (200_000, -.02, "scaled_capex_proxy_nonpositive_growth"),
])
def test_unusable_growth_return_is_disclosed_without_inventing_a_rate(ebitda, terminal_growth, basis):
    result = _dcf(ebitda=ebitda, terminal_growth=terminal_growth)
    investment = result["terminal_reinvestment"]
    assert investment["basis"] == basis
    assert investment["growth_return_hurdle_pct"] is None
    assert investment["target_net_reinvestment"] is None
    assert investment["growth_capex"] == 0
    schedule = build_terminal_cash_flow_schedule(result)
    content = {"dcf_analysis": {"narrative": "DCF review."}}
    inputs = {"dcf_scenarios": {"mid": result}, "terminal_cash_flow_schedule": schedule}
    attach_private_beta_disclosure(content, inputs, "evidence")
    first = copy.deepcopy(content)
    attach_private_beta_disclosure(content, inputs, "evidence")
    assert content == first
    assert ["Growth-investment return hurdle", "Not applied"] in schedule["rows"]
    assert "review" in content["dcf_analysis"]["narrative"]


def test_sensitivity_base_uses_same_terminal_method_as_dcf():
    matrix = compute_dcf_sensitivity_matrix(
        ebitda=200_000, revenue=1_000_000, depreciation_per_year=20_000,
        capex_per_year=20_000, working_capital_ratio=.1,
        wacc_by_valuation_scenario_pct={"high": 8, "mid": 10, "low": 12},
        base_growth_pct=10, tax_rate=.28, years=1, terminal_growth_pct=2,
        illiquidity_discount=0,
    )
    for scenario, rate in (("high", .08), ("mid", .10), ("low", .12)):
        assert matrix["indicated_equity_value_rows"][1][scenario] == round(
            _dcf(wacc=rate)["enterprise_value_dcf"]
        )


def test_terminal_schedule_and_disclosure_include_the_model_assumption():
    result = _dcf()
    schedule = build_terminal_cash_flow_schedule(result)
    assert ["Growth-investment return hurdle", "10.0%"] in schedule["rows"]
    content = {"dcf_analysis": {"narrative": "DCF review."}}
    attach_private_beta_disclosure(
        content, {"dcf_scenarios": {"mid": result}, "terminal_cash_flow_schedule": schedule}, "evidence"
    )
    assert content["dcf_analysis"]["terminal_cash_flow_schedule"] == schedule
    assert "growth-reinvestment return hurdle" in content["dcf_analysis"]["narrative"]
    assert "requiring review" in content["dcf_analysis"]["narrative"]

@pytest.mark.parametrize(("base", "expected"), [
    (-50, [-50, -48, -46]), (-49, [-50, -49, -47]),
    (-20, [-22, -20, -18]), (30, [28, 30, 32]),
    (99, [97, 99, 100]), (100, [96, 98, 100]),
])
def test_sensitivity_keeps_order_and_actual_base_at_growth_boundaries(base, expected):
    assumptions = dict(
        ebitda=200_000, revenue=1_000_000, depreciation_per_year=20_000,
        capex_per_year=20_000, working_capital_ratio=.1, tax_rate=.28,
        years=5, terminal_growth_pct=2, illiquidity_discount=.2,
        gross_debt=400_000, cash=50_000, surplus_assets=10_000,
    )
    matrix = compute_dcf_sensitivity_matrix(
        **assumptions, base_growth_pct=base,
        wacc_by_valuation_scenario_pct={"high": 8, "mid": 10, "low": 12},
    )
    assert matrix["growth_rates_pct"] == expected
    assert len(set(expected)) == 3
    base_row = matrix["indicated_equity_value_rows"][expected.index(base)]
    for scenario, rate in (("high", .08), ("mid", .10), ("low", .12)):
        dcf = compute_dcf(
            ebitda=200_000, revenue=1_000_000, depreciation_per_year=20_000,
            capex_per_year=20_000, working_capital_ratio=.1, tax_rate=.28,
            years=5, terminal_growth=.02, wacc=rate, growth_rate=base / 100,
        )
        equity = dcf["enterprise_value_dcf"] - 400_000 + 50_000 + 10_000
        assert base_row[scenario] == pytest.approx(round(equity - max(equity, 0) * .2), abs=1)
    table = build_sensitivity_analysis_table(matrix, base_growth_pct=base)
    assert sum("- base" in row[0] for row in table["rows"]) == 1
    assert "- base" in table["rows"][expected.index(base)][0]


@pytest.mark.parametrize(("base", "step"), [(101, 2), (-51, 2), (float("nan"), 2), (8, 0), (8, float("inf"))])
def test_sensitivity_rejects_invalid_growth_grid(base, step):
    with pytest.raises(ValueError):
        compute_dcf_sensitivity_matrix(
            ebitda=200_000, revenue=1_000_000, depreciation_per_year=20_000,
            capex_per_year=20_000, working_capital_ratio=.1, tax_rate=.28, years=5,
            terminal_growth_pct=2, illiquidity_discount=0, base_growth_pct=base,
            growth_step_pct=step, wacc_by_valuation_scenario_pct={"high": 8, "mid": 10, "low": 12},
        )


def test_sensitivity_table_distinguishes_small_growth_steps():
    matrix = compute_dcf_sensitivity_matrix(
        ebitda=200_000, revenue=1_000_000, depreciation_per_year=20_000,
        capex_per_year=20_000, working_capital_ratio=.1, tax_rate=.28, years=5,
        terminal_growth_pct=2, illiquidity_discount=0, base_growth_pct=8,
        growth_step_pct=.01, wacc_by_valuation_scenario_pct={"high": 8, "mid": 10, "low": 12},
    )
    table = build_sensitivity_analysis_table(matrix, base_growth_pct=8)
    assert [row[0] for row in table["rows"]] == ["7.99%", "8.0% - base", "8.01%"]
