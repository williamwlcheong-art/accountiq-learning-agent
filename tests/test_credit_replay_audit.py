import copy

import pytest

from scripts.audit_credit_replay import audit_credit_report


def credit_example():
    def table(rows):
        return {"table": {"rows": rows}}

    return {
        "facilities_requested": table([
            ["Amount requested", "$250,000"], ["Annual interest", "$21,250"],
            ["Annual principal", "$50,000"], ["Annual debt service", "$71,250"],
            ["Year 1 debt service", "$71,250"],
        ]),
        "coverage_and_sensitivity": {
            **table([
                ["Base case", "$0.210m", "8.50%", "$21,250", "$50,000", "2.95x", "9.88x"],
                ["Rate stress +1.50%", "$0.210m", "10.00%", "$25,000", "$50,000", "2.80x", "8.40x"],
                ["EBITDA downside -10%", "$0.189m", "8.50%", "$21,250", "$50,000", "2.65x", "8.89x"],
                ["EBITDA downside -20%", "$0.168m", "8.50%", "$21,250", "$50,000", "2.36x", "7.91x"],
            ]),
            "amortisation_profile_table": {"rows": [
                ["Year 1", "$250,000", "$50,000", "$21,250", "$200,000", "1.19x"],
                ["Year 2", "$200,000", "$50,000", "$17,000", "$150,000", "0.95x"],
                ["Year 3", "$150,000", "$50,000", "$12,750", "$100,000", "0.71x"],
                ["Year 4", "$100,000", "$50,000", "$8,500", "$50,000", "0.48x"],
                ["Year 5", "$50,000", "$50,000", "$4,250", "$0", "0.24x"],
            ]},
        },
        "balance_sheet_debt_capacity": {"debt_capacity_table": {"rows": [
            ["Leverage limit", "$525,000"], ["EBITDA interest-cover limit", "$823,529"],
            ["EBITDA debt-service proxy limit", "$526,316"],
        ]}},
    }


def test_credit_audit_reconciles_source_and_detects_changed_report_cells():
    answers = {"amount_requested": 250000, "proposed_term_years": 5,
               "conservative_funding_cost_pct": 8.5, "repayment_profile": "principal_and_interest"}
    content = credit_example()
    result = audit_credit_report(content, answers, 210000)
    assert result["schedule_years_checked"] == 5
    assert result["coverage_cases_checked"] == 4
    for section, table, row, column, replacement in (
        ("coverage_and_sensitivity", "table", 0, 1, "$0.999m"),
        ("coverage_and_sensitivity", "table", 0, 5, "3.95x"),
        ("coverage_and_sensitivity", "amortisation_profile_table", 2, 3, "$21,250"),
        ("balance_sheet_debt_capacity", "debt_capacity_table", 0, 1, "$600,000"),
    ):
        changed = copy.deepcopy(content)
        changed[section][table]["rows"][row][column] = replacement
        with pytest.raises(ValueError, match="independently calculated"):
            audit_credit_report(changed, answers, 210000)
    with pytest.raises(ValueError):
        audit_credit_report(content, {**answers, "repayment_profile": "unsupported"}, 210000)


@pytest.mark.parametrize(("term", "profile", "io_years"), [
    (0.25, "principal_and_interest", None),
    (1.5, "principal_and_interest", None),
    (0.25, "interest_only", None),
    (5, "interest_only", None),
    (5, "interest_only_then_amortising", 2),
])
def test_credit_audit_checks_repayment_timing_and_maturity(term, profile, io_years):
    from main import _bank_credit_report_tables
    from report_prompts import compute_bank_credit_figures

    answers = {"amount_requested": 300000, "proposed_term_years": term,
               "conservative_funding_cost_pct": 8, "repayment_profile": profile}
    if io_years:
        answers["interest_only_period_years"] = io_years
    figures = compute_bank_credit_figures(
        [{"canonical_key": "ebitda", "statement": "pnl", "values": {"FY2025": 300000}}], answers,
    )
    content = _bank_credit_report_tables(figures)
    result = audit_credit_report(content, answers, 300000)
    assert result["balloon_checked"] is (profile == "interest_only")
    if profile == "interest_only":
        content["coverage_and_sensitivity"]["amortisation_profile_table"]["rows"][-1][2] = "$0"
    elif io_years:
        content["coverage_and_sensitivity"]["amortisation_profile_table"]["rows"][0][2] = "$100,000"
    else:
        content["coverage_and_sensitivity"]["amortisation_profile_table"]["rows"][0][3] = "$0"
    with pytest.raises(ValueError, match="independently calculated"):
        audit_credit_report(content, answers, 300000)
