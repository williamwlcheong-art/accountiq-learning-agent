import json
import math
import random
import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from financial_scenario import build_financial_cash_flow_scenario
from financial_scenario_report import (
    _downside_cash_difference_table,
    build_financial_scenario_report_appendix,
    normalise_financial_scenario_payload,
    validate_financial_scenario_report_appendix,
)


def _scenario_payload():
    return {
        "base": {
            "revenue": 1_000_000,
            "ebitda": 200_000,
            "cash": 100_000,
            "debt": 300_000,
            "operating_working_capital": 100_000,
            "operating_current_assets": 200_000,
            "operating_current_liabilities": 100_000,
            "currency": "NZD",
            "pnl_period": "Year ended 31 March 2025",
            "balance_sheet_period": "As at 31 March 2025",
        },
        "assumptions": {
            "revenue_growth_pct": 10,
            "ebitda_margin_pct": 20,
            "depreciation_pct": 5,
            "cash_tax_rate_pct": 28,
            "capex_pct": 3,
            "operating_working_capital_pct": 10,
            "operating_current_assets_pct": 20,
            "operating_current_liabilities_pct": 10,
            "interest_rate_pct": 10,
            "annual_principal_repayment": 30_000,
        },
    }


def test_negative_equity_is_flagged_even_when_cash_is_positive():
    payload = _scenario_payload()
    payload["base"].update(cash=300_000, debt=800_000, operating_working_capital=0,
                           operating_current_assets=100_000, operating_current_liabilities=100_000,
                           total_assets=1_000_000, total_liabilities=900_000, equity=100_000,
                           fixed_assets=600_000)
    payload["assumptions"].update(revenue_growth_pct=0, ebitda_margin_pct=0, depreciation_pct=10,
                                  capex_pct=0, operating_working_capital_pct=0,
                                  operating_current_assets_pct=10, operating_current_liabilities_pct=10,
                                  annual_principal_repayment=0)
    result = build_financial_cash_flow_scenario(payload)
    assert result["equity_review_version"] == 1
    assert result["projections"][0]["closing_cash"] == 220_000
    assert result["balance_sheet_projection"]["projections"][0]["closing_equity"] == -80_000
    flags = [a for a in result["alerts"] if a["key"] == "negative_equity"]
    assert flags[0]["year"] == 1
    assert "NZD 80,000.00" in flags[0]["message"]
    assert "legal solvency" in flags[0]["message"]
    appendix = build_financial_scenario_report_appendix(payload)
    assert any("Base scenario alert:" in row[0] and "closing equity is negative" in row[0]
               for row in appendix["limitations_table"]["rows"])


def test_missing_opening_equity_does_not_create_negative_equity_alert():
    payload = _scenario_payload()
    payload["base"].pop("equity", None)
    payload["assumptions"]["ebitda_margin_pct"] = -20
    result = build_financial_cash_flow_scenario(payload)
    assert not any(a["key"] == "negative_equity" for a in result["alerts"])


def test_report_profit_to_cash_bridge_explains_both_cases():
    payload = _scenario_payload()
    payload["downside_sensitivity"] = {"revenue_growth_reduction_pp": 5,
                                      "ebitda_margin_reduction_pp": 2, "interest_rate_increase_pp": 2}
    appendix = build_financial_scenario_report_appendix(payload)
    base = appendix["operating_cash_bridge_table"]
    assert [row[1] for row in base["rows"]] == [
        "NZD 98,280", "NZD 55,000", "NZD 28,500", "NZD (10,000)", "NZD 0", "NZD 171,780",
    ]
    result = build_financial_cash_flow_scenario(payload)
    for key, case in (("operating_cash_bridge_table", result),
                      ("downside_operating_cash_bridge_table", result["downside_sensitivity"]["result"])):
        rows = appendix[key]["rows"]
        assert len(rows) == 6
        for projection in case["projections"]:
            bridge = (projection["net_profit_after_tax"] + projection["depreciation_amortisation"]
                      + projection["interest_expense"] - projection["change_in_operating_working_capital"])
            assert bridge == pytest.approx(projection["cash_flow_from_operations"], abs=0.03)
    assert validate_financial_scenario_report_appendix(appendix)


def test_downside_cash_difference_reconciles_reported_periods_and_rejects_bad_rollforwards():
    payload = _scenario_payload()
    payload["downside_sensitivity"] = {"revenue_growth_reduction_pp": 5,
                                      "ebitda_margin_reduction_pp": 2, "interest_rate_increase_pp": 2}
    result = build_financial_cash_flow_scenario(payload)
    downside = result["downside_sensitivity"]["result"]
    table = build_financial_scenario_report_appendix(payload)["downside_cash_difference_table"]
    assert table == _downside_cash_difference_table(result, downside, "NZD")
    assert len(table["rows"]) == 6
    for index, (base, stress) in enumerate(zip(result["projections"], downside["projections"])):
        differences = [round((stress[key] - base[key]) * 100) for key in (
            "opening_cash", "cash_flow_from_operations", "cash_flow_from_investing",
            "cash_flow_from_financing", "closing_cash",
        )]
        assert abs(sum(differences[:4]) - differences[4]) <= 6
        assert index + 1 < len(table["headers"])
    invalid = {"projections": [dict(row) for row in downside["projections"]]}
    invalid["projections"][0]["closing_cash"] += 10
    assert _downside_cash_difference_table(result, invalid, "NZD") is None
    invalid["projections"][0] = {**downside["projections"][0], "period_label": "Different year"}
    assert _downside_cash_difference_table(result, invalid, "NZD") is None


def _tax_interest_schedule_payload():
    payload = _scenario_payload()
    payload["base"].update(total_assets=1_000_000, total_liabilities=500_000,
                           equity=500_000, fixed_assets=680_000)
    del payload["assumptions"]["cash_tax_rate_pct"]
    del payload["assumptions"]["interest_rate_pct"]
    payload["tax_interest_schedule"] = [
        {"cash_tax_rate_pct": tax, "interest_rate_pct": interest}
        for tax, interest in [(20, 5), (25, 10), (28, 15)]
    ]
    return payload


def test_customer_funds_review_context_survives_scenario_and_report_exports():
    from io import BytesIO
    from openpyxl import load_workbook
    from financial_scenario_workbook import build_financial_scenario_workbook

    payload = _scenario_payload()
    payload["base"]["customer_funds_present"] = True
    clean = normalise_financial_scenario_payload(payload)
    result = build_financial_cash_flow_scenario(clean)
    assert any("customer-funds movements are not forecast" in item for item in result["warnings"])
    appendix = build_financial_scenario_report_appendix(clean)
    assert "customer-funds movements are not forecast" in str(appendix["limitations_table"])
    workbook = load_workbook(BytesIO(build_financial_scenario_workbook(clean)))
    assert "customer-funds movements are not forecast" in workbook["Forecast"]["B85"].value
    payload["base"]["customer_funds_present"] = False
    assert not any("customer-funds movements" in item for item in build_financial_cash_flow_scenario(payload)["warnings"])


@pytest.mark.parametrize("status", ["true", 1, None, {}])
def test_customer_funds_review_status_rejects_non_boolean_values(status):
    payload = _scenario_payload()
    payload["base"]["customer_funds_present"] = status
    with pytest.raises(ValueError, match="Customer-funds review status"):
        normalise_financial_scenario_payload(payload)


def test_yearly_tax_and_interest_rates_reach_base_downside_and_report():
    payload = _tax_interest_schedule_payload()
    payload["downside_sensitivity"] = {"revenue_growth_reduction_pp": 5,
                                       "ebitda_margin_reduction_pp": 2, "interest_rate_increase_pp": 2}
    clean = normalise_financial_scenario_payload(payload)
    result = build_financial_cash_flow_scenario(clean)
    for case, increase in ((result, 0), (result["downside_sensitivity"]["result"], 2)):
        for row, rates in zip(case["projections"], payload["tax_interest_schedule"]):
            interest = (row["opening_interest_bearing_debt"] + row["closing_interest_bearing_debt"]) / 2 * (rates["interest_rate_pct"] + increase) / 100
            assert row["interest_expense"] == pytest.approx(interest, abs=0.02)
            assert row["estimated_cash_tax"] == pytest.approx(max(row["profit_before_tax"], 0) * rates["cash_tax_rate_pct"] / 100, abs=0.02)
    appendix = build_financial_scenario_report_appendix(clean)
    assert "Forecast year 3 interest rate" in str(appendix)


@pytest.mark.parametrize("bad", [[], [{"cash_tax_rate_pct": 20, "interest_rate_pct": 101}] * 3,
                                [{"cash_tax_rate_pct": 20}] * 3])
def test_yearly_tax_interest_schedule_rejects_invalid_rates(bad):
    payload = _tax_interest_schedule_payload()
    payload["tax_interest_schedule"] = bad
    with pytest.raises(ValueError):
        normalise_financial_scenario_payload(payload)


def test_yearly_rates_reject_conflicting_inputs_and_out_of_range_downside():
    payload = _tax_interest_schedule_payload()
    payload["assumptions"]["interest_rate_pct"] = 10
    with pytest.raises(ValueError, match="either recurring"):
        normalise_financial_scenario_payload(payload)
    del payload["assumptions"]["interest_rate_pct"]
    payload["tax_interest_schedule"][2]["interest_rate_pct"] = 99
    payload["downside_sensitivity"] = {"revenue_growth_reduction_pp": 0,
                                       "ebitda_margin_reduction_pp": 0, "interest_rate_increase_pp": 2}
    with pytest.raises(ValueError, match="above 100%"):
        normalise_financial_scenario_payload(payload)


def _working_capital_schedule_payload():
    payload = _scenario_payload()
    payload["base"].update(total_assets=1_000_000, total_liabilities=500_000,
                           equity=500_000, fixed_assets=680_000)
    for key in ("operating_working_capital_pct", "operating_current_assets_pct", "operating_current_liabilities_pct"):
        del payload["assumptions"][key]
    payload["working_capital_schedule"] = [
        {"operating_current_assets_pct": 25, "operating_current_liabilities_pct": 12},
        {"operating_current_assets_pct": 18, "operating_current_liabilities_pct": 10},
        {"operating_current_assets_pct": 20, "operating_current_liabilities_pct": 15},
    ]
    return payload


def _cash_rounding_boundary_payload(cash=22_676.36):
    payload = _scenario_payload()
    payload["base"].update(
        cash=cash, total_assets=1_000_000, total_liabilities=500_000,
        equity=500_000, fixed_assets=800_000 - cash,
    )
    assumptions = payload["assumptions"]
    assumptions["interest_rate_pct"] = 2.17
    for key in ("revenue_growth_pct", "ebitda_margin_pct", "capex_pct"):
        del assumptions[key]
    payload["operating_schedule"] = [
        {"revenue_growth_pct": 7.31, "ebitda_margin_pct": 5.17, "capex_pct": 3.23},
        {"revenue_growth_pct": 0, "ebitda_margin_pct": 40, "capex_pct": 0},
        {"revenue_growth_pct": 0, "ebitda_margin_pct": 40, "capex_pct": 0},
    ]
    return payload


@pytest.mark.parametrize(("cash", "closing", "available"), [
    (22_676.35, -0.01, False),
    (22_676.36, 0.00, True),
    (22_676.37, 0.01, True),
])
def test_cash_shortfall_respects_display_precision(cash, closing, available):
    payload = _cash_rounding_boundary_payload(cash)
    result = build_financial_cash_flow_scenario(payload)
    assert result["projections"][0]["closing_cash"] == closing
    assert result["balance_sheet_projection"]["available"] is available
    assert any(a["key"] == "negative_closing_cash" for a in result["alerts"]) is (not available)
    # A rounded-to-zero cash residual does not suppress the separate debt-service warning.
    assert any(a["key"] == "debt_service_shortfall" for a in result["alerts"])
    if closing == 0:
        appendix = build_financial_scenario_report_appendix(payload)
        limitations = [row[0] for row in appendix["limitations_table"]["rows"]]
        assert any("below 0.005 currency units" in item for item in limitations)
        assert not any("projected closing cash is below zero" in item for item in limitations)
        assert validate_financial_scenario_report_appendix(appendix)


def test_gross_working_capital_schedule_links_cash_flow_balance_sheet_downside_and_report():
    payload = _working_capital_schedule_payload()
    payload["downside_sensitivity"] = {"revenue_growth_reduction_pp": 5,
                                      "ebitda_margin_reduction_pp": 2, "interest_rate_increase_pp": 2}
    result = build_financial_cash_flow_scenario(payload)
    projections = result["projections"]
    assert [p["closing_operating_current_assets"] for p in projections] == [275_000, 217_800, 266_200]
    assert [p["closing_operating_current_liabilities"] for p in projections] == [132_000, 121_000, 199_650]
    assert [p["closing_operating_working_capital"] for p in projections] == [143_000, 96_800, 66_550]
    assert [p["change_in_operating_working_capital"] for p in projections] == [43_000, -46_200, -30_250]
    assert projections[0]["closing_cash"] == 147_280
    assert [p["balance_check"] for p in result["balance_sheet_projection"]["projections"]] == [0, 0, 0]
    downside = result["downside_sensitivity"]["result"]
    assert downside["projections"][0]["closing_operating_working_capital"] == 136_500
    assert downside["balance_sheet_projection"]["available"]
    assert all(p["balance_check"] == 0 for p in downside["balance_sheet_projection"]["projections"])
    appendix = build_financial_scenario_report_appendix(payload)
    assert validate_financial_scenario_report_appendix(appendix)
    assert ["Forecast year 2 operating current assets / revenue", "18.00%"] in appendix["table"]["rows"]
    assert not any(row[0] == "Operating working capital / revenue" for row in appendix["table"]["rows"])
    rows = {row[0]: row[1:] for row in appendix["cash_flow_scenario_table"]["rows"]}
    assert rows["Closing operating current liabilities"] == ["NZD 132,000", "NZD 121,000", "NZD 199,650"]


@pytest.mark.parametrize("schedule", [None, [], [{}] * 3,
    [{"operating_current_assets_pct": -1, "operating_current_liabilities_pct": 0}] * 3,
    [{"operating_current_assets_pct": 201, "operating_current_liabilities_pct": 0}] * 3,
    [{"operating_current_assets_pct": True, "operating_current_liabilities_pct": 0}] * 3,
    [{"operating_current_assets_pct": 0, "operating_current_liabilities_pct": float("inf")}] * 3,
    [{"operating_current_assets_pct": 0, "operating_current_liabilities_pct": 0, "extra": 1}] * 3,
])
def test_gross_working_capital_schedule_rejects_invalid_inputs(schedule):
    payload = _working_capital_schedule_payload()
    payload["working_capital_schedule"] = schedule
    with pytest.raises(ValueError):
        normalise_financial_scenario_payload(payload)


@pytest.mark.parametrize("key", ["operating_working_capital_pct", "operating_current_assets_pct", "operating_current_liabilities_pct"])
def test_gross_working_capital_schedule_rejects_conflicting_recurring_ratios(key):
    payload = _working_capital_schedule_payload()
    payload["assumptions"][key] = 0
    with pytest.raises(ValueError, match="either recurring working-capital ratios"):
        normalise_financial_scenario_payload(payload)


def test_report_appendix_recalculates_and_discloses_scenario_inputs_and_limits():
    payload = _scenario_payload()
    payload["base"].update({
        "total_assets": 1_000_000,
        "total_liabilities": 500_000,
        "equity": 500_000,
        "fixed_assets": 680_000,
    })
    payload["downside_sensitivity"] = {
        "revenue_growth_reduction_pp": 5,
        "ebitda_margin_reduction_pp": 2,
        "interest_rate_increase_pp": 2,
    }

    appendix = build_financial_scenario_report_appendix(payload)

    assert validate_financial_scenario_report_appendix(appendix)
    assert "not audited or independently verified" in appendix["limitations_table"]["rows"][0][0]
    assert appendix["table"]["rows"][0] == ["Reporting currency", "NZD"]
    assert appendix["income_scenario_table"]["rows"][0][1] == "NZD 1,100,000"
    balance_rows = {row[0]: row[1:] for row in appendix["selected_balance_sheet_scenario_table"]["rows"]}
    assert balance_rows["Balance-check difference"][0] == "NZD 0"
    assert balance_rows["Balance-check tolerance"][0] == "NZD 5,391.40"
    assert len(appendix["downside_sensitivity_scenario_table"]["rows"]) == 18
    debt_rows = {row[0]: row[1:] for row in appendix["debt_service_scenario_table"]["rows"]}
    assert debt_rows["Opening interest-bearing debt"][0] == "NZD 300,000"
    limitations = [row[0] for row in appendix["limitations_table"]["rows"]]
    assert sum("not a complete set of prospective financial statements" in item.lower() for item in limitations) == 1
    assert any("does not change the report's historical accounts" in item for item in limitations)
    model_result = build_financial_cash_flow_scenario(payload)
    assert any("This editable scenario is an indicative internal model" in item for item in model_result["warnings"])


def test_selected_balance_sheet_discloses_the_combined_depreciation_rollforward():
    payload = _scenario_payload()
    payload["base"].update({
        "total_assets": 1_000_000,
        "total_liabilities": 500_000,
        "equity": 500_000,
        "fixed_assets": 680_000,
    })

    result = build_financial_cash_flow_scenario(payload)
    warning = next(item for item in result["warnings"] if "deducts all modelled depreciation and amortisation" in item)
    appendix = build_financial_scenario_report_appendix(payload)
    limitations = [row[0] for row in appendix["limitations_table"]["rows"]]

    assert result["balance_sheet_projection"]["available"] is True
    assert "right-of-use asset depreciation or intangible amortisation" in warning
    assert warning in limitations

    payload["base"]["fixed_assets"] = None
    incomplete = build_financial_cash_flow_scenario(payload)
    assert incomplete["balance_sheet_projection"]["available"] is False
    assert not any("deducts all modelled depreciation and amortisation" in item
                   for item in incomplete["warnings"])


def test_report_appendix_explains_negative_net_debt_ebitda_as_net_cash():
    payload = _scenario_payload()
    payload["base"]["cash"] = 500_000
    payload["base"]["debt"] = 200_000

    appendix = build_financial_scenario_report_appendix(payload)

    row = next(
        row for row in appendix["debt_service_scenario_table"]["rows"]
        if row[0] == "Closing net debt / EBITDA (negative = net cash)"
    )
    assert float(row[1].removesuffix("x")) < 0


def test_report_scenario_input_rejects_client_calculated_results():
    payload = _scenario_payload()
    payload["result"] = {"projections": []}

    with pytest.raises(ValueError, match="only base, assumptions"):
        normalise_financial_scenario_payload(payload)


def test_three_year_cash_flow_scenario_rolls_forward_cash_debt_and_working_capital():
    result = build_financial_cash_flow_scenario(_scenario_payload())

    first, second, third = result["projections"]
    assert result["currency"] == "NZD"
    assert result["pnl_period"] == "Year ended 31 March 2025"
    assert result["balance_sheet_period"] == "As at 31 March 2025"
    assert [projection["period_label"] for projection in result["projections"]] == [
        "Year ending 31 March 2026",
        "Year ending 31 March 2027",
        "Year ending 31 March 2028",
    ]
    assert first["revenue"] == 1_100_000
    assert first["ebitda"] == 220_000
    assert first["estimated_cash_tax"] == 38_220
    assert first["change_in_operating_working_capital"] == 10_000
    assert first["closing_operating_working_capital"] == 110_000
    assert first["cash_flow_before_capex"] == 143_280
    assert first["capital_expenditure"] == 33_000
    assert first["cash_available_for_debt_service"] == 138_780
    assert first["interest"] == 28_500
    assert first["principal_repayment"] == 30_000
    assert first["closing_cash"] == 180_280
    assert first["closing_interest_bearing_debt"] == 270_000
    assert first["net_debt"] == 89_720
    assert first["closing_gross_debt_to_ebitda"] == 1.2273
    assert first["closing_net_debt_to_ebitda"] == 0.4078
    assert first["ebit_to_modelled_interest_cover"] == 5.7895
    assert second["opening_cash"] == first["closing_cash"]
    assert second["closing_operating_working_capital"] == 121_000
    assert second["closing_interest_bearing_debt"] == 240_000
    assert third["closing_interest_bearing_debt"] == 210_000
    assert len(result["warnings"]) >= 4
    assert result["alerts"] == []


def test_downside_sensitivity_uses_explicit_changes_and_same_calculation_engine():
    payload = _scenario_payload()
    payload["downside_sensitivity"] = {
        "revenue_growth_reduction_pp": 5,
        "ebitda_margin_reduction_pp": 2,
        "interest_rate_increase_pp": 2,
    }

    result = build_financial_cash_flow_scenario(payload)

    assert result["projections"][0]["revenue"] == 1_100_000
    comparison = result["downside_sensitivity"]
    assert comparison["changes"] == {
        "revenue_growth_percentage_points": -5,
        "ebitda_margin_percentage_points": -2,
        "interest_rate_percentage_points": 2,
    }
    downside = comparison["result"]["projections"][0]
    assert downside["revenue"] == 1_050_000
    assert downside["ebitda"] == 189_000
    assert downside["interest"] == 34_200
    assert downside["closing_cash"] == 159_656
    assert downside["closing_interest_bearing_debt"] == 270_000
    assert downside["cash_available_for_debt_service"] == 123_856
    assert downside["cash_available_to_debt_service_coverage"] == 1.9292
    assert comparison["result"]["warnings"] == result["warnings"]


@pytest.mark.parametrize(
    ("sensitivity", "message"),
    [
        (
            {"revenue_growth_reduction_pp": 250, "ebitda_margin_reduction_pp": 0, "interest_rate_increase_pp": 0},
            "revenue growth below -100%",
        ),
        (
            {"revenue_growth_reduction_pp": 0, "ebitda_margin_reduction_pp": 250, "interest_rate_increase_pp": 0},
            "margin below -200%",
        ),
        (
            {"revenue_growth_reduction_pp": 0, "ebitda_margin_reduction_pp": 0, "interest_rate_increase_pp": 95},
            "rate above 100%",
        ),
    ],
)
def test_downside_sensitivity_rejects_changes_outside_model_bounds(sensitivity, message):
    payload = _scenario_payload()
    payload["downside_sensitivity"] = sensitivity

    with pytest.raises(ValueError, match=message):
        build_financial_cash_flow_scenario(payload)


def test_scenario_rejects_a_balance_sheet_date_that_does_not_match_the_pnl_cutoff():
    payload = _scenario_payload()
    payload["base"]["balance_sheet_period"] = "As at 31 December 2024"

    with pytest.raises(ValueError, match="Use balances from the same reporting date"):
        build_financial_cash_flow_scenario(payload)


def test_scenario_rejects_different_fiscal_years_when_dates_are_not_explicit():
    payload = _scenario_payload()
    payload["base"].update({
        "pnl_period": "FY2025",
        "balance_sheet_period": "FY2024",
    })

    with pytest.raises(ValueError, match="do not identify the same financial year"):
        build_financial_cash_flow_scenario(payload)


def test_scenario_rejects_interim_pnl_even_when_the_cutoff_date_matches():
    payload = _scenario_payload()
    payload["base"]["pnl_period"] = "Quarter ended 31 March 2025"

    with pytest.raises(ValueError, match="This scenario uses annual figures"):
        build_financial_cash_flow_scenario(payload)


def test_scenario_warns_when_period_labels_do_not_prove_annual_coverage_or_date_alignment():
    payload = _scenario_payload()
    payload["base"].update({
        "pnl_period": "FY2025",
        "balance_sheet_period": "FY2025",
    })

    result = build_financial_cash_flow_scenario(payload)

    assert any("exact P&L period-end" in warning for warning in result["warnings"])
    assert [projection["period_label"] for projection in result["projections"]] == [
        "Forecast year 1",
        "Forecast year 2",
        "Forecast year 3",
    ]


def test_scenario_year_labels_keep_a_february_29_cutoff_without_inventing_a_date():
    payload = _scenario_payload()
    payload["base"].update({
        "pnl_period": "Year ended 29 February 2024",
        "balance_sheet_period": "As at 29 February 2024",
    })

    result = build_financial_cash_flow_scenario(payload)

    assert [projection["period_label"] for projection in result["projections"]] == [
        "Year ending 28 February 2025",
        "Year ending 28 February 2026",
        "Year ending 28 February 2027",
    ]


def test_scenario_year_labels_preserve_calendar_month_end_in_leap_year():
    payload = _scenario_payload()
    payload["base"].update({
        "pnl_period": "Year ended 28 February 2023",
        "balance_sheet_period": "As at 28 February 2023",
    })

    result = build_financial_cash_flow_scenario(payload)

    assert [projection["period_label"] for projection in result["projections"]] == [
        "Year ending 29 February 2024",
        "Year ending 28 February 2025",
        "Year ending 28 February 2026",
    ]
    assert result["projections"][0]["cash_timing_month_labels"][-1] == "February 2024"


def test_scenario_year_labels_do_not_move_a_midmonth_cutoff_to_month_end():
    payload = _scenario_payload()
    payload["base"].update({
        "pnl_period": "Year ended 28 February 2024",
        "balance_sheet_period": "As at 28 February 2024",
    })

    result = build_financial_cash_flow_scenario(payload)

    assert result["projections"][0]["period_label"] == "Year ending 28 February 2025"
    assert result["projections"][0]["cash_timing_month_labels"] is None


def test_scenario_accepts_matching_explicit_pnl_and_balance_sheet_dates():
    payload = _scenario_payload()
    payload["base"].update({
        "pnl_period": "Year ended 31 March 2025",
        "balance_sheet_period": "As at 31 March 2025",
    })

    result = build_financial_cash_flow_scenario(payload)

    assert not any("exact P&L period-end" in warning for warning in result["warnings"])
    assert not any("full financial year" in warning for warning in result["warnings"])


def test_each_scenario_year_reconciles_cash_debt_and_debt_service_rollforwards():
    payload = _scenario_payload()
    payload["assumptions"]["annual_principal_repayment"] = 125_000
    projections = build_financial_cash_flow_scenario(payload)["projections"]
    opening_cash = payload["base"]["cash"]
    opening_debt = payload["base"]["debt"]

    for projection in projections:
        assert projection["opening_cash"] == pytest.approx(opening_cash)
        assert projection["opening_interest_bearing_debt"] == pytest.approx(opening_debt)
        assert projection["closing_cash"] == pytest.approx(
            opening_cash + projection["net_cash_movement"]
        )
        assert projection["net_cash_movement"] == pytest.approx(
            projection["cash_available_for_debt_service"]
            - projection["interest"]
            - projection["principal_repayment"]
        )
        assert projection["modelled_debt_service"] == pytest.approx(
            projection["interest"] + projection["principal_repayment"]
        )
        assert projection["closing_interest_bearing_debt"] == pytest.approx(
            opening_debt - projection["principal_repayment"]
        )
        opening_cash = projection["closing_cash"]
        opening_debt = projection["closing_interest_bearing_debt"]

    assert projections[-1]["closing_interest_bearing_debt"] == 0


def test_scenario_leverage_is_not_meaningful_when_ebitda_is_zero_or_negative():
    payload = _scenario_payload()
    payload["assumptions"].update({
        "ebitda_margin_pct": 0,
        "annual_principal_repayment": 0,
    })

    first = build_financial_cash_flow_scenario(payload)["projections"][0]

    assert first["ebitda"] == 0
    assert first["closing_gross_debt_to_ebitda"] is None
    assert first["closing_net_debt_to_ebitda"] is None
    assert first["ebit_to_modelled_interest_cover"] == pytest.approx(-1.8333)


def test_scenario_interest_cover_and_debt_service_cover_are_not_meaningful_without_interest_or_debt():
    payload = _scenario_payload()
    payload["base"]["debt"] = 0
    payload["assumptions"].update({
        "interest_rate_pct": 0,
        "annual_principal_repayment": 0,
    })

    first = build_financial_cash_flow_scenario(payload)["projections"][0]

    assert first["closing_gross_debt_to_ebitda"] == 0
    assert first["ebit_to_modelled_interest_cover"] is None
    assert first["cash_available_to_debt_service_coverage"] is None


def test_scenario_flags_debt_service_and_negative_cash_shortfalls():
    payload = _scenario_payload()
    payload["assumptions"].update({
        "ebitda_margin_pct": 5,
        "capex_pct": 10,
        "annual_principal_repayment": 300_000,
    })

    result = build_financial_cash_flow_scenario(payload)

    assert {alert["key"] for alert in result["alerts"]} == {
        "debt_service_shortfall", "negative_closing_cash", "principal_repayment_capped",
    }
    assert any(alert["year"] == 1 and alert["key"] == "debt_service_shortfall" for alert in result["alerts"])
    assert any(alert["year"] == 1 and alert["key"] == "negative_closing_cash" for alert in result["alerts"])
    assert all("does not add new borrowing" in alert["message"]
               for alert in result["alerts"] if alert["key"] == "negative_closing_cash")


def test_later_funding_does_not_create_net_debt_from_an_earlier_unfunded_gap():
    payload = _scenario_payload()
    payload["assumptions"].update(ebitda_margin_pct=5, capex_pct=10, annual_principal_repayment=300_000)
    payload["funding_schedule"] = [
        {"new_borrowing": 0, "owner_capital_contributions": 0},
        {"new_borrowing": 1_000_000, "owner_capital_contributions": 0},
        {"new_borrowing": 0, "owner_capital_contributions": 0},
    ]
    result = build_financial_cash_flow_scenario(payload)
    assert result["projections"][0]["closing_cash"] < 0
    assert result["projections"][1]["closing_cash"] > 0
    assert not result["balance_sheet_projection"]["available"]
    assert all(row["net_debt"] is None and row["closing_net_debt_to_ebitda"] is None
               for row in result["projections"])
    assert any("Later funding does not resolve an earlier shortfall" in warning for warning in result["warnings"])
    appendix = build_financial_scenario_report_appendix(payload)
    net_debt = next(row for row in appendix["debt_service_scenario_table"]["rows"] if row[0] == "Net debt / (net cash)")
    assert net_debt[1:] == ["Not available"] * 3
    cash_position = next(row for row in appendix["cash_flow_scenario_table"]["rows"]
                         if row[0] == "Closing cash position before additional funding")
    assert cash_position[1].startswith("NZD (")


def test_selected_balance_sheet_is_withheld_when_negative_cash_would_be_misclassified_as_an_asset():
    payload = _scenario_payload()
    payload["base"].update({
        "total_assets": 700_000,
        "total_liabilities": 400_000,
        "equity": 300_000,
        "fixed_assets": 400_000,
    })
    payload["assumptions"].update({
        "ebitda_margin_pct": 5,
        "capex_pct": 10,
        "annual_principal_repayment": 300_000,
    })

    result = build_financial_cash_flow_scenario(payload)

    first = result["projections"][0]
    assert first["closing_cash"] == -280_000
    assert first["closing_cash_shortfall"] == 280_000
    assert any("NZD 280,000.00" in alert["message"] for alert in result["alerts"]
               if alert["key"] == "negative_closing_cash")
    appendix = build_financial_scenario_report_appendix(payload)
    shortfall_row = next(row for row in appendix["cash_flow_scenario_table"]["rows"]
                         if row[0] == "Year-end cash shortfall")
    assert shortfall_row[1] == "NZD 280,000"
    assert any(alert["key"] == "negative_closing_cash" for alert in result["alerts"])
    # The previous algebra could tie by treating the cash deficit as a
    # negative asset, despite having no overdraft/new-borrowing assumption.
    projected_current_assets = first["revenue"] * 0.20
    projected_current_liabilities = first["revenue"] * 0.10
    projected_fixed_assets = (
        payload["base"]["fixed_assets"]
        + first["capital_expenditure"]
        - first["depreciation_amortisation"]
    )
    assets = (
        payload["base"]["total_assets"]
        + first["closing_cash"] - payload["base"]["cash"]
        + projected_current_assets - payload["base"]["operating_current_assets"]
        + projected_fixed_assets - payload["base"]["fixed_assets"]
    )
    liabilities = (
        payload["base"]["total_liabilities"]
        + projected_current_liabilities - payload["base"]["operating_current_liabilities"]
        - first["principal_repayment"]
    )
    equity = payload["base"]["equity"] + first["net_profit_after_tax"]
    assert assets == pytest.approx(liabilities + equity)

    schedule = result["balance_sheet_projection"]
    assert len(result["projections"]) == 3
    assert schedule["available"] is False
    assert schedule["status"] == "projected_negative_closing_cash"
    assert schedule["projections"] == []
    assert any("does not model an overdraft or automatically add new borrowing" in warning
               for warning in result["warnings"])


def test_scenario_flags_sub_one_coverage_even_when_display_rounds_to_one():
    payload = _scenario_payload()
    payload["assumptions"].update({
        "revenue_growth_pct": 0,
        "cash_tax_rate_pct": 0,
        "capex_pct": 0,
        "interest_rate_pct": 0,
        "annual_principal_repayment": 200_004,
    })

    result = build_financial_cash_flow_scenario(payload)

    first = result["projections"][0]
    assert first["cash_available_to_debt_service_coverage"] == 1.0
    assert any(alert["year"] == 1 and alert["key"] == "debt_service_shortfall" for alert in result["alerts"])


def test_selected_balance_sheet_projection_rolls_assets_liabilities_and_equity():
    payload = _scenario_payload()
    payload["base"].update({
        "total_assets": 1_000_000,
        "total_liabilities": -500_000,
        "equity": 500_000,
        "fixed_assets": 680_000,
    })
    payload["assumptions"]["annual_owner_distributions"] = 10_000

    result = build_financial_cash_flow_scenario(payload)

    schedule = result["balance_sheet_projection"]
    assert schedule["available"] is True
    assert schedule["status"] == "ready"
    assert len(schedule["projections"]) == 3
    assert [projection["period_label"] for projection in schedule["projections"]] == [
        "Year ending 31 March 2026",
        "Year ending 31 March 2027",
        "Year ending 31 March 2028",
    ]
    first = schedule["projections"][0]
    assert first["closing_cash"] == 170_280
    assert first["closing_fixed_assets"] == 658_000
    assert first["closing_operating_current_assets"] == 220_000
    assert first["closing_operating_current_liabilities"] == 110_000
    assert first["total_assets"] == 1_068_280
    assert first["total_liabilities"] == 480_000
    assert first["closing_equity"] == 588_280
    assert first["total_liabilities_and_equity"] == 1_068_280
    assert first["balance_check"] == 0
    assert result["projections"][0]["cash_flow_from_operations"] == 171_780
    assert result["projections"][0]["cash_flow_from_investing"] == -33_000
    assert result["projections"][0]["cash_flow_from_financing"] == -68_500
    assert result["projections"][0]["net_cash_movement"] == 70_280
    assert result["projections"][0]["owner_distributions"] == 10_000
    assert all(item["status"] == "balanced" for item in schedule["projections"])


def test_explicit_funding_rolls_through_cash_debt_equity_and_report():
    payload = _scenario_payload()
    payload["base"].update({
        "total_assets": 1_000_000, "total_liabilities": 500_000,
        "equity": 500_000, "fixed_assets": 680_000,
    })
    payload["assumptions"].update({
        "annual_new_borrowing": 60_000, "annual_owner_capital_contributions": 25_000,
        "annual_owner_distributions": 10_000,
    })
    result = build_financial_cash_flow_scenario(payload)
    first, second, _ = result["projections"]
    balance = result["balance_sheet_projection"]
    assert balance["available"]
    assert first["new_borrowing"] == 60_000
    assert first["owner_capital_contributions"] == 25_000
    assert first["closing_interest_bearing_debt"] == 330_000
    assert first["interest"] == 31_500
    assert first["estimated_cash_tax"] == 37_380
    assert first["cash_flow_from_financing"] == 13_500
    assert first["closing_cash"] == 253_120
    assert second["opening_interest_bearing_debt"] == 330_000
    assert second["interest"] == 34_500
    assert balance["projections"][0]["total_liabilities"] == 540_000
    assert balance["projections"][0]["closing_equity"] == 611_120
    assert all(row["balance_check"] == 0 for row in balance["projections"])
    appendix = build_financial_scenario_report_appendix(payload)
    assert validate_financial_scenario_report_appendix(appendix)
    assert ["Annual new borrowing", "NZD 60,000"] in appendix["table"]["rows"]
    cash_rows = {row[0]: row[1:] for row in appendix["cash_flow_scenario_table"]["rows"]}
    assert cash_rows["Owner capital contributions received"][0] == "NZD 25,000"
    assert cash_rows["New borrowing received"][0] == "NZD 60,000"


def test_new_borrowing_cannot_be_repaid_until_following_year():
    payload = _scenario_payload()
    payload["base"]["debt"] = 0
    payload["assumptions"].update({"annual_new_borrowing": 20_000, "annual_principal_repayment": 50_000})
    first, second, _ = build_financial_cash_flow_scenario(payload)["projections"]
    assert first["principal_repayment"] == 0
    assert first["closing_interest_bearing_debt"] == 20_000
    assert first["interest"] == 1_000
    assert second["principal_repayment"] == 20_000
    assert second["closing_interest_bearing_debt"] == 20_000


def test_one_off_funding_schedule_rolls_through_base_downside_and_report():
    payload = _scenario_payload()
    payload["base"].update({
        "total_assets": 1_000_000, "total_liabilities": 500_000,
        "equity": 500_000, "fixed_assets": 680_000,
    })
    payload["funding_schedule"] = [
        {"new_borrowing": 60_000, "owner_capital_contributions": 25_000},
        {"new_borrowing": 0, "owner_capital_contributions": 0},
        {"new_borrowing": 10_000, "owner_capital_contributions": 5_000},
    ]
    payload["downside_sensitivity"] = {
        "revenue_growth_reduction_pp": 5, "ebitda_margin_reduction_pp": 2,
        "interest_rate_increase_pp": 2,
    }
    result = build_financial_cash_flow_scenario(payload)
    projections = result["projections"]
    assert [row["new_borrowing"] for row in projections] == [60_000, 0, 10_000]
    assert [row["closing_interest_bearing_debt"] for row in projections] == [330_000, 300_000, 280_000]
    assert [row["interest"] for row in projections] == [31_500, 31_500, 29_000]
    assert projections[0]["closing_cash"] == 263_120
    assert result["balance_sheet_projection"]["projections"][0]["closing_equity"] == 621_120
    assert all(row["balance_check"] == 0 for row in result["balance_sheet_projection"]["projections"])
    downside = result["downside_sensitivity"]["result"]
    assert [row["new_borrowing"] for row in downside["projections"]] == [60_000, 0, 10_000]
    assert downside["projections"][0]["interest"] == 37_800
    appendix = build_financial_scenario_report_appendix(payload)
    assert validate_financial_scenario_report_appendix(appendix)
    assert ["Forecast year 2 new borrowing", "NZD 0"] in appendix["table"]["rows"]
    cash = {row[0]: row[1:] for row in appendix["cash_flow_scenario_table"]["rows"]}
    assert cash["Owner capital contributions received"] == ["NZD 25,000", "NZD 0", "NZD 5,000"]


@pytest.mark.parametrize("schedule", [
    [], [{"new_borrowing": 0, "owner_capital_contributions": 0}] * 2,
    [{"new_borrowing": 0}] * 3,
    [{"new_borrowing": -1, "owner_capital_contributions": 0}] * 3,
    [{"new_borrowing": True, "owner_capital_contributions": 0}] * 3,
    [{"new_borrowing": 0, "owner_capital_contributions": float("inf")}] * 3,
])
def test_funding_schedule_rejects_incomplete_or_invalid_years(schedule):
    payload = _scenario_payload()
    payload["funding_schedule"] = schedule
    with pytest.raises(ValueError):
        normalise_financial_scenario_payload(payload)


def test_funding_schedule_rejects_conflicting_recurring_amounts():
    payload = _scenario_payload()
    payload["assumptions"]["annual_new_borrowing"] = 1
    payload["funding_schedule"] = [{"new_borrowing": 0, "owner_capital_contributions": 0}] * 3
    with pytest.raises(ValueError, match="either annual funding amounts"):
        normalise_financial_scenario_payload(payload)


def test_repayment_schedule_flows_through_cash_debt_equity_downside_and_report():
    payload = _scenario_payload()
    payload["base"].update(total_assets=1_000_000, total_liabilities=500_000,
                           equity=500_000, fixed_assets=680_000)
    del payload["assumptions"]["annual_principal_repayment"]
    payload["funding_schedule"] = [
        {"new_borrowing": 60_000, "owner_capital_contributions": 25_000},
        {"new_borrowing": 0, "owner_capital_contributions": 0},
        {"new_borrowing": 0, "owner_capital_contributions": 0},
    ]
    payload["repayment_schedule"] = [
        {"principal_repayment": 0, "owner_distributions": 10_000},
        {"principal_repayment": 100_000, "owner_distributions": 20_000},
        {"principal_repayment": 500_000, "owner_distributions": 30_000},
    ]
    payload["downside_sensitivity"] = {"revenue_growth_reduction_pp": 5,
                                       "ebitda_margin_reduction_pp": 2, "interest_rate_increase_pp": 2}
    result = build_financial_cash_flow_scenario(payload)
    projections = result["projections"]
    assert [r["principal_repayment"] for r in projections] == [0, 100_000, 260_000]
    assert [r["closing_interest_bearing_debt"] for r in projections] == [360_000, 260_000, 0]
    assert [r["interest"] for r in projections] == [33_000, 31_000, 13_000]
    assert [r["closing_cash"] for r in projections[:2]] == [282_040, 283_600]
    balances = result["balance_sheet_projection"]["projections"]
    assert balances[0]["closing_equity"] == 610_040
    assert all(r["balance_check"] == 0 for r in balances)
    assert any(a["key"] == "principal_repayment_capped" and a["year"] == 3 for a in result["alerts"])
    downside = result["downside_sensitivity"]["result"]
    assert [r["principal_repayment"] for r in downside["projections"]] == [0, 100_000, 260_000]
    assert downside["projections"][0]["interest"] == 39_600
    appendix = build_financial_scenario_report_appendix(payload)
    assert validate_financial_scenario_report_appendix(appendix)
    assert ["Forecast year 3 requested principal repayment", "NZD 500,000"] in appendix["table"]["rows"]
    debt_rows = {r[0]: r[1:] for r in appendix["debt_service_scenario_table"]["rows"]}
    assert debt_rows["Principal repayment"] == ["NZD 0", "NZD 100,000", "NZD 260,000"]
    assert any("requested principal repayment exceeds opening debt" in r[0] for r in appendix["limitations_table"]["rows"])


def test_recurring_repayments_warn_when_requested_amount_exceeds_opening_debt():
    payload = _scenario_payload()
    payload["assumptions"]["annual_principal_repayment"] = 200_000
    payload["downside_sensitivity"] = {"revenue_growth_reduction_pp": 5,
                                       "ebitda_margin_reduction_pp": 2, "interest_rate_increase_pp": 2}
    result = build_financial_cash_flow_scenario(payload)
    assert [p["principal_repayment"] for p in result["projections"]] == [200_000, 100_000, 0]
    for case in (result, result["downside_sensitivity"]["result"]):
        capped = [a for a in case["alerts"] if a["key"] == "principal_repayment_capped"]
        assert [a["year"] for a in capped] == [2, 3]
        assert all("requested principal repayment exceeds opening debt" in a["message"] for a in capped)
        assert "Requested NZD 200,000.00, modelled NZD 100,000.00" in capped[0]["message"]
        assert "Requested NZD 200,000.00, modelled NZD 0.00" in capped[1]["message"]
    appendix = build_financial_scenario_report_appendix(payload)
    assert any("requested principal repayment exceeds opening debt" in row[0]
               for row in appendix["limitations_table"]["rows"])


def test_report_discloses_downside_shortfalls_even_when_base_case_covers_debt():
    payload = _scenario_payload()
    payload["assumptions"]["annual_principal_repayment"] = 90_000
    payload["downside_sensitivity"] = {"revenue_growth_reduction_pp": 5,
                                       "ebitda_margin_reduction_pp": 5, "interest_rate_increase_pp": 5}
    result = build_financial_cash_flow_scenario(payload)
    assert not result["alerts"]
    assert result["downside_sensitivity"]["result"]["projections"][0]["cash_available_to_debt_service_coverage"] < 1
    appendix = build_financial_scenario_report_appendix(payload)
    alerts = [row[0] for row in appendix["limitations_table"]["rows"] if "scenario alert:" in row[0]]
    assert len(alerts) == 2
    assert all(row.startswith("Downside scenario alert:") and "below modelled interest and principal" in row for row in alerts)


@pytest.mark.parametrize("schedule", [
    None, [], [{"principal_repayment": 0}] * 3,
    [{"principal_repayment": -1, "owner_distributions": 0}] * 3,
    [{"principal_repayment": 0, "owner_distributions": True}] * 3,
    [{"principal_repayment": 0, "owner_distributions": float("inf")}] * 3,
    [{"principal_repayment": 0, "owner_distributions": 0, "extra": 1}] * 3,
])
def test_repayment_schedule_rejects_invalid_inputs(schedule):
    payload = _scenario_payload()
    del payload["assumptions"]["annual_principal_repayment"]
    payload["repayment_schedule"] = schedule
    with pytest.raises(ValueError):
        normalise_financial_scenario_payload(payload)


def test_repayment_schedule_rejects_conflicting_recurring_amounts():
    payload = _scenario_payload()
    payload["repayment_schedule"] = [{"principal_repayment": 0, "owner_distributions": 0}] * 3
    with pytest.raises(ValueError, match="either annual repayments"):
        normalise_financial_scenario_payload(payload)


def _operating_schedule_payload():
    payload = _scenario_payload()
    payload["base"].update({"total_assets": 1_000_000, "total_liabilities": 500_000,
                            "equity": 500_000, "fixed_assets": 680_000})
    for key in ("revenue_growth_pct", "ebitda_margin_pct", "capex_pct"):
        del payload["assumptions"][key]
    payload["operating_schedule"] = [
        {"revenue_growth_pct": 10, "ebitda_margin_pct": 20, "capex_pct": 3},
        {"revenue_growth_pct": -10, "ebitda_margin_pct": 15, "capex_pct": 0},
        {"revenue_growth_pct": 20, "ebitda_margin_pct": 25, "capex_pct": 8},
    ]
    return payload


def test_yearly_depreciation_flows_through_income_cash_balance_and_downside():
    payload = _scenario_payload()
    del payload["assumptions"]["depreciation_pct"]
    payload["base"].update(total_assets=1_000_000, total_liabilities=500_000,
                           equity=500_000, fixed_assets=680_000)
    payload["depreciation_schedule"] = [{"depreciation_pct": rate} for rate in (2, 4, 6)]
    payload["downside_sensitivity"] = {"revenue_growth_reduction_pp": 5,
                                      "ebitda_margin_reduction_pp": 2, "interest_rate_increase_pp": 2}
    result = build_financial_cash_flow_scenario(payload)
    assert [p["depreciation_amortisation"] for p in result["projections"]] == [22_000, 48_400, 79_860]
    assert [p["depreciation_amortisation"] for p in result["downside_sensitivity"]["result"]["projections"]] == [21_000, 44_100, 69_457.5]
    sheets = result["balance_sheet_projection"]["projections"]
    assert len(sheets) == 3
    assert all(p["balance_check"] == 0 for p in sheets)
    assert sheets[0]["closing_fixed_assets"] == 691_000
    appendix = build_financial_scenario_report_appendix(payload)
    assert validate_financial_scenario_report_appendix(appendix)
    assert ["Forecast year 2 depreciation and amortisation / revenue", "4.00%"] in appendix["table"]["rows"]


@pytest.mark.parametrize("schedule", [None, [], [{}] * 3, [{"depreciation_pct": -1}] * 3,
    [{"depreciation_pct": 201}] * 3, [{"depreciation_pct": True}] * 3,
    [{"depreciation_pct": float("inf")}] * 3, [{"depreciation_pct": 2, "extra": 1}] * 3])
def test_depreciation_schedule_rejects_invalid_inputs(schedule):
    payload = _scenario_payload()
    del payload["assumptions"]["depreciation_pct"]
    payload["depreciation_schedule"] = schedule
    with pytest.raises(ValueError):
        normalise_financial_scenario_payload(payload)


def test_depreciation_schedule_rejects_recurring_value():
    payload = _scenario_payload()
    payload["depreciation_schedule"] = [{"depreciation_pct": 2}] * 3
    with pytest.raises(ValueError, match="either recurring depreciation"):
        normalise_financial_scenario_payload(payload)


def test_operating_schedule_flows_through_cash_balance_downside_and_report():
    payload = _operating_schedule_payload()
    payload["downside_sensitivity"] = {"revenue_growth_reduction_pp": 5,
                                      "ebitda_margin_reduction_pp": 2, "interest_rate_increase_pp": 2}
    result = build_financial_cash_flow_scenario(payload)
    projections = result["projections"]
    assert [p["revenue"] for p in projections] == [1_100_000, 990_000, 1_188_000]
    assert [p["ebitda"] for p in projections] == [220_000, 148_500, 297_000]
    assert [p["capital_expenditure"] for p in projections] == [33_000, 0, 95_040]
    assert all(p["balance_check"] == 0 for p in result["balance_sheet_projection"]["projections"])
    downside = result["downside_sensitivity"]["result"]["projections"]
    assert [p["revenue"] for p in downside] == [1_050_000, 892_500, 1_026_375]
    assert [p["ebitda"] for p in downside] == [189_000, 116_025, 236_066.25]
    assert [p["capital_expenditure"] for p in downside] == [31_500, 0, 82_110]
    appendix = build_financial_scenario_report_appendix(payload)
    assert validate_financial_scenario_report_appendix(appendix)
    assert ["Forecast year 2 revenue growth", "-10.00%"] in appendix["table"]["rows"]
    assert ["Forecast year 3 capital expenditure / revenue", "8.00%"] in appendix["table"]["rows"]
    assert not any(row[0] == "Annual revenue growth" for row in appendix["table"]["rows"])


@pytest.mark.parametrize("schedule", [None, [], [{}] * 3,
    [{"revenue_growth_pct": 0, "ebitda_margin_pct": 10, "capex_pct": -1}] * 3,
    [{"revenue_growth_pct": True, "ebitda_margin_pct": 10, "capex_pct": 0}] * 3,
    [{"revenue_growth_pct": 0, "ebitda_margin_pct": float("inf"), "capex_pct": 0}] * 3,
])
def test_operating_schedule_rejects_invalid_inputs(schedule):
    payload = _operating_schedule_payload()
    payload["operating_schedule"] = schedule
    with pytest.raises(ValueError):
        normalise_financial_scenario_payload(payload)


def test_operating_schedule_rejects_recurring_values_and_invalid_downside_year():
    payload = _operating_schedule_payload()
    payload["assumptions"]["capex_pct"] = 0
    with pytest.raises(ValueError, match="either recurring growth"):
        normalise_financial_scenario_payload(payload)
    del payload["assumptions"]["capex_pct"]
    payload["operating_schedule"][1]["revenue_growth_pct"] = -99
    payload["downside_sensitivity"] = {"revenue_growth_reduction_pp": 2,
                                      "ebitda_margin_reduction_pp": 0, "interest_rate_increase_pp": 0}
    with pytest.raises(ValueError, match="below -100%"):
        normalise_financial_scenario_payload(payload)


@pytest.mark.parametrize("key", ["annual_new_borrowing", "annual_owner_capital_contributions"])
@pytest.mark.parametrize("value", [-1, float("inf"), True])
def test_funding_assumptions_reject_invalid_values(key, value):
    payload = _scenario_payload()
    payload["assumptions"][key] = value
    with pytest.raises(ValueError):
        normalise_financial_scenario_payload(payload)


def test_accepted_opening_balance_residual_is_disclosed_in_model_and_report_appendix():
    payload = _scenario_payload()
    payload["base"].update({
        "total_assets": 1_000_000,
        "total_liabilities": 500_000,
        "equity": 496_000,
        "fixed_assets": 680_000,
    })

    result = build_financial_cash_flow_scenario(payload)
    schedule = result["balance_sheet_projection"]
    assert schedule["available"] is True
    assert schedule["opening_balance_difference"] == 4_000
    assert schedule["opening_balance_tolerance"] == 5_000
    first = schedule["projections"][0]
    assert first["balance_check"] == 4_000
    assert first["balance_tolerance"] == 5_391.4
    assert first["status"] == "within_review_tolerance"
    assert any("opening balance sheet differs by +4,000.00" in warning for warning in result["warnings"])

    appendix = build_financial_scenario_report_appendix(payload)
    assert validate_financial_scenario_report_appendix(appendix)
    balance_table = appendix["selected_balance_sheet_scenario_table"]
    rows = {row[0]: row[1:] for row in balance_table["rows"]}
    assert rows["Balance-check status"][0] == "within review tolerance"
    assert rows["Balance-check difference"][0] == "NZD 4,000"
    assert rows["Balance-check tolerance"][0] == "NZD 5,391.40"
    assert any(
        "opening balance sheet differs by +4,000.00" in row[0]
        for row in appendix["limitations_table"]["rows"]
    )


@pytest.mark.parametrize("difference", [-500, 500])
def test_opening_working_capital_difference_is_disclosed_in_model_and_report(difference):
    payload = _scenario_payload()
    payload["base"].update({
        "total_assets": 1_000_000, "total_liabilities": 500_000,
        "equity": 500_000, "fixed_assets": 680_000,
        "operating_working_capital": 100_000 - difference,
    })
    result = build_financial_cash_flow_scenario(payload)
    balance = result["balance_sheet_projection"]
    assert balance["available"] is True
    assert balance["opening_working_capital_difference"] == difference
    assert all(row["balance_check"] == -difference for row in balance["projections"])
    warning = f"net working capital by {difference:+,.2f}"
    assert any(warning in item for item in result["warnings"])
    appendix = build_financial_scenario_report_appendix(payload)
    assert validate_financial_scenario_report_appendix(appendix)
    assert any(warning in row[0] for row in appendix["limitations_table"]["rows"])


@pytest.mark.parametrize("residual", [0.5, -0.5])
def test_small_balance_residual_is_visible_in_model_and_report(residual):
    payload = _scenario_payload()
    payload["base"].update({
        "total_assets": 1_000_000,
        "total_liabilities": 500_000,
        "equity": 500_000 - residual,
        "fixed_assets": 680_000,
    })
    result = build_financial_cash_flow_scenario(payload)
    balance = result["balance_sheet_projection"]
    assert balance["opening_balance_difference"] == residual
    assert all(row["status"] == "within_review_tolerance" for row in balance["projections"])
    assert any("opening balance sheet differs" in warning for warning in result["warnings"])
    appendix = build_financial_scenario_report_appendix(payload)
    rows = {row[0]: row[1:] for row in appendix["selected_balance_sheet_scenario_table"]["rows"]}
    assert rows["Balance-check difference"][0] == ("NZD 0.50" if residual > 0 else "NZD (0.50)")
    assert any(
        f"opening balance sheet differs by {residual:+,.2f}" in row[0]
        for row in appendix["limitations_table"]["rows"]
    )


def test_selected_balance_sheet_rollforward_preserves_identity_across_assumption_combinations():
    rng = random.Random(20261127)
    for _ in range(40):
        payload = _scenario_payload()
        base = payload["base"]
        operating_working_capital = rng.uniform(-50_000, 250_000)
        operating_current_assets = 200_000 + max(operating_working_capital, 0)
        operating_current_liabilities = 200_000 + max(-operating_working_capital, 0)
        debt = rng.uniform(50_000, 1_000_000 - operating_current_liabilities - 1)
        base.update({
            "cash": rng.uniform(20_000, 300_000),
            "debt": debt,
            "operating_working_capital": operating_working_capital,
            "operating_current_assets": operating_current_assets,
            "operating_current_liabilities": operating_current_liabilities,
            "total_assets": 2_000_000,
            "total_liabilities": 1_000_000,
            "equity": 1_000_000,
            "fixed_assets": 800_000,
        })
        payload["assumptions"].update({
            "revenue_growth_pct": rng.uniform(-20, 50),
            "ebitda_margin_pct": rng.uniform(-10, 40),
            "depreciation_pct": rng.uniform(1, 8),
            "cash_tax_rate_pct": rng.uniform(0, 35),
            "capex_pct": rng.uniform(0, 15),
            "operating_working_capital_pct": operating_working_capital / base["revenue"] * 100,
            "operating_current_assets_pct": operating_current_assets / base["revenue"] * 100,
            "operating_current_liabilities_pct": operating_current_liabilities / base["revenue"] * 100,
            "interest_rate_pct": rng.uniform(0, 15),
            "annual_principal_repayment": rng.uniform(0, debt / 3),
            "annual_owner_distributions": rng.uniform(0, 20_000),
        })

        result = build_financial_cash_flow_scenario(payload)
        schedule = result["balance_sheet_projection"]

        if any(projection["closing_cash"] < 0 for projection in result["projections"]):
            assert schedule["available"] is False, schedule
            assert schedule["status"] == "projected_negative_closing_cash"
            assert schedule["projections"] == []
            continue

        assert schedule["available"] is True, schedule
        assert len(schedule["projections"]) == 3
        for projection in schedule["projections"]:
            assert projection["balance_check"] == pytest.approx(0, abs=0.01)
            assert projection["total_assets"] == pytest.approx(
                projection["total_liabilities_and_equity"], abs=0.01
            )


def test_scenario_boundary_assumptions_preserve_rollforwards_or_withhold_unsafe_balance_sheet():
    rng = random.Random(20261129)
    outcome_counts = {
        "ready": 0,
        "projected_negative_closing_cash": 0,
        "projected_fixed_assets_below_zero": 0,
    }
    for _ in range(500):
        payload = _scenario_payload()
        base = payload["base"]
        working_capital = rng.uniform(-150_000, 150_000)
        operating_current_assets = 200_000 + max(working_capital, 0)
        operating_current_liabilities = 200_000 + max(-working_capital, 0)
        debt_ceiling = 1_000_000 - operating_current_liabilities - 1
        debt = rng.uniform(1, debt_ceiling)
        opening_cash = rng.uniform(
            1,
            min(300_000, 2_000_000 - operating_current_assets - 800_000 - 1),
        )
        working_capital_pct = rng.uniform(-200, 200)
        if working_capital_pct >= 0:
            operating_current_assets_pct = rng.uniform(working_capital_pct, 200)
            operating_current_liabilities_pct = operating_current_assets_pct - working_capital_pct
        else:
            operating_current_liabilities_pct = rng.uniform(-working_capital_pct, 200)
            operating_current_assets_pct = operating_current_liabilities_pct + working_capital_pct

        base.update({
            "cash": opening_cash,
            "debt": debt,
            "operating_working_capital": working_capital,
            "operating_current_assets": operating_current_assets,
            "operating_current_liabilities": operating_current_liabilities,
            "total_assets": 2_000_000,
            "total_liabilities": 1_000_000,
            "equity": 1_000_000,
            "fixed_assets": 800_000,
        })
        payload["assumptions"].update({
            "revenue_growth_pct": rng.uniform(-100, 200),
            "ebitda_margin_pct": rng.uniform(-200, 200),
            "depreciation_pct": rng.uniform(0, 200),
            "cash_tax_rate_pct": rng.uniform(0, 100),
            "capex_pct": rng.uniform(0, 200),
            "operating_working_capital_pct": working_capital_pct,
            "operating_current_assets_pct": operating_current_assets_pct,
            "operating_current_liabilities_pct": operating_current_liabilities_pct,
            "interest_rate_pct": rng.uniform(0, 100),
            "annual_principal_repayment": rng.uniform(0, debt * 1.5),
            "annual_owner_distributions": rng.uniform(0, 500_000),
        })

        result = build_financial_cash_flow_scenario(payload)
        opening_cash_for_year = opening_cash
        opening_debt_for_year = debt
        for projection in result["projections"]:
            assert projection["closing_cash"] == pytest.approx(
                opening_cash_for_year + projection["net_cash_movement"], abs=0.011
            )
            assert projection["net_cash_movement"] == pytest.approx(
                projection["cash_available_for_debt_service"]
                - projection["interest"]
                - projection["principal_repayment"]
                - projection["owner_distributions"], abs=0.021
            )
            assert projection["closing_interest_bearing_debt"] == pytest.approx(
                opening_debt_for_year - projection["principal_repayment"], abs=0.011
            )
            opening_cash_for_year = projection["closing_cash"]
            opening_debt_for_year = projection["closing_interest_bearing_debt"]

        schedule = result["balance_sheet_projection"]
        if schedule["available"]:
            assert schedule["status"] == "ready"
            outcome_counts["ready"] += 1
            assert len(schedule["projections"]) == 3
            for projection in schedule["projections"]:
                tolerance = max(1.0, abs(projection["total_assets"]) * 0.005)
                assert projection["balance_check"] == pytest.approx(0, abs=tolerance)
                assert projection["total_assets"] == pytest.approx(
                    projection["total_liabilities_and_equity"], abs=tolerance
                )
        else:
            assert schedule["projections"] == []
            assert schedule["status"] in {
                "projected_negative_closing_cash",
                "projected_fixed_assets_below_zero",
            }
            outcome_counts[schedule["status"]] += 1

    assert all(outcome_counts.values()), outcome_counts


def test_selected_balance_sheet_projection_is_withheld_for_missing_or_unbalanced_opening_inputs():
    payload = _scenario_payload()
    incomplete = build_financial_cash_flow_scenario(payload)
    assert incomplete["balance_sheet_projection"]["available"] is False
    assert incomplete["balance_sheet_projection"]["status"] == "incomplete_opening_balance_sheet"
    assert incomplete["balance_sheet_projection"]["projections"] == []

    payload["base"].update({
        "total_assets": 1_000_000,
        "total_liabilities": 500_000,
        "equity": 100_000,
        "fixed_assets": 680_000,
    })
    unbalanced = build_financial_cash_flow_scenario(payload)
    assert unbalanced["balance_sheet_projection"]["available"] is False
    assert unbalanced["balance_sheet_projection"]["status"] == "unbalanced_opening_balance_sheet"
    assert unbalanced["balance_sheet_projection"]["opening_balance_difference"] == 400_000
    assert unbalanced["balance_sheet_projection"]["projections"] == []
    assert len(unbalanced["projections"]) == 3


def test_selected_balance_sheet_projection_is_withheld_if_projected_ppe_goes_negative():
    payload = _scenario_payload()
    payload["base"].update({
        "total_assets": 1_000_000,
        "total_liabilities": 500_000,
        "equity": 500_000,
        "fixed_assets": 1_000,
    })
    payload["assumptions"].update({"depreciation_pct": 5, "capex_pct": 0})

    result = build_financial_cash_flow_scenario(payload)

    assert result["balance_sheet_projection"]["available"] is False
    assert result["balance_sheet_projection"]["status"] == "projected_fixed_assets_below_zero"
    assert result["balance_sheet_projection"]["projections"] == []


def test_small_negative_fixed_assets_are_not_clamped_to_zero():
    payload = _scenario_payload()
    payload["base"].update(total_assets=1_000_000, total_liabilities=500_000,
                           equity=500_000, fixed_assets=1_000)
    payload["assumptions"].update(depreciation_pct=0.15, capex_pct=0)
    result = build_financial_cash_flow_scenario(payload)
    assert result["balance_sheet_projection"]["status"] == "projected_fixed_assets_below_zero"
    assert not result["balance_sheet_projection"]["available"]
    assert len(result["projections"]) == 3


def test_selected_balance_sheet_projection_checks_opening_component_signs_and_totals():
    payload = _scenario_payload()
    payload["base"].update({
        "total_assets": 1_000_000,
        "total_liabilities": 500_000,
        "equity": 500_000,
        "fixed_assets": -50_000,
    })
    invalid_assets = build_financial_cash_flow_scenario(payload)
    assert invalid_assets["balance_sheet_projection"]["status"] == "invalid_opening_balance_sheet"

    payload["base"].update({"fixed_assets": 680_000, "total_assets": 300_000,
                            "total_liabilities": 100_000, "equity": 200_000})
    inconsistent = build_financial_cash_flow_scenario(payload)
    assert inconsistent["balance_sheet_projection"]["available"] is False
    assert inconsistent["balance_sheet_projection"]["status"] == "inconsistent_opening_balance_sheet_components"

    # Cash, non-cash operating current assets and fixed assets are distinct
    # gross asset components and must fit within total assets.
    payload["base"].update({
        "total_assets": 1_000_000,
        "total_liabilities": 500_000,
        "equity": 500_000,
        "cash": 400_000,
        "debt": 300_000,
        "fixed_assets": 680_000,
    })
    combined_assets_exceed_total = build_financial_cash_flow_scenario(payload)
    assert combined_assets_exceed_total["balance_sheet_projection"]["available"] is False
    assert combined_assets_exceed_total["balance_sheet_projection"]["status"] == "inconsistent_opening_balance_sheet_components"
    assert combined_assets_exceed_total["balance_sheet_projection"]["projections"] == []
    assert any("cash, operating current assets and net fixed assets together exceed total assets" in warning
               for warning in combined_assets_exceed_total["warnings"])

    payload["base"].update({"total_assets": 1_000_000, "equity": 500_000, "total_liabilities": 500_000,
                            "cash": 1_100_000})
    inconsistent = build_financial_cash_flow_scenario(payload)
    assert inconsistent["balance_sheet_projection"]["available"] is False
    assert inconsistent["balance_sheet_projection"]["status"] == "inconsistent_opening_balance_sheet_components"


def test_balance_sheet_projection_requires_gross_working_capital_components():
    payload = _scenario_payload()
    payload["base"].update({
        "total_assets": 1_000_000,
        "total_liabilities": 500_000,
        "equity": 500_000,
        "fixed_assets": 680_000,
    })
    payload["base"]["operating_current_assets"] = None
    payload["base"]["operating_current_liabilities"] = None

    result = build_financial_cash_flow_scenario(payload)

    assert len(result["projections"]) == 3
    assert result["balance_sheet_projection"]["available"] is False
    assert result["balance_sheet_projection"]["status"] == "incomplete_opening_operating_working_capital_components"
    assert result["balance_sheet_projection"]["projections"] == []
    assert any("net working-capital balance alone cannot determine gross projected assets and liabilities" in warning
               for warning in result["warnings"])


def test_balance_sheet_projection_withholds_gross_working_capital_assumptions_that_do_not_match_cash_flow():
    payload = _scenario_payload()
    payload["base"].update({
        "total_assets": 1_000_000,
        "total_liabilities": 500_000,
        "equity": 500_000,
        "fixed_assets": 680_000,
    })
    payload["assumptions"]["operating_current_assets_pct"] = 25

    result = build_financial_cash_flow_scenario(payload)

    assert len(result["projections"]) == 3
    assert result["balance_sheet_projection"]["available"] is False
    assert result["balance_sheet_projection"]["status"] == "inconsistent_projected_operating_working_capital_components"
    assert result["balance_sheet_projection"]["projections"] == []
    assert any("do not reconcile to the net working-capital change used in cash flow" in warning
               for warning in result["warnings"])


def test_small_forecast_working_capital_mismatch_is_not_a_balance_sheet_rounding_tolerance():
    payload = _scenario_payload()
    payload["base"].update(total_assets=1_000_000, total_liabilities=500_000,
                           equity=500_000, fixed_assets=680_000)
    matching = build_financial_cash_flow_scenario(payload)
    assert matching["balance_sheet_projection"]["available"] is True

    # A 0.01 percentage-point difference is below the source balance-sheet
    # review tolerance but still creates a different forecast cash movement.
    payload["assumptions"]["operating_current_assets_pct"] = 20.01
    result = build_financial_cash_flow_scenario(payload)
    assert result["balance_sheet_projection"]["available"] is False
    assert result["balance_sheet_projection"]["status"] == "inconsistent_projected_operating_working_capital_components"
    assert result["balance_sheet_projection"]["projections"] == []
    assert result["projections"][0]["change_in_operating_working_capital"] == matching["projections"][0]["change_in_operating_working_capital"]
    assert result["projections"][0]["closing_cash"] == matching["projections"][0]["closing_cash"]

    payload["assumptions"]["operating_working_capital_pct"] = 10.01
    aligned = build_financial_cash_flow_scenario(payload)
    assert aligned["balance_sheet_projection"]["available"] is True
    for row in aligned["balance_sheet_projection"]["projections"]:
        assert row["closing_operating_current_assets"] - row["closing_operating_current_liabilities"] == pytest.approx(
            row["closing_operating_working_capital"], abs=0.02
        )

def test_scenario_does_not_repay_more_principal_than_outstanding_debt():
    payload = _scenario_payload()
    payload["base"]["debt"] = 15_000
    payload["assumptions"]["annual_principal_repayment"] = 30_000

    first = build_financial_cash_flow_scenario(payload)["projections"][0]

    assert first["principal_repayment"] == 15_000
    assert first["closing_interest_bearing_debt"] == 0
    assert first["cash_available_to_debt_service_coverage"] is not None


@pytest.mark.parametrize(
    ("path", "value", "message"),
    [
        (("base", "revenue"), 0, "greater than zero"),
        (("base", "cash"), -1, "cannot be negative"),
        (("assumptions", "revenue_growth_pct"), -101, "between -100 and 200"),
        (("assumptions", "capex_pct"), 201, "between 0 and 200"),
        (("assumptions", "interest_rate_pct"), float("nan"), "finite number"),
        (("assumptions", "annual_principal_repayment"), -1, "cannot be negative"),
    ],
)
def test_scenario_rejects_invalid_or_unsafe_inputs(path, value, message):
    payload = _scenario_payload()
    payload[path[0]][path[1]] = value

    with pytest.raises(ValueError, match=message):
        build_financial_cash_flow_scenario(payload)


def test_scenario_requires_every_starting_balance_and_assumption():
    payload = _scenario_payload()
    del payload["base"]["operating_working_capital"]

    with pytest.raises(ValueError, match="opening operating working capital"):
        build_financial_cash_flow_scenario(payload)


def test_scenario_rejects_numeric_overflow_in_projection():
    payload = _scenario_payload()
    payload["base"]["revenue"] = 1e308
    payload["base"]["ebitda"] = 1e308
    payload["base"]["operating_working_capital"] = 1e308
    payload["assumptions"]["revenue_growth_pct"] = 200

    with pytest.raises(ValueError, match="supported numeric range"):
        build_financial_cash_flow_scenario(payload)


def test_nonfinite_balance_sheet_projection_is_withheld_without_losing_cash_flow():
    payload = _scenario_payload()
    payload["base"].update({
        "revenue": 1e308,
        "ebitda": 1e307,
        "cash": 1,
        "debt": 0,
        "operating_working_capital": 0,
        "total_assets": 1e308,
        "total_liabilities": 1,
        "equity": 1e308,
        "fixed_assets": 1,
        "operating_current_assets": 1,
        "operating_current_liabilities": 1,
    })
    payload["assumptions"].update({
        "revenue_growth_pct": 0,
        "ebitda_margin_pct": 10,
        "depreciation_pct": 0,
        "cash_tax_rate_pct": 0,
        "capex_pct": 0,
        "operating_working_capital_pct": 0,
        "operating_current_assets_pct": 200,
        "operating_current_liabilities_pct": 200,
        "interest_rate_pct": 0,
        "annual_principal_repayment": 0,
    })

    result = build_financial_cash_flow_scenario(payload)
    balance = result["balance_sheet_projection"]

    assert len(result["projections"]) == 3
    assert all(math.isfinite(value) for period in result["projections"] for value in period.values()
               if isinstance(value, (int, float)))
    assert balance["available"] is False
    assert balance["status"] == "projected_balance_sheet_outside_numeric_range"
    assert balance["projections"] == []
    assert any("projected balance-sheet values exceed the supported numeric range" in warning
               for warning in result["warnings"])

    appendix = build_financial_scenario_report_appendix(payload)
    status_rows = appendix["selected_balance_sheet_scenario_table"]["rows"]
    assert status_rows[0][1] == "projected balance sheet outside numeric range"
    assert any("projected balance-sheet values exceed the supported numeric range" in row[0]
               for row in appendix["limitations_table"]["rows"])
    assert validate_financial_scenario_report_appendix(appendix)


def test_nonfinite_opening_balance_check_is_withheld_without_invalid_json():
    payload = _scenario_payload()
    payload["base"].update({
        "cash": 0,
        "debt": 0,
        "operating_working_capital": 0,
        "total_assets": 1e308,
        "total_liabilities": 0,
        "equity": -1e308,
        "fixed_assets": 1,
        "operating_current_assets": 0,
        "operating_current_liabilities": 0,
    })

    result = build_financial_cash_flow_scenario(payload)
    balance = result["balance_sheet_projection"]

    assert len(result["projections"]) == 3
    assert balance["available"] is False
    assert balance["status"] == "opening_balance_sheet_outside_numeric_range"
    assert balance["opening_balance_difference"] is None
    assert balance["opening_balance_tolerance"] is None
    assert balance["projections"] == []
    assert any("opening balance-sheet check exceeds the supported numeric range" in warning
               for warning in result["warnings"])
    json.dumps(result, allow_nan=False)

    appendix = build_financial_scenario_report_appendix(payload)
    assert appendix["selected_balance_sheet_scenario_table"]["rows"][0][1] == \
        "opening balance sheet outside numeric range"
    assert any("opening balance-sheet check exceeds the supported numeric range" in row[0]
               for row in appendix["limitations_table"]["rows"])
    assert validate_financial_scenario_report_appendix(appendix)
