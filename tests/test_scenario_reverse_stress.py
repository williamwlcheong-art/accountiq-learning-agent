import copy

import pytest

from financial_scenario import build_financial_cash_flow_scenario
from scenario_reverse_stress import reverse_stress_cash_reserve
from test_financial_scenario import _scenario_payload
from test_monthly_cash_timing import schedule


def simple_payload():
    return {
        "base": {"revenue": 1000, "ebitda": 200, "cash": 100, "debt": 0,
                 "operating_working_capital": 0, "currency": "NZD"},
        "assumptions": {"revenue_growth_pct": 0, "ebitda_margin_pct": 20,
                        "depreciation_pct": 0, "cash_tax_rate_pct": 0, "capex_pct": 0,
                        "operating_working_capital_pct": 0, "interest_rate_pct": 0,
                        "annual_principal_repayment": 0},
        "minimum_cash_reserve": 250,
    }


def test_threshold_is_first_grid_step_and_does_not_mutate_input():
    payload = simple_payload()
    original = copy.deepcopy(payload)
    result = reverse_stress_cash_reserve(payload)
    assert result["status"] == "breach_found"
    assert result["frequency"] == "year_end"
    assert result["margin_reduction_pp"] == 5.01
    assert result["lowest_cash"] == pytest.approx(249.9)
    assert result["lowest_year"] == 1
    assert payload == original
    for shock, breach in ((5, False), (5.01, True)):
        changed = copy.deepcopy(payload)
        changed["assumptions"]["ebitda_margin_pct"] -= shock
        cash = build_financial_cash_flow_scenario(changed)["projections"][0]["closing_cash"]
        assert (cash < 250) is breach


def test_fractional_cent_reserve_uses_modelled_cent_target():
    payload = simple_payload()
    payload["minimum_cash_reserve"] = 300.004
    result = reverse_stress_cash_reserve(payload)
    assert result["minimum_cash_reserve"] == 300
    assert result["status"] == "breach_found"
    assert result["margin_reduction_pp"] == 0.01


def test_threshold_can_occur_in_later_year_and_respects_monthly_timing():
    payload = simple_payload()
    payload["minimum_cash_reserve"] = 0
    annual = reverse_stress_cash_reserve(payload)
    assert annual["margin_reduction_pp"] == 23.34
    assert annual["lowest_year"] == 3
    assert annual["first_breach_year"] == 3
    assert annual["first_breach_month"] is None
    payload["monthly_cash_timing_schedule"] = schedule()
    payload["monthly_cash_timing_schedule"][0]["operations"] = [0] * 11 + [10000]
    monthly = reverse_stress_cash_reserve(payload)
    assert monthly["frequency"] == "month_end"
    assert monthly["status"] == "breach_found"
    assert monthly["lowest_month"] is not None
    assert monthly["first_breach_month"] is not None
    assert monthly["margin_reduction_pp"] <= annual["margin_reduction_pp"]


def test_yearly_margins_move_together_and_downside_is_not_compounded():
    payload = simple_payload()
    payload["operating_schedule"] = [
        {"revenue_growth_pct": 0, "ebitda_margin_pct": margin, "capex_pct": 0}
        for margin in (20, 25, 30)
    ]
    for key in ("revenue_growth_pct", "ebitda_margin_pct", "capex_pct"):
        del payload["assumptions"][key]
    payload["downside_sensitivity"] = {"revenue_growth_reduction_pp": 99}
    result = reverse_stress_cash_reserve(payload)
    assert result["margin_reduction_pp"] == 5.01
    assert result["maximum_tested_reduction_pp"] == 220


def test_baseline_breach_and_no_breach_are_distinct():
    payload = simple_payload()
    payload["minimum_cash_reserve"] = 301
    assert reverse_stress_cash_reserve(payload)["status"] == "baseline_below_reserve"
    assert reverse_stress_cash_reserve(payload)["first_breach_year"] == 1
    payload["minimum_cash_reserve"] = 0
    payload["base"]["cash"] = 10_000
    result = reverse_stress_cash_reserve(payload)
    assert result["status"] == "no_breach_in_range"
    assert result["maximum_tested_reduction_pp"] == 220
    assert result["margin_reduction_pp"] is None


def test_unavailable_monthly_timing_does_not_fall_back_to_annual():
    payload = simple_payload()
    payload["base"]["cash"] = 1e14
    payload["monthly_cash_timing_schedule"] = schedule()
    result = reverse_stress_cash_reserve(payload)
    assert result["status"] == "unavailable"
    assert result["frequency"] == "month_end"
    assert result["lowest_cash"] is None


def test_tax_and_debt_threshold_matches_direct_model_at_adjacent_steps():
    payload = _scenario_payload()
    payload["minimum_cash_reserve"] = 100_000
    result = reverse_stress_cash_reserve(payload)
    assert result["status"] == "breach_found"
    shock = result["margin_reduction_pp"]
    for reduction, expected_breach in ((shock - 0.01, False), (shock, True)):
        changed = copy.deepcopy(payload)
        changed["assumptions"]["ebitda_margin_pct"] -= reduction
        projections = build_financial_cash_flow_scenario(changed)["projections"]
        assert (min(row["closing_cash"] for row in projections) < 100_000) is expected_breach


@pytest.mark.parametrize("reserve", [None, -1, "NaN", True])
def test_reserve_is_required_and_validated(reserve):
    payload = _scenario_payload()
    payload["minimum_cash_reserve"] = reserve
    with pytest.raises(ValueError):
        reverse_stress_cash_reserve(payload)
