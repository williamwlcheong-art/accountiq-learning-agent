"""Market-value financing is explicit, validated and applied consistently."""
from datetime import date

import pytest

import main
from valuation import compute_private_company_discount_rates, compute_dcf
from valuation_financing import normalise_valuation_financing


FINANCING = {
    "basis": "market_value_financed", "target_de_pct": 40, "cost_of_debt_pct": 8,
    "tax_pct": 25, "source": "Reviewed target market values and lender quote, fictional.",
    "as_of": "2026-11-01", "confirmed": True,
}


def test_default_and_financed_premises_are_idempotent():
    assert normalise_valuation_financing(None) == {"basis": "all_equity"}
    premise = normalise_valuation_financing(FINANCING, date(2026, 11, 28))
    assert normalise_valuation_financing(premise, "2026-11-28") == premise
    rates = compute_private_company_discount_rates(
        risk_free_rate=4, total_unlevered_beta=2, erp=5.5,
        target_debt_to_equity=premise["target_de_pct"] / 100,
        cost_of_debt_pct=premise["cost_of_debt_pct"], tax_rate=premise["tax_pct"] / 100,
    )
    assert rates["valuation_scenarios"]["mid"]["total_levered_beta"] == pytest.approx(2.6)
    assert rates["valuation_scenarios"]["mid"]["discount_rate_pct"] == pytest.approx((4 + 2.6 * 5.5 + 8 * .75 * .4) / 1.4)
    kwargs = dict(ebitda=100000, wacc=.15, growth_rate=.02, years=5, terminal_growth=.02,
                  revenue=500000, depreciation_per_year=10000, capex_per_year=10000, working_capital_ratio=.1)
    low_tax = compute_dcf(**kwargs, tax_rate=.25)
    high_tax = compute_dcf(**kwargs, tax_rate=.28)
    assert low_tax["yearly"][0]["tax"] < high_tax["yearly"][0]["tax"]


@pytest.mark.parametrize("change", [
    {"confirmed": False}, {"confirmed": "true"}, {"target_de_pct": 0}, {"target_de_pct": True},
    {"cost_of_debt_pct": float("nan")}, {"cost_of_debt_pct": 101}, {"tax_pct": -1},
    {"tax_pct": 100}, {"source": "unknown"}, {"as_of": "2026-12-01"},
    {"as_of": "not a date"}, {"extra": 1},
])
def test_financing_rejects_incomplete_or_unsafe_inputs(change):
    with pytest.raises(ValueError):
        normalise_valuation_financing({**FINANCING, **change}, "2026-11-28")


def test_api_validation_returns_actionable_error():
    with pytest.raises(main.HTTPException) as err:
        main._validate_valuation_intake_answers({
            "valuation_purpose": "understand_value", "owner_dependency": "unknown",
            "customer_concentration": "unknown", "revenue_quality": "unknown",
            "revenue_outlook": "not_sure", "valuation_financing": {**FINANCING, "confirmed": False},
        })
    assert err.value.status_code == 422
    assert "Confirm" in err.value.detail
