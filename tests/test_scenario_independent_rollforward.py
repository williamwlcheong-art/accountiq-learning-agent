"""Independent arithmetic checks for linked income, cash, debt and equity forecasts."""
import random

import pytest

from financial_scenario import build_financial_cash_flow_scenario


def test_seeded_three_year_base_and_downside_match_independent_rollforward():
    rng = random.Random(20261218)
    for _ in range(100):
        operating = [{"revenue_growth_pct": rng.randint(-5, 12), "ebitda_margin_pct": rng.randint(15, 30),
                      "capex_pct": rng.randint(3, 7)} for _ in range(3)]
        tax_interest = [{"cash_tax_rate_pct": rng.randint(20, 30), "interest_rate_pct": rng.randint(3, 10)}
                        for _ in range(3)]
        working = [{"operating_current_assets_pct": rng.randint(25, 35),
                    "operating_current_liabilities_pct": rng.randint(10, 15)} for _ in range(3)]
        depreciation = [{"depreciation_pct": rng.randint(2, 5)} for _ in range(3)]
        funding = [{"new_borrowing": rng.randint(0, 20) * 1000,
                    "owner_capital_contributions": rng.randint(0, 10) * 1000} for _ in range(3)]
        repayments = [{"principal_repayment": rng.randint(10, 40) * 1000,
                       "owner_distributions": rng.randint(0, 10) * 1000} for _ in range(3)]
        payload = {
            "base": {"revenue": 1_000_000, "ebitda": 200_000, "cash": 500_000, "debt": 400_000,
                     "operating_working_capital": 150_000, "operating_current_assets": 300_000,
                     "operating_current_liabilities": 150_000, "total_assets": 3_000_000,
                     "total_liabilities": 900_000, "equity": 2_100_000, "fixed_assets": 1_200_000,
                     "currency": "NZD"},
            "assumptions": {}, "operating_schedule": operating, "tax_interest_schedule": tax_interest,
            "working_capital_schedule": working, "depreciation_schedule": depreciation,
            "funding_schedule": funding, "repayment_schedule": repayments,
            "downside_sensitivity": {"revenue_growth_reduction_pp": 2, "ebitda_margin_reduction_pp": 3,
                                     "interest_rate_increase_pp": 2},
        }
        result = build_financial_cash_flow_scenario(payload)
        for downside, case in ((False, result), (True, result["downside_sensitivity"]["result"])):
            revenue, cash, debt, equity = 1_000_000, 500_000, 400_000, 2_100_000
            current_assets, current_liabilities, fixed = 300_000, 150_000, 1_200_000
            assert case["balance_sheet_projection"]["available"]
            for year, (flow, balance) in enumerate(zip(case["projections"], case["balance_sheet_projection"]["projections"])):
                op, rates, wc, fund, repay = operating[year], tax_interest[year], working[year], funding[year], repayments[year]
                revenue *= 1 + (op["revenue_growth_pct"] - (2 if downside else 0)) / 100
                ebitda = revenue * (op["ebitda_margin_pct"] - (3 if downside else 0)) / 100
                dep = revenue * depreciation[year]["depreciation_pct"] / 100
                new_debt = debt + fund["new_borrowing"] - repay["principal_repayment"]
                interest = (debt + new_debt) / 2 * (rates["interest_rate_pct"] + (2 if downside else 0)) / 100
                tax = max(0, ebitda - dep - interest) * rates["cash_tax_rate_pct"] / 100
                new_assets = revenue * wc["operating_current_assets_pct"] / 100
                new_liabilities = revenue * wc["operating_current_liabilities_pct"] / 100
                operating_cf = ebitda - tax - ((new_assets - new_liabilities) - (current_assets - current_liabilities))
                capex = revenue * op["capex_pct"] / 100
                financing_cf = fund["new_borrowing"] + fund["owner_capital_contributions"] - interest - repay["principal_repayment"] - repay["owner_distributions"]
                cash += operating_cf - capex + financing_cf
                profit = ebitda - dep - interest - tax
                equity += profit + fund["owner_capital_contributions"] - repay["owner_distributions"]
                fixed += capex - dep
                assets = cash + new_assets + fixed + 1_000_000
                liabilities = new_liabilities + new_debt + 350_000
                for actual, expected in ((flow["revenue"], revenue), (flow["net_profit_after_tax"], profit),
                                         (flow["cash_flow_from_operations"], operating_cf),
                                         (flow["cash_flow_from_investing"], -capex),
                                         (flow["cash_flow_from_financing"], financing_cf), (flow["closing_cash"], cash),
                                         (balance["closing_equity"], equity), (balance["closing_fixed_assets"], fixed),
                                         (balance["total_assets"], assets), (balance["total_liabilities"], liabilities)):
                    assert actual == pytest.approx(expected, abs=0.011, rel=0)
                debt, current_assets, current_liabilities = new_debt, new_assets, new_liabilities
