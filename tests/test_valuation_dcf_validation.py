"""DCF must reject invalid inputs before producing report values."""
import json

import pytest

from valuation import compute_dcf


def calculate(**overrides):
    inputs = dict(ebitda=200_000, revenue=1_000_000, depreciation_per_year=20_000,
                  capex_per_year=25_000, working_capital_ratio=.1, wacc=.10,
                  growth_rate=.08, tax_rate=.28, years=5, terminal_growth=.02)
    return compute_dcf(**{**inputs, **overrides})


@pytest.mark.parametrize("field", ["ebitda", "revenue", "depreciation_per_year",
    "capex_per_year", "working_capital_ratio", "wacc", "growth_rate", "tax_rate", "terminal_growth"])
@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf"), True, "0.1"])
def test_nonfinite_or_non_numeric_inputs_are_rejected(field, value):
    with pytest.raises(ValueError, match="finite number"):
        calculate(**{field: value})


@pytest.mark.parametrize("years", [0, -1, 1.5, True, None])
def test_forecast_requires_positive_integer_years(years):
    with pytest.raises(ValueError, match="forecast years"):
        calculate(years=years)


@pytest.mark.parametrize("overrides", [
    {"tax_rate": -.01}, {"tax_rate": 1.01}, {"growth_rate": -1.01},
    {"terminal_growth": -1.01}, {"wacc": -1}, {"revenue": -1},
    {"capex_per_year": -1}, {"depreciation_per_year": -1},
    {"revenue": None}, {"ebitda": None},
])
def test_invalid_economic_inputs_are_rejected(overrides):
    with pytest.raises(ValueError):
        calculate(**overrides)


def test_overflow_cannot_enter_a_report():
    with pytest.raises(ValueError, match="numeric range"):
        calculate(ebitda=1e308, growth_rate=1)


def test_valid_total_revenue_loss_and_zero_ratio_are_supported():
    result = calculate(growth_rate=-1, working_capital_ratio=0, revenue=None)
    assert result["yearly"][0]["ebitda"] == 0
    json.dumps(result, allow_nan=False)
