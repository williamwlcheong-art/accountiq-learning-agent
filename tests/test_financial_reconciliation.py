"""Tests for multi-file financial reconciliation and balance-sheet checks."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest


BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from financial_reconciliation import (
    _calculated_ebitda_alternatives,
    exclude_explicit_interim_pnl_rows,
    exclude_unconfirmed_ambiguous_pnl_rows,
    financial_period_labels_compatible,
    normalise_financial_period,
    reconcile_financial_rows,
)
from financial_metrics import derive_ebitda_values


@pytest.mark.parametrize("value,unit", [(1e308, "millions"), (2**53, "whole"),
                                        (10**400, "thousands"), (float("inf"), "whole"), (True, "whole")])
def test_out_of_range_source_amounts_are_withheld_and_block_report_readiness(value, unit):
    import json
    from main import _apply_statement_arithmetic_review_gate, _statement_arithmetic_reconciliation_error

    rows = [
        _row(1, "accounts.pdf", "pnl", "revenue", "FY2025", 100, unit="whole", currency="NZD"),
        _row(1, "accounts.pdf", "pnl", "ebitda", "FY2025", value, unit=unit, currency="NZD"),
    ]
    review = reconcile_financial_rows(rows)
    assert review["status"] == "needs_review"
    assert review["rows"] == []
    assert review["numeric_review"]["sources"][0]["row_key"] == "ebitda"
    assert "reporting scale" in _statement_arithmetic_reconciliation_error(review)
    assert not _apply_statement_arithmetic_review_gate({"ready": True, "issues": []}, review)["ready"]
    json.dumps(review, allow_nan=False)


def test_supported_whole_unit_boundary_and_normal_scaling_remain_available():
    from financial_reconciliation import _normalised_value, MAX_EXACT_FINANCIAL_UNITS

    assert _normalised_value(MAX_EXACT_FINANCIAL_UNITS, "whole") == MAX_EXACT_FINANCIAL_UNITS
    assert _normalised_value(125.5, "thousands") == 125500
    assert _normalised_value(-2, "millions") == -2000000


def _row(
    document_id: int,
    filename: str,
    statement: str,
    row_key: str,
    period: str,
    value: float,
    **extra,
) -> dict:
    return {
        "document_id": document_id,
        "filename": filename,
        "statement": statement,
        "row_key": row_key,
        "row_label": row_key.replace("_", " ").title(),
        "period": period,
        "value": value,
        "currency": "NZD",
        "unit": "whole",
        "confidence": 0.9,
        **extra,
    }


def test_normalise_financial_period_groups_common_fiscal_year_labels():
    assert normalise_financial_period("FY25") == "FY2025"
    assert normalise_financial_period("Year ended 31 March 2025") == "FY2025"
    assert normalise_financial_period("2024/25") == "FY2025"


def test_opening_balance_snapshot_period_stays_distinct_from_annual_period():
    opening_period = "ASAT:2024-01-01"
    assert normalise_financial_period(opening_period) == opening_period
    assert normalise_financial_period(opening_period) != normalise_financial_period("2024")
    assert financial_period_labels_compatible(
        [{"As at 1 January 2024"}], opening_period
    )
    assert not financial_period_labels_compatible(
        [{"As at 31 December 2024"}], opening_period
    )
    assert not financial_period_labels_compatible(
        [{"As at 1 January 2024"}], opening_period, require_annual=True
    )


def test_income_statement_review_checks_gross_profit_without_correcting_source_values():
    result = reconcile_financial_rows([
        _row(1, "accounts.pdf", "pnl", "revenue", "FY2026", 1_000_000),
        _row(1, "accounts.pdf", "pnl", "cogs", "FY2026", -600_000),
        _row(1, "accounts.pdf", "pnl", "gross_profit", "FY2026", 390_000),
    ])

    review = result["income_statement"]
    assert review["ready"] is False
    assert "FY2026" in review["issues"][0]
    check = review["periods"][0]["checks"][0]
    assert check["status"] == "review"
    assert check["difference"] == -10_000
    assert check["tolerance"] == 5_000
    assert {row["row_key"]: row["value"] for row in result["rows"]} == {
        "revenue": 1_000_000,
        "cogs": -600_000,
        "gross_profit": 390_000,
    }


def test_income_statement_review_accepts_rounding_and_positive_cost_presentation():
    result = reconcile_financial_rows([
        _row(1, "accounts.pdf", "pnl", "revenue", "FY2026", 1_000_000),
        _row(1, "accounts.pdf", "pnl", "cogs", "FY2026", 600_000),
        _row(1, "accounts.pdf", "pnl", "gross_profit", "FY2026", 404_000),
    ])

    assert result["income_statement"]["ready"] is True
    assert result["income_statement"]["periods"][0]["checks"][0]["status"] == "reconciled"


def test_income_statement_review_warns_when_gross_profit_check_lacks_a_required_line():
    result = reconcile_financial_rows([
        _row(1, "accounts.pdf", "pnl", "revenue", "FY2026", 1_000_000),
        _row(1, "accounts.pdf", "pnl", "cogs", "FY2026", -600_000),
    ])

    review = result["income_statement"]
    assert review["ready"] is True
    assert review["periods"] == []
    assert "gross-profit arithmetic was not checked" in review["warnings"][0]
    assert "gross_profit" in review["warnings"][0]


@pytest.mark.parametrize(
    ("cogs_currency", "gross_profit_period", "expected_warning"),
    [
        ("USD", "FY2026", "currencies differ or are unidentified"),
        ("NZD", "Quarter ended 31 March 2026", "source reporting periods differ"),
    ],
)
def test_income_statement_review_withholds_comparison_when_currency_or_period_differs(
    cogs_currency, gross_profit_period, expected_warning
):
    result = reconcile_financial_rows([
        _row(1, "accounts.pdf", "pnl", "revenue", "FY2026", 1_000_000,
             source_period="Year ended 31 March 2026"),
        _row(1, "accounts.pdf", "pnl", "cogs", "FY2026", -600_000,
             source_period="Year ended 31 March 2026", currency=cogs_currency),
        _row(1, "accounts.pdf", "pnl", "gross_profit", "FY2026", 390_000,
             source_period=gross_profit_period),
    ])

    review = result["income_statement"]
    assert review["ready"] is True
    assert review["periods"] == []
    assert expected_warning in review["warnings"][0]


def test_income_statement_review_flags_conflicting_profit_before_tax_captions():
    result = reconcile_financial_rows([
        _row(1, "accounts.pdf", "pnl", "pbt", "FY2025", 150_000,
             source_period="Year ended 31 March 2025"),
        _row(1, "accounts.pdf", "pnl", "profit_before_tax", "FY2025", 50_000,
             source_period="Year ended 31 March 2025"),
        _row(1, "accounts.pdf", "pnl", "interest_expense", "FY2025", -12_000,
             source_period="Year ended 31 March 2025"),
        _row(1, "accounts.pdf", "pnl", "depreciation", "FY2025", -30_000,
             source_period="Year ended 31 March 2025"),
        _row(1, "accounts.pdf", "pnl", "ebitda", "FY2025", 250_000,
             source_period="Year ended 31 March 2025"),
    ])

    review = result["income_statement"]
    assert result["status"] == "needs_review"
    assert review["ready"] is False
    assert "profit before tax captions conflict" in review["issues"][0].lower()
    assert review["alias_conflicts"][0]["reasons"] == ["values"]
    assert {row["row_key"] for row in review["alias_conflicts"][0]["source_rows"]} == {
        "pbt", "profit_before_tax",
    }
    assert not any(conflict["row_key"] == "ebitda" for conflict in result["conflicts"])


def test_period_compatibility_does_not_treat_an_undated_year_as_an_exact_date_match():
    assert not financial_period_labels_compatible(
        [{"As at 31 March 2025"}, {"FY2025"}],
        "FY2025",
    )


def test_reconciliation_preserves_raw_tax_benefit_label_for_earnings_bridge():
    reconciled = reconcile_financial_rows([
        _row(1, "accounts.pdf", "pnl", "net_profit", "FY2026", 110_000,
             raw_label="Net profit after tax"),
        _row(1, "accounts.pdf", "pnl", "tax", "FY2026", 10_000,
             raw_label="Income tax benefit"),
        _row(1, "accounts.pdf", "pnl", "interest_expense", "FY2026", 0,
             raw_label="Interest expense"),
        _row(1, "accounts.pdf", "pnl", "depreciation", "FY2026", 10_000,
             raw_label="Depreciation"),
    ])

    tax_row = next(row for row in reconciled["rows"] if row["row_key"] == "tax")
    assert tax_row["raw_label"] == "Income tax benefit"
    assert derive_ebitda_values(reconciled["rows"]) == {"FY2026": 110_000.0}


def test_reconciliation_keeps_exact_annual_source_period_label():
    result = reconcile_financial_rows(
        [_row(1, "annual-accounts.pdf", "pnl", "revenue", "Year ended 31 March 2025", 1_000_000)]
    )

    assert result["rows"][0]["period"] == "FY2025"
    assert result["rows"][0]["period_label"] == "Year ended 31 March 2025"


def test_reconciliation_resolves_continuation_page_year_from_same_statement():
    rows = [
        _row(1, "accounts.pdf", "pnl", "pbt", "FY2025", 288_028,
             source_period="FY2025"),
        _row(1, "accounts.pdf", "pnl", "interest_expense", "FY2025", -19,
             source_period="For the year ended 31 March 2025"),
        _row(1, "accounts.pdf", "pnl", "interest_income", "FY2025", 10,
             source_period="For the year ended 31 March 2025"),
        _row(1, "accounts.pdf", "pnl", "depreciation", "FY2025", -119_481,
             source_period="For the year ended 31 March 2025"),
        _row(1, "accounts.pdf", "pnl", "cogs", "FY2025", -2_780_728,
             source_period="Mixed source periods: 2025; For the year ended 31 March 2025"),
    ]

    result = reconcile_financial_rows(rows)
    labels = {row["row_key"]: row["period_label"] for row in result["rows"]}

    assert labels["pbt"] == "For the year ended 31 March 2025"
    assert derive_ebitda_values(result["rows"]) == {"FY2025": 407_518.0}


def test_reconciliation_does_not_borrow_annual_date_across_files_or_conflicting_dates():
    across_files = reconcile_financial_rows([
        _row(1, "income.pdf", "pnl", "pbt", "FY2025", 288_028,
             source_period="FY2025"),
        _row(2, "appendix.pdf", "pnl", "interest_expense", "FY2025", -19,
             source_period="For the year ended 31 March 2025"),
        _row(2, "appendix.pdf", "pnl", "depreciation", "FY2025", -119_481,
             source_period="For the year ended 31 March 2025"),
    ])
    assert next(row for row in across_files["rows"] if row["row_key"] == "pbt")["period_label"] == "FY2025"
    assert derive_ebitda_values(across_files["rows"]) == {}

    conflicting_dates = reconcile_financial_rows([
        _row(3, "conflicting.pdf", "pnl", "pbt", "FY2025", 288_028,
             source_period="FY2025"),
        _row(3, "conflicting.pdf", "pnl", "interest_expense", "FY2025", -19,
             source_period="For the year ended 31 March 2025"),
        _row(3, "conflicting.pdf", "pnl", "depreciation", "FY2025", -119_481,
             source_period="For the year ended 30 June 2025"),
    ])
    assert next(row for row in conflicting_dates["rows"] if row["row_key"] == "pbt")["period_label"] == "FY2025"
    assert derive_ebitda_values(conflicting_dates["rows"]) == {}


def test_earnings_bridge_does_not_mix_same_date_statements_from_different_files():
    period = "Year ended 31 March 2025"
    rows = [
        _row(1, "signed-accounts.pdf", "pnl", "revenue", "FY2025", 1_000_000, source_period=period),
        _row(1, "signed-accounts.pdf", "pnl", "profit_before_tax", "FY2025", 150_000, source_period=period),
        _row(2, "management-accounts.pdf", "pnl", "interest_expense", "FY2025", -12_000, source_period=period),
        _row(2, "management-accounts.pdf", "pnl", "depreciation", "FY2025", -30_000, source_period=period),
    ]
    review = reconcile_financial_rows(rows)
    warnings = []
    assert derive_ebitda_values(review["rows"], warnings=warnings) == {}
    assert any("source statements differ" in warning for warning in warnings)

    from valuation import assess_valuation_financial_readiness
    readiness = assess_valuation_financial_readiness(review["rows"])
    assert readiness["ready"] is False
    assert readiness["ebitda_periods"] == []

    # A reported EBITDA may come from another file, but a calculated comparison
    # must use a complete bridge from one source.
    rows.append(_row(3, "summary.pdf", "pnl", "ebitda", "FY2025", 200_000, source_period=period))
    assert _calculated_ebitda_alternatives(reconcile_financial_rows(rows)["rows"]) == []

    rows[1] = _row(2, "management-accounts.pdf", "pnl", "profit_before_tax", "FY2025", 150_000, source_period=period)
    assert len(_calculated_ebitda_alternatives(reconcile_financial_rows(rows)["rows"])) == 1


def test_selected_calculated_ebitda_retains_the_bridge_source_for_valuation():
    from valuation import assess_valuation_financial_readiness

    period = "Year ended 31 March 2025"
    rows = [
        _row(1, "management.pdf", "pnl", "ebitda", "FY2025", 90_000, source_period=period),
        _row(2, "annual.pdf", "pnl", "revenue", "FY2025", 1_000_000, source_period=period),
        _row(2, "annual.pdf", "pnl", "pbt", "FY2025", 100_000, source_period=period),
        _row(2, "annual.pdf", "pnl", "interest_expense", "FY2025", -10_000, source_period=period),
        _row(2, "annual.pdf", "pnl", "depreciation", "FY2025", -20_000, source_period=period),
    ]
    review = reconcile_financial_rows(rows, overrides={"pnl:ebitda:FY2025": 0})
    assert review["unresolved_conflict_ids"] == []
    calculated = next(row for row in review["rows"] if row["row_key"] == "ebitda")
    assert calculated["document_id"] == 0
    assert calculated["calculation_source_document_id"] == 2
    readiness = assess_valuation_financial_readiness(review["rows"])
    assert readiness["ready"] is True
    assert readiness["depreciation_base"] == 20_000


@pytest.mark.parametrize("caution_key", [
    "fair_value_movement", "imputed_interest_income", "imputed_interest_charge",
    "finance_income", "other_finance_gain_loss",
])
def test_calculated_ebitda_cannot_bypass_finance_item_classification(caution_key):
    rows = [
        _row(1, "accounts.pdf", "pnl", "ebitda", "FY2025", 90_000),
        _row(1, "accounts.pdf", "pnl", "pbt", "FY2025", 100_000),
        _row(1, "accounts.pdf", "pnl", "interest_expense", "FY2025", -10_000),
        _row(1, "accounts.pdf", "pnl", "depreciation", "FY2025", -20_000),
        _row(1, "accounts.pdf", "pnl", caution_key, "FY2025", 5_000),
    ]
    review = reconcile_financial_rows(rows)
    assert _calculated_ebitda_alternatives(review["rows"]) == []
    assert "pnl:ebitda:FY2025" not in review["unresolved_conflict_ids"]
    assert derive_ebitda_values([row for row in review["rows"] if row["row_key"] != "ebitda"]) == {}


def test_total_debt_is_classified_and_flags_unstated_current_noncurrent_maturity():
    result = reconcile_financial_rows([
        _row(1, "annual-report.pdf", "bs", "debt_maturity_unspecified", "FY2026", 586_322_000),
    ])

    period_review = result["balance_sheet"]["periods"][0]
    assert {item["key"] for item in period_review["classifications"]} == {"debt_maturity_unspecified"}
    assert period_review["unclassified_lines"] == []
    assert any("balance-sheet presentation does not state their current or non-current maturities" in warning for warning in result["balance_sheet"]["warnings"])


def test_reported_total_debt_is_checked_against_current_and_noncurrent_components():
    source_date = "As at 31 March 2025"
    result = reconcile_financial_rows([
        _row(1, "accounts.pdf", "bs", "total_debt", "FY2025", -120_000,
             source_period=source_date),
        _row(1, "accounts.pdf", "bs", "short_term_debt", "FY2025", -30_000,
             source_period=source_date),
        _row(1, "accounts.pdf", "bs", "long_term_debt", "FY2025", -100_000,
             source_period=source_date),
    ])

    period_review = result["balance_sheet"]["periods"][0]
    debt_check = next(
        check for check in period_review["checks"]
        if check["name"] == "Reported total debt vs current + non-current debt"
    )
    assert debt_check == {
        "name": "Reported total debt vs current + non-current debt",
        "status": "review",
        "difference": -10_000.0,
    }
    assert any(
        "reported total debt and current/non-current debt components differ by ($10,000)"
        in warning
        for warning in result["balance_sheet"]["warnings"]
    )


@pytest.mark.parametrize(
    ("short_currency", "long_currency", "long_date", "expected_warning"),
    [
        ("NZD", "USD", "As at 31 March 2025", "currencies differ or are unidentified"),
        ("NZD", "NZD", "As at 31 December 2025", "source dates differ"),
    ],
)
def test_debt_component_comparison_is_withheld_for_currency_or_date_mismatch(
    short_currency, long_currency, long_date, expected_warning
):
    result = reconcile_financial_rows([
        _row(1, "accounts.pdf", "bs", "total_debt", "FY2025", 120_000,
             source_period="As at 31 March 2025", currency="NZD"),
        _row(1, "accounts.pdf", "bs", "short_term_debt", "FY2025", 30_000,
             source_period="As at 31 March 2025", currency=short_currency),
        _row(1, "accounts.pdf", "bs", "long_term_debt", "FY2025", 90_000,
             source_period=long_date, currency=long_currency),
    ])

    period_review = result["balance_sheet"]["periods"][0]
    assert not any(
        check["name"] == "Reported total debt vs current + non-current debt"
        for check in period_review["checks"]
    )
    assert any(
        "reported total debt was not reconciled" in warning and expected_warning in warning
        for warning in result["balance_sheet"]["warnings"]
    )


def test_mixed_currency_ebitda_components_do_not_create_a_calculated_alternative():
    rows = [
        _row(1, "accounts.pdf", "pnl", "ebitda", "FY2025", 190_000, currency="NZD"),
        _row(1, "accounts.pdf", "pnl", "pbt", "FY2025", 150_000, currency="NZD"),
        _row(1, "accounts.pdf", "pnl", "interest_expense", "FY2025", -12_000, currency="NZD"),
        _row(1, "accounts.pdf", "pnl", "depreciation", "FY2025", -30_000, currency="USD"),
    ]

    assert _calculated_ebitda_alternatives(rows) == []


@pytest.mark.parametrize(
    ("reported", "pbt", "interest", "depreciation", "expected_bridge"),
    [
        (70_000, 50_000, 0, -10_000, 60_000),
        (55_000, 0, 10_000, -40_000, 50_000),
        (0, 0, 0, -10_000, 10_000),
    ],
)
def test_zero_valued_earnings_lines_still_trigger_material_ebitda_review(
    reported, pbt, interest, depreciation, expected_bridge
):
    rows = [
        _row(1, "accounts.pdf", "pnl", "ebitda", "FY2025", reported),
        _row(1, "accounts.pdf", "pnl", "pbt", "FY2025", pbt),
        _row(1, "accounts.pdf", "pnl", "interest_expense", "FY2025", interest),
        _row(1, "accounts.pdf", "pnl", "depreciation", "FY2025", depreciation),
    ]

    alternatives = _calculated_ebitda_alternatives(rows)
    result = reconcile_financial_rows(rows)

    assert len(alternatives) == 1
    assert alternatives[0]["value"] == expected_bridge
    assert any(
        conflict["row_key"] == "ebitda" and not conflict["resolved"]
        for conflict in result["conflicts"]
    )


def test_mixed_currency_balance_sheet_and_cash_flow_checks_are_withheld():
    result = reconcile_financial_rows(
        [
            _row(1, "accounts.pdf", "bs", "total_assets", "FY2025", 100_000, currency="NZD"),
            _row(1, "accounts.pdf", "bs", "total_liabilities", "FY2025", 60_000, currency="NZD"),
            _row(1, "accounts.pdf", "bs", "shareholders_equity", "FY2025", 40_000, currency="USD"),
            _row(1, "accounts.pdf", "cf", "operating_cashflow", "FY2025", 50_000, currency="NZD"),
            _row(1, "accounts.pdf", "cf", "investing_cashflow", "FY2025", -10_000, currency="NZD"),
            _row(1, "accounts.pdf", "cf", "financing_cashflow", "FY2025", -5_000, currency="NZD"),
            _row(1, "accounts.pdf", "cf", "net_change_in_cash", "FY2025", 35_000, currency="USD"),
            _row(1, "accounts.pdf", "pnl", "net_profit", "FY2025", 25_000, currency="USD"),
        ]
    )

    assert result["currency_review"]["ready"] is False
    assert result["status"] == "needs_review"
    assert result["balance_sheet"]["periods"][0]["checks"] == []
    cash_flow_period = result["cash_flow"]["periods"][0]
    assert cash_flow_period["checks"] == []
    assert cash_flow_period["operating_cash_conversion"] is None


def test_unidentified_currency_blocks_reports_and_names_source_file():
    result = reconcile_financial_rows([
        _row(7, "accounts-currency-unknown.pdf", "pnl", "revenue", "FY2025", 100_000, currency=None),
    ])

    assert result["currency_review"]["ready"] is False
    assert result["currency_review"]["issues"] == ["one consistent reporting currency"]
    assert result["currency_review"]["unidentified_sources"] == [
        {"document_id": 7, "filename": "accounts-currency-unknown.pdf"}
    ]
    assert "confirm NZD" in result["currency_review"]["message"]


def test_unidentified_statement_scale_hides_calculated_values_until_confirmed():
    result = reconcile_financial_rows([
        _row(
            9,
            "scale-not-stated.pdf",
            "pnl",
            "revenue",
            "FY2025",
            150_000,
            unit=None,
            unit_source="unidentified",
        ),
    ])

    assert result["unit_review"]["ready"] is False
    assert result["unit_review"]["unidentified_sources"] == [
        {"document_id": 9, "filename": "scale-not-stated.pdf"}
    ]
    assert result["rows"] == []
    assert result["status"] == "needs_review"


def test_conflicting_statement_scales_block_reconciliation():
    result = reconcile_financial_rows([
        _row(
            10,
            "mixed-scale.pdf",
            "pnl",
            "revenue",
            "FY2025",
            150,
            unit=None,
            unit_source="source_conflict",
        ),
    ])

    assert result["unit_review"]["ready"] is False
    assert result["unit_review"]["conflicting_sources"] == [
        {"document_id": 10, "filename": "mixed-scale.pdf"}
    ]
    assert result["rows"] == []


def test_currency_source_conflict_remains_visible_when_scale_conflict_hides_rows():
    result = reconcile_financial_rows([
        _row(
            11,
            "mixed-currency-and-scale.pdf",
            "pnl",
            "revenue",
            "FY2025",
            150,
            currency=None,
            currency_source="source_conflict",
            unit=None,
            unit_source="source_conflict",
        ),
    ])

    assert result["rows"] == []
    assert result["unit_review"]["ready"] is False
    assert result["currency_review"]["ready"] is False
    assert result["currency_review"]["issues"] == ["one consistent reporting currency"]
    assert "source headings identify different reporting currencies" in result["currency_review"]["message"]


def test_currency_conflict_blocks_even_when_nzd_is_also_recorded():
    from financial_reconciliation import assess_reporting_currency

    rows = [_row(12, "conflict.pdf", "pnl", "revenue", "FY2025", 100,
                 currency="NZD", currency_source="source_conflict")]
    review = assess_reporting_currency(rows)
    assert review["ready"] is False
    assert review["issues"] == ["one consistent reporting currency"]
    assert "source headings identify different reporting currencies" in review["message"]
    reconciled = reconcile_financial_rows(rows)
    assert reconciled["currency_review"]["ready"] is False
    assert reconciled["status"] == "needs_review"


def test_owner_confirmed_nzd_is_retained_as_visible_currency_provenance():
    result = reconcile_financial_rows([
        _row(
            8,
            "accounts-dollar-sign-only.pdf",
            "pnl",
            "revenue",
            "FY2025",
            100_000,
            currency="NZD",
            currency_source="user_confirmed",
        ),
    ])

    assert result["currency_review"]["ready"] is True
    assert result["currency_review"]["user_confirmed_sources"] == [
        {"document_id": 8, "filename": "accounts-dollar-sign-only.pdf"}
    ]
    assert result["rows"][0]["currency_source"] == "user_confirmed"


def test_reconciliation_deduplicates_equivalent_values_after_unit_normalisation():
    result = reconcile_financial_rows(
        [
            _row(1, "annual-accounts.pdf", "pnl", "revenue", "FY25", 1_250, unit="thousands"),
            _row(2, "management-accounts.pdf", "pnl", "revenue", "31 March 2025", 1_250_000),
        ]
    )

    assert result["status"] == "ready"
    assert result["conflicts"] == []
    assert result["rows"] == [
        {
            "document_id": 1,
            "source_filename": "annual-accounts.pdf",
            "statement": "pnl",
            "row_key": "revenue",
            "row_label": "Revenue",
            "raw_label": "Revenue",
            "period": "FY2025",
            "period_label": "FY2025",
            "value": 1_250_000.0,
            "currency": "NZD",
            "confidence": 0.9,
        }
    ]


def test_reconciliation_requires_source_selection_for_material_duplicate_year_difference():
    rows = [
        _row(1, "draft-accounts.pdf", "pnl", "revenue", "2025", 1_250_000, confidence=0.95, source_page=3),
        _row(2, "final-accounts.pdf", "pnl", "revenue", "FY2025", 1_100_000, confidence=0.85, source_page=7),
    ]

    unresolved = reconcile_financial_rows(rows)

    assert unresolved["status"] == "needs_review"
    assert unresolved["unresolved_conflict_ids"] == ["pnl:revenue:FY2025"]
    assert unresolved["conflicts"][0]["suggested_document_id"] == 1
    assert [source["filename"] for source in unresolved["conflicts"][0]["sources"]] == [
        "draft-accounts.pdf",
        "final-accounts.pdf",
    ]

    resolved = reconcile_financial_rows(rows, overrides={"pnl:revenue:FY2025": 2})

    assert resolved["status"] == "ready"
    assert resolved["unresolved_conflict_ids"] == []
    assert resolved["rows"][0]["source_filename"] == "final-accounts.pdf"
    assert resolved["rows"][0]["value"] == 1_100_000
    assert resolved["rows"][0]["source_page"] == 7


def test_reconciliation_withholds_material_duplicate_lines_from_the_same_file():
    rows = [
        _row(
            1,
            "annual-accounts.pdf",
            "pnl",
            "revenue",
            "FY2025",
            1_000_000,
            raw_label="Revenue",
            source_page=2,
            source_period="Year ended 31 March 2025",
            confidence=0.98,
        ),
        _row(
            1,
            "annual-accounts.pdf",
            "pnl",
            "revenue",
            "FY2025",
            850_000,
            raw_label="Total income",
            source_page=11,
            source_period="Year ended 31 March 2025",
            confidence=0.82,
        ),
    ]

    review = reconcile_financial_rows(rows)

    assert review["status"] == "needs_review"
    assert review["unresolved_conflict_ids"] == []
    assert review["rows"] == []
    assert review["unresolved_source_line_conflicts"] == [
        {
            "id": "source-lines:pnl:revenue:FY2025:1",
            "document_id": 1,
            "filename": "annual-accounts.pdf",
            "statement": "pnl",
            "row_key": "revenue",
            "row_label": "Revenue",
            "period": "FY2025",
            "source_lines": [
                {
                    "raw_label": "Revenue",
                    "value": 1_000_000.0,
                    "currency": "NZD",
                    "confidence": 0.98,
                    "source_page": 2,
                },
                {
                    "raw_label": "Total income",
                    "value": 850_000.0,
                    "currency": "NZD",
                    "confidence": 0.82,
                    "source_page": 11,
                },
            ],
        }
    ]
    assert any("Review the source lines before continuing" in warning for warning in review["warnings"])


def test_reconciliation_keeps_consistent_repeated_values_from_the_same_file():
    review = reconcile_financial_rows(
        [
            _row(1, "annual-accounts.pdf", "pnl", "revenue", "FY2025", 1_000_000, source_page=2),
            _row(1, "annual-accounts.pdf", "pnl", "revenue", "FY2025", 1_000_000, source_page=11),
        ]
    )

    assert review["status"] == "ready"
    assert review["unresolved_source_line_conflicts"] == []
    assert len(review["rows"]) == 1
    assert review["rows"][0]["value"] == 1_000_000


def test_reconciliation_surfaces_smaller_cost_differences_that_break_a_profit_bridge():
    rows = [
        _row(1, "2025-accounts.pdf", "pnl", "cogs", "FY2025", -4_732_818),
        _row(2, "2026-comparative.pdf", "pnl", "cogs", "FY2025", -4_720_680),
    ]

    review = reconcile_financial_rows(rows)

    assert review["status"] == "needs_review"
    assert review["unresolved_conflict_ids"] == ["pnl:cogs:FY2025"]
    assert review["conflicts"][0]["sources"][0]["value"] == -4_732_818
    assert review["conflicts"][0]["sources"][1]["value"] == -4_720_680
    resolved = reconcile_financial_rows(rows, overrides={"pnl:cogs:FY2025": 2})
    assert resolved["status"] == "ready"
    assert resolved["rows"][0]["value"] == -4_720_680


def test_reported_ebitda_can_be_reconciled_to_a_calculated_statement_bridge():
    rows = [
        _row(1, "management-accounts.pdf", "pnl", "ebitda", "FY2025", 1_253_447,
             source_period="Year ended 31 March 2025"),
        _row(2, "signed-accounts.pdf", "pnl", "pbt", "FY2025", 582_473,
             source_period="Year ended 31 March 2025"),
        _row(2, "signed-accounts.pdf", "pnl", "interest_expense", "FY2025", -231_557,
             source_period="Year ended 31 March 2025"),
        _row(2, "signed-accounts.pdf", "pnl", "depreciation", "FY2025", -486_520,
             source_period="Year ended 31 March 2025"),
        _row(2, "signed-accounts.pdf", "pnl", "interest_income", "FY2025", 16_704,
             source_period="Year ended 31 March 2025"),
    ]

    review = reconcile_financial_rows(rows)
    conflict = next(item for item in review["conflicts"] if item["id"] == "pnl:ebitda:FY2025")

    assert review["unresolved_conflict_ids"] == ["pnl:ebitda:FY2025"]
    assert conflict["row_label"] == "EBITDA (reported or calculated bridge)"
    assert conflict["suggested_document_id"] == 1
    calculated = next(source for source in conflict["sources"] if source["document_id"] == 0)
    assert calculated["value"] == pytest.approx(1_283_846)
    assert "Calculated EBITDA" in calculated["filename"]

    selected_bridge = reconcile_financial_rows(rows, overrides={"pnl:ebitda:FY2025": 0})
    assert selected_bridge["status"] == "ready"
    assert selected_bridge["unresolved_conflict_ids"] == []
    bridge_row = next(row for row in selected_bridge["rows"] if row["row_key"] == "ebitda")
    assert bridge_row["document_id"] == 0
    assert bridge_row["value"] == pytest.approx(1_283_846)
    assert bridge_row["period_label"] == "Year ended 31 March 2025"

    selected_reported = reconcile_financial_rows(rows, overrides={"pnl:ebitda:FY2025": 1})
    assert selected_reported["status"] == "ready"
    assert next(row for row in selected_reported["rows"] if row["row_key"] == "ebitda")["value"] == 1_253_447


def test_ebitda_review_does_not_offer_a_bridge_with_conflicting_annual_end_dates():
    rows = [
        _row(1, "management-accounts.pdf", "pnl", "ebitda", "FY2025", 90_000,
             source_period="Year ended 31 March 2025"),
        _row(2, "signed-accounts.pdf", "pnl", "pbt", "FY2025", 100_000,
             source_period="Year ended 31 March 2025"),
        _row(2, "signed-accounts.pdf", "pnl", "interest_expense", "FY2025", 10_000,
             source_period="Year ended 31 March 2025"),
        _row(2, "signed-accounts.pdf", "pnl", "depreciation", "FY2025", -20_000,
             source_period="Year ended 30 June 2025"),
    ]

    review = reconcile_financial_rows(rows)

    assert _calculated_ebitda_alternatives(review["rows"]) == []
    assert "pnl:ebitda:FY2025" not in review["unresolved_conflict_ids"]


def test_ebitda_bridge_does_not_create_conflict_within_tolerance_or_without_components():
    near_match = [
        _row(1, "management-accounts.pdf", "pnl", "ebitda", "FY2025", 1_283_846),
        _row(2, "signed-accounts.pdf", "pnl", "pbt", "FY2025", 582_473),
        _row(2, "signed-accounts.pdf", "pnl", "interest_expense", "FY2025", -231_557),
        _row(2, "signed-accounts.pdf", "pnl", "depreciation", "FY2025", -486_520),
        _row(2, "signed-accounts.pdf", "pnl", "interest_income", "FY2025", 16_704),
    ]
    assert reconcile_financial_rows(near_match)["conflicts"] == []

    incomplete = [row for row in near_match if row["row_key"] != "pbt"]
    assert reconcile_financial_rows(incomplete)["conflicts"] == []


def test_interest_source_selection_can_surface_a_new_ebitda_bridge_conflict():
    rows = [
        _row(1, "management-accounts.pdf", "pnl", "ebitda", "FY2025", 1_253_447),
        _row(1, "management-accounts.pdf", "pnl", "interest_expense", "FY2025", -206_015),
        _row(2, "signed-accounts.pdf", "pnl", "pbt", "FY2025", 582_473),
        _row(2, "signed-accounts.pdf", "pnl", "interest_expense", "FY2025", -231_557),
        _row(2, "signed-accounts.pdf", "pnl", "depreciation", "FY2025", -486_520),
        _row(2, "signed-accounts.pdf", "pnl", "interest_income", "FY2025", 16_704),
    ]

    initial = reconcile_financial_rows(rows)
    assert "pnl:interest_expense:FY2025" in initial["unresolved_conflict_ids"]
    assert "pnl:ebitda:FY2025" not in initial["unresolved_conflict_ids"]

    signed_interest = reconcile_financial_rows(
        rows,
        overrides={"pnl:interest_expense:FY2025": 2},
    )
    assert "pnl:ebitda:FY2025" in signed_interest["unresolved_conflict_ids"]
    bridge_conflict = next(item for item in signed_interest["conflicts"] if item["id"] == "pnl:ebitda:FY2025")
    calculated = next(source for source in bridge_conflict["sources"] if source["document_id"] == 0)
    assert calculated["value"] == pytest.approx(1_283_846)

    resolved = reconcile_financial_rows(
        rows,
        overrides={
            "pnl:interest_expense:FY2025": 2,
            "pnl:ebitda:FY2025": 0,
        },
    )
    assert resolved["unresolved_conflict_ids"] == []
    assert next(row for row in resolved["rows"] if row["row_key"] == "ebitda")["value"] == pytest.approx(1_283_846)


def test_balance_sheet_review_classifies_core_lines_and_checks_accounting_identity():
    result = reconcile_financial_rows(
        [
            _row(1, "accounts.pdf", "bs", "cash_and_bank", "2025", 95_000),
            _row(1, "accounts.pdf", "bs", "trade_debtors", "2025", 210_000),
            _row(1, "accounts.pdf", "bs", "inventory", "2025", 65_000),
            _row(1, "accounts.pdf", "bs", "fixed_assets_net", "2025", 185_000),
            _row(1, "accounts.pdf", "bs", "trade_creditors", "2025", 155_000),
            _row(1, "accounts.pdf", "bs", "short_term_debt", "2025", 60_000),
            _row(1, "accounts.pdf", "bs", "long_term_debt", "2025", 100_000),
            _row(1, "accounts.pdf", "bs", "total_assets", "2025", 850_000),
            _row(1, "accounts.pdf", "bs", "total_liabilities", "2025", 420_000),
            _row(1, "accounts.pdf", "bs", "shareholders_equity", "2025", 430_000),
        ]
    )

    review = result["balance_sheet"]
    assert review["ready"] is True
    assert review["issues"] == []
    classification_labels = {item["label"] for item in review["periods"][0]["classifications"]}
    assert {
        "Cash and bank",
        "Accounts receivable",
        "Stock / inventory",
        "Fixed assets",
        "Accounts payable",
        "Current debt / borrowings",
        "Non-current debt / borrowings",
    } <= classification_labels
    assert review["periods"][0]["checks"] == [
        {
            "name": "Assets = liabilities + equity",
            "status": "balanced",
            "difference": 0.0,
            "tolerance": 4250.0,
        }
    ]


def test_balance_sheet_review_reconciles_intangible_and_biological_asset_components():
    rows = [
        _row(1, "accounts.pdf", "bs", "fixed_assets_net", "FY2026", 29_063_000),
        _row(1, "accounts.pdf", "bs", "right_of_use_assets", "FY2026", 8_799_000),
        _row(1, "accounts.pdf", "bs", "intangible_assets", "FY2026", 225_000),
        _row(1, "accounts.pdf", "bs", "biological_assets", "FY2026", 1_668_000),
        _row(1, "accounts.pdf", "bs", "other_noncurrent_assets", "FY2026", 561_000),
        _row(1, "accounts.pdf", "bs", "total_noncurrent_assets", "FY2026", 40_316_000),
    ]

    review = reconcile_financial_rows(rows)["balance_sheet"]
    check = next(
        check for check in review["periods"][0]["checks"]
        if check["name"] == "Non-current asset components"
    )
    assert check == {
        "name": "Non-current asset components",
        "status": "reconciled",
        "difference": 0.0,
    }


@pytest.mark.parametrize(("component", "total", "label"), [
    ("fixed_assets_net", "total_noncurrent_assets", "non-current assets"),
    ("cash_and_bank", "total_current_assets", "current assets"),
    ("trade_creditors", "total_current_liab", "current liabilities"),
])
def test_balance_sheet_review_discloses_component_difference_within_tolerance(component, total, label):
    rows = [
        _row(1, "accounts.pdf", "bs", component, "FY2026", 99_500),
        _row(1, "accounts.pdf", "bs", total, "FY2026", 100_000),
    ]
    review = reconcile_financial_rows(rows)["balance_sheet"]
    assert any(label in warning and "$500" in warning and "within the 1% review tolerance" in warning
               for warning in review["warnings"])


def test_balance_sheet_review_flags_missing_noncurrent_asset_components():
    rows = [
        _row(1, "accounts.pdf", "bs", "fixed_assets_net", "FY2026", 29_063_000),
        _row(1, "accounts.pdf", "bs", "right_of_use_assets", "FY2026", 8_799_000),
        _row(1, "accounts.pdf", "bs", "other_noncurrent_assets", "FY2026", 561_000),
        _row(1, "accounts.pdf", "bs", "total_noncurrent_assets", "FY2026", 40_316_000),
    ]

    review = reconcile_financial_rows(rows)["balance_sheet"]
    check = next(
        check for check in review["periods"][0]["checks"]
        if check["name"] == "Non-current asset components"
    )
    assert check == {
        "name": "Non-current asset components",
        "status": "review",
        "difference": 1_893_000.0,
    }
    assert any(
        "non-current assets less extracted components differ by $1,893,000" in warning
        for warning in review["warnings"]
    )


def test_balance_sheet_review_labels_and_warns_on_nonzero_difference_inside_tolerance():
    result = reconcile_financial_rows(
        [
            _row(1, "accounts.pdf", "bs", "cash_and_bank", "2025", 95_000),
            _row(1, "accounts.pdf", "bs", "trade_debtors", "2025", 210_000),
            _row(1, "accounts.pdf", "bs", "inventory", "2025", 65_000),
            _row(1, "accounts.pdf", "bs", "fixed_assets_net", "2025", 185_000),
            _row(1, "accounts.pdf", "bs", "trade_creditors", "2025", 155_000),
            _row(1, "accounts.pdf", "bs", "short_term_debt", "2025", 60_000),
            _row(1, "accounts.pdf", "bs", "long_term_debt", "2025", 100_000),
            _row(1, "accounts.pdf", "bs", "total_assets", "2025", 850_000),
            _row(1, "accounts.pdf", "bs", "total_liabilities", "2025", 420_000),
            _row(1, "accounts.pdf", "bs", "shareholders_equity", "2025", 426_000),
        ]
    )

    review = result["balance_sheet"]
    identity = next(
        check for check in review["periods"][0]["checks"]
        if check["name"] == "Assets = liabilities + equity"
    )
    assert identity == {
        "name": "Assets = liabilities + equity",
        "status": "within_review_tolerance",
        "difference": 4_000.0,
        "tolerance": 4_250.0,
    }
    assert review["ready"] is False
    assert review["issues"] == []
    assert any("identity is not exact" in warning for warning in review["warnings"])
    assert any("$4,000" in warning and "$4,250" in warning for warning in review["warnings"])


def test_balance_sheet_review_keeps_combined_receivables_and_payables_separate():
    result = reconcile_financial_rows(
        [
            _row(1, "accounts.pdf", "bs", "cash_and_bank", "2025", 20_000),
            _row(1, "accounts.pdf", "bs", "trade_and_other_receivables", "2025", 150_000),
            _row(1, "accounts.pdf", "bs", "inventory", "2025", 50_000),
            _row(1, "accounts.pdf", "bs", "other_current_assets", "2025", 80_000),
            _row(1, "accounts.pdf", "bs", "total_current_assets", "2025", 300_000),
            _row(1, "accounts.pdf", "bs", "trade_and_other_payables", "2025", 40_000),
            _row(1, "accounts.pdf", "bs", "short_term_debt", "2025", 20_000),
            _row(1, "accounts.pdf", "bs", "other_current_liab", "2025", 40_000),
            _row(1, "accounts.pdf", "bs", "total_current_liab", "2025", 100_000),
        ]
    )

    review = result["balance_sheet"]["periods"][0]
    labels = {item["label"] for item in review["classifications"]}
    assert "Trade and other receivables (combined)" in labels
    assert "Trade and other payables (combined)" in labels
    assert "Accounts receivable" not in labels
    assert "Accounts payable" not in labels
    checks = {item["name"]: item["status"] for item in review["checks"]}
    assert checks["Current-asset components"] == "reconciled"
    assert checks["Current-liability components"] == "reconciled"
    assert any("trade receivables breakdown" in warning for warning in result["balance_sheet"]["warnings"])
    assert any("combined captions" in warning for warning in result["balance_sheet"]["warnings"])


def test_balance_sheet_review_flags_an_unbalanced_statement():
    result = reconcile_financial_rows(
        [
            _row(1, "accounts.pdf", "bs", "total_assets", "2025", 850_000),
            _row(1, "accounts.pdf", "bs", "total_liabilities", "2025", 420_000),
            _row(1, "accounts.pdf", "bs", "shareholders_equity", "2025", 390_000),
        ]
    )

    assert result["balance_sheet"]["ready"] is False
    assert result["balance_sheet"]["issues"] == [
        "FY2025: total assets do not reconcile to total liabilities plus equity."
    ]


def test_balance_sheet_identity_accepts_negative_credit_balance_liabilities():
    values = {
        "cash_and_bank": 10,
        "trade_debtors": 20,
        "inventory": 20,
        "fixed_assets_net": 70,
        "trade_creditors": -20,
        "short_term_debt": -30,
        "long_term_debt": -10,
        "total_current_assets": 50,
        "total_current_liab": -50,
        "total_assets": 120,
        "total_liabilities": -60,
        "shareholders_equity": 60,
    }
    result = reconcile_financial_rows([
        _row(1, "signed-accounts.pdf", "bs", key, "FY2025", value)
        for key, value in values.items()
    ])

    review = result["balance_sheet"]
    identity = next(
        check for check in review["periods"][0]["checks"]
        if check["name"] == "Assets = liabilities + equity"
    )
    assert identity["status"] == "balanced"
    assert identity["difference"] == 0
    assert identity["liability_presentation"] == "negative_credit_balances"
    assert review["ready"] is True


def test_balance_sheet_identity_still_flags_wrong_negative_liability_magnitude():
    result = reconcile_financial_rows([
        _row(1, "signed-accounts.pdf", "bs", "total_assets", "FY2025", 120),
        _row(1, "signed-accounts.pdf", "bs", "total_liabilities", "FY2025", -60),
        _row(1, "signed-accounts.pdf", "bs", "shareholders_equity", "FY2025", 55),
    ])

    identity = next(
        check for check in result["balance_sheet"]["periods"][0]["checks"]
        if check["name"] == "Assets = liabilities + equity"
    )
    assert identity["status"] == "unbalanced"
    assert identity["difference"] == 5


def test_balance_sheet_identity_is_not_checked_across_different_statement_dates():
    result = reconcile_financial_rows(
        [
            _row(1, "accounts.pdf", "bs", "total_assets", "As at 31 December 2025", 850_000),
            _row(1, "accounts.pdf", "bs", "total_liabilities", "As at 31 March 2025", 420_000),
            _row(1, "accounts.pdf", "bs", "shareholders_equity", "As at 31 March 2025", 390_000),
        ]
    )

    review = result["balance_sheet"]
    assert review["ready"] is False
    assert review["periods"][0]["checks"] == []
    assert any("assets, liabilities and equity were not reconciled" in warning for warning in review["warnings"])


def test_balance_sheet_review_is_not_ready_when_core_lines_are_missing():
    result = reconcile_financial_rows(
        [_row(1, "accounts.pdf", "bs", "cash_and_bank", "2025", 95_000)]
    )

    review = result["balance_sheet"]
    assert review["ready"] is False
    assert review["issues"] == []
    assert review["warnings"] == [
        "FY2025: no extracted line found for accounts receivable, stock / inventory, fixed assets, accounts payable, current debt / borrowings, non-current debt / borrowings."
    ]


def test_balance_sheet_review_surfaces_current_asset_and_liability_variances():
    result = reconcile_financial_rows(
        [
            _row(1, "accounts.pdf", "bs", "cash_and_bank", "2025", 100_000),
            _row(1, "accounts.pdf", "bs", "trade_debtors", "2025", 200_000),
            _row(1, "accounts.pdf", "bs", "inventory", "2025", 50_000),
            _row(1, "accounts.pdf", "bs", "total_current_assets", "2025", 400_000),
            _row(1, "accounts.pdf", "bs", "fixed_assets_net", "2025", 100_000),
            _row(1, "accounts.pdf", "bs", "trade_creditors", "2025", 40_000),
            _row(1, "accounts.pdf", "bs", "short_term_debt", "2025", 50_000),
            _row(1, "accounts.pdf", "bs", "total_current_liab", "2025", 150_000),
            _row(1, "accounts.pdf", "bs", "long_term_debt", "2025", 30_000),
        ]
    )

    review = result["balance_sheet"]
    assert review["ready"] is False
    assert review["warnings"] == [
        "FY2025: reported current assets less extracted components differ by $50,000; review missing or unclassified lines.",
        "FY2025: reported current liabilities less extracted components differ by $60,000; review missing or unclassified lines.",
    ]
    assert [check["status"] for check in review["periods"][0]["checks"]] == ["review", "review"]


def test_balance_sheet_component_checks_run_for_zero_balances():
    result = reconcile_financial_rows(
        [
            _row(1, "accounts.pdf", "bs", "cash_and_bank", "2025", 0),
            _row(1, "accounts.pdf", "bs", "trade_debtors", "2025", 0),
            _row(1, "accounts.pdf", "bs", "inventory", "2025", 0),
            _row(1, "accounts.pdf", "bs", "total_current_assets", "2025", 0),
            _row(1, "accounts.pdf", "bs", "fixed_assets_net", "2025", 0),
            _row(1, "accounts.pdf", "bs", "trade_creditors", "2025", 0),
            _row(1, "accounts.pdf", "bs", "short_term_debt", "2025", 0),
            _row(1, "accounts.pdf", "bs", "total_current_liab", "2025", 0),
            _row(1, "accounts.pdf", "bs", "long_term_debt", "2025", 0),
        ]
    )

    review = result["balance_sheet"]
    assert review["ready"] is True
    assert review["periods"][0]["checks"] == [
        {"name": "Current-asset components", "status": "reconciled", "difference": 0.0},
        {"name": "Current-liability components", "status": "reconciled", "difference": 0.0},
    ]


def test_cash_flow_review_reconciles_activity_categories_and_balance_sheet_cash():
    result = reconcile_financial_rows(
        [
            _row(1, "accounts.pdf", "bs", "cash_and_bank", "2024", 80_000),
            _row(1, "accounts.pdf", "bs", "cash_and_bank", "2025", 125_000),
            _row(1, "accounts.pdf", "pnl", "net_profit", "2025", 75_000),
            _row(1, "accounts.pdf", "cf", "operating_cashflow", "2025", 100_000),
            _row(1, "accounts.pdf", "cf", "investing_cashflow", "2025", -35_000),
            _row(1, "accounts.pdf", "cf", "financing_cashflow", "2025", -20_000),
            _row(1, "accounts.pdf", "cf", "net_change_in_cash", "2025", 45_000),
        ]
    )

    review = result["cash_flow"]
    assert review["ready"] is True
    assert review["issues"] == []
    assert review["periods"][0]["operating_cash_conversion"] == pytest.approx(1.3333)
    assert review["periods"][0]["checks"] == [
        {
            "name": "Operating + investing + financing = net cash movement",
            "status": "reconciled",
            "difference": 0.0,
        },
        {
            "name": "Net cash movement = change in balance-sheet cash",
            "status": "reconciled",
            "difference": 0.0,
        }
    ]


def test_cash_flow_activity_totals_do_not_mix_uploaded_statements():
    result = reconcile_financial_rows([
        _row(1, "annual.pdf", "cf", "operating_cashflow", "2025", 100_000),
        _row(2, "management.pdf", "cf", "investing_cashflow", "2025", -35_000),
        _row(1, "annual.pdf", "cf", "financing_cashflow", "2025", -20_000),
        _row(1, "annual.pdf", "cf", "net_change_in_cash", "2025", 45_000),
        _row(1, "annual.pdf", "cf", "effect_of_exchange_rate_changes", "2025", 0),
    ])
    review = result["cash_flow"]
    assert review["ready"] is False
    assert review["periods"][0]["checks"] == []
    assert review["periods"][0]["reported_cash_movement_includes_exchange_effect"] is None
    assert any("different source files" in warning for warning in review["warnings"])


def test_gross_profit_check_does_not_mix_uploaded_statements():
    result = reconcile_financial_rows([
        _row(1, "annual.pdf", "pnl", "revenue", "2025", 100_000),
        _row(2, "management.pdf", "pnl", "cogs", "2025", 60_000),
        _row(1, "annual.pdf", "pnl", "gross_profit", "2025", 40_000),
    ])
    review = result["income_statement"]
    assert not any(
        check["name"] == "Revenue less cost of sales = gross profit"
        for period in review["periods"] for check in period["checks"]
    )
    assert any("different source files" in warning for warning in review["warnings"])


def test_separate_fx_schedule_is_explicitly_flagged():
    result = reconcile_financial_rows([
        _row(1, "annual.pdf", "bs", "cash_and_bank", "2024", 100_000),
        _row(1, "annual.pdf", "bs", "cash_and_bank", "2025", 146_000),
        _row(1, "annual.pdf", "cf", "operating_cashflow", "2025", 100_000),
        _row(1, "annual.pdf", "cf", "investing_cashflow", "2025", -35_000),
        _row(1, "annual.pdf", "cf", "financing_cashflow", "2025", -20_000),
        _row(1, "annual.pdf", "cf", "net_change_in_cash", "2025", 46_000),
        _row(2, "fx-note.pdf", "cf", "effect_of_exchange_rate_changes", "2025", 1_000),
    ])
    review = result["cash_flow"]
    assert review["periods"][0]["checks"] == []
    assert review["periods"][0]["reported_cash_movement_includes_exchange_effect"] is None
    assert review["periods"][0]["separate_exchange_source"] is True
    assert review["ready"] is False
    assert any("separate source file" in warning for warning in review["warnings"])
    assert any("exchange-rate effect's inclusion" in warning for warning in review["warnings"])
    from report_prompts import compute_bank_credit_figures
    figures = compute_bank_credit_figures(
        [{"canonical_key": key, "statement": "cf", "values": {"FY2025": amount}}
         for key, amount in (("operating_cashflow", 100_000), ("investing_cashflow", -35_000),
                             ("financing_cashflow", -20_000), ("net_change_in_cash", 46_000),
                             ("effect_of_exchange_rate_changes", 1_000))],
        {}, cash_flow_review=review,
    )
    assert "Not comparable: exchange-rate effect comes from a separate source file" in (
        figures["historical_cash_flow_table"]["rows"][0][-1]
    )


def test_supporting_depreciation_reconciliation_is_not_counted_as_cash_flow_activity():
    result = reconcile_financial_rows(
        [
            _row(1, "accounts.pdf", "cf", "operating_cashflow", "2025", 100_000),
            _row(1, "accounts.pdf", "cf", "investing_cashflow", "2025", -35_000),
            _row(1, "accounts.pdf", "cf", "financing_cashflow", "2025", -20_000),
            _row(1, "accounts.pdf", "cf", "net_change_in_cash", "2025", 45_000),
            _row(1, "accounts.pdf", "cf", "depreciation_addback", "2025", 12_000),
        ]
    )

    review = result["cash_flow"]
    assert review["ready"] is True
    assert review["issues"] == []
    assert review["periods"][0]["checks"] == [{
        "name": "Operating + investing + financing = net cash movement",
        "status": "reconciled",
        "difference": 0.0,
    }]
    assert "depreciation_addback" not in {
        item["key"] for item in review["periods"][0]["classifications"]
    }


@pytest.mark.parametrize("conflicting_period", ["2024", "2025"])
def test_cash_flow_review_withholds_balance_sheet_cash_check_for_conflicting_aliases(
    conflicting_period,
):
    rows = [
        _row(1, "accounts.pdf", "bs", "cash_and_bank", "2024", 80_000),
        _row(1, "accounts.pdf", "bs", "cash_and_bank", "2025", 125_000),
        _row(1, "accounts.pdf", "bs", "cash", "2024", 80_000),
        _row(1, "accounts.pdf", "bs", "cash", "2025", 125_000),
        _row(1, "accounts.pdf", "pnl", "net_profit", "2025", 75_000),
        _row(1, "accounts.pdf", "cf", "operating_cashflow", "2025", 100_000),
        _row(1, "accounts.pdf", "cf", "investing_cashflow", "2025", -35_000),
        _row(1, "accounts.pdf", "cf", "financing_cashflow", "2025", -20_000),
        _row(1, "accounts.pdf", "cf", "net_change_in_cash", "2025", 45_000),
    ]
    conflicting_cash = _row(
        1,
        "accounts.pdf",
        "bs",
        "cash_and_equivalents",
        conflicting_period,
        90_000 if conflicting_period == "2024" else 150_000,
    )
    rows.append(conflicting_cash)

    review = reconcile_financial_rows(rows)["cash_flow"]

    assert review["ready"] is False
    checks = review["periods"][0]["checks"]
    assert checks[0]["status"] == "reconciled"
    assert checks[0]["name"] == "Operating + investing + financing = net cash movement"
    assert not any(check["name"] == "Net cash movement = change in balance-sheet cash" for check in checks)
    assert any("cash aliases conflict on values" in warning for warning in review["warnings"])


def test_cash_conversion_accepts_bare_year_comparative_against_matching_annual_period():
    result = reconcile_financial_rows(
        [
            _row(
                1, "accounts-2026.pdf", "pnl", "net_profit", "FY2025", 75_000,
                period_label="2025",
            ),
            _row(
                1, "accounts-2026.pdf", "cf", "operating_cashflow", "FY2025", 100_000,
                period_label="Year ended 31 March 2025",
            ),
            _row(
                1, "accounts-2026.pdf", "cf", "investing_cashflow", "FY2025", -35_000,
                period_label="Year ended 31 March 2025",
            ),
            _row(
                1, "accounts-2026.pdf", "cf", "financing_cashflow", "FY2025", -20_000,
                period_label="Year ended 31 March 2025",
            ),
            _row(
                1, "accounts-2026.pdf", "cf", "net_change_in_cash", "FY2025", 45_000,
                period_label="Year ended 31 March 2025",
            ),
        ]
    )

    period = result["cash_flow"]["periods"][0]
    assert period["operating_cash_conversion"] == pytest.approx(1.3333)
    assert period["operating_cash_conversion_status"] == "available"


@pytest.mark.parametrize(("cash_id", "cash_name"), [(2, "cashflow.pdf"), (2, "accounts.pdf"), (1, "revised.pdf")])
def test_cash_conversion_withheld_for_different_source_files(cash_id, cash_name):
    result = reconcile_financial_rows([
        _row(1, "accounts.pdf", "pnl", "net_profit", "FY2025", 75_000),
        _row(cash_id, cash_name, "cf", "operating_cashflow", "FY2025", 100_000),
    ])
    cash_flow = result["cash_flow"]
    period = cash_flow["periods"][0]
    assert period["operating_cash_conversion"] is None
    assert period["operating_cash_conversion_status"] == "source_mismatch"
    assert any("Confirm the reporting entity and scope" in warning for warning in cash_flow["warnings"])


def test_cash_conversion_is_withheld_when_net_profit_aliases_conflict():
    result = reconcile_financial_rows(
        [
            _row(1, "accounts.pdf", "pnl", "net_profit", "FY2025", 75_000),
            _row(1, "accounts.pdf", "pnl", "net_profit_after_tax", "FY2025", 25_000),
            _row(1, "accounts.pdf", "cf", "operating_cashflow", "FY2025", 100_000),
            _row(1, "accounts.pdf", "cf", "investing_cashflow", "FY2025", -35_000),
            _row(1, "accounts.pdf", "cf", "financing_cashflow", "FY2025", -20_000),
            _row(1, "accounts.pdf", "cf", "net_change_in_cash", "FY2025", 45_000),
        ]
    )

    cash_flow = result["cash_flow"]
    period = cash_flow["periods"][0]
    assert cash_flow["ready"] is False
    assert period["operating_cash_conversion"] is None
    assert period["operating_cash_conversion_status"] == "source_conflict"
    assert any(
        "net-profit aliases conflict on values" in warning
        for warning in cash_flow["warnings"]
    )


def test_cash_conversion_is_not_meaningful_when_net_profit_is_negative():
    result = reconcile_financial_rows(
        [
            _row(1, "accounts.pdf", "pnl", "net_profit", "FY2025", -104_759_000),
            _row(1, "accounts.pdf", "cf", "operating_cashflow", "FY2025", 34_136_000),
            _row(1, "accounts.pdf", "cf", "investing_cashflow", "FY2025", -1_664_000),
            _row(1, "accounts.pdf", "cf", "financing_cashflow", "FY2025", -31_646_000),
            _row(1, "accounts.pdf", "cf", "net_change_in_cash", "FY2025", 826_000),
        ]
    )

    period = result["cash_flow"]["periods"][0]
    assert period["operating_cash_conversion"] is None
    assert period["operating_cash_conversion_status"] == "not_meaningful"


def test_cash_flow_review_includes_separately_reported_exchange_effect():
    result = reconcile_financial_rows(
        [
            _row(1, "accounts.pdf", "cf", "operating_cashflow", "FY2025", 100_000),
            _row(1, "accounts.pdf", "cf", "investing_cashflow", "FY2025", -35_000),
            _row(1, "accounts.pdf", "cf", "financing_cashflow", "FY2025", -20_000),
            _row(1, "accounts.pdf", "cf", "effect_of_exchange_rate_changes", "FY2025", 1_250),
            _row(1, "accounts.pdf", "cf", "net_change_in_cash", "FY2025", 46_250),
        ]
    )

    review = result["cash_flow"]
    assert review["issues"] == []
    assert review["periods"][0]["checks"][0] == {
        "name": "Operating + investing + financing + exchange-rate effect = net cash movement",
        "status": "reconciled",
        "difference": 0.0,
    }
    assert any(
        item["key"] == "effect_of_exchange_rate_changes"
        for item in review["periods"][0]["classifications"]
    )


def test_cash_flow_review_accepts_net_increase_reported_before_fx():
    result = reconcile_financial_rows(
        [
            _row(1, "accounts.pdf", "bs", "cash_and_bank", "FY2024", 8_156_000),
            _row(1, "accounts.pdf", "bs", "cash_and_bank", "FY2025", 9_001_000),
            _row(1, "accounts.pdf", "cf", "operating_cashflow", "FY2025", 34_136_000),
            _row(1, "accounts.pdf", "cf", "investing_cashflow", "FY2025", -1_664_000),
            _row(1, "accounts.pdf", "cf", "financing_cashflow", "FY2025", -31_646_000),
            _row(1, "accounts.pdf", "cf", "net_change_in_cash", "FY2025", 826_000),
            _row(1, "accounts.pdf", "cf", "effect_of_exchange_rate_changes", "FY2025", 19_000),
        ]
    )

    review = result["cash_flow"]
    assert review["ready"] is True
    assert review["issues"] == []
    assert review["periods"][0]["checks"] == [
        {
            "name": "Operating + investing + financing = net increase before exchange-rate effect",
            "status": "reconciled",
            "difference": 0.0,
        },
        {
            "name": "Net increase + exchange-rate effect = change in balance-sheet cash",
            "status": "reconciled",
            "difference": 0.0,
        },
    ]


@pytest.mark.parametrize("activity", ["missing", "unreconciled", "ambiguous"])
def test_cash_bridge_withholds_unestablished_exchange_basis(activity):
    rows = [
        _row(1, "accounts.pdf", "bs", "cash_and_bank", "FY2024", 100_000),
        _row(1, "accounts.pdf", "bs", "cash_and_bank", "FY2025", 150_000),
        _row(1, "accounts.pdf", "cf", "operating_cashflow", "FY2025", 50_000),
        _row(1, "accounts.pdf", "cf", "effect_of_exchange_rate_changes", "FY2025", 2_000),
        _row(1, "accounts.pdf", "cf", "net_change_in_cash", "FY2025", 50_000),
    ]
    if activity != "missing":
        rows.extend([
            _row(1, "accounts.pdf", "cf", "investing_cashflow", "FY2025", 0),
            _row(1, "accounts.pdf", "cf", "financing_cashflow", "FY2025",
                 -10_000 if activity == "unreconciled" else -1_000),
        ])
    review = reconcile_financial_rows(rows)["cash_flow"]
    period = review["periods"][0]
    assert period["reported_cash_movement_includes_exchange_effect"] is None
    assert not any("balance-sheet cash" in check["name"] for check in period["checks"])
    assert any("exchange-rate effect's inclusion" in warning for warning in review["warnings"])
    if activity == "ambiguous":
        import main
        assert "does not establish whether" in main._statement_arithmetic_reconciliation_error({"cash_flow": review})


@pytest.mark.parametrize(
    ("exchange_period", "exchange_currency", "expected_warning"),
    [
        ("Quarter ended 31 March 2025", "NZD", "reporting periods"),
        ("Year ended 31 March 2025", "USD", "currencies"),
    ],
)
def test_cash_flow_review_does_not_mix_exchange_effect_period_or_currency(
    exchange_period, exchange_currency, expected_warning
):
    result = reconcile_financial_rows(
        [
            _row(1, "accounts.pdf", "cf", "operating_cashflow", "FY2025", 100_000,
                 source_period="Year ended 31 March 2025"),
            _row(1, "accounts.pdf", "cf", "investing_cashflow", "FY2025", -35_000,
                 source_period="Year ended 31 March 2025"),
            _row(1, "accounts.pdf", "cf", "financing_cashflow", "FY2025", -20_000,
                 source_period="Year ended 31 March 2025"),
            _row(1, "accounts.pdf", "cf", "effect_of_exchange_rate_changes", "FY2025", 1_250,
                 source_period=exchange_period, currency=exchange_currency),
            _row(1, "accounts.pdf", "cf", "net_change_in_cash", "FY2025", 46_250,
                 source_period="Year ended 31 March 2025"),
        ]
    )

    review = result["cash_flow"]
    assert review["periods"][0]["checks"] == []
    assert expected_warning in review["warnings"][0]


def test_cash_flow_review_does_not_compare_with_non_adjacent_balance_sheet_cash():
    result = reconcile_financial_rows(
        [
            _row(1, "accounts.pdf", "bs", "cash_and_bank", "2023", 80_000),
            _row(1, "accounts.pdf", "bs", "cash_and_bank", "2025", 125_000),
            _row(1, "accounts.pdf", "cf", "operating_cashflow", "2025", 100_000),
            _row(1, "accounts.pdf", "cf", "investing_cashflow", "2025", -35_000),
            _row(1, "accounts.pdf", "cf", "financing_cashflow", "2025", -20_000),
            _row(1, "accounts.pdf", "cf", "net_change_in_cash", "2025", 45_000),
        ]
    )

    review = result["cash_flow"]
    assert review["periods"][0]["checks"] == [
        {
            "name": "Operating + investing + financing = net cash movement",
            "status": "reconciled",
            "difference": 0.0,
        }
    ]
    assert review["warnings"] == [
        "FY2025: net cash movement was not compared with balance-sheet cash because the adjacent prior-period cash balance (FY2024) is unavailable."
    ]


def test_cash_flow_review_does_not_treat_an_explicit_quarter_as_an_annual_period():
    quarter = "Quarter ended 31 March 2025"
    result = reconcile_financial_rows(
        [
            _row(1, "accounts.pdf", "bs", "cash_and_bank", "Year ended 31 March 2024", 80_000),
            _row(1, "accounts.pdf", "bs", "cash_and_bank", quarter, 125_000),
            _row(1, "accounts.pdf", "cf", "operating_cashflow", quarter, 100_000),
            _row(1, "accounts.pdf", "cf", "investing_cashflow", quarter, -35_000),
            _row(1, "accounts.pdf", "cf", "financing_cashflow", quarter, -20_000),
            _row(1, "accounts.pdf", "cf", "net_change_in_cash", quarter, 45_000),
        ]
    )

    review = result["cash_flow"]
    assert review["periods"][0]["period"] == "FY2025"
    assert [check["name"] for check in review["periods"][0]["checks"]] == [
        "Operating + investing + financing = net cash movement"
    ]
    assert review["warnings"] == [
        "FY2025: source cash-flow period 'Quarter ended 31 March 2025' was not compared with annual balance-sheet cash because it is not explicitly annual."
    ]


def test_cash_flow_review_does_not_compare_quarterly_cash_to_annual_net_profit():
    quarter = "Quarter ended 31 March 2025"
    result = reconcile_financial_rows(
        [
            _row(1, "accounts.pdf", "pnl", "net_profit", "Year ended 31 March 2025", 75_000),
            _row(1, "accounts.pdf", "cf", "operating_cashflow", quarter, 100_000),
            _row(1, "accounts.pdf", "cf", "investing_cashflow", quarter, -35_000),
            _row(1, "accounts.pdf", "cf", "financing_cashflow", quarter, -20_000),
            _row(1, "accounts.pdf", "cf", "net_change_in_cash", quarter, 45_000),
        ]
    )

    review = result["cash_flow"]
    assert review["periods"][0]["operating_cash_conversion"] is None
    assert review["periods"][0]["operating_cash_conversion_status"] == "period_mismatch"
    assert review["periods"][0]["checks"][0]["status"] == "reconciled"
    assert any(
        "operating cash conversion was not calculated because the cash-flow and net-profit periods differ" in warning
        for warning in review["warnings"]
    )


def test_cash_flow_review_does_not_compare_cash_movement_to_a_different_balance_sheet_date():
    result = reconcile_financial_rows(
        [
            _row(1, "accounts.pdf", "bs", "cash_and_bank", "As at 31 December 2024", 80_000),
            _row(1, "accounts.pdf", "bs", "cash_and_bank", "As at 31 December 2025", 125_000),
            _row(1, "accounts.pdf", "cf", "operating_cashflow", "Year ended 31 March 2025", 100_000),
            _row(1, "accounts.pdf", "cf", "investing_cashflow", "Year ended 31 March 2025", -35_000),
            _row(1, "accounts.pdf", "cf", "financing_cashflow", "Year ended 31 March 2025", -20_000),
            _row(1, "accounts.pdf", "cf", "net_change_in_cash", "Year ended 31 March 2025", 45_000),
        ]
    )

    review = result["cash_flow"]
    assert [check["name"] for check in review["periods"][0]["checks"]] == [
        "Operating + investing + financing = net cash movement"
    ]
    assert any("the reporting dates differ" in warning for warning in review["warnings"])


def test_cash_flow_activity_lines_with_different_periods_are_not_added_together():
    result = reconcile_financial_rows(
        [
            _row(1, "accounts.pdf", "cf", "operating_cashflow", "Year ended 31 March 2025", 100_000),
            _row(1, "accounts.pdf", "cf", "investing_cashflow", "Quarter ended 31 March 2025", -35_000),
            _row(1, "accounts.pdf", "cf", "financing_cashflow", "Year ended 31 March 2025", -20_000),
            _row(1, "accounts.pdf", "cf", "net_change_in_cash", "Year ended 31 March 2025", 45_000),
        ]
    )

    review = result["cash_flow"]
    assert review["periods"][0]["checks"] == []
    assert any("cash-flow lines use different reporting periods" in warning for warning in review["warnings"])


def test_annual_report_models_exclude_explicit_interim_pnl_but_keep_source_rows_available():
    rows = [
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "period_label": "FY2025", "value": 1_000_000},
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "period_label": "Quarter ended 31 March 2025", "value": 250_000},
        {"statement": "cf", "row_key": "operating_cashflow", "period": "FY2025", "period_label": "Quarter ended 31 March 2025", "value": 75_000},
    ]

    model_rows = exclude_explicit_interim_pnl_rows(rows)

    assert model_rows == [rows[0], rows[2]]
    assert len(rows) == 3


def test_annual_report_models_exclude_date_only_pnl_until_exact_period_confirmation():
    annual = {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "period_label": "31 March 2025", "value": 1_000_000}
    other_period = {"statement": "pnl", "row_key": "revenue", "period": "FY2024", "period_label": "31 March 2024", "value": 900_000}
    balance_sheet = {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "period_label": "31 March 2025", "value": 80_000}
    rows = [annual, other_period, balance_sheet]

    assert exclude_unconfirmed_ambiguous_pnl_rows(rows) == [balance_sheet]
    assert exclude_unconfirmed_ambiguous_pnl_rows(
        rows,
        [{"period": "FY2024", "label": "31 March 2024"}],
    ) == [other_period, balance_sheet]
    assert exclude_unconfirmed_ambiguous_pnl_rows(
        rows,
        [{"period": "FY2025", "label": "31 March 2025"}],
    ) == [annual, balance_sheet]


@pytest.mark.parametrize(
    "period_label",
    ["3 months ended 31 March 2025", "Six months ended 31 March 2025", "Year-to-date to 31 March 2025"],
)
def test_interim_period_detection_covers_common_management_account_labels(period_label):
    from financial_reconciliation import is_explicit_interim_period

    assert is_explicit_interim_period({"period_label": period_label}) is True


def test_cash_flow_review_is_not_ready_when_statement_categories_are_missing():
    result = reconcile_financial_rows(
        [
            _row(1, "accounts.pdf", "cf", "operating_cashflow", "2025", 60_000),
            _row(1, "accounts.pdf", "cf", "financing_cashflow", "2025", -10_000),
        ]
    )

    review = result["cash_flow"]
    assert review["ready"] is False
    assert review["issues"] == []
    assert review["warnings"] == [
        "FY2025: no extracted line found for net cash from investing activities, net change in cash."
    ]
    assert review["periods"][0]["missing_categories"] == [
        "investing_cashflow",
        "net_change_in_cash",
    ]


def test_cash_flow_review_flags_a_non_reconciling_activity_total_and_warns_for_missing_lines():
    result = reconcile_financial_rows(
        [
            _row(1, "accounts.pdf", "cf", "operating_cashflow", "2025", 50_000),
            _row(1, "accounts.pdf", "cf", "investing_cashflow", "2025", -10_000),
            _row(1, "accounts.pdf", "cf", "financing_cashflow", "2025", -5_000),
            _row(1, "accounts.pdf", "cf", "net_change_in_cash", "2025", 45_500),
            _row(1, "accounts.pdf", "cf", "operating_cashflow", "2026", 60_000),
        ]
    )

    review = result["cash_flow"]
    assert review["ready"] is False
    assert review["issues"] == [
        "FY2025: cash-flow activity totals do not reconcile to the reported net cash movement."
    ]
    assert review["periods"][1]["missing_categories"] == [
        "investing_cashflow",
        "financing_cashflow",
        "net_change_in_cash",
    ]
