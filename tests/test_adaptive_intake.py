import math

import pytest

from adaptive_intake import credit_cash_flow, questions_for, review_interview, validate_interview, attach_interview_to_report


def answer(value):
    return {"state": "answered", "value": value}


def budget_case():
    return {"interview": {"version": 1, "answers": {k: answer(v) for k, v in {
        "cash_budget_basis": "available", "debt_position": "schedule",
        "budget_start": "2026-10-01", "budget_source": "Accountant's October budget and lender schedules; test scenario.",
        "debt_reconciliation": "Opening loans include two retained facilities and one repaid at settlement.",
        "budget_ebitda": 500000, "cash_tax": 50000, "cash_capex": 60000,
        "cash_working_capital": 25000, "cash_distributions": 15000,
        "new_interest": 30000, "new_principal": 60000,
        "debt_schedule": [
            {"name": "Retained loan", "treatment": "retain", "balance": 200000, "interest": 16000, "principal": 40000},
            {"name": "Equipment finance", "treatment": "retain", "balance": 50000, "interest": 4000, "principal": 10000},
            {"name": "Refinance payout", "treatment": "refinance", "balance": 120000, "interest": 0, "principal": 0},
        ],
    }.items()}}}


def test_followups_are_conditional_and_changing_answer_removes_stale_branches():
    base = {"owner_dependency": "critical", "customer_concentration": "over_25"}
    interview = {"answers": {"trading_direction": answer("worse"), "premises_basis": answer("leased"), "material_risks": answer("yes")}}
    keys = {q["key"] for q in questions_for("valuation_advisory", base, interview)}
    assert {"owner_continuity", "customer_contracts", "trading_change", "premises_terms", "risk_response"} <= keys
    interview["answers"]["premises_basis"] = answer("none")
    assert "premises_terms" not in {q["key"] for q in questions_for("valuation_advisory", base, interview)}


def test_business_activity_prompt_asks_for_specific_industry_evidence():
    question = next(
        q for q in questions_for("valuation_advisory", {})
        if q["key"] == "business_activity"
    )

    assert "not only a broad label" in question["help"]
    assert "collision and panel repair workshop" in question["help"]
    assert "supports industry selection" in question["report_use"]


def test_unknown_is_a_gap_and_zero_is_an_answer():
    data = {"interview": {"version": 1, "answers": {"maintenance_capex": answer(0), "capex_support": {"state": "unknown"}}}}
    result = review_interview("valuation_advisory", data)
    assert next(q for q in result["questions"] if q["key"] == "maintenance_capex")["state"] == "answered"
    assert "capex_support" in {g["key"] for g in result["gaps"]}
    assert "capex_support" not in result["unanswered"]
    assert result["status"] == "needs_information"
    assert result["responded_count"] == 2
    assert result["unknown_count"] == 1


def test_valuation_cannot_use_zero_depreciation_and_capex_without_support():
    rows = [
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "value": 1_000_000},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "value": 200_000},
    ]
    missing = review_interview("valuation_advisory", {"interview": {"version": 1, "answers": {}}}, rows)
    assert missing["blocking_gaps"]
    assert missing["blocking_gaps"][0]["question_key"] == "maintenance_capex"

    missing_support = review_interview("valuation_advisory", {
        "interview": {"version": 1, "answers": {
            "maintenance_capex": answer(0), "capex_support": {"state": "unknown"},
        }},
    }, rows)
    assert missing_support["blocking_gaps"][0]["question_key"] == "capex_support"

    supplied = review_interview(
        "valuation_advisory",
        {"interview": {"version": 1, "answers": {
            "maintenance_capex": answer(0),
            "capex_support": answer("Asset register and replacement plan reviewed by the owner."),
        }}},
        rows,
    )
    assert supplied["blocking_gaps"] == []


def test_reported_zero_depreciation_does_not_trigger_reinvestment_blocker():
    rows = [
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "value": 1_000_000},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "value": 200_000},
        {"statement": "pnl", "row_key": "depreciation", "period": "FY2025", "value": 0},
    ]
    result = review_interview("valuation_advisory", {"interview": {"version": 1, "answers": {}}}, rows)
    assert result["blocking_gaps"] == []


def test_cash_coverage_counts_retained_payments_once_and_excludes_settlement_payout():
    result = credit_cash_flow(budget_case())
    assert result["cash_available"] == 350000
    assert result["debt_service"] == 160000
    assert result["cash_dscr"] == pytest.approx(2.1875)
    assert result["downside_cash_dscr"] == pytest.approx(1.5625)
    assert result["retained_debt"] == 250000
    assert result["refinance_payout"] == 120000
    assert result["cash_surplus"] == 190000


def test_break_even_cash_budget_is_not_reported_as_a_surplus():
    base = budget_case()
    base["interview"]["answers"]["budget_ebitda"]["value"] = 310_000
    assert credit_cash_flow(base)["cash_surplus"] == 0

    content = {
        "executive_summary": {"narrative": "Existing summary."},
        "recommendation": {"narrative": "Existing recommendation."},
    }
    attach_interview_to_report(content, "bank_credit_paper", base)

    expected = "The supplied cash budget shows no cash cushion after the listed repayments"
    assert content["recommendation"]["narrative"].startswith(expected)
    assert expected in content["executive_summary"]["narrative"]
    assert "shows a surplus" not in content["recommendation"]["narrative"]
    assert "Existing recommendation." not in content["recommendation"]["narrative"]


def test_working_capital_release_adds_cash_without_becoming_a_double_deduction():
    base = budget_case()
    base["interview"]["answers"]["cash_working_capital"] = answer(-25000)
    assert credit_cash_flow(base)["cash_available"] == 400000


@pytest.mark.parametrize("field", ["cash_tax", "new_principal", "debt_reconciliation", "budget_source", "budget_start", "debt_schedule"])
def test_missing_cash_or_debt_input_withholds_all_debt_coverage(field):
    base = budget_case()
    base["interview"]["answers"][field] = {"state": "unknown"}
    assert credit_cash_flow(base) is None


@pytest.mark.parametrize("value", [math.nan, math.inf, -1, True, "not a number"])
def test_invalid_cash_tax_is_rejected(value):
    base = budget_case()
    base["interview"]["answers"]["cash_tax"] = answer(value)
    with pytest.raises(ValueError):
        credit_cash_flow(base)


def test_refinanced_debt_cannot_silently_hide_retained_payments():
    base = budget_case()
    base["interview"]["answers"]["debt_schedule"]["value"][-1]["principal"] = 1000
    with pytest.raises(ValueError, match="zero retained payments"):
        validate_interview(base["interview"])


def test_unknown_overwrites_old_value_and_never_uses_it():
    base = budget_case()
    base["interview"]["answers"]["cash_tax"] = {"state": "unknown", "value": 50000}
    assert "value" not in validate_interview(base["interview"])["answers"]["cash_tax"]
    assert credit_cash_flow(base) is None


def test_report_contains_gaps_management_answers_and_cash_calculation():
    content = {"executive_summary": {"narrative": "Summary"}, "recommendation": {"narrative": "Existing screening assessment"}}
    attach_interview_to_report(content, "bank_credit_paper", budget_case())
    assert content["executive_summary"]["_information_review"]["status"] == "needs_information"
    assert "information outstanding" in content["executive_summary"]["narrative"]
    table = content["coverage_and_sensitivity"]["all_debt_cash_coverage"]
    assert ["All-debt cash DSCR", "2.19x"] in table["rows"]
    assert "shows a surplus after the listed repayments" in content["recommendation"]["narrative"]
    assert "lender assessment remain outstanding" in content["recommendation"]["narrative"]


def test_management_funds_flow_is_separate_from_deterministic_credit_schedule():
    base = budget_case()
    base["amount_requested"] = 300_000
    base["interview"]["answers"]["funding_breakdown"] = answer({
        "purchase": 150_000,
        "refinance": 120_000,
        "fees": 10_000,
        "working_capital": 20_000,
        "equity": 0,
        "other_funding": 0,
    })
    content = {
        "executive_summary": {"narrative": "Summary"},
        "sources_and_uses": {"narrative": "Deterministic lender schedule."},
    }

    attach_interview_to_report(content, "bank_credit_paper", base)

    table = content["sources_and_uses"]["management_funds_flow_table"]
    assert ["Total uses", "$300,000", "Total sources", "$300,000"] in table["rows"]
    assert "table" not in content["sources_and_uses"]


def test_empty_historical_intake_is_not_claimed_ready():
    review = review_interview("valuation_advisory", {})
    assert review["status"] == "needs_information"
    assert review["answered_count"] == 0


def test_top_level_valuation_date_is_not_repeated_as_an_unconfirmed_interview_gap():
    base = {"valuation_date": "2026-10-16"}

    review = review_interview("valuation_advisory", base)
    date_answer = next(q for q in review["questions"] if q["key"] == "valuation_date")

    assert date_answer["state"] == "answered"
    assert date_answer["value"] == "2026-10-16"
    assert "valuation_date" not in {gap["key"] for gap in review["gaps"]}

    content = {"executive_summary": {"narrative": "Valuation summary."}}
    attach_interview_to_report(content, "valuation_advisory", base)
    assert [
        "At what date should the business be valued?",
        "2026-10-16",
        date_answer["report_use"],
    ] in content["sensitivity_and_risks"]["management_evidence"]["rows"]
    assert all(
        row[0] != "At what date should the business be valued?"
        for row in content["executive_summary"]["information_to_confirm"]["rows"]
    )


def test_explicit_unknown_valuation_date_overrides_stale_top_level_date():
    base = {
        "valuation_date": "2026-10-16",
        "interview": {
            "version": 1,
            "answers": {"valuation_date": {"state": "unknown"}},
        },
    }

    date_answer = next(
        q
        for q in review_interview("valuation_advisory", base)["questions"]
        if q["key"] == "valuation_date"
    )

    assert date_answer["state"] == "unknown"
    assert "valuation_date" in {gap["key"] for gap in review_interview("valuation_advisory", base)["gaps"]}


def test_funding_shortfall_and_refinance_mismatch_remain_visible():
    base = budget_case()
    base["amount_requested"] = 300000
    base["interview"]["answers"]["funding_breakdown"] = answer({"purchase": 150000, "refinance": 100000, "fees": 10000, "working_capital": 20000, "equity": 0, "other_funding": 0})
    gaps = {g["key"] for g in review_interview("bank_credit_paper", base)["gaps"]}
    assert {"funding_difference", "payout_difference"} <= gaps
    base["interview"]["answers"]["funding_breakdown"]["value"]["refinance"] = 120000
    gaps = {g["key"] for g in review_interview("bank_credit_paper", base)["gaps"]}
    assert not {"funding_difference", "payout_difference"} & gaps
    content = {}
    attach_interview_to_report(content, "bank_credit_paper", base)
    assert ["Total uses", "$300,000", "Total sources", "$300,000"] in content["sources_and_uses"]["management_funds_flow_table"]["rows"]


def test_cash_shortfall_cannot_keep_a_positive_recommendation():
    base = budget_case()
    base["interview"]["answers"]["budget_ebitda"] = answer(100000)
    content = {"recommendation": {"narrative": "Proceed with the borrowing request."}}
    attach_interview_to_report(content, "bank_credit_paper", base)
    assert "repayment shortfall" in content["recommendation"]["narrative"]
    assert "Proceed with" not in content["recommendation"]["narrative"]


def test_all_answers_captured_is_review_status_not_automatic_approval():
    base = {"owner_dependency": "independent", "customer_concentration": "under_10", "revenue_quality": "mixed", "revenue_outlook": "steady", "interview": {"version": 1, "answers": {}}}
    for q in questions_for("valuation_advisory", base):
        value = "Management supplied a dated reference for adviser review."
        if q["kind"] == "choice":
            value = {"trading_direction": "similar", "premises_basis": "none", "material_risks": "none_known", "valuation_interest": "whole"}[q["key"]]
        elif q["kind"] == "date":
            value = "2026-10-03"
        elif q["kind"] == "money":
            value = 10000
        base["interview"]["answers"][q["key"]] = answer(value)
    review = review_interview("valuation_advisory", base)
    assert review["status"] == "ready_for_review"
    assert "professional review remain necessary" in review["review_note"]
