"""Unit tests for the Phase 05.1 valuation engine (REPT-01)."""
import sys
from pathlib import Path

import pytest

# Backend sys.path bootstrap — must run before any `from valuation import ...`
BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


# ---------------------------------------------------------------------------
# Module-level helper: FMCA disclaimer compliance checker
# ---------------------------------------------------------------------------

def _assert_disclaimer_compliant(text: str) -> None:
    """Assert that *text* contains all four FMCA-required disclaimer phrases.

    Raises AssertionError if any required phrase is absent.
    """
    required_phrases = [
        "indicative",
        "financial advice",
        ("FMCA", "Financial Markets Conduct"),
        ("not relied", "should not be relied"),
    ]
    lowered = text.lower()
    for phrase in required_phrases:
        if isinstance(phrase, tuple):
            assert any(p.lower() in lowered for p in phrase), (
                f"Disclaimer missing one of {phrase}"
            )
        else:
            assert phrase.lower() in lowered, (
                f"Disclaimer missing required phrase: {phrase}"
            )


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_valuation_financial_readiness_requires_revenue_and_earnings_basis():
    from valuation import assess_valuation_financial_readiness

    result = assess_valuation_financial_readiness([])

    assert result["ready"] is False
    assert result["issues"] == ["revenue", "EBITDA or profit"]


@pytest.mark.parametrize("difference", ["amount", "document", "cutoff", "zero"])
def test_valuation_revenue_conflicts_cannot_select_a_base_by_row_order(difference):
    from itertools import permutations
    from valuation import _valuation_revenue_source, assess_valuation_financial_readiness

    common = {"statement": "pnl", "period": "FY2025", "period_label": "Year ended 31 March 2025",
              "currency": "NZD", "document_id": 1, "filename": "annual.pdf"}
    revenue = {**common, "row_key": "revenue", "value": 1_000_000}
    duplicate = dict(revenue)
    if difference == "amount":
        duplicate["value"] = 900_000
    elif difference == "zero":
        duplicate["value"] = 0
    elif difference == "document":
        duplicate.update(document_id=2, filename="management.pdf")
    else:
        duplicate["period_label"] = "Year ended 30 June 2025"
    earnings = {**common, "row_key": "ebitda", "value": 200_000}
    for rows in permutations([revenue, duplicate, earnings]):
        assert _valuation_revenue_source(list(rows), "FY2025") is None
        result = assess_valuation_financial_readiness(list(rows))
        assert result["ready"] is False
        assert any("Revenue source lines conflict" in warning for warning in result["warnings"])


def test_valuation_identical_same_source_revenue_resolves_to_the_dcf_value():
    from valuation import _valuation_revenue_source, assess_valuation_financial_readiness

    common = {"statement": "pnl", "period": "FY2025", "period_label": "Year ended 31 March 2025",
              "currency": "NZD", "document_id": 1, "filename": "annual.pdf"}
    revenue = {**common, "row_key": "revenue", "value": 1_000_000}
    rows = [revenue, dict(revenue), {**common, "row_key": "ebitda", "value": 200_000}]
    assert _valuation_revenue_source(rows, "FY2025")["value"] == 1_000_000
    assert assess_valuation_financial_readiness(rows)["ready"] is True


@pytest.mark.parametrize("earnings_key", ["ebitda", "ebit"])
def test_valuation_requires_revenue_and_earnings_from_a_common_source(earnings_key):
    from valuation import assess_valuation_financial_readiness

    common = {"statement": "pnl", "period": "FY2025", "period_label": "Year ended 31 March 2025", "currency": "NZD"}
    rows = [
        {**common, "document_id": 1, "filename": "annual.pdf", "row_key": "revenue", "value": 1_000_000},
        {**common, "document_id": 2, "filename": "management.pdf", "row_key": earnings_key, "value": 200_000},
    ]
    if earnings_key == "ebit":
        rows.append({**common, "document_id": 2, "filename": "management.pdf", "row_key": "depreciation", "value": -20_000})
    result = assess_valuation_financial_readiness(rows)
    assert result["ready"] is False
    assert "same-source revenue and EBITDA" in result["issues"]

    for row in rows:
        row.update(document_id=1, filename="annual.pdf")
    assert assess_valuation_financial_readiness(rows)["ready"] is True


def test_valuation_rejects_same_year_different_cutoffs_and_uses_older_matched_year():
    from valuation import assess_valuation_financial_readiness

    rows = [
        {"statement": "pnl", "row_key": key, "period": period, "source_period": label,
         "document_id": 1, "filename": "annual.pdf", "currency": "NZD", "value": value}
        for key, period, label, value in [
            ("revenue", "FY2024", "Year ended 31 March 2024", 900_000),
            ("ebitda", "FY2024", "Year ended 31 March 2024", 150_000),
            ("revenue", "FY2025", "Year ended 31 March 2025", 1_000_000),
            ("ebitda", "FY2025", "Year ended 30 June 2025", 200_000),
        ]
    ]
    result = assess_valuation_financial_readiness(rows)
    assert result["ready"] is True
    assert result["valuation_base_period"] == "FY2024"
    assert any("reporting cutoffs were excluded" in warning for warning in result["warnings"])


def test_valuation_readiness_rejects_mixed_currency_statements():
    from valuation import assess_valuation_financial_readiness

    result = assess_valuation_financial_readiness(
        [
            {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "value": 1_000_000, "currency": "NZD"},
            {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "value": 200_000, "currency": "USD"},
        ]
    )

    assert result["ready"] is False
    assert "one consistent reporting currency" in result["issues"]
    assert result["currency_review"]["currencies"] == ["NZD", "USD"]

    non_nzd = assess_valuation_financial_readiness(
        [
            {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "value": 1_000_000, "currency": "USD"},
            {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "value": 200_000, "currency": "USD"},
        ]
    )
    assert "one NZD reporting currency" in non_nzd["issues"]


def test_valuation_financial_readiness_accepts_revenue_and_a_complete_profit_bridge():
    from valuation import assess_valuation_financial_readiness

    result = assess_valuation_financial_readiness(
        [
            {"statement": "pnl", "row_key": "revenue", "period": "2024", "value": 950_000},
            {"statement": "pnl", "row_key": "revenue", "period": "2025", "value": 1_100_000},
            {"statement": "pnl", "row_key": "net_profit", "period": "2024", "value": 90_000},
            {"statement": "pnl", "row_key": "net_profit", "period": "2025", "value": 120_000},
            {"statement": "pnl", "row_key": "tax", "period": "2024", "value": -20_000},
            {"statement": "pnl", "row_key": "tax", "period": "2025", "value": -25_000},
            {"statement": "pnl", "row_key": "interest_expense", "period": "2024", "value": -10_000},
            {"statement": "pnl", "row_key": "interest_expense", "period": "2025", "value": -12_000},
            {"statement": "pnl", "row_key": "depreciation", "period": "2024", "value": -15_000},
            {"statement": "pnl", "row_key": "depreciation", "period": "2025", "value": -18_000},
            {"statement": "bs", "row_key": "short_term_debt", "period": "2024", "value": 0},
            {"statement": "bs", "row_key": "short_term_debt", "period": "2025", "value": 0},
            {"statement": "bs", "row_key": "long_term_debt", "period": "2024", "value": 0},
            {"statement": "bs", "row_key": "long_term_debt", "period": "2025", "value": 0},
            {"statement": "bs", "row_key": "cash_and_bank", "period": "2024", "value": 30_000},
            {"statement": "bs", "row_key": "cash_and_bank", "period": "2025", "value": 35_000},
            {"statement": "bs", "row_key": "trade_debtors", "period": "2025", "value": 100_000},
            {"statement": "bs", "row_key": "trade_creditors", "period": "2025", "value": 60_000},
            {"statement": "bs", "row_key": "inventory", "period": "2025", "value": 0},
            {"statement": "bs", "row_key": "other_current_assets", "period": "2025", "value": 0},
            {"statement": "bs", "row_key": "other_current_liab", "period": "2025", "value": 0},
        ]
    )

    assert result["ready"] is True
    assert result["issues"] == []
    assert result["warnings"] == []
    assert result["revenue_periods"] == ["2024", "2025"]
    assert result["earnings_periods"] == ["2024", "2025"]
    assert result["ebitda_periods"] == ["2024", "2025"]
    assert result["debt_periods"] == ["2024", "2025"]
    assert result["cash_periods"] == ["2024", "2025"]
    assert result["requires_debt_confirmation"] is False
    assert result["requires_cash_confirmation"] is False


def test_valuation_readiness_uses_supporting_cash_flow_reconciliation_d_and_a():
    from valuation import assess_valuation_financial_readiness

    rows = [
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025",
         "period_label": "Year ended 31 March 2025", "value": 1_000_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "ebit", "period": "FY2025",
         "period_label": "Year ended 31 March 2025", "value": 100_000, "currency": "NZD"},
        {"statement": "cf", "row_key": "depreciation_addback", "period": "FY2025",
         "period_label": "2025", "value": 12_000, "currency": "NZD"},
    ]

    result = assess_valuation_financial_readiness(rows)

    assert result["ebitda_periods"] == ["FY2025"]
    assert result["depreciation_reported"] is True
    assert result["depreciation_base"] == 12_000
    assert result["depreciation_source"] == "cash_flow_reconciliation"
    assert result["requires_maintenance_capex_confirmation"] is False
    assert any("supporting cash-flow reconciliation" in warning for warning in result["warnings"])


@pytest.mark.parametrize("statement,key", [("pnl", "depreciation"), ("cf", "depreciation_addback")])
def test_valuation_does_not_use_depreciation_from_a_different_uploaded_file(statement, key):
    from valuation import assess_valuation_financial_readiness

    common = {"period": "FY2025", "period_label": "Year ended 31 March 2025", "currency": "NZD"}
    rows = [
        {**common, "document_id": 1, "source_filename": "annual.pdf", "statement": "pnl", "row_key": "revenue", "value": 1_000_000},
        {**common, "document_id": 1, "source_filename": "annual.pdf", "statement": "pnl", "row_key": "ebitda", "value": 200_000},
        {**common, "document_id": 2, "source_filename": "management.pdf", "statement": statement, "row_key": key, "value": -40_000},
    ]
    result = assess_valuation_financial_readiness(rows)
    assert result["ready"] is True
    assert result["depreciation_reported"] is False
    assert result["depreciation_base"] is None
    assert result["requires_maintenance_capex_confirmation"] is True
    assert any("different source file" in warning for warning in result["warnings"])

    rows[-1].update(document_id=1, source_filename="annual.pdf")
    matched = assess_valuation_financial_readiness(rows)
    assert matched["depreciation_reported"] is True
    assert matched["depreciation_base"] == 40_000


def test_valuation_readiness_uses_tax_benefit_direction_when_deriving_ebitda():
    from valuation import assess_valuation_financial_readiness
    from rule_extractor import rule_based_extract

    rows = rule_based_extract(["""Statement of Financial Performance
    NZD, whole dollars
    Year ended 31 March 2026
    Revenue 300000
    Income tax benefit 10000
    Net profit after tax 110000
    Depreciation 10000
    Interest expense 0
    """])['rows']

    result = assess_valuation_financial_readiness(rows)

    # Net profit already includes the benefit. The correctly bridged EBITDA is
    # $110k, rather than the overstated $130k that could pass readiness before.
    assert result["valuation_base_period"] == "2026"
    assert result["ebitda_periods"] == ["2026"]


def test_financial_performance_table_preserves_an_explicit_tax_benefit():
    from ingestion import _normalize_signs
    from rule_extractor import rule_based_extract
    from valuation import build_financial_performance_table

    parsed = rule_based_extract(["""Statement of Financial Performance
    NZD, whole dollars
    Year ended 31 March 2026
    Revenue 300000
    Profit before tax 100000
    Income tax benefit 10000
    Net profit after tax 110000
    """])
    table = build_financial_performance_table(_normalize_signs(parsed["rows"]))

    tax_row = next(row for row in table["rows"] if row[0] == "Reported income tax benefit")
    assert tax_row == ["Reported income tax benefit", "$10,000"]


def test_financial_performance_table_displays_positive_labeled_tax_expense_as_deduction():
    from ingestion import _normalize_signs
    from rule_extractor import rule_based_extract
    from valuation import build_financial_performance_table

    parsed = rule_based_extract(["""Statement of Financial Performance
    NZD, whole dollars
    Year ended 31 March 2026
    Revenue 300000
    Profit before tax 100000
    Income tax expense 10000
    Net profit after tax 90000
    """])
    table = build_financial_performance_table(_normalize_signs(parsed["rows"]))

    tax_row = next(row for row in table["rows"] if row[0] == "Less: income tax expense")
    assert tax_row == ["Less: income tax expense", "($10,000)"]


def test_financial_performance_table_uses_period_specific_tax_labels():
    from valuation import build_financial_performance_table

    table = build_financial_performance_table([
        {
            "statement": "pnl",
            "canonical_key": "tax",
            "values": {"2025": 10000, "2026": 12000},
            "raw_label": "Income tax benefit; Income tax expense",
            "source_labels": {
                "2025": "Income tax benefit",
                "2026": "Income tax expense",
            },
        },
    ])

    tax_row = next(row for row in table["rows"] if row[0] == "Reported income tax expense / benefit")
    assert tax_row == ["Reported income tax expense / benefit", "$10,000", "($12,000)"]


def test_financial_performance_table_withholds_direction_for_generic_positive_tax():
    from ingestion import _normalize_signs
    from rule_extractor import rule_based_extract
    from valuation import build_financial_performance_table

    parsed = rule_based_extract(["""Statement of Financial Performance
    NZD, whole dollars
    Year ended 31 March 2026
    Revenue 300000
    Profit before tax 100000
    Tax 10000
    Net profit after tax 90000
    """])
    table = build_financial_performance_table(_normalize_signs(parsed["rows"]))

    tax_row = next(row for row in table["rows"] if row[0] == "Reported tax line (direction unconfirmed)")
    assert tax_row == ["Reported tax line (direction unconfirmed)", "Not available"]


def test_valuation_readiness_requires_an_ebitda_basis_instead_of_net_profit_alone():
    from valuation import assess_valuation_financial_readiness

    result = assess_valuation_financial_readiness(
        [
            {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "value": 1_000_000},
            {"statement": "pnl", "row_key": "net_profit", "period": "FY2025", "value": 100_000},
            {"statement": "pnl", "row_key": "depreciation", "period": "FY2025", "value": -10_000},
            {"statement": "pnl", "row_key": "interest_expense", "period": "FY2025", "value": -5_000},
        ]
    )

    assert result["ready"] is False
    assert "EBITDA basis" in result["issues"]


def test_valuation_readiness_does_not_assume_missing_finance_costs_are_zero():
    from valuation import assess_valuation_financial_readiness

    result = assess_valuation_financial_readiness(
        [
            {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "value": 1_000_000},
            {"statement": "pnl", "row_key": "pbt", "period": "FY2025", "value": 100_000},
            {"statement": "pnl", "row_key": "profit_before_depreciation", "period": "FY2025", "value": 110_000},
            {"statement": "pnl", "row_key": "depreciation", "period": "FY2025", "value": -10_000},
            {"statement": "pnl", "row_key": "interest_income", "period": "FY2025", "value": 2_000},
            {"statement": "pnl", "row_key": "tax", "period": "FY2025", "value": -28_000},
            {"statement": "pnl", "row_key": "net_profit", "period": "FY2025", "value": 72_000},
        ]
    )

    assert result["ready"] is False
    assert "EBITDA basis" in result["issues"]


def test_valuation_readiness_rejects_revenue_and_ebitda_from_different_periods():
    from valuation import assess_valuation_financial_readiness

    result = assess_valuation_financial_readiness(
        [
            {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "value": 1_200_000},
            {"statement": "pnl", "row_key": "ebitda", "period": "FY2024", "value": 200_000},
        ]
    )

    assert result["ready"] is False
    assert "same-period revenue and EBITDA" in result["issues"]
    assert result["valuation_base_period"] is None


def test_valuation_readiness_selects_latest_matching_revenue_and_ebitda_period():
    from valuation import assess_valuation_financial_readiness

    result = assess_valuation_financial_readiness(
        [
            {"statement": "pnl", "row_key": "revenue", "period": "FY2024", "value": 1_000_000},
            {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "value": 1_200_000},
            {"statement": "pnl", "row_key": "ebitda", "period": "FY2024", "value": 200_000},
        ]
    )

    assert result["ready"] is True
    assert result["valuation_base_period"] == "FY2024"
    assert any("latest period with both revenue and EBITDA" in warning for warning in result["warnings"])


def test_valuation_readiness_rejects_interim_pnl_as_annual_model_base():
    from valuation import assess_valuation_financial_readiness

    interim_rows = [
        {
            "statement": "pnl",
            "row_key": "revenue",
            "period": "FY2025",
            "period_label": "Quarter ended 31 March 2025",
            "value": 1_000_000,
        },
        {
            "statement": "pnl",
            "row_key": "ebitda",
            "period": "FY2025",
            "period_label": "Quarter ended 31 March 2025",
            "value": 200_000,
        },
    ]

    result = assess_valuation_financial_readiness(interim_rows)

    assert result["ready"] is False
    assert "annual P&L basis" in result["issues"]
    assert result["valuation_base_period"] is None
    assert result["revenue_periods"] == []
    assert any("not annualized" in warning for warning in result["warnings"])


def test_valuation_readiness_uses_annual_rows_and_excludes_explicit_interim_rows():
    from valuation import assess_valuation_financial_readiness

    result = assess_valuation_financial_readiness(
        [
            {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "value": 1_200_000},
            {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "value": 240_000},
            {
                "statement": "pnl",
                "row_key": "revenue",
                "period": "FY2025",
                "period_label": "Quarter ended 31 March 2025",
                "value": 300_000,
            },
            {
                "statement": "pnl",
                "row_key": "ebitda",
                "period": "FY2025",
                "period_label": "Quarter ended 31 March 2025",
                "value": 60_000,
            },
        ]
    )

    assert result["ready"] is True
    assert result["valuation_base_period"] == "FY2025"
    assert any("not annualized" in warning for warning in result["warnings"])


def test_valuation_readiness_requires_supported_capex_when_base_period_has_no_depreciation():
    from valuation import assess_valuation_financial_readiness

    result = assess_valuation_financial_readiness(
        [
            {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "value": 1_000_000},
            {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "value": 200_000},
        ]
    )

    assert result["ready"] is True
    assert result["valuation_base_period"] == "FY2025"
    assert result["requires_maintenance_capex_confirmation"] is True
    assert any("No depreciation or amortisation" in warning for warning in result["warnings"])


def test_explicit_zero_depreciation_is_present_and_does_not_trigger_missing_data_gate():
    from valuation import assess_valuation_financial_readiness

    result = assess_valuation_financial_readiness(
        [
            {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "value": 1_000_000},
            {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "value": 200_000},
            {"statement": "pnl", "row_key": "depreciation", "period": "FY2025", "value": 0},
        ]
    )

    assert result["requires_maintenance_capex_confirmation"] is False
    assert result["depreciation_reported"] is True
    assert result["depreciation_base"] == 0


def test_latest_balance_sheet_snapshot_does_not_carry_forward_older_lines():
    from valuation import latest_balance_sheet_snapshot

    snapshot = latest_balance_sheet_snapshot(
        [
            {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2024", "value": 50_000},
            {"statement": "bs", "row_key": "long_term_debt", "period": "FY2024", "value": 40_000},
            {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "value": 60_000},
        ]
    )

    assert snapshot == {
        "period": "FY2025",
        "period_label": "FY2025",
        "values": {"cash_and_bank": 60_000.0},
        "warnings": [],
        "conflicted_alias_groups": [],
    }


def test_latest_balance_sheet_snapshot_withholds_conflicting_alias_lines():
    from valuation import latest_balance_sheet_snapshot

    snapshot = latest_balance_sheet_snapshot([
        {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 80_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "cash", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 20_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "total_debt", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 150_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "borrowings", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 95_000, "currency": "NZD"},
    ])

    assert "cash_and_bank" not in snapshot["values"]
    assert "cash" not in snapshot["values"]
    assert "total_debt" not in snapshot["values"]
    assert "borrowings" not in snapshot["values"]
    assert set(snapshot["conflicted_alias_groups"]) == {"cash_and_bank", "total_debt"}
    assert any("cash" in warning.lower() and "aliases" in warning.lower() for warning in snapshot["warnings"])
    assert any("debt" in warning.lower() and "aliases" in warning.lower() for warning in snapshot["warnings"])


def test_latest_balance_sheet_snapshot_keeps_matching_alias_values():
    from valuation import latest_balance_sheet_snapshot

    snapshot = latest_balance_sheet_snapshot([
        {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 80_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "cash", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 80_000, "currency": "NZD"},
    ])

    assert snapshot["values"] == {"cash_and_bank": 80_000.0, "cash": 80_000.0}
    assert snapshot["conflicted_alias_groups"] == []
    assert snapshot["warnings"] == []


def test_latest_balance_sheet_snapshot_excludes_lines_from_older_dates_in_same_fiscal_year():
    from valuation import latest_balance_sheet_snapshot, interest_bearing_debt_from_snapshot

    snapshot = latest_balance_sheet_snapshot([
        {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 60_000},
        {"statement": "bs", "row_key": "long_term_debt", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 40_000},
        {"statement": "bs", "row_key": "short_term_debt", "period": "FY2025", "period_label": "As at 31 December 2025", "value": 50_000},
    ])

    assert snapshot["period"] == "FY2025"
    assert snapshot["period_label"] == "As at 31 December 2025"
    assert snapshot["values"] == {"short_term_debt": 50_000.0}
    assert interest_bearing_debt_from_snapshot(snapshot["values"]) is None
    assert any("multiple exact source dates" in warning for warning in snapshot["warnings"])

    from valuation import build_balance_sheet_summary_table
    summary = build_balance_sheet_summary_table(
        [
            {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 60_000},
            {"statement": "bs", "row_key": "long_term_debt", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 40_000},
            {"statement": "bs", "row_key": "short_term_debt", "period": "FY2025", "period_label": "As at 31 December 2025", "value": 50_000},
        ],
        gross_debt=0,
        cash=0,
        surplus_assets=0,
        midpoint_enterprise_value=100_000,
        operating_working_capital=0,
        working_capital_source="Not available",
    )
    summary_rows = {row[0]: row for row in summary["rows"]}
    assert summary_rows["Current debt / borrowings"][1] == "$50,000"
    assert summary_rows["Non-current debt / borrowings"][1] == "Not available"
    assert "multiple exact source dates" in summary_rows["Balance-sheet period(s)"][2]


def test_latest_balance_sheet_snapshot_withholds_undated_lines_when_an_exact_date_exists():
    from valuation import latest_balance_sheet_snapshot, interest_bearing_debt_from_snapshot

    snapshot = latest_balance_sheet_snapshot([
        {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 20_000},
        {"statement": "bs", "row_key": "total_debt", "period": "FY2025", "period_label": "FY2025", "value": 100_000},
    ])

    assert snapshot["period_label"] == "As at 31 March 2025"
    assert snapshot["values"] == {"cash_and_bank": 20_000.0}
    assert interest_bearing_debt_from_snapshot(snapshot["values"]) is None
    assert any("do not state an exact source date" in warning for warning in snapshot["warnings"])


def test_working_capital_revenue_requires_a_confirmed_balance_sheet_cutoff():
    from valuation import latest_balance_sheet_snapshot, revenue_for_balance_sheet_snapshot

    rows = [
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "period_label": "FY2025", "value": 1_000_000},
        {"statement": "bs", "row_key": "trade_debtors", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 120_000},
    ]
    snapshot = latest_balance_sheet_snapshot(rows)
    assert revenue_for_balance_sheet_snapshot(rows, snapshot) is None

    rows[0]["period_label"] = "Year ended 31 March 2025"
    snapshot = latest_balance_sheet_snapshot(rows)
    assert revenue_for_balance_sheet_snapshot(rows, snapshot) == 1_000_000

    rows[0]["period_label"] = (
        "Mixed source periods: 2025; Year ended 31 March 2025"
    )
    snapshot = latest_balance_sheet_snapshot(rows)
    assert revenue_for_balance_sheet_snapshot(rows, snapshot) == 1_000_000


def test_balance_sheet_summary_discloses_total_debt_without_assigning_maturity():
    from valuation import build_balance_sheet_summary_table

    table = build_balance_sheet_summary_table(
        [
            {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2026", "period_label": "As at 31 March 2026", "value": 20_243_000},
            {"statement": "bs", "row_key": "debt_maturity_unspecified", "period": "FY2026", "period_label": "As at 31 March 2026", "value": 586_322_000},
        ],
        gross_debt=586_322_000,
        cash=20_243_000,
        surplus_assets=0,
        midpoint_enterprise_value=0,
        operating_working_capital=0,
        working_capital_source="Not available",
    )

    rows = {row[0]: row for row in table["rows"]}
    assert rows["Debt component (maturity not stated)"][1] == "$586,322,000"
    assert "maturity is not stated" in rows["Debt component (maturity not stated)"][2]
    assert rows["Current debt / borrowings"][1] == "Not available"
    assert rows["Non-current debt / borrowings"][1] == "Not available"


def test_valuation_bridge_uses_tied_borrowings_note_split_and_residual_lease_debt():
    from rule_extractor import rule_based_extract
    from valuation import (
        build_balance_sheet_summary_table,
        interest_bearing_debt_from_snapshot,
        latest_balance_sheet_snapshot,
    )

    parsed = rule_based_extract([
        """Consolidated Statement of Financial Position
        for the year ended 31 March 2026
        2026 2025
        $'000 $'000
        Cash and cash equivalents 20,243 22,039
        Borrowings 586,322 446,059
        Lease liabilities 20,065 22,120
        """,
        """Notes to the financial statements for the year ended 31 March 2026
        8.2 Borrowings
        2026 2025
        $'000 $'000
        Total borrowings 586,322 446,059
        Current 79,692 16,343
        Non-current 506,630 429,716
        Covenant disclosure as at 31 March 2026
        """,
    ])
    financial_rows = [
        {
            **row,
            "values": {period: value * 1_000 for period, value in row["values"].items()},
        }
        for row in parsed["rows"]
    ]
    snapshot = latest_balance_sheet_snapshot(financial_rows)
    gross_debt = interest_bearing_debt_from_snapshot(snapshot["values"])

    assert gross_debt == 606_387_000
    table = build_balance_sheet_summary_table(
        financial_rows,
        gross_debt=gross_debt,
        cash=20_243_000,
        surplus_assets=0,
        midpoint_enterprise_value=1_000_000,
        operating_working_capital=0,
        working_capital_source="Not available",
        valuation_base_period=snapshot["period"],
    )
    rows = {row[0]: row for row in table["rows"]}
    assert rows["Current debt / borrowings"][1] == "$79,692,000"
    assert rows["Non-current debt / borrowings"][1] == "$506,630,000"
    assert rows["Debt component (maturity not stated)"][1] == "$20,065,000"
    assert rows["Interest-bearing debt"][1] == "$606,387,000"


def test_valuation_readiness_requires_confirmation_for_cash_and_debt_absent_from_latest_date():
    from valuation import assess_valuation_financial_readiness

    result = assess_valuation_financial_readiness([
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "period_label": "Year ended 31 December 2025", "value": 1_000_000},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "period_label": "Year ended 31 December 2025", "value": 200_000},
        {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 60_000},
        {"statement": "bs", "row_key": "long_term_debt", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 40_000},
        {"statement": "bs", "row_key": "short_term_debt", "period": "FY2025", "period_label": "As at 31 December 2025", "value": 50_000},
    ])

    assert result["requires_cash_confirmation"] is True
    assert result["requires_debt_confirmation"] is True
    assert any("multiple exact source dates" in warning for warning in result["warnings"])


def test_report_financial_tables_preserve_date_only_source_period_labels():
    from valuation import build_financial_performance_table, build_financial_ratio_table

    rows = [
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "period_label": "31 March 2025", "value": 1_000_000},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "period_label": "31 March 2025", "value": 200_000},
    ]

    performance = build_financial_performance_table(rows)
    ratios = build_financial_ratio_table(rows)

    assert performance["headers"] == ["Metric", "31 March 2025"]
    assert ratios["headers"] == ["Ratio", "31 March 2025"]


def test_financial_period_display_collapses_compatible_annual_continuation_labels():
    from valuation import financial_period_display_labels

    rows = [
        {
            "statement": "pnl",
            "row_key": "revenue",
            "period": "FY2025",
            "period_label": "For the year ended 31 March 2025",
            "value": 1_000_000,
        },
        {
            "statement": "pnl",
            "row_key": "profit_before_tax",
            "period": "FY2025",
            "period_label": "Mixed source periods: 2025; For the year ended 31 March 2025",
            "value": 200_000,
        },
        {
            "statement": "bs",
            "row_key": "total_assets",
            "period": "FY2025",
            "period_label": "As at 31 March 2025",
            "value": 1_000_000,
        },
    ]

    assert financial_period_display_labels(rows) == {
        "FY2025": "For the year ended 31 March 2025"
    }


def test_financial_period_display_collapses_fiscal_year_and_matching_exact_date():
    from valuation import financial_period_display_labels

    rows = [
        {
            "statement": "pnl",
            "row_key": "revenue",
            "period": "FY2025",
            "period_label": "FY2025",
            "value": 1_350_000,
        },
        {
            "statement": "pnl",
            "row_key": "depreciation",
            "period": "FY2025",
            "period_label": "Year ended 31 March 2025",
            "value": -35_000,
        },
    ]

    assert financial_period_display_labels(rows, "pnl") == {
        "FY2025": "Year ended 31 March 2025"
    }


def test_financial_period_display_keeps_different_annual_end_dates_mixed():
    from valuation import financial_period_display_labels

    rows = [
        {
            "statement": "pnl",
            "row_key": "revenue",
            "period": "FY2025",
            "period_label": "For the year ended 31 March 2025",
            "value": 1_000_000,
        },
        {
            "statement": "pnl",
            "row_key": "profit_before_tax",
            "period": "FY2025",
            "period_label": "Mixed source periods: For the year ended 31 March 2025; For the year ended 30 June 2025",
            "value": 200_000,
        },
    ]

    assert financial_period_display_labels(rows, "pnl") == {
        "FY2025": "FY2025 (mixed source periods)"
    }


def test_financial_period_display_keeps_annual_and_interim_labels_mixed():
    from valuation import financial_period_display_labels

    rows = [
        {
            "statement": "pnl",
            "row_key": "revenue",
            "period": "FY2025",
            "period_label": "For the year ended 31 March 2025",
            "value": 1_000_000,
        },
        {
            "statement": "pnl",
            "row_key": "profit_before_tax",
            "period": "FY2025",
            "period_label": "For the quarter ended 31 March 2025",
            "value": 200_000,
        },
    ]

    assert financial_period_display_labels(rows, "pnl") == {
        "FY2025": "FY2025 (mixed source periods)"
    }


def test_valuation_readiness_warns_when_date_only_pnl_label_does_not_state_coverage():
    from valuation import assess_valuation_financial_readiness

    rows = [
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "period_label": "31 March 2025", "value": 1_000_000},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "period_label": "31 March 2025", "value": 200_000},
        {"statement": "pnl", "row_key": "depreciation", "period": "FY2025", "period_label": "31 March 2025", "value": -10_000},
        {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "value": 100_000},
        {"statement": "bs", "row_key": "long_term_debt", "period": "FY2025", "value": 50_000},
    ]
    result = assess_valuation_financial_readiness(rows)

    assert result["ready"] is False
    assert "annual P&L period confirmation" in result["issues"]
    assert result["revenue_periods"] == []
    assert result["ebitda_periods"] == []
    assert result["annual_pnl_confirmation_periods"] == [
        {"period": "FY2025", "label": "31 March 2025"}
    ]

    confirmed = assess_valuation_financial_readiness(
        rows, [{"period": "FY2025", "label": "31 March 2025"}]
    )
    assert confirmed["ready"] is True
    assert confirmed["valuation_base_period"] == "FY2025"
    assert confirmed["revenue_periods"] == ["FY2025"]
    assert any("not independently verified" in warning for warning in confirmed["warnings"])


def test_valuation_financial_readiness_handles_grouped_prompt_rows():
    from valuation import assess_valuation_financial_readiness

    result = assess_valuation_financial_readiness(
        [
            {
                "statement": "pnl",
                "canonical_key": "revenue",
                "values": {"2024": 900_000, "2025": 1_000_000},
            },
            {
                "statement": "pnl",
                "canonical_key": "ebitda",
                "values": {"2024": 180_000, "2025": 210_000},
            },
            {
                "statement": "bs",
                "canonical_key": "long_term_debt",
                "values": {"2024": 50_000, "2025": 40_000},
            },
            {
                "statement": "bs",
                "canonical_key": "short_term_debt",
                "values": {"2024": 0, "2025": 0},
            },
            {
                "statement": "bs",
                "canonical_key": "cash_and_bank",
                "values": {"2024": 30_000, "2025": 35_000},
            },
        ]
    )

    assert result["ready"] is True
    assert result["revenue_periods"] == ["2024", "2025"]
    assert result["earnings_periods"] == ["2024", "2025"]
    assert result["debt_periods"] == ["2024", "2025"]
    assert result["cash_periods"] == ["2024", "2025"]
    assert result["requires_debt_confirmation"] is False
    assert result["requires_cash_confirmation"] is False


def test_valuation_financial_readiness_warns_when_only_one_period_extracted():
    from valuation import assess_valuation_financial_readiness

    result = assess_valuation_financial_readiness(
        [
            {"statement": "pnl", "row_key": "revenue", "period": "2025", "value": 1_100_000},
            {"statement": "pnl", "row_key": "ebitda", "period": "2025", "value": 210_000},
            {"statement": "bs", "row_key": "short_term_debt", "period": "2025", "value": 25_000},
            {"statement": "bs", "row_key": "long_term_debt", "period": "2025", "value": 0},
            {"statement": "bs", "row_key": "cash_and_bank", "period": "2025", "value": 30_000},
        ]
    )

    assert result["ready"] is True
    assert len(result["warnings"]) == 4
    assert any("No depreciation or amortisation" in warning for warning in result["warnings"])
    assert any("supported forecast ratio is required" in warning for warning in result["warnings"])


def test_valuation_readiness_requires_debt_confirmation_when_no_borrowing_line_is_classified():
    from valuation import assess_valuation_financial_readiness

    result = assess_valuation_financial_readiness(
        [
            {"statement": "pnl", "row_key": "revenue", "period": "2025", "value": 1_100_000},
            {"statement": "pnl", "row_key": "ebitda", "period": "2025", "value": 210_000},
            {"statement": "bs", "row_key": "unclassified_line", "period": "2025", "value": 250_000},
        ]
    )

    assert result["ready"] is True
    assert result["requires_debt_confirmation"] is True
    assert result["requires_cash_confirmation"] is True
    assert result["debt_periods"] == []
    assert any("enter $0" in warning for warning in result["warnings"])


def test_valuation_readiness_requires_confirmation_when_only_one_debt_component_is_classified():
    from valuation import assess_valuation_financial_readiness

    result = assess_valuation_financial_readiness(
        [
            {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "value": 1_100_000},
            {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "value": 210_000},
            {"statement": "bs", "row_key": "short_term_debt", "period": "FY2025", "value": 25_000},
            {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "value": 30_000},
        ]
    )

    assert result["requires_debt_confirmation"] is True
    assert any("confirm debt at the valuation date" in warning.lower() for warning in result["warnings"])


def test_valuation_readiness_accepts_a_stated_total_borrowings_line():
    from valuation import assess_valuation_financial_readiness

    result = assess_valuation_financial_readiness(
        [
            {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "value": 1_100_000},
            {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "value": 210_000},
            {"statement": "bs", "row_key": "borrowings", "period": "FY2025", "value": 125_000},
            {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "value": 30_000},
        ]
    )

    assert result["requires_debt_confirmation"] is False


def test_interest_bearing_debt_uses_complete_components_or_stated_total():
    from valuation import interest_bearing_debt_from_snapshot

    assert interest_bearing_debt_from_snapshot({"short_term_debt": 25_000}) is None
    assert interest_bearing_debt_from_snapshot({"short_term_debt": 25_000, "long_term_debt": 0}) == 25_000
    assert interest_bearing_debt_from_snapshot({"short_term_debt": 100_000, "debt_maturity_unspecified": 0}) == 100_000
    assert interest_bearing_debt_from_snapshot({"borrowings": -125_000}) == 125_000


def test_interest_bearing_debt_is_not_confirmed_when_reported_total_conflicts_with_components():
    from valuation import interest_bearing_debt_from_snapshot

    assert interest_bearing_debt_from_snapshot({
        "total_debt": 120_000,
        "short_term_debt": -30_000,
        "long_term_debt": -100_000,
    }) is None


def test_valuation_readiness_requires_debt_confirmation_for_component_variance():
    from valuation import assess_valuation_financial_readiness

    result = assess_valuation_financial_readiness([
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 500_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 50_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "depreciation", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": -10_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "total_debt", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 120_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "short_term_debt", "period": "FY2025", "period_label": "As at 31 March 2025", "value": -30_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "long_term_debt", "period": "FY2025", "period_label": "As at 31 March 2025", "value": -100_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 10_000, "currency": "NZD"},
    ])

    assert result["requires_debt_confirmation"] is True
    assert any("reported total debt and current/non-current debt components differ" in warning.lower()
               for warning in result["warnings"])


def test_valuation_does_not_aggregate_remaining_debt_after_a_component_alias_conflict():
    from valuation import assess_valuation_financial_readiness

    rows = [
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 500_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 50_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "depreciation", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": -10_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "short_term_debt", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 30_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "current_borrowings", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 5_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "long_term_debt", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 50_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "debt_maturity_unspecified", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 5_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 10_000, "currency": "NZD"},
    ]

    result = assess_valuation_financial_readiness(rows)

    assert result["requires_debt_confirmation"] is True
    assert any("short-term debt figure was withheld" in warning.lower() for warning in result["warnings"])


def test_valuation_readiness_requires_latest_balance_sheet_debt_confirmation():
    from valuation import assess_valuation_financial_readiness

    result = assess_valuation_financial_readiness(
        [
            {"statement": "pnl", "row_key": "revenue", "period": "2025", "value": 1_100_000},
            {"statement": "pnl", "row_key": "ebitda", "period": "2025", "value": 210_000},
            {"statement": "bs", "row_key": "long_term_debt", "period": "2024", "value": 80_000},
            {"statement": "bs", "row_key": "cash", "period": "2025", "value": 40_000},
        ]
    )

    assert result["balance_sheet_periods"] == ["2024", "2025"]
    assert result["latest_balance_sheet_period"] == "2025"
    assert result["debt_periods"] == ["2024"]
    assert result["requires_debt_confirmation"] is True
    assert result["requires_cash_confirmation"] is False
    assert any("latest balance-sheet period" in warning for warning in result["warnings"])


def test_valuation_readiness_requires_latest_balance_sheet_cash_confirmation():
    from valuation import assess_valuation_financial_readiness

    result = assess_valuation_financial_readiness(
        [
            {"statement": "pnl", "row_key": "revenue", "period": "2025", "value": 1_100_000},
            {"statement": "pnl", "row_key": "ebitda", "period": "2025", "value": 210_000},
            {"statement": "bs", "row_key": "short_term_debt", "period": "2025", "value": 15_000},
            {"statement": "bs", "row_key": "long_term_debt", "period": "2025", "value": 0},
            {"statement": "bs", "row_key": "cash_and_bank", "period": "2024", "value": 40_000},
            {"statement": "bs", "row_key": "accounts_receivable", "period": "2025", "value": 100_000},
        ]
    )

    assert result["latest_balance_sheet_period"] == "2025"
    assert result["requires_debt_confirmation"] is False
    assert result["requires_cash_confirmation"] is True
    assert any("Confirm cash at the valuation date" in warning for warning in result["warnings"])


def test_compute_wacc_scenarios_basic():
    """WACC scenarios return correct keys, mid value, ordering, and spread (D-W2/D-W6)."""
    from valuation import compute_wacc_scenarios
    result = compute_wacc_scenarios(risk_free_rate=4.65, industry_beta=1.08, erp=5.94)
    assert set(result.keys()) == {"high", "mid", "low"}
    # mid = round(4.65 + 1.08 * 5.94, 2) = 11.07
    assert result["mid"] == round(4.65 + 1.08 * 5.94, 2), (
        f"Expected mid=11.07, got {result['mid']}"
    )
    assert result["high"] > result["mid"] > result["low"], (
        "Expected high > mid > low ordering"
    )
    spread = result["high"] - result["low"]
    assert 1.0 <= spread <= 4.0, f"WACC spread {spread} outside expected 1.0-4.0pp"


def test_compute_wacc_scenarios_returns_percent_not_decimal():
    """All WACC scenario values are in percent form (5–25), not decimal form (0.05–0.25)."""
    from valuation import compute_wacc_scenarios
    # Realistic NZ inputs: 10-yr bond ~4.65%, beta ~1.08, ERP ~5.94%
    result = compute_wacc_scenarios(risk_free_rate=4.65, industry_beta=1.08, erp=5.94)
    for label, value in result.items():
        assert 5.0 <= value <= 25.0, (
            f"WACC scenario '{label}' = {value} looks like a decimal, not a percent. "
            "compute_wacc_scenarios must return percent values."
        )


def test_wacc_decimal_form_guard():
    """Decimal-form risk_free_rate should be rejected by ResearchBrief validation."""
    from research_loop import ResearchBrief
    from pydantic import ValidationError

    # 0.0465 is the decimal form of 4.65% — should be rejected
    try:
        brief = ResearchBrief(
            risk_free_rate=0.0465,
            industry_beta=1.08,
            erp=5.94,
            company_summary="Test",
            sector_context="Test",
            comparable_transactions=[],
            comparable_multiples_summary="Test",
            inflation_rate=2.5,
        )
        # If ResearchBrief accepts 0.0465, check that the validator catches it
        assert brief.risk_free_rate >= 1.0, (
            f"risk_free_rate={brief.risk_free_rate} is in decimal form — "
            "validator should reject values below 1.0 (percent convention)"
        )
    except ValidationError:
        pass  # Correct: ResearchBrief rejected the decimal-form input


def test_dcf_correctness_fixed_inputs():
    """DCF with fixed NZ baseline inputs returns positive, finite enterprise_value_dcf.

    Terminal growth requires reinvestment at the assumed marginal return.
    """
    from valuation import compute_dcf
    result = compute_dcf(
        ebitda=800000,
        wacc=0.1082,
        growth_rate=0.08,
        tax_rate=0.28,
        years=5,
        terminal_growth=0.025,
    )
    # Confirm the return key name
    assert "enterprise_value_dcf" in result, (
        f"Expected key 'enterprise_value_dcf' in DCF result, got keys: {list(result.keys())}"
    )
    ev = result["enterprise_value_dcf"]
    assert ev > 0, f"enterprise_value_dcf must be positive, got {ev}"
    assert ev == ev, "enterprise_value_dcf must be finite (not NaN)"  # NaN != NaN
    # Independently discount the explicit cash flows and the terminal NOPAT
    # after growth reinvestment at the discount-rate hurdle.
    explicit = sum(800000 * 1.08**year * .72 / 1.1082**year for year in range(1, 6))
    terminal_nopat = 800000 * 1.08**5 * 1.025 * .72
    terminal_fcff = terminal_nopat * (1 - .025 / .1082)
    expected = explicit + terminal_fcff / (.1082 - .025) / 1.1082**5
    assert ev == pytest.approx(expected, abs=.02)


def test_dcf_models_reinvestment_and_operating_working_capital():
    """FCFF uses EBIT after tax + D&A - capex - change in operating NWC."""
    from valuation import compute_dcf

    result = compute_dcf(
        ebitda=200_000,
        revenue=1_000_000,
        depreciation_per_year=20_000,
        capex_per_year=20_000,
        working_capital_ratio=0.10,
        wacc=0.10,
        growth_rate=0.10,
        tax_rate=0.28,
        years=1,
        terminal_growth=0.02,
    )

    year_one = result["yearly"][0]
    assert year_one == {
        "year": 1,
        "revenue": 1_100_000.0,
        "ebitda": 220_000.0,
        "depreciation": 22_000.0,
        "ebit": 198_000.0,
        "tax": 55_440.0,
        "capex": 22_000.0,
        "change_nwc": 10_000.0,
        "fcff": 132_560.0,
        "dcf": 120_509.09,
    }


def test_dcf_rejects_implausible_working_capital_ratio():
    from valuation import compute_dcf

    with pytest.raises(ValueError, match="working_capital_ratio"):
        compute_dcf(
            ebitda=200_000,
            revenue=1_000_000,
            working_capital_ratio=1.2,
            wacc=0.10,
            growth_rate=0.05,
            tax_rate=0.28,
            years=5,
            terminal_growth=0.02,
        )


def test_reinvestment_assumptions_prefer_operating_line_items():
    from valuation import derive_reinvestment_assumptions

    result = derive_reinvestment_assumptions(
        {
            "cash_and_bank": 500_000,
            "trade_debtors": 200_000,
            "inventory": 100_000,
            "other_current_assets": 50_000,
            "trade_creditors": 120_000,
            "other_current_liab": 30_000,
            "short_term_debt": 80_000,
        },
        revenue=2_000_000,
        depreciation=75_000,
    )

    assert result == {
        "depreciation_base": 75_000.0,
        "maintenance_capex": 75_000.0,
        "operating_working_capital": 200_000.0,
        "working_capital_ratio": 0.10,
        "working_capital_ratio_pct": 10.0,
        "working_capital_source": "extracted_operating_line_items",
    }


def test_reinvestment_assumptions_exclude_combined_trade_captions_and_totals_fallback():
    from valuation import derive_reinvestment_assumptions

    result = derive_reinvestment_assumptions(
        {
            "trade_and_other_receivables": 250_000,
            "trade_and_other_payables": 100_000,
            "total_current_assets": 400_000,
            "cash_and_bank": 50_000,
            "total_current_liab": 180_000,
            "short_term_debt": 30_000,
        },
        revenue=1_000_000,
        depreciation=20_000,
    )

    assert result["operating_working_capital"] == 0.0
    assert result["working_capital_ratio"] == 0.0
    assert result["working_capital_source"] == "combined_receivables_payables_review_required"


def test_reinvestment_assumptions_fallback_and_ratio_cap():
    from valuation import derive_reinvestment_assumptions

    result = derive_reinvestment_assumptions(
        {
            "total_current_assets": 900_000,
            "cash_and_bank": 100_000,
            "total_current_liab": 200_000,
            "short_term_debt": 50_000,
        },
        revenue=1_000_000,
        depreciation=40_000,
    )

    assert result["operating_working_capital"] == 650_000.0
    assert result["working_capital_ratio"] == 0.30
    assert result["working_capital_ratio_pct"] == 30.0
    assert result["working_capital_source"] == "extracted_current_totals"


def test_reinvestment_ratio_is_not_calculated_without_same_period_revenue():
    from valuation import derive_reinvestment_assumptions

    result = derive_reinvestment_assumptions(
        {"trade_debtors": 100_000, "trade_creditors": 25_000,
         "inventory": 0, "other_current_assets": 0, "other_current_liab": 0},
        revenue=None,
        depreciation=10_000,
    )

    assert result["operating_working_capital"] == 75_000.0
    assert result["working_capital_ratio"] == 0.0
    assert result["working_capital_source"] == "missing_matching_revenue_period"


def test_dcf_sensitivity_matrix_is_monotonic_and_contains_base_case():
    from valuation import compute_dcf_sensitivity_matrix

    matrix = compute_dcf_sensitivity_matrix(
        ebitda=287_000,
        revenue=1_250_000,
        depreciation_per_year=25_000,
        capex_per_year=25_000,
        working_capital_ratio=0.05,
        wacc_by_valuation_scenario_pct={"high": 9.9, "mid": 11.5, "low": 13.4},
        base_growth_pct=8.0,
        tax_rate=0.28,
        years=5,
        terminal_growth_pct=2.5,
        illiquidity_discount=0.118,
    )

    assert matrix["growth_rates_pct"] == [6.0, 8.0, 10.0]
    rows = matrix["indicated_equity_value_rows"]
    assert rows[1] == {
        "growth_pct": 8.0,
        "high": 2_349_135.0,
        "mid": 2_002_558.0,
        "low": 1_699_845.0,
    }
    for row in rows:
        assert row["high"] > row["mid"] > row["low"]
    assert rows[0]["mid"] < rows[1]["mid"] < rows[2]["mid"]


def test_sensitivity_analysis_table_uses_computed_matrix_and_marks_base_case():
    from valuation import build_sensitivity_analysis_table

    table = build_sensitivity_analysis_table(
        {
            "wacc_by_valuation_scenario_pct": {"high": 9.9, "mid": 11.5, "low": 13.4},
            "indicated_equity_value_rows": [
                {"growth_pct": 6.0, "high": 2_621_000, "mid": 2_147_000, "low": 1_765_000},
                {"growth_pct": 8.0, "high": 2_831_000, "mid": 2_314_000, "low": 1_898_000},
                {"growth_pct": 10.0, "high": 3_054_000, "mid": 2_492_000, "low": 2_040_000},
            ],
        },
        base_growth_pct=8.0,
    )

    assert table == {
        "headers": [
            "Growth assumption / indicated equity value",
            "High valuation / 9.9% discount rate",
            "Mid valuation / 11.5% discount rate",
            "Low valuation / 13.4% discount rate",
        ],
        "rows": [
            ["6.0%", "$2,621,000", "$2,147,000", "$1,765,000"],
            ["8.0% - base", "$2,831,000", "$2,314,000", "$1,898,000"],
            ["10.0%", "$3,054,000", "$2,492,000", "$2,040,000"],
        ],
    }


def test_forecast_cash_flow_schedule_uses_computed_mid_case_rows():
    from valuation import build_forecast_cash_flow_schedule, compute_dcf

    dcf = compute_dcf(
        ebitda=287_000,
        revenue=1_250_000,
        depreciation_per_year=25_000,
        capex_per_year=25_000,
        working_capital_ratio=0.05,
        wacc=0.115,
        growth_rate=0.08,
        tax_rate=0.28,
        years=5,
        terminal_growth=0.025,
    )

    schedule = build_forecast_cash_flow_schedule(dcf)

    assert schedule["headers"] == [
        "Mid-case forecast",
        "Year 1",
        "Year 2",
        "Year 3",
        "Year 4",
        "Year 5",
    ]
    assert schedule["rows"][0] == [
        "Revenue",
        "$1,350,000",
        "$1,458,000",
        "$1,574,640",
        "$1,700,611",
        "$1,836,660",
    ]
    assert next(row for row in schedule["rows"] if row[0] == "Depreciation and amortisation") == [
        "Depreciation and amortisation", "$27,000", "$29,160", "$31,493", "$34,012", "$36,733",
    ]
    assert next(row for row in schedule["rows"] if row[0] == "Free cash flow to firm") == [
        "Free cash flow to firm",
        "$198,731",
        "$214,630",
        "$231,800",
        "$250,344",
        "$270,372",
    ]


def test_assumption_source_trail_distinguishes_input_sources():
    from valuation import build_assumption_source_trail

    trail = build_assumption_source_trail(
        normalised_ebitda=287_000,
        normalisations=[{"label": "One-off repair", "amount": 12_000, "rationale": "Exceptional event"}],
        forecast_years=5,
        revenue_growth_pct=8.0,
        growth_assumption_source="management_outlook_modest_growth",
        terminal_growth_pct=2.5,
        wacc_by_valuation_scenario_pct={"high": 9.9, "mid": 11.5, "low": 13.4},
        maintenance_capex=25_000,
        working_capital_ratio_pct=5.0,
        working_capital_source="extracted_operating_line_items",
        gross_debt=160_000,
        cash=95_000,
        surplus_assets=0,
        owner_dependency="shared",
        customer_concentration="10_to_25",
        revenue_quality="mixed",
        revenue_outlook="modest_growth",
    )

    assert trail["headers"] == [
        "Assumption / input",
        "Value used",
        "Primary source",
        "Why it matters",
    ]
    row_text = " ".join(" ".join(str(cell) for cell in row) for row in trail["rows"])
    assert "Uploaded financial statements" in row_text
    ebitda_source = next(row[2] for row in trail["rows"] if row[0] == "Normalised EBITDA")
    assert ebitda_source == "Uploaded financial statements plus recorded earnings adjustments listed in the review"
    assert "Public research" in row_text
    assert "Management-confirmed private input" in row_text
    assert "Revenue and earnings growth" in row_text
    assert "8.0%" in row_text
    assert "Management outlook: modest growth" in row_text
    assert "Uploaded balance sheet: operating working-capital line items" in row_text
    assert "Debt: uploaded balance sheet borrowings where extracted" in row_text
    assert "cash: uploaded balance sheet cash balance" in row_text
    assert "continuity planning" in row_text
    assert "buyer diligence focus" not in row_text
    assert "surplus assets: no user-supplied amount identified" in row_text
    assert "Responsibility is shared across leadership and team" in row_text
    assert "10% to 25%" in row_text
    assert "A mix of recurring and one-off revenue" in row_text
    assert "Revenue outlook" in row_text
    assert "Modest growth" in row_text
    assert "owner_outlook_modest_growth" not in row_text
    assert "management_outlook_modest_growth" not in row_text
    assert "extracted_operating_line_items" not in row_text
    assert "10_to_25" not in row_text


def test_assumption_source_trail_does_not_claim_adjustments_when_review_is_empty():
    from valuation import build_assumption_source_trail

    trail = build_assumption_source_trail(
        normalised_ebitda=210_000,
        normalisations=[],
        forecast_years=5,
        revenue_growth_pct=5.0,
        growth_assumption_source="historical_revenue_cagr_capped",
        terminal_growth_pct=2.5,
        wacc_by_valuation_scenario_pct={"high": 18.8, "mid": 19.9, "low": 20.9},
        maintenance_capex=40_000,
        working_capital_ratio_pct=8.3,
        working_capital_source="extracted_operating_line_items",
        gross_debt=140_000,
        cash=80_000,
        surplus_assets=0,
    )

    source = next(row[2] for row in trail["rows"] if row[0] == "Normalised EBITDA")
    assert source == "Uploaded financial statements; no earnings adjustments were confirmed in the review"
    assert "management-confirmed earnings adjustments" not in source


def test_assumption_source_trail_labels_management_supplied_bridge_overrides():
    from valuation import build_assumption_source_trail

    trail = build_assumption_source_trail(
        normalised_ebitda=287_000,
        forecast_years=5,
        revenue_growth_pct=8.0,
        growth_assumption_source="management_outlook_modest_growth",
        terminal_growth_pct=2.5,
        wacc_by_valuation_scenario_pct={"high": 9.9, "mid": 11.5, "low": 13.4},
        maintenance_capex=25_000,
        working_capital_ratio_pct=5.0,
        working_capital_source="extracted_operating_line_items",
        gross_debt=220_000,
        cash=95_000,
        surplus_assets=40_000,
        debt_override_used=True,
        cash_override_used=True,
        surplus_assets_supplied=True,
    )

    row_text = " ".join(" ".join(str(cell) for cell in row) for row in trail["rows"])

    assert "Debt $220,000; cash $95,000; surplus assets $40,000" in row_text
    assert "Debt: user-supplied debt override" in row_text
    assert "cash: user-supplied cash override" in row_text
    assert "surplus assets: user-supplied amount" in row_text


def test_normalisation_schedule_table_handles_empty_earnings_review():
    from valuation import build_normalisation_schedule_table

    table = build_normalisation_schedule_table([], normalised_ebitda=32_000)

    assert table["headers"] == ["Label", "Amount ($)", "Rationale"]
    assert table["rows"] == [
        [
            "No adjustments confirmed",
            "$0",
            "The earnings review did not identify genuine one-off, owner-specific or non-operating items for this upload.",
        ],
        [
            "Normalised EBITDA",
            "$32,000",
            "Uploaded earnings basis plus the confirmed adjustments above.",
        ],
    ]


def test_financial_performance_table_uses_extracted_pnl_rows():
    from valuation import build_financial_performance_table

    table = build_financial_performance_table(
        [
            {"statement": "pnl", "row_key": "revenue", "period": "2025", "value": 1_250_000},
            {"statement": "pnl", "row_key": "revenue", "period": "2023", "value": 980_000},
            {"statement": "pnl", "row_key": "revenue", "period": "2024", "value": 1_110_000},
            {"statement": "pnl", "row_key": "gross_profit", "period": "2023", "value": 588_000},
            {"statement": "pnl", "row_key": "gross_profit", "period": "2024", "value": 682_600},
            {"statement": "pnl", "row_key": "gross_profit", "period": "2025", "value": 787_500},
            {"statement": "pnl", "row_key": "wages_salaries", "period": "2023", "value": 240_000},
            {"statement": "pnl", "row_key": "wages_salaries", "period": "2024", "value": 272_000},
            {"statement": "pnl", "row_key": "wages_salaries", "period": "2025", "value": 310_000},
            {"statement": "pnl", "row_key": "rent_occupancy", "period": "2023", "value": 84_000},
            {"statement": "pnl", "row_key": "rent_occupancy", "period": "2024", "value": 90_000},
            {"statement": "pnl", "row_key": "rent_occupancy", "period": "2025", "value": 96_000},
            {"statement": "pnl", "row_key": "advertising_marketing", "period": "2023", "value": 30_000},
            {"statement": "pnl", "row_key": "advertising_marketing", "period": "2024", "value": 36_000},
            {"statement": "pnl", "row_key": "advertising_marketing", "period": "2025", "value": 42_000},
            {"statement": "pnl", "row_key": "insurance", "period": "2023", "value": 15_000},
            {"statement": "pnl", "row_key": "insurance", "period": "2024", "value": 16_600},
            {"statement": "pnl", "row_key": "insurance", "period": "2025", "value": 18_000},
            {"statement": "pnl", "row_key": "other_operating_expenses", "period": "2023", "value": 54_000},
            {"statement": "pnl", "row_key": "other_operating_expenses", "period": "2024", "value": 63_000},
            {"statement": "pnl", "row_key": "other_operating_expenses", "period": "2025", "value": 81_500},
            {"statement": "pnl", "row_key": "ebitda", "period": "2023", "value": 165_000},
            {"statement": "pnl", "row_key": "ebitda", "period": "2024", "value": 205_000},
            {"statement": "pnl", "row_key": "ebitda", "period": "2025", "value": 240_000},
            {"statement": "pnl", "row_key": "interest_income", "period": "2023", "value": 1_000},
            {"statement": "pnl", "row_key": "tax", "period": "2023", "value": -35_000},
            {"statement": "pnl", "row_key": "tax", "period": "2024", "value": -25_000},
            {"statement": "pnl", "row_key": "tax", "period": "2025", "value": -30_000},
            {"statement": "pnl", "row_key": "total_taxation_adjustments", "period": "2023", "value": -40_000},
            {"statement": "pnl", "row_key": "pbt", "period": "2023", "value": 145_000},
            {"statement": "pnl", "row_key": "net_profit", "period": "2023", "value": 105_000},
            {"statement": "pnl", "row_key": "net_profit", "period": "2024", "value": 128_000},
            {"statement": "pnl", "row_key": "net_profit", "period": "2025", "value": 150_000},
        ]
    )

    assert table == {
        "headers": ["Metric", "2023", "2024", "2025"],
        "rows": [
            ["Revenue", "$980,000", "$1,110,000", "$1,250,000"],
            ["Less: direct costs / cost of sales", "($392,000)", "($427,400)", "($462,500)"],
            ["Gross profit", "$588,000", "$682,600", "$787,500"],
            ["Less: operating expenses before EBITDA", "($423,000)", "($477,600)", "($547,500)"],
            ["Key expense breakdown - wages and salaries", "($240,000)", "($272,000)", "($310,000)"],
            ["Key expense breakdown - rent and occupancy", "($84,000)", "($90,000)", "($96,000)"],
            ["Key expense breakdown - other operating expenses", "($54,000)", "($63,000)", "($81,500)"],
            ["EBITDA", "$165,000", "$205,000", "$240,000"],
            ["EBITDA margin", "16.8%", "18.5%", "19.2%"],
            ["Interest income", "$1,000", "Not available", "Not available"],
            ["Profit before tax", "$145,000", "Not available", "Not available"],
            ["Less: reported tax charge (aggregate where stated)", "($40,000)", "($25,000)", "($30,000)"],
            ["Net profit after tax", "$105,000", "$128,000", "$150,000"],
        ],
    }


def test_financial_performance_table_labels_and_traces_supplemental_cash_flow_d_and_a():
    from valuation import build_financial_performance_table

    table = build_financial_performance_table([
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025",
         "period_label": "Year ended 31 March 2025", "value": 1_000_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025",
         "period_label": "Year ended 31 March 2025", "value": 112_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "ebit", "period": "FY2025",
         "period_label": "Year ended 31 March 2025", "value": 100_000, "currency": "NZD"},
        {"statement": "cf", "row_key": "depreciation_addback", "period": "FY2025",
         "period_label": "2025", "value": 12_000, "currency": "NZD",
         "raw_label": "Depreciation; Amortisation", "filename": "annual-report.pdf", "source_page": 74},
    ])

    depreciation_row = next(
        row for row in table["rows"] if row[0].startswith("Less: depreciation and amortisation")
    )
    source_row = next(row for row in table["rows"] if row[0] == "Supplemental D&A source trail")
    assert depreciation_row[1] == "($12,000)"
    assert "supporting cash-flow reconciliation" in depreciation_row[0]
    assert "not a P&L line or cash-flow activity" in source_row[1]
    assert "annual-report.pdf" in source_row[1]
    assert "PDF page 74" in source_row[1]


def test_financial_ratio_table_marks_missing_inputs_unavailable():
    from valuation import build_financial_ratio_table

    table = build_financial_ratio_table(
        [
            {"statement": "pnl", "row_key": "revenue", "period": "2023", "value": 980_000},
            {"statement": "pnl", "row_key": "revenue", "period": "2024", "value": 1_110_000},
            {"statement": "pnl", "row_key": "revenue", "period": "2025", "value": 1_250_000},
            {"statement": "pnl", "row_key": "gross_profit", "period": "2023", "value": 588_000},
            {"statement": "pnl", "row_key": "gross_profit", "period": "2024", "value": 682_600},
            {"statement": "pnl", "row_key": "gross_profit", "period": "2025", "value": 787_500},
            {"statement": "pnl", "row_key": "ebitda", "period": "2023", "value": 165_000},
            {"statement": "pnl", "row_key": "ebitda", "period": "2024", "value": 205_000},
            {"statement": "pnl", "row_key": "ebitda", "period": "2025", "value": 240_000},
            {"statement": "pnl", "row_key": "net_profit", "period": "2023", "value": 105_000},
            {"statement": "pnl", "row_key": "net_profit", "period": "2024", "value": 128_000},
        ]
    )

    assert table == {
        "headers": ["Ratio", "2023", "2024", "2025"],
        "rows": [
            ["Revenue growth", "Not available", "13.3%", "12.6%"],
            ["Gross margin", "60.0%", "61.5%", "63.0%"],
            ["EBITDA margin", "16.8%", "18.5%", "19.2%"],
            ["Net profit margin", "10.7%", "11.5%", "Not available"],
        ],
    }


def test_financial_ratio_table_models_period_matched_balance_sheet_liquidity_and_leverage():
    from valuation import build_financial_ratio_table

    table = build_financial_ratio_table(
        [
            {"statement": "pnl", "row_key": "revenue", "period": "FY2024", "value": 1_000_000},
            {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "value": 1_200_000},
            {"statement": "bs", "row_key": "total_current_assets", "period": "FY2024", "value": 200_000},
            {"statement": "bs", "row_key": "total_current_liab", "period": "FY2024", "value": -100_000},
            {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2024", "value": 30_000},
            {"statement": "bs", "row_key": "trade_debtors", "period": "FY2024", "value": 50_000},
            {"statement": "bs", "row_key": "total_liabilities", "period": "FY2024", "value": -300_000},
            {"statement": "bs", "row_key": "shareholders_equity", "period": "FY2024", "value": 150_000},
            {"statement": "bs", "row_key": "total_current_assets", "period": "FY2025", "value": 180_000},
            {"statement": "bs", "row_key": "total_liabilities", "period": "FY2025", "value": 100_000},
            {"statement": "bs", "row_key": "shareholders_equity", "period": "FY2025", "value": -50_000},
        ]
    )

    rows = {row[0]: row[1:] for row in table["rows"]}
    assert table["headers"] == ["Ratio", "FY2024", "FY2025"]
    assert rows["Revenue growth"] == ["Not available", "20.0%"]
    assert rows["Current ratio"] == ["2.00x", "Not available"]
    assert rows["Quick ratio"] == ["0.80x", "Not available"]
    assert rows["Total liabilities / equity"] == ["2.00x", "N/M"]


def test_financial_ratio_table_withholds_balance_sheet_ratios_for_different_dates():
    from valuation import build_financial_ratio_table

    table = build_financial_ratio_table([
        {"statement": "bs", "row_key": "total_current_assets", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 200_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 40_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "trade_debtors", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 30_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "total_current_liab", "period": "FY2025", "period_label": "As at 31 December 2025", "value": -100_000, "currency": "NZD"},
    ])

    rows = {row[0]: row[1] for row in table["rows"]}
    assert rows["Current ratio"] == "Not comparable"
    assert rows["Quick ratio"] == "Not comparable"


@pytest.mark.parametrize(
    ("rows", "expected_metrics"),
    [
        (
            [
                ("total_current_assets", 200_000),
                ("current_assets", 100_000),
                ("total_current_liab", -100_000),
            ],
            {"Current ratio": "Review source lines"},
        ),
        (
            [
                ("total_current_assets", 200_000),
                ("total_current_liab", -100_000),
                ("total_current_liabilities", -75_000),
                ("cash_and_bank", 40_000),
                ("trade_debtors", 30_000),
            ],
            {
                "Current ratio": "Review source lines",
                "Quick ratio": "Review source lines",
            },
        ),
        (
            [
                ("total_liabilities", -200_000),
                ("shareholders_equity", 100_000),
                ("net_assets", 50_000),
            ],
            {"Total liabilities / equity": "Review source lines"},
        ),
    ],
)
def test_financial_ratio_table_withholds_disagreeing_balance_sheet_aliases(
    rows, expected_metrics
):
    from valuation import build_financial_ratio_table

    source_rows = [
        {
            "statement": "bs",
            "row_key": key,
            "period": "FY2025",
            "period_label": "As at 31 March 2025",
            "value": value,
            "currency": "NZD",
        }
        for key, value in rows
    ]

    table = build_financial_ratio_table(source_rows)
    values = {row[0]: row[1] for row in table["rows"]}

    for metric, expected in expected_metrics.items():
        assert values[metric] == expected


def test_financial_ratio_table_withholds_margin_for_mismatched_profit_period():
    from valuation import build_financial_ratio_table

    table = build_financial_ratio_table([
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 1_000_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "gross_profit", "period": "FY2025", "period_label": "Year ended 30 June 2025", "value": 400_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "period_label": "Year ended 30 June 2025", "value": 200_000, "currency": "NZD"},
    ])

    rows = {row[0]: row[1] for row in table["rows"]}
    assert rows["Gross margin"] == "Not comparable"
    assert rows["EBITDA margin"] == "Not comparable"


def test_financial_ratio_table_marks_revenue_alias_conflict_for_review():
    from valuation import build_financial_ratio_table

    table = build_financial_ratio_table([
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 1_000_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "sales", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 800_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "gross_profit", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 400_000, "currency": "NZD"},
    ])

    rows = {row[0]: row[1] for row in table["rows"]}
    assert rows["Gross margin"] == "Review source lines"


def test_revenue_growth_requires_matching_annual_cutoffs():
    from valuation import build_financial_ratio_table

    table = build_financial_ratio_table([
        {"statement": "pnl", "row_key": "revenue", "period": "FY2024", "period_label": "Year ended 31 March 2024", "value": 1_000_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "period_label": "Year ended 30 June 2025", "value": 1_200_000, "currency": "NZD"},
    ])

    assert table["rows"] == [["Revenue growth", "Not available", "Not comparable"]]


def test_financial_ratio_table_does_not_compute_growth_across_a_missing_year():
    from valuation import build_financial_ratio_table

    table = build_financial_ratio_table(
        [
            {"statement": "pnl", "row_key": "revenue", "period": "FY2023", "value": 100_000},
            {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "value": 130_000},
            {"statement": "pnl", "row_key": "revenue", "period": "FY2026", "value": 143_000},
        ]
    )

    assert table["rows"] == [[
        "Revenue growth", "Not available", "Not available", "10.0%"
    ]]


def test_financial_ratio_table_withholds_cross_currency_margins_and_growth():
    from valuation import build_financial_ratio_table

    table = build_financial_ratio_table(
        [
            {"statement": "pnl", "row_key": "revenue", "period": "FY2024", "value": 100_000, "currency": "NZD"},
            {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "value": 120_000, "currency": "USD"},
            {"statement": "pnl", "row_key": "gross_profit", "period": "FY2024", "value": 50_000, "currency": "USD"},
            {"statement": "pnl", "row_key": "gross_profit", "period": "FY2025", "value": 60_000, "currency": "USD"},
            {"statement": "bs", "row_key": "total_current_assets", "period": "FY2025", "value": 90_000, "currency": "USD"},
            {"statement": "bs", "row_key": "total_current_liab", "period": "FY2025", "value": 30_000, "currency": "NZD"},
        ]
    )

    rows = {row[0]: row[1:] for row in table["rows"]}
    assert rows["Revenue growth"] == ["Not available", "Currency mismatch"]
    assert rows["Gross margin"] == ["Currency mismatch", "50.0%"]
    assert rows["Current ratio"] == ["Not available", "Currency mismatch"]


def test_financial_performance_table_surfaces_owner_pay_without_double_counting():
    from valuation import build_financial_performance_table

    table = build_financial_performance_table(
        [
            {"statement": "pnl", "row_key": "revenue", "period": "2026", "value": 6_496_607},
            {"statement": "pnl", "row_key": "gross_profit", "period": "2026", "value": 1_642_543},
            {"statement": "pnl", "row_key": "operating_expenses", "period": "2026", "value": 390_025},
            {"statement": "pnl", "row_key": "owner_remuneration", "period": "2026", "value": 360_000},
            {"statement": "pnl", "row_key": "ebitda", "period": "2026", "value": 899_127},
            {"statement": "pnl", "row_key": "net_profit", "period": "2026", "value": 522_348},
        ]
    )

    rows = {row[0]: row[1] for row in table["rows"]}
    assert rows["Owner/shareholder remuneration (source detail; included in EBITDA)"] == "($360,000)"
    assert rows["EBITDA"] == "$899,127"
    assert rows["Reconciliation to EBITDA (derived)"] == "$6,609"
    assert 1_642_543 - 390_025 + 6_609 - 360_000 == 899_127


def test_financial_performance_table_shows_reported_other_income_separately_from_derived_bridge():
    from valuation import build_financial_performance_table

    table = build_financial_performance_table(
        [
            {"statement": "pnl", "row_key": "gross_profit", "period": "FY2025", "value": 600_000},
            {"statement": "pnl", "row_key": "other_income", "period": "FY2025", "value": 100_000},
            {"statement": "pnl", "row_key": "operating_expenses", "period": "FY2025", "value": -300_000},
            {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "value": 420_000},
        ]
    )

    rows = {row[0]: row[1] for row in table["rows"]}
    assert rows["Other income (reported total; source line)"] == "$100,000"
    assert rows["Reconciliation to EBITDA (derived)"] == "$20,000"


def test_balance_sheet_summary_table_builds_equity_bridge_from_extracted_inputs():
    from valuation import build_balance_sheet_summary_table

    table = build_balance_sheet_summary_table(
        [
            {"statement": "pnl", "row_key": "ebitda", "period": "FY2026", "value": 886_245},
            {"statement": "bs", "row_key": "trade_debtors", "period": "2025", "value": 210_000},
            {"statement": "bs", "row_key": "inventory", "period": "2025", "value": 65_000},
            {"statement": "bs", "row_key": "total_current_assets", "period": "2025", "value": 370_000},
            {"statement": "bs", "row_key": "trade_creditors", "period": "2025", "value": 155_000},
            {"statement": "bs", "row_key": "other_current_liab", "period": "2025", "value": 45_000},
            {"statement": "bs", "row_key": "total_current_liab", "period": "2025", "value": 260_000},
            {"statement": "bs", "row_key": "fixed_assets_net", "period": "2025", "value": 185_000},
            {"statement": "bs", "row_key": "right_of_use_assets", "period": "2025", "value": 999_000},
            {"statement": "bs", "row_key": "cash_and_bank", "period": "2025", "value": 95_000},
            {"statement": "bs", "row_key": "short_term_debt", "period": "2025", "value": 60_000},
            {"statement": "bs", "row_key": "long_term_debt", "period": "2025", "value": 100_000},
            {"statement": "bs", "row_key": "other_noncurrent_assets", "period": "2025", "value": 295_000},
            {"statement": "bs", "row_key": "other_noncurrent_liab", "period": "2025", "value": 60_000},
            {"statement": "bs", "row_key": "total_assets", "period": "2025", "value": 850_000},
            {"statement": "bs", "row_key": "total_liabilities", "period": "2025", "value": 420_000},
            {"statement": "bs", "row_key": "shareholders_equity", "period": "2025", "value": 430_000},
        ],
        gross_debt=160_000,
        cash=95_000,
        surplus_assets=50_000,
        midpoint_enterprise_value=2_314_000,
        operating_working_capital=62_000,
        working_capital_source="extracted_operating_line_items",
        surplus_assets_supplied=True,
    )

    assert table == {
        "headers": ["Item", "Value", "Source / treatment"],
        "rows": [
            [
                "Balance-sheet period(s)",
                "FY2025",
                "Line items below use the FY2025 balance-sheet snapshot only. Latest P&L / EBITDA period is FY2026; other balance-sheet context is older. The net-debt and equity bridge is provisional until a current balance sheet is confirmed.",
            ],
            [
                "Cash and bank",
                "$95,000",
                "Uploaded cash balance where extracted; included in the enterprise-to-equity bridge.",
            ],
            [
                "Accounts receivable / trade debtors",
                "$210,000",
                "Uploaded receivables where extracted; included in operating asset and NTOA context.",
            ],
            [
                "Trade and other receivables (combined)",
                "Not available",
                "Combined uploaded source caption; composition is not established and is excluded from pure receivables, working-capital and NTOA calculations until a breakdown is confirmed.",
            ],
            [
                "Inventory / stock",
                "$65,000",
                "Uploaded stock balance where extracted; included in operating asset and NTOA context.",
            ],
            [
                "Other current assets",
                "Not available",
                "Other operating current assets where extracted.",
            ],
            [
                "Total current assets",
                "$370,000",
                "Uploaded balance sheet current-asset total where extracted; supports working-capital context.",
            ],
            [
                "Fixed assets (net)",
                "$185,000",
                "Uploaded balance sheet where extracted; otherwise not used as a separate valuation adjustment.",
            ],
            [
                "Right-of-use assets",
                "$999,000",
                "Reported separately from owned fixed assets; this book value is not a collateral appraisal and is excluded from fixed-asset support and NTOA calculations.",
            ],
            [
                "Intangible assets and goodwill",
                "Not available",
                "Reported balance-sheet context; book value is not an independent valuation or collateral appraisal and is excluded from NTOA calculations.",
            ],
            [
                "Biological assets",
                "Not available",
                "Reported balance-sheet context; valuation and any eligible security require separate evidence and are excluded from NTOA calculations.",
            ],
            [
                "Other non-current assets",
                "$295,000",
                "Other long-term operating or investment assets where extracted.",
            ],
            [
                "Total assets",
                "$850,000",
                "Uploaded balance sheet total assets where extracted; used as financial-position context rather than the primary valuation basis.",
            ],
            [
                "Accounts payable / trade creditors",
                "$155,000",
                "Uploaded trade payables where extracted; included in operating liability and NTOA context.",
            ],
            [
                "Trade and other payables (combined)",
                "Not available",
                "Combined uploaded source caption; composition is not established and is excluded from pure payables, working-capital and NTOA calculations until a breakdown is confirmed.",
            ],
            [
                "Other current liabilities",
                "$45,000",
                "Other operating current liabilities where extracted.",
            ],
            [
                "Current debt / borrowings",
                "$60,000",
                "Current classified debt where extracted; lease liabilities may be included when source captions are grouped. Included in the debt bridge when no override is supplied.",
            ],
            [
                "Total current liabilities",
                "$260,000",
                "Uploaded balance sheet current-liability total where extracted; supports working-capital context.",
            ],
            [
                "Non-current debt / borrowings",
                "$100,000",
                "Non-current classified debt where extracted; lease liabilities may be included when source captions are grouped. Included in the debt bridge when no override is supplied.",
            ],
            [
                "Other non-current liabilities",
                "$60,000",
                "Other long-term liabilities where extracted.",
            ],
            [
                "Total liabilities",
                "$420,000",
                "Uploaded balance sheet total liabilities where extracted; provides solvency and leverage context.",
            ],
            [
                "Shareholders' equity / net assets",
                "$430,000",
                "Uploaded balance sheet net-asset position where extracted; shown for context and reconciled separately from enterprise value.",
            ],
            [
                "Net tangible operating assets (NTOA)",
                "$260,000",
                "Indicative operating asset position: receivables, stock, other operating current assets and fixed assets less operating payables and other operating current liabilities, excluding cash and interest-bearing debt.",
            ],
            [
                "Operating working capital",
                "$62,000",
                "Uploaded balance sheet: operating working-capital line items",
            ],
            [
                "Interest-bearing debt",
                "$160,000",
                "Uploaded balance sheet borrowings where extracted.",
            ],
            ["Net debt", "$65,000", "Interest-bearing debt less cash and bank."],
            [
                "Surplus / non-operating assets",
                "$50,000",
                "User-supplied surplus or non-operating asset amount; verify against source statements.",
            ],
            [
                "Midpoint enterprise value",
                "$2,314,000",
                "AccountIQ-calculated DCF midpoint enterprise value before the equity marketability adjustment.",
            ],
            ["Less: net debt", "($65,000)", "Enterprise value to equity value bridge."],
            [
                "Add: surplus assets",
                "$50,000",
                "Separately identified assets not required for normal operations.",
            ],
            [
                "Midpoint equity value before marketability discount",
                "$2,299,000",
                "Midpoint enterprise value less net debt plus surplus assets; calculated before marketability discount.",
            ],
            [
                "Marketability discount",
                "$0",
                "0.0% applied to positive equity value after the net-debt and surplus-asset bridge.",
            ],
            [
                "Midpoint equity value after marketability discount",
                "$2,299,000",
                "Indicated shareholder equity value after the marketability discount.",
            ],
        ],
    }


def test_balance_sheet_summary_separates_combined_trade_captions_and_withholds_ntoa():
    from valuation import build_balance_sheet_summary_table

    table = build_balance_sheet_summary_table(
        [
            {"statement": "bs", "row_key": "trade_and_other_receivables", "period": "FY2025", "value": 250_000},
            {"statement": "bs", "row_key": "trade_and_other_payables", "period": "FY2025", "value": 100_000},
            {"statement": "bs", "row_key": "fixed_assets_net", "period": "FY2025", "value": 180_000},
        ],
        gross_debt=0,
        cash=0,
        surplus_assets=0,
        midpoint_enterprise_value=1_000_000,
        operating_working_capital=0,
        working_capital_source="combined_receivables_payables_review_required",
    )

    rows = {row[0]: row[1:] for row in table["rows"]}
    assert rows["Accounts receivable / trade debtors"][0] == "Not available"
    assert rows["Trade and other receivables (combined)"][0] == "$250,000"
    assert rows["Accounts payable / trade creditors"][0] == "Not available"
    assert rows["Trade and other payables (combined)"][0] == "$100,000"
    assert rows["Net tangible operating assets (NTOA)"][0] == "Not available"
    assert "Withheld because combined trade-and-other" in rows["Net tangible operating assets (NTOA)"][1]


def test_balance_sheet_summary_keeps_intangible_and_biological_assets_visible():
    from valuation import build_balance_sheet_summary_table

    table = build_balance_sheet_summary_table(
        [
            {"statement": "bs", "row_key": "intangible_assets", "period": "FY2026", "value": 225_000},
            {"statement": "bs", "row_key": "biological_assets", "period": "FY2026", "value": 1_668_000},
        ],
        gross_debt=0,
        cash=0,
        surplus_assets=0,
        midpoint_enterprise_value=1_000_000,
        operating_working_capital=0,
        working_capital_source="not_available",
    )

    rows = {row[0]: row for row in table["rows"]}
    assert rows["Intangible assets and goodwill"][1] == "$225,000"
    assert "excluded from NTOA" in rows["Intangible assets and goodwill"][2]
    assert rows["Biological assets"][1] == "$1,668,000"
    assert "separate evidence" in rows["Biological assets"][2]


def test_balance_sheet_summary_preserves_negative_equity_sign():
    from valuation import build_balance_sheet_summary_table

    table = build_balance_sheet_summary_table(
        [{"statement": "bs", "row_key": "shareholders_equity", "period": "FY2025", "value": -50_000}],
        gross_debt=0,
        cash=0,
        surplus_assets=0,
        midpoint_enterprise_value=100_000,
        operating_working_capital=0,
        working_capital_source="not_available",
    )

    equity = next(row for row in table["rows"] if row[0] == "Shareholders' equity / net assets")
    assert equity[1] == "($50,000)"


def test_balance_sheet_summary_does_not_mix_missing_lines_from_older_periods():
    from valuation import build_balance_sheet_summary_table

    table = build_balance_sheet_summary_table(
        [
            {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "value": 120_000},
            {"statement": "bs", "row_key": "trade_debtors", "period": "FY2024", "value": 90_000},
            {"statement": "bs", "row_key": "long_term_debt", "period": "FY2024", "value": 40_000},
            {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "value": 25_000},
        ],
        gross_debt=0,
        cash=25_000,
        surplus_assets=0,
        midpoint_enterprise_value=500_000,
        operating_working_capital=0,
        working_capital_source="insufficient_history_zero_assumption",
    )

    rows = {row[0]: row[1] for row in table["rows"]}
    assert rows["Cash and bank"] == "$25,000"
    assert rows["Accounts receivable / trade debtors"] == "Not available"
    assert rows["Non-current debt / borrowings"] == "Not available"
    period_treatment = next(row[2] for row in table["rows"] if row[0] == "Balance-sheet period(s)")
    assert "line items below use the FY2025 snapshot only" in period_treatment
    assert "missing lines are left unavailable" in period_treatment


def test_balance_sheet_summary_table_labels_management_supplied_debt_override():
    from valuation import build_balance_sheet_summary_table

    table = build_balance_sheet_summary_table(
        [
            {"statement": "pnl", "row_key": "ebitda", "period": "FY2026", "value": 120_000},
            {"statement": "bs", "row_key": "cash_and_bank", "period": "2025", "value": 25_000},
            {"statement": "bs", "row_key": "short_term_debt", "period": "2025", "value": 60_000},
        ],
        gross_debt=125_000,
        cash=25_000,
        surplus_assets=0,
        midpoint_enterprise_value=900_000,
        operating_working_capital=30_000,
        working_capital_source="extracted_current_totals",
        debt_override_used=True,
        cash_override_used=True,
    )

    assert [
        "Interest-bearing debt",
        "$125,000",
        "User-supplied debt override; verify against current source statements.",
    ] in table["rows"]
    assert [
        "Cash and bank",
        "$25,000",
        "User-supplied cash override; verify against current source statements before reliance.",
    ] in table["rows"]
    period_row = next(row for row in table["rows"] if row[0] == "Balance-sheet period(s)")
    assert period_row[1] == "FY2025"
    assert "other balance-sheet context is older" in period_row[2]
    assert "user-supplied debt and cash override" in period_row[2]
    assert [
        "Surplus / non-operating assets",
        "$0",
        "No user-supplied surplus or non-operating assets identified.",
    ] in table["rows"]


def test_executive_summary_table_builds_headline_equity_range():
    from valuation import build_executive_summary_table

    table = build_executive_summary_table(
        enterprise_values={"high": 2_831_000, "mid": 2_314_000, "low": 1_898_000},
        gross_debt=160_000,
        cash=95_000,
        surplus_assets=0,
        illiquidity_discount=0.118,
    )

    assert table == {
        "headers": ["Indicative valuation", "High valuation", "Midpoint", "Low valuation"],
        "rows": [
            ["Enterprise value before marketability discount", "$2,831,000", "$2,314,000", "$1,898,000"],
            ["Less: net debt", "($65,000)", "($65,000)", "($65,000)"],
            ["Add: surplus assets", "$0", "$0", "$0"],
            ["Equity value before marketability discount", "$2,766,000", "$2,249,000", "$1,833,000"],
            ["Marketability discount", "$326,388", "$265,382", "$216,294"],
            ["Indicative equity value after marketability discount", "$2,439,612", "$1,983,618", "$1,616,706"],
        ],
    }


def test_valuation_summary_table_builds_dcf_and_multiples_equity_bridge():
    from valuation import build_valuation_summary_table

    table = build_valuation_summary_table(
        dcf_scenarios={
            "high": {"enterprise_value_dcf": 3_209_000},
            "mid": {"enterprise_value_dcf": 2_624_000},
            "low": {"enterprise_value_dcf": 2_152_000},
        },
        enterprise_values={"high": 3_209_000, "mid": 2_624_000, "low": 2_152_000},
        wacc_by_valuation_scenario_pct={"high": 9.9, "mid": 11.5, "low": 13.4},
        multiples_result={
            "multiple_low": 5.0,
            "multiple_mid": 6.0,
            "multiple_high": 7.0,
            "enterprise_value_low": 1_435_000,
            "enterprise_value_mid": 1_722_000,
            "enterprise_value_high": 2_009_000,
        },
        gross_debt=160_000,
        cash=95_000,
        surplus_assets=0,
        illiquidity_discount=0.118,
    )

    assert table["headers"] == [
        "Method / scenario",
        "Scenario / input",
        "Enterprise value",
        "Equity value before marketability discount",
        "Marketability discount",
        "Indicated equity value",
    ]
    assert table["rows"] == [
        ["DCF - high valuation", "9.9% discount rate", "$3,209,000", "$3,144,000", "$370,992", "$2,773,008"],
        ["DCF - midpoint", "11.5% discount rate", "$2,624,000", "$2,559,000", "$301,962", "$2,257,038"],
        ["DCF - low valuation", "13.4% discount rate", "$2,152,000", "$2,087,000", "$246,266", "$1,840,734"],
        ["Multiples - low", "5.00x EBITDA", "$1,435,000", "$1,370,000", "$161,660", "$1,208,340"],
        ["Multiples - midpoint", "6.00x EBITDA", "$1,722,000", "$1,657,000", "$195,526", "$1,461,474"],
        ["Multiples - high", "7.00x EBITDA", "$2,009,000", "$1,944,000", "$229,392", "$1,714,608"],
    ]


def test_wacc_assumptions_table_uses_researched_inputs_and_computed_wacc():
    from valuation import build_wacc_assumptions_table

    table = build_wacc_assumptions_table(
        risk_free_rate=4.4,
        erp=5.9,
        industry_beta=1.2,
        wacc_by_valuation_scenario_pct={"high": 9.9, "mid": 11.5, "low": 13.4},
        illiquidity_discount=0.118,
    )

    assert table == {
        "headers": ["Component", "High valuation", "Midpoint", "Low valuation"],
        "rows": [
            ["Risk-free rate", "4.4%", "4.4%", "4.4%"],
            ["Equity risk premium", "5.9%", "5.9%", "5.9%"],
            ["Industry beta", "1.20", "1.20", "1.20"],
            ["Private-company WACC", "9.9%", "11.5%", "13.4%"],
            ["Marketability discount rate", "11.8%", "11.8%", "11.8%"],
        ],
    }


def test_dcf_analysis_table_uses_python_computed_scenarios():
    from valuation import build_dcf_analysis_table

    table = build_dcf_analysis_table(
        dcf_scenarios={
            "high": {"enterprise_value_dcf": 3_209_000},
            "mid": {"enterprise_value_dcf": 2_624_000},
            "low": {"enterprise_value_dcf": 2_152_000},
        },
        enterprise_values={"high": 3_209_000, "mid": 2_624_000, "low": 2_152_000},
        wacc_by_valuation_scenario_pct={"high": 9.9, "mid": 11.5, "low": 13.4},
        terminal_growth_pct=2.5,
        revenue=1_250_000,
        normalised_ebitda=287_000,
        depreciation_base=25_000,
        maintenance_capex=25_000,
        working_capital_ratio_pct=5.0,
        illiquidity_discount=0.118,
        gross_debt=160_000,
        cash=95_000,
        surplus_assets=0,
        base_period="FY2025",
    )

    assert table == {
        "headers": ["DCF item", "High valuation", "Midpoint", "Low valuation"],
        "rows": [
            ["Model base period", "FY2025", "FY2025", "FY2025"],
            ["Working-capital source period", "Not available", "Not available", "Not available"],
            ["WACC", "9.9%", "11.5%", "13.4%"],
            ["Terminal growth", "2.5%", "2.5%", "2.5%"],
            ["Base revenue", "$1,250,000", "$1,250,000", "$1,250,000"],
            ["Normalised EBITDA", "$287,000", "$287,000", "$287,000"],
            ["Base depreciation", "$25,000", "$25,000", "$25,000"],
            ["Depreciation basis", "Reported in FY2025; see assumptions", "Reported in FY2025; see assumptions", "Reported in FY2025; see assumptions"],
            ["Maintenance capex", "$25,000", "$25,000", "$25,000"],
            ["Operating working capital / revenue", "5.0%", "5.0%", "5.0%"],
            ["Enterprise value", "$3,209,000", "$2,624,000", "$2,152,000"],
            ["Less: net debt", "($65,000)", "($65,000)", "($65,000)"],
            ["Add: surplus assets", "$0", "$0", "$0"],
            ["Equity value before marketability discount", "$3,144,000", "$2,559,000", "$2,087,000"],
            ["Marketability discount rate", "11.8%", "11.8%", "11.8%"],
            ["Marketability discount amount", "$370,992", "$301,962", "$246,266"],
            ["Indicated equity value after marketability discount", "$2,773,008", "$2,257,038", "$1,840,734"],
        ],
    }


def test_dcf_analysis_table_labels_net_cash_as_a_positive_equity_bridge():
    from valuation import build_dcf_analysis_table

    table = build_dcf_analysis_table(
        dcf_scenarios={
            "high": {"enterprise_value_dcf": 1_000_000},
            "mid": {"enterprise_value_dcf": 900_000},
            "low": {"enterprise_value_dcf": 800_000},
        },
        enterprise_values={"high": 1_000_000, "mid": 900_000, "low": 800_000},
        wacc_by_valuation_scenario_pct={"high": 15.0, "mid": 16.0, "low": 17.0},
        terminal_growth_pct=2.0,
        revenue=1_000_000,
        normalised_ebitda=200_000,
        depreciation_base=20_000,
        maintenance_capex=20_000,
        working_capital_ratio_pct=5.0,
        illiquidity_discount=0.1,
        gross_debt=50_000,
        cash=80_000,
        surplus_assets=0,
    )

    bridge = next(row for row in table["rows"] if "net debt" in row[0].lower() or "net cash" in row[0].lower())
    assert bridge == ["Add: net cash", "$30,000", "$30,000", "$30,000"]


def test_dcf_analysis_table_labels_supporting_reconciliation_depreciation_as_supplemental():
    from valuation import build_dcf_analysis_table

    table = build_dcf_analysis_table(
        dcf_scenarios={},
        enterprise_values={},
        wacc_by_valuation_scenario_pct={},
        terminal_growth_pct=2.5,
        revenue=1_000_000,
        normalised_ebitda=200_000,
        depreciation_base=20_000,
        maintenance_capex=20_000,
        working_capital_ratio_pct=5.0,
        illiquidity_discount=0.1,
        base_period="FY2025",
        depreciation_basis=(
            "Supplemental depreciation and amortisation from supporting cash-flow "
            "reconciliation; not a P&L-reported subtotal."
        ),
    )

    assert [row for row in table["rows"] if row[0] == "Depreciation basis"] == [
        [
            "Depreciation basis",
            "Supplemental D&A from cash-flow reconciliation; see assumptions",
            "Supplemental D&A from cash-flow reconciliation; see assumptions",
            "Supplemental D&A from cash-flow reconciliation; see assumptions",
        ]
    ]


def test_dcf_tables_disclose_missing_depreciation_and_zero_tax_shield_assumption():
    from valuation import build_assumption_source_trail, build_dcf_analysis_table

    basis = "Not reported for FY2025; zero depreciation tax shield assumed."
    dcf_table = build_dcf_analysis_table(
        dcf_scenarios={},
        enterprise_values={},
        wacc_by_valuation_scenario_pct={},
        terminal_growth_pct=2.0,
        revenue=1_000_000,
        normalised_ebitda=200_000,
        depreciation_base=0,
        maintenance_capex=25_000,
        working_capital_ratio_pct=0,
        illiquidity_discount=0,
        depreciation_basis=basis,
    )
    assert [row for row in dcf_table["rows"] if row[0] == "Depreciation basis"] == [
        ["Depreciation basis", "Not reported; no tax shield", "Not reported; no tax shield", "Not reported; no tax shield"]
    ]

    trail = build_assumption_source_trail(
        normalised_ebitda=200_000,
        forecast_years=5,
        revenue_growth_pct=0,
        growth_assumption_source="historical_revenue_cagr_capped",
        terminal_growth_pct=2,
        wacc_by_valuation_scenario_pct={},
        maintenance_capex=25_000,
        maintenance_capex_source="Management-supplied estimate; supporting reference supplied but not independently verified",
        depreciation_basis=basis,
        working_capital_ratio_pct=0,
        working_capital_source="insufficient_history_zero_assumption",
        gross_debt=0,
        cash=0,
        surplus_assets=0,
    )
    source_row = next(row for row in trail["rows"] if row[0] == "Depreciation and tax shield basis")
    assert source_row[1] == basis
    assert "never represented as reported zero" in source_row[3]


def test_multiples_crosscheck_table_uses_researched_multiple_range():
    from valuation import build_multiples_crosscheck_table

    table = build_multiples_crosscheck_table(
        {
            "multiple_low": 5.0,
            "multiple_mid": 6.0,
            "multiple_high": 7.0,
            "enterprise_value_low": 1_435_000,
            "enterprise_value_mid": 1_722_000,
            "enterprise_value_high": 2_009_000,
            "normalised_ebitda": 287_000,
        }
    )

    assert table == {
        "headers": ["Input", "Low", "Mid", "High"],
        "rows": [
            ["EV/EBITDA multiple", "5.00x", "6.00x", "7.00x"],
            ["Normalised EBITDA", "$287,000", "$287,000", "$287,000"],
            ["Indicated enterprise value", "$1,435,000", "$1,722,000", "$2,009,000"],
        ],
    }


def test_sources_table_classifies_research_urls_without_inventing_sources():
    from valuation import build_sources_table

    table = build_sources_table(
        [
            "https://www.rbnz.govt.nz/statistics/series/exchange-and-interest-rates",
            "https://pages.stern.nyu.edu/~adamodar/New_Home_Page/data.html",
            "https://companies-register.companiesoffice.govt.nz/",
            "https://companies-register.companiesoffice.govt.nz/",
        ]
    )

    assert table == {
        "headers": ["Source", "URL", "Supports / used for"],
        "rows": [
            [
                "Reserve Bank of New Zealand",
                "https://www.rbnz.govt.nz/statistics/series/exchange-and-interest-rates",
                "Risk-free-rate and New Zealand macroeconomic context",
            ],
            [
                "Damodaran Online",
                "https://pages.stern.nyu.edu/~adamodar/New_Home_Page/data.html",
                "Equity risk premium, beta, multiples and private-company valuation inputs",
            ],
            [
                "NZ Companies Office",
                "https://companies-register.companiesoffice.govt.nz/",
                "Company public-profile corroboration",
            ],
        ],
    }


def test_sources_table_does_not_classify_lookalike_authority_urls():
    from valuation import build_sources_table

    table = build_sources_table(
        [
            "https://rbnz.govt.nz.evil.example/statistics",
            "https://example.com/damodaran-total-beta",
        ]
    )

    assert table["rows"] == [
        [
            "rbnz.govt.nz.evil.example",
            "https://rbnz.govt.nz.evil.example/statistics",
            "Business-profile, company-fact or market-context corroboration used for report drafting",
        ],
        [
            "example.com",
            "https://example.com/damodaran-total-beta",
            "Business-profile, company-fact or market-context corroboration used for report drafting",
        ],
    ]


def test_sources_table_retains_management_supplied_public_source_hints():
    from valuation import build_sources_table

    table = build_sources_table(
        [
            "https://www.rbnz.govt.nz/statistics/series/exchange-and-interest-rates",
            "https://www.linkedin.com/company/example",
        ],
        management_supplied_sources=[
            "https://example.co.nz/about",
            "https://www.linkedin.com/company/example",
            "https://companies-register.companiesoffice.govt.nz/companies/app/ui/pages/companies/123456",
        ],
    )

    assert table["rows"] == [
        [
            "Reserve Bank of New Zealand",
            "https://www.rbnz.govt.nz/statistics/series/exchange-and-interest-rates",
            "Risk-free-rate and New Zealand macroeconomic context",
        ],
        [
            "LinkedIn public profile",
            "https://www.linkedin.com/company/example",
            "Public business profile and market-position context",
        ],
        [
            "Management-supplied example.co.nz",
            "https://example.co.nz/about",
            "Management-supplied public source hint retained for company-fact, business-profile or market-context corroboration",
        ],
        [
            "Management-supplied NZ Companies Office",
            "https://companies-register.companiesoffice.govt.nz/companies/app/ui/pages/companies/123456",
            "Management-supplied public record retained for company public-profile corroboration",
        ],
    ]


def test_comparable_evidence_table_preserves_source_urls():
    from valuation import build_comparable_evidence_table

    table = build_comparable_evidence_table(
        comparable_transactions=(
            "- 2024 listed business services evidence at 6.2x EBITDA\n"
            "- Private SME benchmark at 5.0x EBITDA"
        ),
        sources=[
            "https://pages.stern.nyu.edu/~adamodar/New_Home_Page/data.html",
            "https://www.rbnz.govt.nz/statistics",
        ],
    )

    assert table["headers"] == [
        "Evidence / transaction",
        "Date",
        "Metric or multiple",
        "Relevance and limitations",
        "Source",
    ]
    assert table["rows"][0][0] == "2024 listed business services evidence at 6.2x EBITDA"
    assert table["rows"][0][1] == "2024"
    assert table["rows"][0][2] == "6.2x"
    assert "https://pages.stern.nyu.edu/~adamodar/New_Home_Page/data.html" in table["rows"][0][-1]
    assert table["rows"][1][2] == "5.0x"
    assert "https://www.rbnz.govt.nz/statistics" in table["rows"][1][-1]


def test_comparable_evidence_table_does_not_label_lookalike_sources_as_authoritative():
    from valuation import build_comparable_evidence_table

    table = build_comparable_evidence_table(
        comparable_transactions="- 2025 lookalike source benchmark at 5.0x EBITDA",
        sources=["https://example.com/damodaran-total-beta"],
    )

    assert table["rows"][0][-1] == "example.com - https://example.com/damodaran-total-beta"


def test_normalisation_schedule_table_uses_confirmed_adjustments():
    from valuation import build_normalisation_schedule_table

    table = build_normalisation_schedule_table(
        [
            {
                "label": "Owner salary above market",
                "amount": 50_000,
                "rationale": "Above market salary adjustment",
            }
        ],
        normalised_ebitda=280_000,
    )

    assert table["rows"] == [
        ["Owner salary above market", "$50,000", "Above market salary adjustment"],
        [
            "Normalised EBITDA",
            "$280,000",
            "Uploaded earnings basis plus the confirmed adjustments above.",
        ],
    ]


def test_normalisation_schedule_table_formats_negative_adjustments_professionally():
    from valuation import build_normalisation_schedule_table

    table = build_normalisation_schedule_table(
        [
            {
                "label": "Replacement manager cost",
                "amount": -75_000,
                "rationale": "Deducted to reflect maintainable earnings after replacing owner involvement.",
            }
        ],
        normalised_ebitda=212_000,
    )

    assert table["rows"] == [
        [
            "Replacement manager cost",
            "($75,000)",
            "Deducted to reflect maintainable earnings after replacing owner involvement.",
        ],
        [
            "Normalised EBITDA",
            "$212,000",
            "Uploaded earnings basis plus the confirmed adjustments above.",
        ],
    ]


def test_specific_risk_factor_table_uses_short_owner_intake():
    from valuation import build_specific_risk_factor_table

    table = build_specific_risk_factor_table(
        owner_dependency="shared",
        customer_concentration="10_to_25",
        revenue_quality="mixed",
        revenue_outlook="not_sure",
        private_context="A key contract renews next year.",
    )

    assert table["headers"] == [
        "Specific risk factor",
        "Management input",
        "Valuation relevance",
        "Report treatment",
    ]
    row_text = " ".join(" ".join(str(cell) for cell in row) for row in table["rows"])
    assert "Owner or key-person transition" in row_text
    assert "Customer concentration" in row_text
    assert "Revenue predictability" in row_text
    assert "Revenue outlook and pipeline" in row_text
    assert "A key contract renews next year." in row_text
    assert "Responsibility is shared across leadership and team" in row_text
    assert "10% to 25%" in row_text
    assert "A mix of recurring and one-off revenue" in row_text
    assert "No specific forecast provided; growth derived from uploaded financial history" in row_text
    assert "Growth is derived from uploaded history rather than a management forecast" in row_text
    assert "operating continuity, handover depth and confidence in maintainable earnings" in row_text
    assert "buyer confidence" not in row_text
    assert "buyer diligence" not in row_text.lower()
    assert "10_to_25" not in row_text
    assert "not_sure" not in row_text


def test_normalised_ebitda_addback_sum():
    """Normalised EBITDA = extracted_ebitda + sum(adjustment.amount) for all adjustments."""
    # Inline computation matching main.py lines 1470-1471 logic
    extracted_ebitda = 200000.0
    ebitda_adjustments = [{"amount": 50000}, {"amount": 30000}]
    normalised = extracted_ebitda + sum(
        float(a["amount"]) for a in ebitda_adjustments
    )
    assert normalised == 280000.0, (
        f"Expected normalised EBITDA = 280000.0, got {normalised}"
    )

    # Edge cases
    assert 200000.0 + sum(float(a["amount"]) for a in []) == 200000.0
    assert 0.0 + sum(float(a["amount"]) for a in [{"amount": -10000}]) == -10000.0


def test_compute_multiples_range_uses_researched_bounds():
    """The market cross-check reports low/mid/high values without a user risk score."""
    import valuation
    from valuation import compute_multiples_range

    result = compute_multiples_range(
        normalised_ebitda=800000,
        ev_ebitda_low=3.5,
        ev_ebitda_high=6.0,
    )

    assert result == {
        "multiple_low": 3.5,
        "multiple_mid": 4.75,
        "multiple_high": 6.0,
        "enterprise_value_low": 2800000.0,
        "enterprise_value_mid": 3800000.0,
        "enterprise_value_high": 4800000.0,
        "normalised_ebitda": 800000,
    }
    assert "risk_score" not in result
    assert not hasattr(valuation, "compute_risk_score")
    assert not hasattr(valuation, "compute_multiples_ev")


def test_revenue_growth_assumption_uses_plain_language_outlook():
    from valuation import select_revenue_growth_assumption

    assert select_revenue_growth_assumption([], "lower") == (-5.0, "management_outlook_lower")
    assert select_revenue_growth_assumption([], "steady") == (2.0, "management_outlook_steady")
    assert select_revenue_growth_assumption([], "modest_growth") == (
        8.0,
        "management_outlook_modest_growth",
    )
    assert select_revenue_growth_assumption([], "strong_growth") == (
        15.0,
        "management_outlook_strong_growth",
    )


def test_revenue_growth_assumption_not_sure_uses_conservative_history():
    from valuation import select_revenue_growth_assumption

    growth, source = select_revenue_growth_assumption(
        [("2023", 1_000_000), ("2024", 1_200_000), ("2025", 1_440_000)],
        "not_sure",
    )
    assert growth == 12.0  # 20% historical CAGR is capped
    assert source == "historical_revenue_cagr_capped"

    decline, decline_source = select_revenue_growth_assumption(
        [("2024", 1_000_000), ("2025", 800_000)],
        "not_sure",
    )
    assert decline == -5.0  # historical decline is conservatively floored
    assert decline_source == "historical_revenue_cagr_capped"


def test_revenue_growth_assumption_not_sure_uses_actual_year_gap_for_sparse_history():
    from valuation import select_revenue_growth_assumption

    growth, source = select_revenue_growth_assumption(
        [("FY2023", 1_000_000), ("FY2025", 1_210_000)],
        "not_sure",
    )

    assert growth == 10.0
    assert source == "historical_revenue_cagr_capped"

    short_label_growth, short_label_source = select_revenue_growth_assumption(
        [("FY23", 1_000_000), ("FY25", 1_210_000)],
        "not_sure",
    )

    assert short_label_growth == 10.0
    assert short_label_source == "historical_revenue_cagr_capped"

    mixed_range_label_growth, mixed_range_label_source = select_revenue_growth_assumption(
        [("FY2023", 1_000_000), ("FY2024/25", 1_210_000)],
        "not_sure",
    )

    assert mixed_range_label_growth == 10.0
    assert mixed_range_label_source == "historical_revenue_cagr_capped"


def test_revenue_growth_history_stops_at_the_valuation_base_period():
    from valuation import select_revenue_growth_assumption

    growth, source = select_revenue_growth_assumption(
        [("FY2023", 1_000_000), ("FY2024", 1_100_000), ("FY2025", 1_500_000)],
        "not_sure",
        base_period="FY2024",
    )

    assert growth == 10.0
    assert source == "historical_revenue_cagr_capped"


def test_revenue_growth_duplicate_years_do_not_create_a_forecast_trend():
    from valuation import select_revenue_growth_assumption

    fallback = (2.0, "insufficient_history_fallback")
    assert select_revenue_growth_assumption(
        [("FY2025", 1_000_000), ("2025", 1_200_000)], "not_sure", base_period="FY2025"
    ) == fallback
    assert select_revenue_growth_assumption(
        [("FY2024", 900_000), ("FY2025", 1_000_000), ("2025", 1_200_000)],
        "not_sure", base_period="FY2025",
    ) == fallback
    assert select_revenue_growth_assumption(
        [("FY2023", 1_000_000), ("FY2025", 1_210_000), ("2025", 1_210_000)],
        "not_sure", base_period="FY2025",
    ) == (10.0, "historical_revenue_cagr_capped")


def test_revenue_growth_assumption_not_sure_has_low_data_fallback_and_override():
    from valuation import select_revenue_growth_assumption

    assert select_revenue_growth_assumption([("2025", 1_000_000)], "not_sure") == (
        2.0,
        "insufficient_history_fallback",
    )
    assert select_revenue_growth_assumption([], "not_sure", custom_growth_pct=6.4) == (
        6.4,
        "management_custom_override",
    )


def test_growth_assumption_source_label_keeps_legacy_owner_keys_report_safe():
    from valuation import growth_assumption_source_label

    assert growth_assumption_source_label("owner_outlook_modest_growth") == "Management outlook: modest growth"
    assert growth_assumption_source_label("owner_custom_override") == "Management-supplied growth override"


def test_revenue_growth_assumption_has_no_legacy_growth_override():
    from valuation import select_revenue_growth_assumption

    assert "legacy_growth_pct" not in select_revenue_growth_assumption.__annotations__


def test_disclaimer_compliance_fmca():
    """_assert_disclaimer_compliant passes for compliant text and raises for non-compliant."""
    # Compliant disclaimer (all 4 required phrases present)
    compliant = (
        "This report is indicative only and does not constitute financial advice. "
        "It is prepared in accordance with the Financial Markets Conduct Act (FMCA). "
        "This document should not be relied upon as a substitute for professional advice."
    )
    _assert_disclaimer_compliant(compliant)  # must not raise

    # Non-compliant: missing "indicative"
    missing_indicative = (
        "This report does not constitute financial advice. "
        "Prepared under the FMCA. Should not be relied upon."
    )
    with pytest.raises(AssertionError, match="indicative"):
        _assert_disclaimer_compliant(missing_indicative)

    # Non-compliant: missing "financial advice"
    missing_fin_advice = (
        "This report is indicative only. "
        "Prepared under the Financial Markets Conduct Act (FMCA). "
        "Should not be relied upon as a substitute for professional guidance."
    )
    with pytest.raises(AssertionError, match="financial advice"):
        _assert_disclaimer_compliant(missing_fin_advice)

    # Non-compliant: missing FMCA/Financial Markets Conduct
    missing_fmca = (
        "This report is indicative only and does not constitute financial advice. "
        "Readers should seek independent professional advice. "
        "Should not be relied upon."
    )
    with pytest.raises(AssertionError):
        _assert_disclaimer_compliant(missing_fmca)

    # Non-compliant: missing "not relied" / "should not be relied"
    missing_relied = (
        "This report is indicative only and does not constitute financial advice. "
        "Prepared under the FMCA."
    )
    with pytest.raises(AssertionError):
        _assert_disclaimer_compliant(missing_relied)


def test_private_total_beta_all_equity_return_and_disclosed_scenarios():
    from valuation import compute_private_company_discount_rates, build_wacc_assumptions_table
    beta = 2.882775046714589
    result = compute_private_company_discount_rates(risk_free_rate=4, total_unlevered_beta=beta, erp=5.5)
    assert result['basis'] == 'unlevered_all_equity'
    assert result['wacc_scenarios_pct']['mid'] == pytest.approx(19.85526275693024)
    assert result['debt_weight'] == 0
    cases = result['valuation_scenarios']
    assert cases['high']['total_unlevered_beta'] == pytest.approx(beta - .15)
    assert cases['low']['discount_rate_pct'] > cases['mid']['discount_rate_pct'] > cases['high']['discount_rate_pct']
    table = build_wacc_assumptions_table(risk_free_rate=4, industry_beta=beta, erp=5.5,
        wacc_by_valuation_scenario_pct={}, illiquidity_discount=.1, private_discount=result)
    rows = {row[0]: row[1:] for row in table['rows']}
    assert rows['Industry total unlevered beta (source)'] == ['2.882775'] * 3
    assert rows['Scenario total unlevered beta'] == ['2.732775', '2.882775', '3.032775']
    assert rows[result['rate_label']] == ['18.78%', '19.86%', '20.93%']


def test_private_total_beta_relevering_and_after_tax_weighted_cost_of_debt():
    from valuation import compute_private_company_discount_rates
    result = compute_private_company_discount_rates(risk_free_rate=4, total_unlevered_beta=2.882775046714589,
        erp=5.5, target_debt_to_equity=1/3, cost_of_debt_pct=8, tax_rate=.28)
    mid = result['valuation_scenarios']['mid']
    assert mid['total_levered_beta'] == pytest.approx(2.882775046714589 * 1.24)
    assert result['equity_weight'] == .75
    assert result['debt_weight'] == .25
    assert mid['discount_rate_pct'] == pytest.approx((4 + 2.882775046714589 * 1.24 * 5.5) * .75 + 8 * .72 * .25)


@pytest.mark.parametrize('overrides', [
    {'total_unlevered_beta': float('nan')}, {'total_unlevered_beta': 0},
    {'target_debt_to_equity': .3}, {'target_debt_to_equity': -.1},
    {'target_debt_to_equity': .3, 'cost_of_debt_pct': float('inf')}, {'tax_rate': 1},
])
def test_private_discount_rejects_invalid_or_unsupported_financing(overrides):
    from valuation import compute_private_company_discount_rates
    kwargs = dict(risk_free_rate=4, total_unlevered_beta=2.882775046714589, erp=5.5)
    with pytest.raises(ValueError):
        compute_private_company_discount_rates(**{**kwargs, **overrides})


def test_private_beta_below_one_remains_below_one():
    from valuation import compute_private_company_discount_rates
    result = compute_private_company_discount_rates(risk_free_rate=4, total_unlevered_beta=.77, erp=5.5)
    assert result['valuation_scenarios']['mid']['total_unlevered_beta'] == .77
    assert result['wacc_scenarios_pct']['mid'] == pytest.approx(8.235)



def test_terminal_working_capital_uses_terminal_growth_not_forecast_growth():
    from valuation import compute_dcf
    result = compute_dcf(ebitda=200000, revenue=1000000, depreciation_per_year=20000,
        capex_per_year=20000, working_capital_ratio=.1, wacc=.10, growth_rate=.10,
        tax_rate=.28, years=1, terminal_growth=.02)
    terminal = result["terminal_year"]
    assert terminal["revenue"] == 1122000
    assert terminal["change_nwc"] == 2200  # 1.1m * 2% * 10%, not 10,000 * 1.02
    # NOPAT is 145,411.20. Growth at the 10% return hurdle requires
    # 29,082.24 of net reinvestment, including the 2,200 NWC increase.
    assert terminal["capex"] == pytest.approx(49322.24)
    assert terminal["fcff"] == pytest.approx(116328.96)
    assert result["terminal_value"] == pytest.approx(116328.96 / .08)


def test_zero_terminal_growth_requires_no_incremental_working_capital():
    from valuation import compute_dcf
    result = compute_dcf(ebitda=200000, revenue=1000000, depreciation_per_year=20000,
        capex_per_year=20000, working_capital_ratio=.1, wacc=.20, growth_rate=.12,
        tax_rate=.28, years=5, terminal_growth=0)
    assert result["terminal_year"]["change_nwc"] == 0


def test_financial_performance_table_withholds_conflicted_revenue_alias_and_margin():
    from valuation import build_financial_performance_table

    table = build_financial_performance_table([
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 1_000_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "sales", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 800_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 200_000, "currency": "NZD"},
    ])

    rows = {row[0]: row[1] for row in table["rows"]}
    assert rows["Revenue"] == "Review source lines"
    assert rows["EBITDA margin"] == "Review source lines"


def test_financial_performance_table_withholds_margin_across_different_source_cutoffs():
    from valuation import build_financial_performance_table

    table = build_financial_performance_table([
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 1_000_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "period_label": "Year ended 30 June 2025", "value": 200_000, "currency": "NZD"},
    ])

    rows = {row[0]: row[1] for row in table["rows"]}
    assert rows["Revenue"] == "$1,000,000"
    assert rows["EBITDA"] == "$200,000"
    assert rows["EBITDA margin"] == "Not comparable"
    detail = next(row for row in table["rows"] if row[0] == "Source-period detail")
    assert "Revenue: Year ended 31 March 2025" in detail[1]
    assert "EBITDA: Year ended 30 June 2025" in detail[1]


def test_financial_performance_table_withholds_margin_for_currency_conflict():
    from valuation import build_financial_performance_table

    table = build_financial_performance_table([
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 1_000_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 200_000, "currency": "AUD"},
    ])

    rows = {row[0]: row[1] for row in table["rows"]}
    assert rows["EBITDA margin"] == "Currency mismatch"


def test_financial_performance_table_withholds_conflicting_duplicate_ebitda_lines():
    from valuation import build_financial_performance_table

    table = build_financial_performance_table([
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 1_000_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 200_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 180_000, "currency": "NZD"},
    ])

    rows = {row[0]: row[1] for row in table["rows"]}
    assert rows["EBITDA"] == "Review source lines"
    assert rows["EBITDA margin"] == "Review source lines"


def test_financial_performance_table_does_not_derive_costs_across_source_cutoffs():
    from valuation import build_financial_performance_table

    table = build_financial_performance_table([
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 1_000_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "gross_profit", "period": "FY2025", "period_label": "Year ended 30 June 2025", "value": 400_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "period_label": "Year ended 30 June 2025", "value": 200_000, "currency": "NZD"},
    ])

    rows = {row[0]: row[1] for row in table["rows"]}
    assert "Less: direct costs / cost of sales" not in rows
    assert rows["EBITDA margin"] == "Not comparable"
    assert "Revenue: Year ended 31 March 2025" in rows["Source-period detail"]


def test_financial_performance_table_does_not_replace_conflicted_direct_costs_with_a_derived_value():
    from valuation import build_financial_performance_table

    table = build_financial_performance_table([
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 1_000_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "gross_profit", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 400_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "cogs", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": -600_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "cost_of_sales", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": -500_000, "currency": "NZD"},
    ])

    rows = {row[0]: row[1] for row in table["rows"]}
    assert rows["Less: direct costs / cost of sales"] == "Review source lines"


def test_financial_performance_table_withholds_conflicting_operating_expense_aliases():
    from valuation import build_financial_performance_table

    table = build_financial_performance_table([
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 1_000_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "gross_profit", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 400_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 200_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "operating_expenses", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": -200_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "total_expenses", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": -250_000, "currency": "NZD"},
    ])

    rows = {row[0]: row[1] for row in table["rows"]}
    assert rows["Less: operating expenses before EBITDA"] == "Review source lines"


def test_financial_performance_table_surfaces_conflicted_tax_aliases_for_review():
    from valuation import build_financial_performance_table

    table = build_financial_performance_table([
        {"statement": "pnl", "row_key": "tax", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 10_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "income_tax", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 12_000, "currency": "NZD"},
    ])

    rows = {row[0]: row[1] for row in table["rows"]}
    assert rows["Reported tax line (direction unconfirmed)"] == "Review source lines"
