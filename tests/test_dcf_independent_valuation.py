"""Check discounted cash flows and terminal reinvestment against decimal arithmetic."""
from decimal import Decimal, localcontext
import random

import pytest

from valuation import build_executive_summary_table, build_valuation_summary_table, compute_dcf


def test_seeded_dcf_matches_independent_present_value_and_terminal_bridge():
    rng = random.Random(20261219)
    with localcontext() as context:
        context.prec = 36
        d = lambda value: Decimal(str(value))
        for _ in range(150):
            inputs = dict(ebitda=rng.randint(-50, 350) * 1000, revenue=rng.randint(500, 2000) * 1000,
                          depreciation_per_year=rng.randint(5, 60) * 1000,
                          capex_per_year=rng.randint(5, 100) * 1000,
                          working_capital_ratio=rng.choice([-.1, 0, .1, .25]),
                          wacc=rng.choice([.08, .1, .12, .16]), growth_rate=rng.choice([-.1, 0, .05, .15]),
                          tax_rate=.28, years=rng.choice([3, 5, 7]), terminal_growth=rng.choice([-.02, 0, .02, .04]))
            result = compute_dcf(**inputs)
            growth, wacc, terminal_growth, tax_rate, nwc = map(d, (
                inputs["growth_rate"], inputs["wacc"], inputs["terminal_growth"], inputs["tax_rate"], inputs["working_capital_ratio"]))
            base_ebitda, base_revenue = d(inputs["ebitda"]), d(inputs["revenue"])
            base_dep, base_capex = d(inputs["depreciation_per_year"]), d(inputs["capex_per_year"])
            years = inputs["years"]
            pv = Decimal(0)
            for year in range(1, years + 1):
                factor = (1 + growth) ** year
                ebit = (base_ebitda - base_dep) * factor
                tax = max(ebit, 0) * tax_rate
                change_nwc = base_revenue * (factor - (1 + growth) ** (year - 1)) * nwc
                fcff = ebit - tax + (base_dep - base_capex) * factor - change_nwc
                pv += fcff / (1 + wacc) ** year
                assert result["yearly"][year - 1]["fcff"] == pytest.approx(float(fcff), abs=.011, rel=0)
            end_factor = (1 + growth) ** years
            terminal_factor = end_factor * (1 + terminal_growth)
            terminal_ebit = (base_ebitda - base_dep) * terminal_factor
            nopat = terminal_ebit - max(terminal_ebit, 0) * tax_rate
            dep = base_dep * terminal_factor
            change_nwc = base_revenue * end_factor * terminal_growth * nwc
            capex = base_capex * terminal_factor
            if terminal_growth > 0 and nopat > 0:
                capex = max(capex, dep + nopat * terminal_growth / wacc - change_nwc)
            terminal_fcff = nopat + dep - capex - change_nwc
            terminal_value = terminal_fcff / (wacc - terminal_growth)
            terminal_pv = terminal_value / (1 + wacc) ** years
            assert result["terminal_year"]["fcff"] == pytest.approx(float(terminal_fcff), abs=.011, rel=0)
            assert result["terminal_value_npv"] == pytest.approx(float(terminal_pv), abs=.011, rel=0)
            assert result["enterprise_value_dcf"] == pytest.approx(float(pv + terminal_pv), abs=.011, rel=0)


@pytest.mark.parametrize("debt,cash,surplus,discount", [(30, 10, 5, .2), (200, 0, 0, .25), (0, 40, 10, .1)])
def test_report_equity_bridges_match_independent_arithmetic(debt, cash, surplus, discount):
    values = {"high": 150, "mid": 100, "low": 50}
    summary = build_executive_summary_table(enterprise_values=values, gross_debt=debt, cash=cash,
                                            surplus_assets=surplus, illiquidity_discount=discount)
    detail = build_valuation_summary_table(
        dcf_scenarios={key: {"enterprise_value": value} for key, value in values.items()},
        enterprise_values=values, wacc_by_valuation_scenario_pct={"high": 8, "mid": 10, "low": 12},
        multiples_result={f"enterprise_value_{key}": value for key, value in values.items()},
        gross_debt=debt, cash=cash, surplus_assets=surplus, illiquidity_discount=discount,
    )
    def money(value):
        return f"${value:,.0f}"
    summary_rows = {row[0]: row[1:] for row in summary["rows"]}
    detail_rows = {row[0]: row[1:] for row in detail["rows"]}
    for index, (scenario, label) in enumerate((("high", "DCF - high valuation"), ("mid", "DCF - midpoint"), ("low", "DCF - low valuation"))):
        equity = values[scenario] - debt + cash + surplus
        adjustment = max(equity, 0) * discount
        assert detail_rows[label][1:] == [money(values[scenario]), money(equity), money(adjustment), money(equity - adjustment)]
        assert summary_rows["Equity value before marketability discount"][index] == money(equity)
        assert summary_rows["Indicative equity value after marketability discount"][index] == money(equity - adjustment)
