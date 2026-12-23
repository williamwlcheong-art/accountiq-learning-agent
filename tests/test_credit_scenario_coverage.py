"""Credit coverage must reflect the opted-in cash model and its debt scope."""
import copy

import pytest

from financial_scenario import build_financial_cash_flow_scenario
from financial_scenario_report import (
    CREDIT_SCENARIO_COVERAGE_NOTE,
    build_credit_scenario_coverage_table,
    build_credit_scenario_scope_table,
    normalise_financial_scenario_payload,
)
from main import (
    _compile_bank_credit_report_tables,
    _demo_report_content_from_inputs,
    _validate_generated_report_content,
)
from report_prompts import compute_bank_credit_figures


def scenario_payload():
    return {
        "base": {
            "revenue": 1_000_000, "ebitda": 200_000, "cash": 100_000, "debt": 300_000,
            "operating_working_capital": 100_000, "currency": "NZD",
            "pnl_period": "Year ended 31 March 2025", "balance_sheet_period": "As at 31 March 2025",
        },
        "assumptions": {
            "revenue_growth_pct": 10, "ebitda_margin_pct": 20, "depreciation_pct": 5,
            "cash_tax_rate_pct": 28, "capex_pct": 3, "operating_working_capital_pct": 10,
            "interest_rate_pct": 10, "annual_principal_repayment": 30_000,
        },
        "downside_sensitivity": {
            "revenue_growth_reduction_pp": 5, "ebitda_margin_reduction_pp": 2,
            "interest_rate_increase_pp": 2,
        },
    }


def test_credit_cash_coverage_uses_cash_tax_working_capital_and_capex():
    result = build_financial_cash_flow_scenario(scenario_payload())
    rows = {row[0]: row[1:] for row in build_credit_scenario_coverage_table(result)["rows"]}
    # Year one EBITDA 220,000 less tax 38,220, working capital 10,000 and capex 33,000.
    assert rows["Base · Cash available for debt service"][0] == "NZD 138,780"
    assert rows["Base · Modelled interest"][0] == "NZD 28,500"
    assert rows["Base · Modelled principal"][0] == "NZD 30,000"
    assert rows["Base · Cash available / modelled debt service"][0] == "2.37x"
    assert rows["Downside · Modelled interest"][0] == "NZD 34,200"
    assert rows["Downside · Cash available / modelled debt service"][0] != "2.37x"


@pytest.mark.parametrize("reverse", [False, True])
def test_credit_screen_withholds_equal_ebitda_from_conflicting_documents(reverse):
    rows = [
        {"statement": "pnl", "canonical_key": "revenue", "values": {"FY2026": 1_000_000}},
        {"statement": "pnl", "canonical_key": "ebitda", "values": {"FY2026": 200_000},
         "document_id": 1, "currency": "NZD"},
        {"statement": "pnl", "canonical_key": "ebitda", "values": {"FY2026": 200_000},
         "document_id": 2, "currency": "NZD"},
    ]
    figures = compute_bank_credit_figures(
        list(reversed(rows)) if reverse else rows,
        {"amount_requested": 250_000, "proposed_term_years": 5, "conservative_funding_cost_pct": 8},
    )
    assert figures["trend_table"]["FY2026"]["ebitda"] is None
    assert figures["trend_table"]["FY2026"]["ebitda_status"] == "Review source lines"


def test_no_debt_and_unfunded_shortfall_are_explicit():
    payload = scenario_payload()
    payload["base"].update(debt=0, cash=0)
    payload["assumptions"].update(annual_principal_repayment=50_000, ebitda_margin_pct=-10)
    result = build_financial_cash_flow_scenario(payload)
    rows = {row[0]: row[1:] for row in build_credit_scenario_coverage_table(result)["rows"]}
    assert rows["Base · Cash available / modelled debt service"][0] == "N/M"
    assert rows["Base · Requested principal capped"][0] == "Flagged"
    assert rows["Base · Closing cash shortfall"][0] == "Flagged"


def test_credit_coverage_exposes_monthly_shortfall_despite_positive_year_end():
    from test_monthly_cash_timing import payload_with_timing

    payload = payload_with_timing()
    payload["assumptions"]["capex_pct"] = 10
    payload["minimum_cash_reserve"] = 50_000
    payload["monthly_cash_timing_schedule"][0]["operations"] = [0] * 11 + [10000]
    result = build_financial_cash_flow_scenario(payload)
    assert result["projections"][0]["closing_cash"] > 0
    timing = result["monthly_cash_timing"][0]
    assert timing["lowest_cash"] < 0
    rows = {row[0]: row[1:] for row in build_credit_scenario_coverage_table(result)["rows"]}
    assert rows["Base · Lowest cash month"][0].startswith(f"Month {timing['lowest_month']}")
    assert rows["Base · Month-end cash shortfall"][0] == f"NZD {timing['cash_needed_to_avoid_shortfall']:,.0f}"
    assert rows["Base · First month-end cash shortfall"][0].startswith(f"Month {timing['first_shortfall_month']}")
    assert rows["Base · First month-end below reserve"][0].startswith("Month 1")
    assert "Downside · Lowest month-end cash" in rows


def test_credit_coverage_marks_missing_monthly_timing_unavailable():
    result = build_financial_cash_flow_scenario(scenario_payload())
    rows = {row[0]: row[1:] for row in build_credit_scenario_coverage_table(result)["rows"]}
    assert rows["Base · Lowest month-end cash"] == ["Not available"] * 3
    assert rows["Base · Lowest cash month"] == ["Not available"] * 3
    assert rows["Base · First month-end cash shortfall"] == ["Not available"] * 3


def test_credit_compilation_requires_exact_opted_in_table_and_scope():
    financial_rows = [
        {"statement": "pnl", "canonical_key": "revenue", "values": {"FY2025": 1_000_000}},
        {"statement": "pnl", "canonical_key": "ebitda", "values": {"FY2025": 200_000}},
        {"statement": "pnl", "canonical_key": "net_profit", "values": {"FY2025": 120_000}},
    ]
    intake = {"amount_requested": 250_000, "proposed_term_years": 5,
              "conservative_funding_cost_pct": 8, "lvr_percent": 60}
    figures = compute_bank_credit_figures(financial_rows, intake)
    figures["modelled_cash_coverage_table"] = build_credit_scenario_coverage_table(
        build_financial_cash_flow_scenario(scenario_payload())
    )
    figures["modelled_debt_scope_table"] = build_credit_scenario_scope_table({
        "requested_facility": "excluded", "existing_debt": "partial", "reference": "Lender schedule",
    })
    content = _demo_report_content_from_inputs(
        report_type="bank_credit_paper", company_name="Fictional Ltd", financial_rows=financial_rows,
        valuation_result=None, bank_credit_figures=figures, credit_research_brief={}, intake_answers=intake,
    )
    _compile_bank_credit_report_tables(content, figures)
    _compile_bank_credit_report_tables(content, figures)
    coverage = content["coverage_and_sensitivity"]
    assert coverage["narrative"].count(CREDIT_SCENARIO_COVERAGE_NOTE) == 1
    _validate_generated_report_content(content, "bank_credit_paper", bank_credit_figures=figures)
    tampered = copy.deepcopy(content)
    tampered["coverage_and_sensitivity"]["modelled_cash_coverage_table"]["rows"][0][1] = "NZD 999,999"
    with pytest.raises(ValueError, match="Python-computed"):
        _validate_generated_report_content(tampered, "bank_credit_paper", bank_credit_figures=figures)
    tampered = copy.deepcopy(content)
    tampered["coverage_and_sensitivity"]["modelled_debt_scope_table"]["rows"][0][1] = "Included"
    with pytest.raises(ValueError, match="Python-computed"):
        _validate_generated_report_content(tampered, "bank_credit_paper", bank_credit_figures=figures)
    tampered = copy.deepcopy(content)
    tampered["coverage_and_sensitivity"]["narrative"] = "Cash coverage uses the supplied scenario."
    with pytest.raises(ValueError, match="scope disclosure"):
        _validate_generated_report_content(tampered, "bank_credit_paper", bank_credit_figures=figures)
    figures.pop("modelled_cash_coverage_table")
    with pytest.raises(ValueError, match="opted-in scenario"):
        _validate_generated_report_content(content, "bank_credit_paper", bank_credit_figures=figures)


def test_credit_scope_defaults_to_unconfirmed_and_round_trips():
    assert build_credit_scenario_scope_table()["rows"] == [
        ["Requested facility", "Not confirmed"], ["Existing debt", "Not confirmed"],
        ["Supporting reference", "Not supplied"],
    ]
    payload = scenario_payload()
    payload["credit_scope"] = {"requested_facility": "included", "existing_debt": "all", "reference": "  Schedule A  "}
    normalised = normalise_financial_scenario_payload(payload)
    assert normalised["credit_scope"] == {
        "requested_facility": "included", "existing_debt": "all", "reference": "Schedule A",
    }
    assert build_financial_cash_flow_scenario(normalised) == build_financial_cash_flow_scenario(scenario_payload())


@pytest.mark.parametrize("scope", [None, {"requested_facility": "verified"}, {"existing_debt": []},
                                   {"reference": "x" * 241}, {"verified": True}])
def test_credit_scope_rejects_invalid_claims_and_fields(scope):
    payload = scenario_payload()
    payload["credit_scope"] = scope
    with pytest.raises(ValueError, match="scope"):
        normalise_financial_scenario_payload(payload)
