"""Regression tests for no-key rule-based financial extraction."""
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from rule_extractor import (
    BS_SYNS,
    _detect_currency_and_unit,
    _detect_financial_unit_scale,
    rule_based_extract,
)
from financial_metrics import build_balance_sheet_cash_flow_model


def _row(parsed: dict, key: str) -> dict:
    return next(row for row in parsed["rows"] if row["canonical_key"] == key)


def test_rule_based_extract_preserves_decimal_amounts_and_ebitda_from_chequers_pnl():
    text = """
Profit and Loss
Towing And Recovery Limited
For the year ended 31 March 2026
                                                                      2026           2025           2024

TradingIncome
  Sales                                                       4,423,902.72   4,955,763.65   5,686,143.48
  TotalTradingIncome                                          4,423,902.72   4,955,763.65   5,686,143.48

Costof Sales
  Fuel                                                          186,498.50     199,276.72     318,360.49
  Wages&Salaries                                              1,648,147.73   1,707,082.14   2,026,330.30
  TotalCostofSales                                            2,191,826.18   2,258,075.25   2,843,926.50

GrossProfit                                                   2,232,076.54   2,697,688.40   2,842,216.98

OtherIncome
  SundryIncome                                                    1,153.79      70,857.68      34,002.87
  TotalOtherIncome                                                1,153.79      70,857.68      34,002.87

OperatingExpenses
  DepreciationExpenses                                          400,839.79     486,519.57     544,901.88
  Interest                                                       66,396.94     206,014.80     227,208.38
  OtherExpenses                                               1,002,385.40   1,165,996.33   1,310,753.59
  Rent                                                          228,053.51     237,979.13     195,276.25
  TotalOperatingExpenses                                      1,814,221.83   2,384,175.89   2,533,223.58

NetProfit                                                      419,008.50     384,370.19     342,996.27
EBITDA                                                         886,245.23   1,253,447.15   1,260,619.56
"""

    parsed = rule_based_extract([text])

    assert parsed["periods"] == ["2026", "2025", "2024"]
    assert _row(parsed, "revenue")["values"]["2026"] == 4_423_902.72
    assert _row(parsed, "revenue")["values"]["2025"] == 4_955_763.65
    assert _row(parsed, "ebitda")["values"]["2026"] == 886_245.23
    assert _row(parsed, "interest_expense")["values"]["2026"] == 66_396.94
    assert _row(parsed, "net_profit")["values"]["2024"] == 342_996.27


def test_rule_based_extract_preserves_conflicting_profit_caption_values_for_review():
    from financial_reconciliation import reconcile_financial_rows

    parsed = rule_based_extract(["""Statement of Financial Performance (NZD, whole dollars)
    Year ended 31 March 2025
    2025
    Revenue 1,000,000
    Profit before tax 150,000
    Net profit before tax 50,000
    """])

    pbt_rows = [row for row in parsed["rows"] if row["canonical_key"] == "pbt"]
    assert len(pbt_rows) == 2
    assert {row["values"]["2025"] for row in pbt_rows} == {150_000, 50_000}
    assert {row["raw_label"] for row in pbt_rows} >= {
        "Profit before tax; Net profit before tax",
        "Net profit before tax",
    }

    source_rows = [
        {
            "document_id": 1,
            "filename": "annual-accounts.pdf",
            "statement": row["statement"],
            "row_key": row["canonical_key"],
            "raw_label": row["raw_label"],
            "period": period,
            "source_period": row["period_labels"].get(period, period),
            "value": value,
            "currency": parsed["currency"],
            "unit": parsed["unit"],
            "confidence": row["confidence"],
        }
        for row in pbt_rows
        for period, value in row["values"].items()
    ]
    review = reconcile_financial_rows(source_rows)

    assert review["status"] == "needs_review"
    assert review["rows"] == []
    assert review["unresolved_source_line_conflicts"][0]["row_key"] == "pbt"


def test_financial_year_headings_are_not_account_lines_and_common_receipts_are_revenue():
    pages = [
        """Profit and Loss
        Year ended 31 March 2026
        2026 2025
        Workshop service receipts 1,440,000 1,350,000
        Gross profit 720,000 675,000
        Operating expenses 510,000 500,000
        EBITDA 210,000 175,000
        """,
        """Balance Sheet
        Year ended 31 March 2026
        2026 2025
        Cash and bank 80,000 65,000
        Total assets 700,000 650,000
        Total liabilities 280,000 290,000
        Total equity 420,000 360,000
        """,
        """Cash Flow Statement
        Year ended 31 March 2026
        2026 2025
        Cash flows from operating activities 155,000 120,000
        Cash flows from investing activities (50,000) (40,000)
        Cash flows from financing activities (90,000) (65,000)
        Net change in cash and cash equivalents 15,000 15,000
        """,
    ]

    parsed = rule_based_extract(pages)

    assert _row(parsed, "revenue")["values"] == {"2026": 1_440_000, "2025": 1_350_000}
    assert _row(parsed, "operating_expenses")["values"] == {"2026": 510_000, "2025": 500_000}
    assert _row(parsed, "cash_and_bank")["values"] == {"2026": 80_000, "2025": 65_000}
    assert _row(parsed, "operating_cashflow")["values"] == {"2026": 155_000, "2025": 120_000}
    assert not any(
        "year ended" in str(item.get("raw_label", "")).lower()
        for item in parsed["line_items"]
    )


def test_identical_statement_pages_keep_distinct_source_page_provenance():
    page = """Profit and Loss
    Year ended 31 March 2026
    2026 2025
    Revenue 100,000 90,000
    Gross profit 40,000 35,000
    Operating expenses (20,000) (18,000)
    EBITDA 20,000 17,000
    """

    parsed = rule_based_extract([page, page])
    revenue_sources = [
        item["source_page"]
        for item in parsed["line_items"]
        if item["canonical_key"] == "revenue"
    ]

    assert revenue_sources == [1, 2]


def test_owner_drawings_are_held_for_review_and_do_not_replace_total_operating_expenses():
    from valuation import build_financial_performance_table

    parsed = rule_based_extract(["""Statement of Financial Performance (NZD)
    FY2026 FY2025
    Revenue 1000000 900000
    Total operating expenses 350000 320000
    Owners drawings 50000 45000
    EBITDA 650000 580000
    """])

    drawings = next(
        item for item in parsed["line_items"]
        if item["raw_label"].lower() == "owners drawings"
    )
    assert drawings["canonical_key"] is None
    assert drawings["mapping_status"] == "unmapped"
    assert _row(parsed, "operating_expenses")["values"] == {
        "2026": 350000.0,
        "2025": 320000.0,
    }
    compiled = build_financial_performance_table(parsed["rows"])
    expense_row = next(
        row for row in compiled["rows"]
        if row[0] == "Less: operating expenses before EBITDA"
    )
    assert expense_row[1:] == ["($320,000)", "($350,000)"]


def test_director_fees_are_expense_detail_and_never_replace_reported_total():
    from valuation import build_financial_performance_table

    parsed = rule_based_extract(["""Statement of Financial Performance (NZD)
    FY2026 FY2025
    Revenue 1000000 900000
    Total operating expenses 350000 320000
    Directors fees 25000 20000
    EBITDA 650000 580000
    """])

    fees = next(
        item for item in parsed["line_items"]
        if item["raw_label"].lower() == "directors fees"
    )
    assert fees["canonical_key"] == "other_operating_expenses"
    assert _row(parsed, "other_operating_expenses")["values"] == {
        "2026": 25000.0,
        "2025": 20000.0,
    }
    assert _row(parsed, "operating_expenses")["values"] == {
        "2026": 350000.0,
        "2025": 320000.0,
    }
    compiled = build_financial_performance_table(parsed["rows"])
    expense_row = next(
        row for row in compiled["rows"]
        if row[0] == "Less: operating expenses before EBITDA"
    )
    director_fee_row = next(
        row for row in compiled["rows"]
        if row[0] == "Key expense breakdown - other operating expenses"
    )
    assert expense_row[1:] == ["($320,000)", "($350,000)"]
    assert director_fee_row[1:] == ["($20,000)", "($25,000)"]


def test_net_profit_before_depreciation_is_captured_separately_from_ebitda():
    parsed = rule_based_extract(["""Statement of Financial Performance
    2026 2025
    Net Profit (Loss) Before Depreciation 100,000 90,000
    Depreciation 10,000 9,000
    Total Less Depreciation 10,000 9,000
    Tax Expense 25,000 22,500
    Net Profit (Loss) for the Year 65,000 58,500
    """])

    source_line = next(
        item for item in parsed["line_items"]
        if item["raw_label"] == "Net Profit (Loss) Before Depreciation"
    )
    assert source_line["canonical_key"] == "profit_before_depreciation"
    assert _row(parsed, "profit_before_depreciation")["values"] == {"2026": 100000, "2025": 90000}
    assert not any(row["canonical_key"] == "ebitda" for row in parsed["rows"])


def test_balance_sheet_total_categories_are_not_misclassified_as_fixed_assets_or_debt():
    assert "total non current assets" not in BS_SYNS["fixed_assets_net"]
    assert "total noncurrent assets" not in BS_SYNS["fixed_assets_net"]
    assert "total non current assets" in BS_SYNS["total_noncurrent_assets"]
    assert "total noncurrent liabilities" not in BS_SYNS["long_term_debt"]
    assert "total noncurrent liabilities" in BS_SYNS["total_noncurrent_liab"]


def test_generic_asset_lines_follow_current_or_noncurrent_section_and_require_context():
    parsed = rule_based_extract(["""Balance Sheet
    2026 2025
    Current Assets
    Other assets 100000 90000
    Prepayments 20000 15000
    Investments 50000 40000
    Non-current Assets
    Other assets 80000 70000
    Contract assets 30000 25000
    Investments 60000 55000
    Total current assets 170000 145000
    Total non-current assets 170000 150000
    Total assets 500000 450000
    """])

    current_lines = [
        line for line in parsed["line_items"]
        if line["raw_label"] in {"Other assets", "Prepayments", "Investments"}
        and line["section"] == "current_assets"
    ]
    noncurrent_lines = [
        line for line in parsed["line_items"]
        if line["raw_label"] in {"Other assets", "Contract assets", "Investments"}
        and line["section"] == "noncurrent_assets"
    ]
    assert len(current_lines) == 3
    assert all(line["canonical_key"] == "other_current_assets" for line in current_lines)
    assert len(noncurrent_lines) == 3
    assert all(line["canonical_key"] == "other_noncurrent_assets" for line in noncurrent_lines)
    assert _row(parsed, "other_current_assets")["values"] == {"2026": 170000, "2025": 145000}
    assert _row(parsed, "other_noncurrent_assets")["values"] == {"2026": 170000, "2025": 150000}


def test_generic_other_assets_without_section_context_remain_unmapped():
    parsed = rule_based_extract(["""Balance Sheet
    2026 2025
    Other assets 100000 90000
    Investments 50000 45000
    Total assets 500000 450000
    """])

    for label in ("Other assets", "Investments"):
        line = next(item for item in parsed["line_items"] if item["raw_label"] == label)
        assert line["canonical_key"] is None
        assert line["mapping_status"] == "unmapped"
    assert not any(row["canonical_key"] == "other_current_assets" for row in parsed["rows"])
    assert not any(row["canonical_key"] == "other_noncurrent_assets" for row in parsed["rows"])


def test_generic_liabilities_follow_current_or_noncurrent_section_and_require_context():
    parsed = rule_based_extract(["""Balance Sheet
    2026 2025
    Current Liabilities
    Provisions 120000 110000
    Contract liabilities 30000 25000
    Non-current Liabilities
    Provisions 400000 380000
    Deferred revenue 50000 45000
    Total current liabilities 150000 135000
    Total non-current liabilities 450000 425000
    Total liabilities 600000 560000
    """])

    current_lines = [
        line for line in parsed["line_items"]
        if line["raw_label"] in {"Provisions", "Contract liabilities"}
        and line["section"] == "current_liabilities"
    ]
    noncurrent_lines = [
        line for line in parsed["line_items"]
        if line["raw_label"] in {"Provisions", "Deferred revenue"}
        and line["section"] == "noncurrent_liabilities"
    ]
    assert len(current_lines) == 2
    assert all(line["canonical_key"] == "other_current_liab" for line in current_lines)
    assert len(noncurrent_lines) == 2
    assert all(line["canonical_key"] == "other_noncurrent_liab" for line in noncurrent_lines)
    assert _row(parsed, "other_current_liab")["values"] == {"2026": 150000, "2025": 135000}
    assert _row(parsed, "other_noncurrent_liab")["values"] == {"2026": 450000, "2025": 425000}


def test_generic_liabilities_without_section_context_remain_unmapped():
    parsed = rule_based_extract(["""Balance Sheet
    2026 2025
    Provisions 120000 110000
    Total liabilities 500000 450000
    """])

    line = next(item for item in parsed["line_items"] if item["raw_label"] == "Provisions")
    assert line["canonical_key"] is None
    assert line["mapping_status"] == "unmapped"
    assert not any(row["canonical_key"] == "other_current_liab" for row in parsed["rows"])
    assert not any(row["canonical_key"] == "other_noncurrent_liab" for row in parsed["rows"])


def test_explicit_liability_maturity_captions_keep_their_stated_classification():
    parsed = rule_based_extract(["""Balance Sheet
    2026
    Current provisions 120000
    Current accrued expenses 30000
    Non-current employee entitlements 40000
    Non-current contract liabilities 50000
    """])

    mapped = {
        item["raw_label"]: item["canonical_key"]
        for item in parsed["line_items"]
    }
    assert mapped == {
        "Current provisions": "other_current_liab",
        "Current accrued expenses": "other_current_liab",
        "Non-current employee entitlements": "other_noncurrent_liab",
        "Non-current contract liabilities": "other_noncurrent_liab",
    }


def test_combined_receivables_and_payables_keep_distinct_canonical_keys():
    parsed = rule_based_extract(["""Balance Sheet
    2026
    Trade and other receivables 300,000
    Trade receivables and other debtors 280,000
    Trade receivables 120,000
    Trade and other payables 190,000
    Trade payables 80,000
    """])

    labels = {
        item["raw_label"]: item["canonical_key"]
        for item in parsed["line_items"]
    }
    assert labels["Trade and other receivables"] == "trade_and_other_receivables"
    assert labels["Trade receivables and other debtors"] == "trade_and_other_receivables"
    assert labels["Trade receivables"] == "trade_debtors"
    assert labels["Trade and other payables"] == "trade_and_other_payables"
    assert labels["Trade payables"] == "trade_creditors"


def test_unqualified_borrowings_remain_a_debt_component_when_maturity_is_not_stated():
    parsed = rule_based_extract(["""Statement of Financial Position
    2026 2025
    Cash and cash equivalents 20,243 22,039
    Borrowings 586,322 446,059
    Total assets 1,070,585 917,772
    """])

    assert _row(parsed, "debt_maturity_unspecified")["values"] == {"2026": 586322.0, "2025": 446059.0}
    assert not any(row["canonical_key"] == "long_term_debt" for row in parsed["rows"])
    source_line = next(item for item in parsed["line_items"] if item["raw_label"] == "Borrowings")
    assert source_line["canonical_key"] == "debt_maturity_unspecified"


def test_generic_borrowings_use_explicit_current_or_noncurrent_statement_section():
    parsed = rule_based_extract(["""Balance Sheet
    2026 2025
    Current Liabilities
    Borrowings 10,000 9,000
    Non-current Liabilities
    Borrowings 40,000 35,000
    """])

    assert _row(parsed, "short_term_debt")["values"] == {"2026": 10000.0, "2025": 9000.0}
    assert _row(parsed, "long_term_debt")["values"] == {"2026": 40000.0, "2025": 35000.0}


def test_explicit_total_borrowings_stays_a_stated_debt_total():
    parsed = rule_based_extract(["""Balance Sheet
    2026 2025
    Total borrowings 50,000 40,000
    """])

    assert _row(parsed, "total_debt")["values"] == {"2026": 50000.0, "2025": 40000.0}


def test_numbered_borrowings_note_splits_only_tied_debt_and_preserves_other_debt():
    pages = [
        """Consolidated Statement of Financial Position
        for the year ended 31 March 2026
        2026 2025
        $'000 $'000
        Borrowings 586,322 446,059
        Lease liabilities 20,065 22,120
        Total liabilities 700,000 600,000
        """,
        """Notes to the financial statements for the year ended 31 March 2026
        8.2 Borrowings
        2026 2025
        $'000 $'000
        Secured bank borrowings 430,262 424,470
        Non-bank borrowings 156,060 21,589
        Total borrowings 586,322 446,059
        Current 79,692 16,343
        Non-current 506,630 429,716
        Fair value
        Borrowings 587,602 449,721
        Contractual repricing dates 2026 2025
        1 year or less 248,262 -
        Over 1 to 2 years 182,000 424,470
        Over 5 years 156,060 21,589
        586,322 446,059
        Covenant disclosure as at 31 March 2026
        """,
    ]

    parsed = rule_based_extract(pages)

    assert _row(parsed, "short_term_debt")["values"] == {"2026": 79692.0, "2025": 16343.0}
    assert _row(parsed, "long_term_debt")["values"] == {"2026": 506630.0, "2025": 429716.0}
    assert _row(parsed, "debt_maturity_unspecified")["values"] == {"2026": 20065.0, "2025": 22120.0}
    assert not any(row["canonical_key"] == "total_debt" for row in parsed["rows"])

    split_evidence = [
        item for item in parsed["line_items"]
        if item.get("source_type") == "borrowings_note_schedule"
        and item["canonical_key"] in {"short_term_debt", "long_term_debt"}
    ]
    assert {(item["canonical_key"], item["source_page"]) for item in split_evidence} == {
        ("short_term_debt", 2), ("long_term_debt", 2),
    }
    assert all(item["period_labels"]["2026"] == "for the year ended 31 March 2026" for item in split_evidence)
    assert _row(parsed, "short_term_debt")["period_labels"]["2026"] == "for the year ended 31 March 2026"
    assert _row(parsed, "long_term_debt")["period_labels"]["2026"] == "for the year ended 31 March 2026"


def test_borrowings_note_with_non_reconciling_components_does_not_override_statement():
    pages = [
        """Balance Sheet
        2026 2025
        Borrowings 586,322 446,059
        """,
        """8.2 Borrowings
        2026 2025
        $'000 $'000
        Total borrowings 586,322 446,059
        Current 79,692 16,343
        Non-current 500,000 429,716
        """,
    ]

    parsed = rule_based_extract(pages)

    assert _row(parsed, "debt_maturity_unspecified")["values"] == {"2026": 586322.0, "2025": 446059.0}
    assert not any(row["canonical_key"] in {"short_term_debt", "long_term_debt"} for row in parsed["rows"])
    assert not any(item.get("source_type") == "borrowings_note_schedule" for item in parsed["line_items"])


def test_borrowings_note_total_that_does_not_tie_to_statement_does_not_split():
    pages = [
        """Balance Sheet
        2026 2025
        Borrowings 586,322 446,059
        """,
        """8.2 Borrowings
        2026 2025
        $'000 $'000
        Total borrowings 586,322 440,000
        Current 79,692 16,343
        Non-current 506,630 423,657
        """,
    ]

    parsed = rule_based_extract(pages)

    assert _row(parsed, "debt_maturity_unspecified")["values"] == {"2026": 586322.0, "2025": 446059.0}
    assert not any(row["canonical_key"] in {"short_term_debt", "long_term_debt"} for row in parsed["rows"])


def test_borrowings_note_is_not_added_on_top_of_existing_maturity_classifications():
    pages = [
        """Balance Sheet
        2026 2025
        Borrowings 586,322 446,059
        Current borrowings 10,000 9,000
        """,
        """8.2 Borrowings
        2026 2025
        $'000 $'000
        Total borrowings 586,322 446,059
        Current 79,692 16,343
        Non-current 506,630 429,716
        """,
    ]

    parsed = rule_based_extract(pages)

    assert _row(parsed, "debt_maturity_unspecified")["values"] == {"2026": 586322.0, "2025": 446059.0}
    assert _row(parsed, "short_term_debt")["values"] == {"2026": 10000.0, "2025": 9000.0}
    assert not any(row["canonical_key"] == "long_term_debt" for row in parsed["rows"])
    assert not any(item.get("source_type") == "borrowings_note_schedule" for item in parsed["line_items"])


def test_borrowings_note_that_matches_multiple_statement_debt_lines_is_ambiguous():
    pages = [
        """Balance Sheet
        2026 2025
        Borrowings 586,322 446,059
        Loans 586,322 446,059
        """,
        """8.2 Borrowings
        2026 2025
        $'000 $'000
        Total borrowings 586,322 446,059
        Current 79,692 16,343
        Non-current 506,630 429,716
        """,
    ]

    parsed = rule_based_extract(pages)

    assert _row(parsed, "debt_maturity_unspecified")["values"] == {"2026": 1172644.0, "2025": 892118.0}
    assert not any(row["canonical_key"] in {"short_term_debt", "long_term_debt"} for row in parsed["rows"])
    assert not any(item.get("source_type") == "borrowings_note_schedule" for item in parsed["line_items"])


def test_shareholder_employee_salaries_are_classified_as_owner_remuneration():
    parsed = rule_based_extract(["""Statement of Financial Performance
    FY2026 FY2025
    Revenue 1000000 900000
    Shareholder Employee Salaries 360000 350000
    Profit Before Tax 120000 100000
    """])

    remuneration = _row(parsed, "owner_remuneration")
    assert remuneration["values"] == {"2026": 360000.0, "2025": 350000.0}
    assert remuneration["raw_label"] == "Shareholder Employee Salaries"


def test_rule_based_extract_combines_multi_page_profit_and_loss_statements():
    pages = [
        """
        Statement of Profit or Loss
        2025 2024
        Revenue 1,000,000 900,000
        EBITDA 220,000 180,000
        """,
        """
        Statement of Profit or Loss
        2025 2024
        Net Profit (Loss) for the Year 145,000 110,000
        """,
        """
        Notes to the Financial Statements
        Revenue 9,999,999 9,999,999
        """,
    ]

    parsed = rule_based_extract(pages)

    assert _row(parsed, "revenue")["values"] == {"2025": 1_000_000.0, "2024": 900_000.0}
    assert _row(parsed, "ebitda")["values"] == {"2025": 220_000.0, "2024": 180_000.0}
    assert _row(parsed, "net_profit")["values"] == {"2025": 145_000.0, "2024": 110_000.0}


def test_rule_based_extract_keeps_pnl_continuation_with_ocr_logo_suffix():
    pages = [
        """Statement of Profit or Loss
        2026 2025
        Sales 1,000,000 900,000
        Gross Profit 400,000 350,000
        """,
        """Statement of Profit or Loss ALN
        2026 2025
        Net Profit (Loss) Before Depreciation 300,000 250,000
        Less Depreciation:
        Depreciation 100,000 80,000
        Total Less Depreciation 100,000 80,000
        Surplus before Tax 200,000 170,000
        Taxation and Adjustments
        Tax Expense (50,000) (42,500)
        Total Taxation and Adjustments (50,000) (42,500)
        Net Profit (Loss) for the Year 150,000 127,500
        """,
    ]

    parsed = rule_based_extract(pages)

    assert _row(parsed, "revenue")["values"] == {"2026": 1_000_000.0, "2025": 900_000.0}
    assert _row(parsed, "profit_before_depreciation")["values"] == {
        "2026": 300_000.0,
        "2025": 250_000.0,
    }
    assert _row(parsed, "depreciation")["values"] == {
        "2026": 100_000.0,
        "2025": 80_000.0,
    }
    assert _row(parsed, "pbt")["values"] == {"2026": 200_000.0, "2025": 170_000.0}
    assert _row(parsed, "tax")["values"] == {"2026": -50_000.0, "2025": -42_500.0}
    assert _row(parsed, "net_profit")["values"] == {
        "2026": 150_000.0,
        "2025": 127_500.0,
    }
    continuation = next(
        item for item in parsed["line_items"]
        if item["raw_label"] == "Surplus before Tax"
    )
    assert continuation["source_page"] == 2


def test_new_single_year_statement_page_does_not_inherit_comparative_columns():
    pages = [
        """Cash Flow Statement
        All values NZD
        Year ended 31 March 2025 2025 2024
        Effect of exchange rate changes on cash and cash equivalents 1,000 1,250
        """,
        """Cash Flow Statement
        All values NZD
        Year ended 31 March 2026 2026
        Effect of exchange rate changes on cash and cash equivalents 4,000
        """,
    ]
    parsed = rule_based_extract(pages)
    assert _row(parsed, "effect_of_exchange_rate_changes")["values"] == {
        "2025": 1000.0, "2024": 1250.0, "2026": 4000.0,
    }
    second = next(item for item in parsed["line_items"] if item["source_page"] == 2)
    assert second["values"] == {"2026": 4000.0}
    assert second["period_labels"] == {"2026": "Year ended 31 March 2026"}


def test_group_statements_beat_company_tables_and_restatement_notes_keep_opening_balance_date():
    pages = [
        """Group Income Statement
        For the year ended 31 December 2025
        2025 2024
        NZD $000 $000
        Operating revenue 128,948 120,122
        Operating earnings (EBITDA)2 51,689 46,549
        Profit before income tax 29,313 32,764
        Profit for the year 21,475 25,033
        """,
        """Company Income Statement
        2025 2024
        NZD $000 $000
        Operating revenue 30,000 28,000
        EBITDA 10,000 9,000
        """,
        """Group Statement of Financial Position
        As at 31 December 2025
        31 December 31 December 1 January
        2025 2024 2024
        NZD $000 $000 $000
        Current assets
        Cash and cash equivalents 32,055 28,825 24,670
        Total current assets 96,938 95,515 82,246
        Total assets 277,389 282,434 276,470
        Total liabilities 155,204 162,749 165,954
        Total equity 122,185 119,685 110,516
        """,
        """Statement of Profit or Loss:
        2024
        $000 Previously reported Adjustments Restated
        Operating revenue 120,756 (634) 120,122
        EBITDA 47,183 (634) 46,549
        Profit before income tax 33,398 (634) 32,764
        Profit for the year 25,490 (457) 25,033
        """,
        """Balance Sheet, Liquidity & Debt
        2025 2024
        $ million
        Cash and bank 99 98
        """,
    ]

    parsed = rule_based_extract(pages)

    assert _row(parsed, "revenue")["values"] == {"2025": 128_948, "2024": 120_122}
    assert _row(parsed, "revenue")["raw_label"] == "Operating revenue"
    assert {item["source_page"] for item in parsed["line_items"] if item["canonical_key"] == "revenue"} == {1}
    assert _row(parsed, "ebitda")["values"] == {"2025": 51_689, "2024": 46_549}
    assert _row(parsed, "ebitda")["raw_label"] == "Operating earnings (EBITDA)"
    assert _row(parsed, "cash_and_bank")["values"] == {
        "2025": 32_055,
        "2024": 28_825,
        "ASAT:2024-01-01": 24_670,
    }
    assert _row(parsed, "cash_and_bank")["period_labels"] == {
        "2025": "As at 31 December 2025",
        "2024": "As at 31 December 2024",
        "ASAT:2024-01-01": "As at 1 January 2024",
    }
    assert parsed["periods"] == ["2025", "2024", "ASAT:2024-01-01"]
    assert parsed["unit"] == "thousands"
    assert parsed["unit_conflict"] is False


def test_rule_based_extract_includes_cash_flow_statement_rows_by_period():
    parsed = rule_based_extract(["""Statement of Cash Flows
    Example Services Limited
    For the year ended 31 March 2025
    2025 2024
    Net cash from operations 112,000 84,000
    Net cash used in investing (25,000) (18,000)
    Net cash from financing (50,000) (40,000)
    Net increase in cash 37,000 26,000
    """])

    assert _row(parsed, "operating_cashflow")["values"] == {"2025": 112_000, "2024": 84_000}
    assert _row(parsed, "investing_cashflow")["values"] == {"2025": -25_000, "2024": -18_000}
    assert _row(parsed, "financing_cashflow")["values"] == {"2025": -50_000, "2024": -40_000}
    assert _row(parsed, "net_change_in_cash")["values"] == {"2025": 37_000, "2024": 26_000}


def test_rule_based_extract_captures_d_and_a_only_from_titled_cash_flow_reconciliation():
    parsed = rule_based_extract(["""Reconciliation of Profit After Tax With Net Cash Flow From Operating Activities
    2025 2024
    NZD $'000 $'000
    Depreciation 163 201
    Depreciation ROU assets 831 802
    Amortisation 1,675 1,010
    Net cash from operating activities 13,176 28,861
    """])

    row = _row(parsed, "depreciation_addback")
    assert row["statement"] == "cf"
    assert row["values"] == {"2025": 2_669, "2024": 2_013}
    assert row["raw_label"] == "Depreciation; Depreciation ROU assets; Amortisation"
    assert row["period_labels"] == {"2025": "2025", "2024": "2024"}
    source_lines = [
        item for item in parsed["line_items"]
        if item["canonical_key"] == "depreciation_addback"
    ]
    assert {item["raw_label"] for item in source_lines} == {
        "Depreciation", "Depreciation ROU assets", "Amortisation",
    }
    assert {item["source_page"] for item in source_lines} == {1}

    untitled = rule_based_extract(["""Cash flow reconciliation
    2025 2024
    Depreciation 163 201
    """])
    assert not any(item["canonical_key"] == "depreciation_addback" for item in untitled["rows"])


def test_cash_generated_from_operations_is_not_mistaken_for_final_operating_cash_flow():
    subtotal_only = rule_based_extract(["""Statement of Cash Flows
    Year ended 31 March 2026
    2026
    Cash generated from operations 200000
    Interest paid (30000)
    Income tax paid (40000)
    """])

    subtotal = next(
        item for item in subtotal_only["line_items"]
        if item["raw_label"] == "Cash generated from operations"
    )
    assert subtotal["canonical_key"] is None
    assert subtotal["mapping_status"] == "unmapped"
    assert not any(row["canonical_key"] == "operating_cashflow" for row in subtotal_only["rows"])

    with_final_total = rule_based_extract(["""Statement of Cash Flows
    Year ended 31 March 2026
    2026
    Cash generated from operations 200000
    Interest paid (30000)
    Income tax paid (40000)
    Net cash from operating activities 130000
    """])

    reviewed_subtotal = next(
        item for item in with_final_total["line_items"]
        if item["raw_label"] == "Cash generated from operations"
    )
    final_total = next(
        item for item in with_final_total["line_items"]
        if item["raw_label"] == "Net cash from operating activities"
    )
    assert reviewed_subtotal["canonical_key"] is None
    assert final_total["canonical_key"] == "operating_cashflow"
    assert _row(with_final_total, "operating_cashflow")["values"] == {"2026": 130000}


def test_turners_fy2026_audited_statements_and_borrowings_note_keep_nzd_thousands():
    # Audited Turners Automotive Group FY2026 annual report, printed pp. 45,
    # 47-48 and 62 (financial statements authorised 25 June 2026):
    # https://www.turnersautogroup.co.nz/wp-content/uploads/2026/06/Turners-Annual-Report-2026_electronic.pdf
    parsed = rule_based_extract([
        """Consolidated statement of comprehensive income for the year ended 31 March 2026
        2026 2025
        Notes $’000 $’000
        Revenue 3.1 450,171 412,904
        Profit before taxation 55,750 54,274
        Profit for the year 38,172 38,587
        """,
        """Consolidated statement of financial position as at 31 March 2026
        2026 2025
        Notes $’000 $’000
        Cash and cash equivalents 11.2 20,243 22,039
        Finance receivables 4 566,023 447,218
        Total assets 1,070,585 917,772
        Borrowings 8 586,322 446,059
        Lease liabilities 6 20,065 22,120
        Total liabilities 752,719 619,279
        Total shareholders’ equity 317,866 298,493
        Total shareholders’ equity and liabilities 1,070,585 917,772
        """,
        """Consolidated statement of cash flows for the year ended 31 March 2026
        2026 2025
        Notes $’000 $’000
        Cash flows from operating activities
        Net cash (outflow)/inflow from operating activities 11.13 (74,981) 33,457
        Cash flows from investing activities
        Net cash outflow from investing activities (38,521) (30,030)
        Cash flows from financing activities
        Net cash inflow/(outflow) from financing activities 111,706 1,089
        Net movement in cash and cash equivalents (1,796) 4,516
        """,
        """Turners Automotive Group Limited
        Notes to the financial statements for the year ended 31 March 2026
        8.2 Borrowings
        2026 2025
        $’000 $’000
        Secured bank borrowings 430,262 424,470
        Non-bank borrowings - Turners Marque ABS 2023-1 Trust - 21,589
        Non-bank borrowings - Turners Marque ABS 2025-1 Trust 156,060 -
        Total borrowings 586,322 446,059
        Current 79,692 16,343
        Non-current 506,630 429,716
        586,322 446,059
        As at 31 March 2026, the drawn funding facilities are classified by maturity.
        """,
        """Turners Automotive Group Limited
        Notes to the financial statements for the year ended 31 March 2026
        6.4 Lease Liabilities
        2026 2025
        $’000 $’000
        Lease liabilities 20,065 22,120
        Current 5,155 5,534
        Non-current 14,910 16,586
        20,065 22,120
        """,
        """Functional and Presentation Currency
        These financial statements are presented in New Zealand Dollars ($).
        The group has exposure to Australian dollars (AUD), including A$202 thousand.
        All values are rounded to the nearest thousand ($000), except when otherwise indicated.
        """,
        """Historical performance chart
        PROFIT BEFORE TAX ($M)
        2024 2023
        40 35
        """,
    ])

    assert parsed["periods"] == ["2026", "2025"]
    assert parsed["currency"] == "NZD"
    assert parsed["unit"] == "thousands"
    assert _row(parsed, "revenue")["values"] == {"2026": 450_171, "2025": 412_904}
    assert _row(parsed, "pbt")["values"] == {"2026": 55_750, "2025": 54_274}
    assert _row(parsed, "net_profit")["values"] == {"2026": 38_172, "2025": 38_587}
    assert _row(parsed, "operating_cashflow")["values"] == {"2026": -74_981, "2025": 33_457}
    assert _row(parsed, "investing_cashflow")["values"] == {"2026": -38_521, "2025": -30_030}
    assert _row(parsed, "financing_cashflow")["values"] == {"2026": 111_706, "2025": 1_089}
    assert _row(parsed, "net_change_in_cash")["values"] == {"2026": -1_796, "2025": 4_516}

    assets = _row(parsed, "total_assets")["values"]
    liabilities = _row(parsed, "total_liabilities")["values"]
    equity = _row(parsed, "shareholders_equity")["values"]
    assert {period: assets[period] - liabilities[period] - equity[period] for period in assets} == {
        "2026": 0,
        "2025": 0,
    }
    cash = _row(parsed, "cash_and_bank")["values"]
    assert cash == {"2026": 20_243, "2025": 22_039}
    assert cash["2026"] == cash["2025"] + _row(parsed, "net_change_in_cash")["values"]["2026"]

    assert _row(parsed, "short_term_debt")["values"] == {"2026": 84_847, "2025": 21_877}
    assert _row(parsed, "long_term_debt")["values"] == {"2026": 521_540, "2025": 446_302}
    assert not any(row["canonical_key"] == "debt_maturity_unspecified" for row in parsed["rows"])
    note_rows = [item for item in parsed["line_items"] if item.get("source_type") == "borrowings_note_schedule"]
    assert {(item["raw_label"], item["canonical_key"]) for item in note_rows} == {
        ("Current", "short_term_debt"),
        ("Non-current", "long_term_debt"),
        ("Total borrowings", "ignore"),
        ("Lease liabilities", "ignore"),
    }
    assert sum(item["canonical_key"] == "short_term_debt" for item in note_rows) == 2
    assert sum(item["canonical_key"] == "long_term_debt" for item in note_rows) == 2
    assert all(
        not str(label).startswith("Mixed source periods:")
        for item in note_rows
        for label in item.get("period_labels", {}).values()
    )
    credit_model = build_balance_sheet_cash_flow_model(parsed["rows"])
    credit_metrics = {item["key"]: item for item in credit_model["metrics"]}
    assert credit_metrics["gross_debt"]["values"]["FY2026"] == 606_387
    assert credit_metrics["gross_debt"]["values"]["FY2025"] == 468_179
    assert credit_metrics["net_debt"]["values"]["FY2026"] == 586_144
    assert credit_metrics["net_debt"]["values"]["FY2025"] == 446_140


def test_rule_extractor_maps_separately_reported_exchange_effect_on_cash():
    parsed = rule_based_extract([
        """Statement of cash flows for the year ended 31 March 2026
        2026
        NZD
        Net cash from operating activities 100,000
        Net cash from investing activities (35,000)
        Net cash from financing activities (20,000)
        Effect of exchange rate changes on cash and cash equivalents 1,250
        Net increase in cash and cash equivalents 46,250
        """
    ])

    assert _row(parsed, "effect_of_exchange_rate_changes")["values"] == {"2026": 1_250}


def test_fx_effect_survives_generated_statement_pdf_text_extraction(tmp_path):
    from ingestion import extract_pdf_text
    from scripts.verify_pilot import create_accounts

    statement_pdf = tmp_path / "synthetic-accounts-2026.pdf"
    create_accounts(statement_pdf, 2026)
    _text, pages, page_count, used_ocr = extract_pdf_text(str(statement_pdf))

    parsed = rule_based_extract(pages)

    assert page_count == 3
    assert used_ocr is False
    assert _row(parsed, "effect_of_exchange_rate_changes")["values"] == {
        "2026": 4_000,
        "2025": 1_000,
    }
    assert _row(parsed, "net_change_in_cash")["values"] == {
        "2026": 15_000,
        "2025": 15_000,
    }


def test_parallel_balance_sheet_and_cash_flow_columns_remain_separate(tmp_path):
    from reportlab.pdfgen import canvas
    from ingestion import extract_pdf_text

    path = tmp_path / "parallel-financial-statements.pdf"
    pdf = canvas.Canvas(str(path), pagesize=(600, 800))
    pdf.setFont("Helvetica", 8)
    left = [
        "Consolidated Statement",
        "of Financial Position",
        "AS AT",
        "In thousands of New Zealand dollars 30 June 2026 30 June 2025",
        "Assets",
        "Cash and cash equivalents 100 90",
        "Inventory 200 180",
        "Total current assets 300 270",
        "Total assets 500 470",
    ]
    right = [
        "Consolidated Statement",
        "of Cash Flows",
        "FOR THE YEAR ENDED",
        "In thousands of New Zealand dollars 30 June 2026 30 June 2025",
        "Net cash flows from operating activities 50 40",
        "Net cash flows from investing activities (10) (8)",
        "Net cash flows from financing activities (30) (20)",
        "Net increase in cash and cash equivalents 10 12",
        "Effect of exchange rate fluctuations on cash held 1 2",
    ]
    for index, line in enumerate(left):
        pdf.drawString(25, 770 - index * 24, line)
    for index, line in enumerate(right):
        pdf.drawString(315, 770 - index * 24, line)
    pdf.save()

    _text, pages, page_count, used_ocr = extract_pdf_text(str(path))
    parsed = rule_based_extract(pages)

    assert page_count == 1
    assert used_ocr is False
    assert "[[ACCOUNTIQ STATEMENT COLUMN BREAK]]" in pages[0]
    assert _row(parsed, "cash_and_bank")["values"] == {"2026": 100, "2025": 90}
    assert _row(parsed, "operating_cashflow")["values"] == {"2026": 50, "2025": 40}
    assert _row(parsed, "net_change_in_cash")["values"] == {"2026": 10, "2025": 12}
    assert _row(parsed, "operating_cashflow")["period_labels"] == {
        "2026": "For the year ended 30 June 2026",
        "2025": "For the year ended 30 June 2025",
    }
    assert {
        item["source_page"]
        for item in parsed["line_items"]
        if item["canonical_key"] in {"cash_and_bank", "operating_cashflow"}
    } == {1}


def test_balance_sheet_subtotals_bound_unheaded_asset_and_liability_blocks():
    parsed = rule_based_extract(["""Consolidated Statement of Financial Position
    2026 2025
    Assets
    Property, plant and equipment 200 180
    Total non-current assets 200 180
    Cash and cash equivalents 100 80
    Inventory 50 40
    Sundry receivables 25 20
    Total current assets 175 140
    Total assets 375 320
    Equity
    Total equity 100 90
    Liabilities
    Loans and borrowings 40 50
    Trade and other payables 5 4
    Lease liabilities 6 7
    Total non-current liabilities 51 61
    Loans and borrowings 10 20
    Trade and other payables 30 25
    Lease liabilities 3 4
    Tax payable 1 2
    Derivatives 2 3
    Deferred tax liability 0 0
    Total current liabilities 46 54
    Total liabilities 97 115
    """])

    values = {row["canonical_key"]: row["values"] for row in parsed["rows"]}
    assert values["other_current_assets"] == {"2026": 25, "2025": 20}
    assert values["trade_and_other_payables"] == {"2026": 30, "2025": 25}
    assert values["other_noncurrent_liab"] == {"2026": 5, "2025": 4}
    assert values["short_term_debt"] == {"2026": 13, "2025": 24}
    assert values["long_term_debt"] == {"2026": 46, "2025": 57}
    assert values["other_current_liab"] == {"2026": 3, "2025": 5}


def test_rule_extractor_identifies_currency_only_from_explicit_source_evidence():
    unknown = rule_based_extract(["""Statement of Financial Performance
    2026 2025
    $'000 $'000
    Revenue 150 100
    Net profit 30 25
    """])
    explicit_nzd = rule_based_extract(["""Statement of Financial Performance (NZD $'000)
    2026 2025
    Revenue 150 100
    Net profit 30 25
    """])
    explicit_nz_dollars = rule_based_extract(["""Statement of Financial Performance (NZ dollars)
        2026 2025
        Revenue 150000 100000
        Net profit 30000 25000
        """])
    declared_nzd = rule_based_extract(["""Statement of Financial Performance
    2026 2025
    Revenue 150 100
    Net profit 30 25
    All values NZD.
    """])
    declared_nz_dollars = rule_based_extract(["""Statement of Financial Performance
        2026 2025
        Revenue 150000 100000
        Net profit 30000 25000
        All amounts are in NZ dollars.
        """])
    conflict = rule_based_extract([
        """Statement of Financial Performance (NZD)
        2026 2025
        Revenue 150 100
        Net profit 30 25
        """,
        """Statement of Financial Position (AUD)
        2026 2025
        Total assets 500 400
        """,
    ])

    assert unknown["currency"] is None
    assert explicit_nzd["currency"] == "NZD"
    assert explicit_nz_dollars["currency"] == "NZD"
    assert declared_nzd["currency"] == "NZD"
    assert declared_nz_dollars["currency"] == "NZD"
    assert conflict["currency"] is None
    assert conflict["currency_conflict"] is True


def test_rule_extractor_does_not_assume_whole_units_and_detects_mixed_statement_scales():
    unstated = rule_based_extract([
        """Statement of Financial Performance (NZD)
        2026 2025
        Revenue 150000 100000
        Net profit 30000 25000
        """,
    ])
    mixed = rule_based_extract([
        """Statement of Financial Performance ($'000)
        2026 2025
        Revenue 150 100
        Net profit 30 25
        """,
        """Statement of Financial Position ($m)
        2026 2025
        Total assets 5.0 4.0
        """,
    ])

    assert unstated["unit"] is None
    assert unstated["unit_conflict"] is False
    assert mixed["unit"] is None
    assert mixed["unit_conflict"] is True


def test_rule_extractor_detects_conflicting_scale_and_currency_in_same_page_statement_headers():
    page = """Statement of Financial Position
NZD $'000
As at 31 March 2025
Cash 100
Total current assets 150
Total assets 200
Statement of Cash Flows
USD $m
Year ended 31 March 2025
Net cash from operating activities 2
"""

    parsed = rule_based_extract([page])

    assert parsed["currency"] is None
    assert parsed["currency_conflict"] is True
    assert parsed["unit"] is None
    assert parsed["unit_conflict"] is True


def test_rule_extractor_reads_compacted_presentation_currency_and_rounding_note():
    currency, unit, conflict = _detect_currency_and_unit([
        "FinancialstatementsarepresentedinNewZealand(NZ$)andallvaluesareroundedtothenearestNZ$,exceptotherwiseindicated."
    ])

    assert currency == "NZD"
    assert unit == "whole"
    assert conflict is False
    assert _detect_financial_unit_scale([
        "FinancialstatementsarepresentedinNewZealand(NZ$)andallvaluesareroundedtothenearestNZ$,exceptotherwiseindicated."
    ]) == ("whole", False)


def test_whole_dollar_note_handles_ocr_dollar_sign_without_overriding_header_scale():
    note = ("The financial statements are presented in New\nZealand dollars (NZ$) "
            "and all values are rounded to the nearest NZS, except when otherwise indicated.")
    assert _detect_financial_unit_scale([note]) == ("whole", False)
    assert _detect_financial_unit_scale(["All values are rounded to the nearest NZS, except when otherwise indicated."]) == (None, False)
    assert _detect_financial_unit_scale(["Statement of Financial Position\nNZD $'000\n2025 2024\nTotal assets 100 90", note]) == (None, True)
    assert _detect_financial_unit_scale(["All values are rounded to the nearest NZ$, except when otherwise indicated."]) == ("whole", False)


def test_rule_extractor_maps_split_restatement_headers_and_thousands_from_audited_report():
    # Header layout and facts transcribed from Ryman Healthcare Limited,
    # Consolidated Financial Statements, 31 March 2025, pp. 2, 6–7:
    # https://www.rymanhealthcare.co.nz/hubfs/Investor%20Centre/Annual%20and%20interim%20reports/Ryman%20Healthcare%20Limited%20-%20Consolidated%20Financial%20Statements%20-%2031%20March%202025.pdf
    pages = [
        """RYMAN HEALTHCARE LIMITED
Consolidated income statement
FOR THE YEAR ENDED 31 MARCH 2025
2024
Note 2025 (restated)
$000 $000
Interest received 1,531 2,326
Imputed interest income on refundable accommodation 3
deposits 32,499 24,455
Total revenue 760,695 689,886
Operating expenses 4 (751,093) (711,915)
Depreciation and amortisation expenses 5 (48,461) (45,985)
Finance costs 6 (140,263) (53,831)
Imputed interest charge on refundable accommodation 3
deposits (32,499) (24,455)
Impairment losses 11 (172,941) (96,480)
Total expenses (1,145,257) (932,666)
Profit/(loss) before income tax and fair-value
movements (PBTF) (384,562) (242,780)
Fair-value movement of investment properties 10,12 169,173 (39,149)
Profit/(loss) before income tax (215,389) (281,929)
Income-tax (expense)/credit 7 (221,442) 112,264
Net profit/(loss) after tax (NPAT) (436,831) (169,665)
""",
        """RYMAN HEALTHCARE LIMITED
Consolidated statement of financial position
AS AT 31 MARCH 2025
2024 2023
Note 2025 (restated) (restated)
$000 $000 $000
Cash and cash equivalents 17,658 41,809 27,879
Inventory 13 2,386 14,618
Total assets 12,063,362 11,903,502 11,451,438
Total equity 4,261,123 3,746,373 4,198,267
Interest-bearing loans and borrowings 19 1,682,552 2,546,947 2,330,950
Occupancy advances (non-interest bearing) 21 5,217,158 4,784,979 4,247,304
Lease liabilities 22 12,712 22,117 13,787
Total liabilities 7,802,239 8,157,129 7,253,171
""",
        """RYMAN HEALTHCARE LIMITED
Consolidated statement of cash flows
FOR THE YEAR ENDED 31 MARCH 2025
2024
Note 2025 (restated)
$000 $000
Net operating cash flows 410,250 595,261
Net investing cash flows (525,579) (778,832)
Net financing cash flows 91,178 197,501
Net increase/(decrease) in cash and cash equivalents (24,151) 13,930
""",
        """Notes to the consolidated financial statements
The information is presented in thousands of New Zealand Dollars ($ or NZD), except when otherwise indicated.
""",
        """Notes to the consolidated financial statements
23. FINANCIAL INSTRUMENTS – FAIR VALUES AND RISK MANAGEMENT
Maturity profile
The following table details contractual maturity dates, including contractual interest obligations.
2025 Less than 1 year 1–5 years Greater than 5 years Total
$000 $000 $000 $000
Financial liabilities:
Bank loans (secured) 78,641 1,651,043 - 1,729,684
Retail bond (secured) 3,690 152,869 - 156,559
""",
    ]

    parsed = rule_based_extract(pages)

    assert _row(parsed, "revenue")["values"] == {"2025": 760695, "2024": 689886}
    assert _row(parsed, "revenue")["period_labels"] == {
        "2025": "FOR THE YEAR ENDED 31 March 2025",
        "2024": "2024 (restated)",
    }
    assert _row(parsed, "interest_expense")["values"] == {"2025": -140263, "2024": -53831}
    assert _row(parsed, "reported_total_expenses")["values"] == {
        "2025": -1145257,
        "2024": -932666,
    }
    assert _row(parsed, "imputed_interest_income")["values"] == {
        "2025": 32499,
        "2024": 24455,
    }
    assert _row(parsed, "profit_before_fair_value")["values"] == {
        "2025": -384562,
        "2024": -242780,
    }
    assert _row(parsed, "fair_value_movement")["values"] == {
        "2025": 169173,
        "2024": -39149,
    }
    assert _row(parsed, "imputed_interest_charge")["values"] == {
        "2025": -32499,
        "2024": -24455,
    }
    assert _row(parsed, "impairment_losses")["values"] == {
        "2025": -172941,
        "2024": -96480,
    }
    assert _row(parsed, "pbt")["values"] == {"2025": -215389, "2024": -281929}
    assert _row(parsed, "tax")["values"] == {"2025": -221442, "2024": 112264}
    assert _row(parsed, "net_profit")["values"] == {"2025": -436831, "2024": -169665}
    for period in ("2025", "2024"):
        component_expenses = sum(
            _row(parsed, key)["values"][period]
            for key in (
                "operating_expenses",
                "depreciation",
                "interest_expense",
                "imputed_interest_charge",
                "impairment_losses",
            )
        )
        assert component_expenses == _row(parsed, "reported_total_expenses")["values"][period]
        assert (
            _row(parsed, "profit_before_fair_value")["values"][period]
            + _row(parsed, "fair_value_movement")["values"][period]
            == _row(parsed, "pbt")["values"][period]
        )
        assert (
            _row(parsed, "pbt")["values"][period]
            + _row(parsed, "tax")["values"][period]
            == _row(parsed, "net_profit")["values"][period]
        )
    assert _row(parsed, "operating_expenses")["values"] == {
        "2025": -751093,
        "2024": -711915,
    }
    total_expenses = next(
        item for item in parsed["line_items"]
        if item["statement"] == "pnl" and item["raw_label"] == "Total expenses"
    )
    assert total_expenses["canonical_key"] == "reported_total_expenses"
    assert _row(parsed, "cash_and_bank")["values"] == {"2025": 17658, "2024": 41809, "2023": 27879}
    assert _row(parsed, "cash_and_bank")["period_labels"] == {
        "2025": "AS AT 31 March 2025",
        "2024": "2024 (restated)",
        "2023": "2023 (restated)",
    }
    # The report's Note column puts footnote 13 before the FY2024/FY2023
    # amounts; the blank FY2025 cell must stay missing rather than become 13.
    assert _row(parsed, "inventory")["values"] == {
        "2025": None,
        "2024": 2386,
        "2023": 14618,
    }
    assert _row(parsed, "total_assets")["values"] == {"2025": 12063362, "2024": 11903502, "2023": 11451438}
    assert _row(parsed, "total_debt")["values"] == {
        "2025": 1682552,
        "2024": 2546947,
        "2023": 2330950,
    }
    assert not any(
        row["canonical_key"] in {"total_debt", "debt_maturity_unspecified"}
        and "occupancy advances" in row["raw_label"].lower()
        for row in parsed["rows"]
    )
    assert _row(parsed, "operating_cashflow")["values"] == {"2025": 410250, "2024": 595261}
    assert _row(parsed, "investing_cashflow")["values"] == {"2025": -525579, "2024": -778832}
    assert _row(parsed, "financing_cashflow")["values"] == {"2025": 91178, "2024": 197501}
    assert _row(parsed, "net_change_in_cash")["values"] == {"2025": -24151, "2024": 13930}
    assert _row(parsed, "shareholders_equity")["values"] == {
        "2025": 4261123,
        "2024": 3746373,
        "2023": 4198267,
    }
    assert _row(parsed, "total_liabilities")["values"] == {
        "2025": 7802239,
        "2024": 8157129,
        "2023": 7253171,
    }
    for period, prior_period in (("2025", "2024"), ("2024", "2023")):
        activity_cash_flow = sum(
            _row(parsed, key)["values"][period]
            for key in ("operating_cashflow", "investing_cashflow", "financing_cashflow")
        )
        assert activity_cash_flow == _row(parsed, "net_change_in_cash")["values"][period]
        assert (
            _row(parsed, "cash_and_bank")["values"][period]
            - _row(parsed, "cash_and_bank")["values"][prior_period]
            == _row(parsed, "net_change_in_cash")["values"][period]
        )
        assert (
            _row(parsed, "shareholders_equity")["values"][period]
            + _row(parsed, "total_liabilities")["values"][period]
            == _row(parsed, "total_assets")["values"][period]
        )
    assert _row(parsed, "total_debt")["values"] == {
        "2025": 1682552,
        "2024": 2546947,
        "2023": 2330950,
    }
    assert not any(row["canonical_key"] in {"short_term_debt", "long_term_debt"} for row in parsed["rows"])
    assert parsed["unit"] == "thousands"
    # Statement headers use a bare dollar sign, but the report's notes specify
    # the presentation basis. Currency comes from that explicit declaration.
    assert parsed["currency"] == "NZD"
    from financial_metrics import (
        build_balance_sheet_cash_flow_model,
        derive_ebitda_values,
    )

    derivation_warnings = []
    assert derive_ebitda_values(parsed["rows"], warnings=derivation_warnings) == {}
    assert len([warning for warning in derivation_warnings if "fair-value movement" in warning]) == 2
    model = build_balance_sheet_cash_flow_model(parsed["rows"])
    debt_to_ebitda = next(
        metric for metric in model["metrics"]
        if metric["key"] == "gross_debt_to_ebitda"
    )
    assert debt_to_ebitda["values"]
    assert set(debt_to_ebitda["values"].values()) == {None}
    assert any("fair-value movement" in warning for warning in model["warnings"])


def test_total_expenses_without_an_operating_expense_subtotal_keeps_legacy_mapping():
    parsed = rule_based_extract(["""Profit and Loss (NZD, whole dollars)
    Year ended 31 March 2026
    2026
    Total expenses 75,000
    """])

    assert _row(parsed, "operating_expenses")["values"] == {"2026": 75000}
    total_expense_line = next(
        item for item in parsed["line_items"]
        if item["statement"] == "pnl" and item["raw_label"] == "Total expenses"
    )
    assert total_expense_line["canonical_key"] == "operating_expenses"


def test_small_balance_sheet_amount_is_retained_without_an_explicit_notes_column():
    parsed = rule_based_extract(["""Statement of Financial Position
AS AT 31 MARCH 2025
2025 2024 2023
$000 $000 $000
Inventory 13 2,386 14,618
"""])

    assert _row(parsed, "inventory")["values"] == {
        "2025": 13,
        "2024": 2386,
        "2023": 14618,
    }


def test_inventory_and_goodwill_components_are_not_mistaken_for_totals():
    parsed = rule_based_extract(["""Statement of Financial Position (NZD, whole dollars)
    As at 31 March 2026
    2026 2025
    Current assets
    Raw materials 12,000 10,000
    Finished goods 18,000 15,000
    Total inventory 30,000 25,000
    Non-current assets
    Goodwill 40,000 40,000
    Intangible assets and goodwill 55,000 52,000
    """])

    assert _row(parsed, "inventory")["values"] == {"2026": 30000, "2025": 25000}
    assert _row(parsed, "intangible_assets")["values"] == {"2026": 55000, "2025": 52000}
    for label in ("Raw materials", "Finished goods", "Goodwill"):
        item = next(item for item in parsed["line_items"] if item["raw_label"] == label)
        assert item["canonical_key"] is None


def test_components_without_reported_totals_remain_available_for_review():
    parsed = rule_based_extract(["""Statement of Financial Position (NZD, whole dollars)
    As at 31 March 2026
    2026
    Current assets
    Raw materials 12,000
    Finished goods 18,000
    Non-current assets
    Goodwill 40,000
    """])

    assert not any(row["canonical_key"] in {"inventory", "intangible_assets"} for row in parsed["rows"])
    assert {item["raw_label"] for item in parsed["line_items"]} >= {
        "Raw materials", "Finished goods", "Goodwill",
    }


def test_interest_cost_components_sum_without_treating_missing_periods_as_zero():
    parsed = rule_based_extract(["""Statement of Financial Performance
    NOTES 2025 % 2024 % 2023 %
    Interest - Bank Overdraft 1,000 0% - - - -
    Interest - IRD 250 0% 100 0% - -
    """])

    assert _row(parsed, "interest_expense")["values"] == {
        "2025": 1250.0,
        "2024": 100.0,
    }
    assert _row(parsed, "interest_expense")["raw_label"] == "Interest - Bank Overdraft; Interest - IRD"


def test_explicit_interest_cost_total_overrides_detail_even_when_listed_first():
    parsed = rule_based_extract(["""Statement of Financial Performance
    NOTES 2025 % 2024 %
    Total Finance Costs 1,300 0% 200 0%
    Interest - Bank Overdraft 1,000 0% 50 0%
    Interest - IRD 250 0% 100 0%
    """])

    assert _row(parsed, "interest_expense")["values"] == {"2025": 1300.0, "2024": 200.0}


def test_tax_adjustments_and_interest_income_cannot_become_depreciation_or_interest_expense():
    parsed = rule_based_extract(["""StatementofProfitorLoss
    2026 2025
    Sales 1200000 1000000
    GainonSaleofFixedAssets 3000 5000
    InterestReceived 900 800
    Depreciation 30000 20000
    TotalLessDepreciation 30000 20000
    SurplusbeforeTax 150000 100000
    TaxExpense 42000 28000
    TotalTaxationandAdjustments 42000 28000
    NetProfit(Loss)for theYear 108000 72000
    """])
    assert _row(parsed, "depreciation")["values"]["2026"] == 30000
    assert _row(parsed, "pbt")["values"]["2026"] == 150000
    assert _row(parsed, "interest_income")["values"]["2026"] == 900
    assert _row(parsed, "total_taxation_adjustments")["values"] == {"2026": 42000, "2025": 28000}
    assert not any(r["canonical_key"] == "interest_expense" for r in parsed["rows"])


def test_compact_balance_sheet_headers_and_totals_keep_both_years_and_currency():
    parsed = rule_based_extract(["""Balance Sheet
    Example Business
    NOTES 31MAR2025 31MAR2024
    CurrentAssets
    CashandBank 0 75
    TotalAssets 150000 140000
    """, """BalanceSheet
    NOTES 31MAR2025 31MAR2024
    TotalLiabilities 50000 60000
    TotalEquity 100000 80000
    Exchange rates used to convert foreign currency into NZD
    0.909559AUD(AustralianDollar)
    """])
    assert _row(parsed, "total_assets")["values"] == {"2025": 150000, "2024": 140000}
    assert _row(parsed, "cash_and_bank")["values"] == {"2025": 0, "2024": 75}
    assert _row(parsed, "shareholders_equity")["values"]["2025"] == 100000
    assert parsed["currency"] is None


def test_unfamiliar_labels_are_reviewable_and_confirmations_apply_to_new_periods():
    first = """Income Statement
    2024 2023
    Subscription takings 150000 130000
    Trading result after tax 30000 20000
    """
    initial = rule_based_extract([first])
    assert initial["rows"] == []
    assert len(initial["line_items"]) == 2
    mappings = [
        {"statement": "pnl", "section": "", "raw_label": "Subscription takings", "canonical_key": "revenue"},
        {"statement": "pnl", "section": "", "raw_label": "Trading result after tax", "canonical_key": "net_profit"},
    ]
    learned = rule_based_extract([first.replace("2024 2023", "2026 2025").replace("150000", "175000")], confirmed_mappings=mappings)
    assert _row(learned, "revenue")["values"]["2026"] == 175000
    assert _row(learned, "revenue")["raw_label"] == "Subscription takings"
    assert all(r["mapping_status"] == "confirmed" for r in learned["line_items"])


def test_learned_shareholder_loan_label_respects_asset_versus_liability_context():
    mapping = {"statement": "bs", "section": "current_liabilities", "raw_label": "Owner settlement account", "canonical_key": "short_term_debt"}
    parsed = rule_based_extract(["""Balance Sheet
    2026 2025
    Current Assets
    Owner settlement account 20000 15000
    Current Liabilities
    Owner settlement account 60000 40000
    """], confirmed_mappings=[mapping])
    assert _row(parsed, "short_term_debt")["values"]["2026"] == 60000
    assert parsed["line_items"][0]["canonical_key"] is None


def test_empty_document_does_not_crash_or_invent_financial_rows():
    assert rule_based_extract([])["rows"] == []


def test_total_other_income_is_extracted_as_a_separate_reported_pnl_total():
    parsed = rule_based_extract(["""Statement of Financial Performance
    2025 2024
    Gross Profit 600000 550000
    Total Other Income 100000 90000
    Total Expenses (300000) (280000)
    """])

    assert _row(parsed, "other_income")["values"] == {"2025": 100000, "2024": 90000}
    assert not any(row["canonical_key"] == "revenue" for row in parsed["rows"])


def test_scanned_financial_performance_with_percentage_columns_and_wrapped_tax_label():
    parsed = rule_based_extract(["""Statement of Financial Performance
    NOTES 2026 % 2025 % 2024 %
    Sales 1,800,000 100% 1,600,000 100% 1,400,000 100%
    Gross Profit 900,000 50% 720,000 45% 560,000 40%
    Gross Profit % 50 0% 45 0% 40 0%
    Depreciation 25,000 1% 20,000 1% 18,000 1%
    Interest Received - - 50 0% 40 0%
    """, """Statement of Financial Performance
    NOTES 2026 % 2025 % 2024 %
    Net Profit (Loss) Before (100,000) -6% 200,000 13% 150,000 11%
    Taxation
    Income Tax Expense 2 - - 56,000 4% 42,000 3%
    Net Profit (Loss) for the Year (100,000) -6% 144,000 9% 108,000 8%
    """])
    assert _row(parsed, "revenue")["values"] == {"2026": 1800000, "2025": 1600000, "2024": 1400000}
    assert _row(parsed, "gross_profit")["values"]["2026"] == 900000
    assert _row(parsed, "interest_income")["values"] == {"2026": None, "2025": 50, "2024": 40}
    assert _row(parsed, "pbt")["values"]["2026"] == -100000
    assert _row(parsed, "tax")["values"] == {"2026": None, "2025": 56000, "2024": 42000}
    assert _row(parsed, "net_profit")["values"]["2025"] == 144000
    assert not any(line["raw_label"].endswith("%") for line in parsed["line_items"])


def test_ocr_thousands_repair_requires_corroborating_amount_on_same_page():
    parsed = rule_based_extract(["""Balance Sheet
    2026 2025
    Total Current Liabilities 125,750 90,000
    Total Liabilities 125.750 90,000
    Cash and Bank 12.345 10.25
    """])
    assert _row(parsed, "total_liabilities")["values"]["2026"] == 125750
    assert _row(parsed, "cash_and_bank")["values"]["2026"] == 12.345


def test_ocr_wrapped_profit_label_with_initial_letter_on_amount_line():
    parsed = rule_based_extract(["""Statement of Financial Performance
    2026 % 2025 %
    Sales 500,000 100% 400,000 100%
et Profit (Loss) Before
N . ( ) 50,000 10% (20,000) -5%
Taxation
    """])
    assert _row(parsed, "pbt")["values"] == {"2026": 50000, "2025": -20000}


def test_hyphenated_loan_names_are_not_shortened_to_a_generic_loan_label():
    parsed = rule_based_extract(["""Balance Sheet
    2026 2025
    Current Assets ee ee
    Loan - Related Business Limited 12000 10000
    Current Liabilities
    Loan - Another Business Limited 60000 40000
    """])
    assert [(line['raw_label'], line['section']) for line in parsed['line_items']] == [
        ('Loan - Related Business Limited', 'current_assets'),
        ('Loan - Another Business Limited', 'current_liabilities'),
    ]


def test_ocr_border_and_corrupted_percent_cells_do_not_hide_or_shift_money():
    parsed = rule_based_extract(["""Statement of Financial Performance
    NOTES 2026 % 2025 % 2024 % |
    Sales 900,000 100% 800,000 100% 700,000 100% |
    Total Cost of Sales 420,000 4T% 400,000 50% 350,000 50% |
    Net Profit (Loss) for the Year 90,000 10% 56,000 7% 49,000 TM%
    """])
    assert _row(parsed, "revenue")["values"]["2026"] == 900000
    assert _row(parsed, "cogs")["values"] == {"2026": 420000, "2025": 400000, "2024": 350000}
    assert _row(parsed, "net_profit")["values"]["2024"] == 49000
def test_review_excludes_date_headings_and_currency_footnotes():
    result = rule_based_extract([
        "Profit and Loss\nFor the year ended 31 March 2026\n2026 2025\n"
        "Revenue 100000 90000\nWages&Salaries 30000 28000\n"
        "ProfitandLoss ExampleCompany 6May2026\n"
        "• 31Mar2026 31Mar2025\n0.909559AUD(AustralianDollar) 0.91"
    ])
    assert [item['raw_label'] for item in result['line_items']] == ['Revenue', 'Wages&Salaries']
    assert next(row for row in result['rows'] if row['canonical_key'] == 'wages_salaries')['values']['2026'] == 30000


def test_aft_2025_annual_report_keeps_columns_and_cash_flow_labels_aligned():
    # Compact statement excerpts transcribed from AFT Pharmaceuticals Limited,
    # Annual Report 2025, printed pp. 67-71. The heading says "Financial
    # Statements 2024-2025" before the actual column header "2025 2024".
    # Source: https://api.nzx.com/public/announcement/452011/attachment/443928/452011-443928.pdf
    pages = [
        """FINANCIAL STATEMENTS 2024-2025
Consolidated Income Statement
For The Year Ended 31 March 2025
2025 2024
Note $’000 $’000
Revenue 4 208,021 195,411
Cost of sales (116,308) (107,139)
Gross profit 91,713 88,272
Other Income 753 528
Operating profit 17,648 24,235
Finance income 25 66
Interest costs 7 (2,821) (3,686)
Other finance gain / (loss) 7 1,182 1,404
Profit before tax 16,034 22,019
Income tax expense 13 (4,634) (6,410)
Net Income 11,400 15,609
""",
        """FINANCIAL STATEMENTS 2024-2025
Consolidated Statement Of Comprehensive Income
For The Year Ended 31 March 2025
2025 2024
Note $’000 $’000
Profit after tax 11,400 15,609
Other comprehensive loss for the year, net of tax (342) (67)
Total comprehensive income 11,058 15,542
""",
        """FINANCIAL STATEMENTS 2024-2025
Consolidated Balance Sheet
As at 31 March 2025
2025 2024
Note $'000 $'000
Current assets
Cash and cash equivalents 11,110 12,040
Total current assets 108,342 105,727
Non-current assets
Property, plant and equipment 479 363
Intangible assets 58,223 53,459
Right of use assets 2,771 3,458
Total assets 169,815 165,257
Current liabilities
Lease liabilities 728 796
Related party loan 1,083 -
Total current liabilities 43,256 46,068
Non-current liabilities
Interest bearing liabilities 25,600 28,200
Total liabilities 72,738 77,462
Total equity 97,077 87,795
Total liabilities and equity 169,815 165,257
""",
        """FINANCIAL STATEMENTS 2024-2025
Consolidated Statement Of Cash Flows
For The Year Ended 31 March 2025
2025 2024
$’000 $’000
CASH FLOWS FROM OPERATING ACTIVITIES
Net cash generated from operating activities 13,176 28,861
CASH FLOWS FROM INVESTING ACTIVITIES
Net cash used in investing activities (6,951) (9,527)
CASH FLOWS FROM FINANCING ACTIVITIES
Net cash used in financing activities (6,811) (10,633)
Net increase/(decrease) in cash (586) 8,701
Impact of foreign exchange on cash and cash equivalents (344) 48
""",
        """Notes to the Financial Statements
The consolidated financial statements are presented in New Zealand dollars
(NZD) rounded to the nearest thousand dollars unless otherwise stated.
""",
    ]

    parsed = rule_based_extract(pages)

    assert _row(parsed, "revenue")["values"] == {"2025": 208_021, "2024": 195_411}
    assert _row(parsed, "cogs")["values"] == {"2025": -116_308, "2024": -107_139}
    assert _row(parsed, "net_profit")["values"] == {"2025": 11_400, "2024": 15_609}
    assert _row(parsed, "finance_income")["values"] == {"2025": 25, "2024": 66}
    assert _row(parsed, "other_finance_gain_loss")["values"] == {"2025": 1_182, "2024": 1_404}
    assert _row(parsed, "cash_and_bank")["values"] == {"2025": 11_110, "2024": 12_040}
    assert _row(parsed, "fixed_assets_net")["values"] == {"2025": 479, "2024": 363}
    assert _row(parsed, "right_of_use_assets")["values"] == {"2025": 2_771, "2024": 3_458}
    assert _row(parsed, "short_term_debt")["values"] == {"2025": 1_811, "2024": 796}
    assert _row(parsed, "total_assets")["values"] == {"2025": 169_815, "2024": 165_257}
    assert _row(parsed, "total_liabilities")["values"] == {"2025": 72_738, "2024": 77_462}
    assert _row(parsed, "shareholders_equity")["values"] == {"2025": 97_077, "2024": 87_795}
    assert _row(parsed, "operating_cashflow")["values"] == {"2025": 13_176, "2024": 28_861}
    assert _row(parsed, "investing_cashflow")["values"] == {"2025": -6_951, "2024": -9_527}
    assert _row(parsed, "financing_cashflow")["values"] == {"2025": -6_811, "2024": -10_633}
    assert _row(parsed, "net_change_in_cash")["values"] == {"2025": -586, "2024": 8_701}
    assert _row(parsed, "effect_of_exchange_rate_changes")["values"] == {"2025": -344, "2024": 48}
    assert parsed["currency"] == "NZD"
    assert parsed["unit"] == "thousands"
    assert not any(
        item["canonical_key"] == "net_profit" and item["raw_label"] == "Total comprehensive income"
        for item in parsed["line_items"]
    )
    assert any(
        item["canonical_key"] == "long_term_debt" and item["raw_label"] == "Interest bearing liabilities"
        for item in parsed["line_items"]
    )


def test_comvita_fy2026_primary_statement_rows_and_d_and_a_bridge():
    # Compact public-source excerpts from Comvita Limited's audited FY2026
    # annual report. Official PDF: https://comvita.co.nz/cdn/shop/files/Annual_Report_2026_WEB_FA.pdf?v=532612328412886246
    pages = [
        """Consolidated Income Statement
FOR THE YEAR ENDED
In thousands of New Zealand dollars Note 30 June 2026 30 June 2025
Revenue 2 212,964 192,428
Cost of sales (98,166) (109,728)
Gross profit 114,798 82,700
Operating profit/(loss) before financing costs 14,018 (28,986)
Finance income 11 44 133
Finance expenses 11 (6,304) (8,116)
Fair value movement in biological assets 20 394 (3,522)
Profit/(Loss) before income tax 8,152 (94,416)
Income tax expense (409) (10,343)
Profit/(Loss) after tax 7,743 (104,759)
""",
        """Consolidated Statement of Financial Position
AS AT
In thousands of New Zealand dollars Note 30 June 2026 30 June 2025
Assets
Property, plant and equipment 16 29,063 28,656
Intangible assets and goodwill 18 225 –
Right-of-use assets 17 8,799 9,868
Biological assets 20 1,668 1,274
Derivatives 22 – 1,300
Deferred tax asset 7 561 –
Sundry receivables 14 – 814
Total non-current assets 40,316 41,912
Cash and cash equivalents 13,002 9,001
Inventory 12 79,878 89,043
Trade receivables 13 20,873 21,746
Sundry receivables 14 10,482 9,701
Derivatives 22 – 1,943
Tax receivable 7 330 1
Total current assets 124,565 131,435
Total assets 164,881 173,347
Equity
Total equity 96,826 54,898
Liabilities
Loans and borrowings 10 12,462 23,912
Trade and other payables 15 720 376
Derivatives 22 970 –
Lease liabilities 12,371 14,756
Deferred tax liability 7 – 2
Total non-current liabilities 26,523 39,046
Loans and borrowings 10 – 47,443
Trade and other payables 15 32,169 25,228
Lease liabilities 5,711 5,591
Tax payable 7 863 1,141
Derivatives 22 2,789 –
Total current liabilities 41,532 79,403
Total liabilities 68,055 118,449
""",
        """Consolidated Statement of Cash Flows
FOR THE YEAR ENDED
In thousands of New Zealand dollars Note 30 June 2026 30 June 2025
Net cash flows from operating activities 4 40,260 34,136
Net cash flows from investing activities (1,447) (1,664)
Net cash flows from financing activities (35,466) (31,646)
Net increase in cash and cash equivalents 3,347 826
Effect of exchange rate fluctuations on cash held 654 19
""",
        """04. Operating cash flow
Reconciliation of the profit/(loss) for the year with the net cash from operating activities
In thousands of New Zealand dollars Note 30 June 2026 30 June 2025
Profit for the year 7,743 (104,759)
Adjustments for:
Depreciation 8,982 11,838
Amortisation 10 456
""",
    ]

    parsed = rule_based_extract(pages)
    assert parsed["currency"] == "NZD"
    assert parsed["unit"] == "thousands"
    assert _row(parsed, "revenue")["values"] == {"2026": 212_964, "2025": 192_428}
    assert _row(parsed, "ebit")["values"] == {"2026": 14_018, "2025": -28_986}
    assert _row(parsed, "finance_income")["values"] == {"2026": 44, "2025": 133}
    assert _row(parsed, "interest_expense")["values"] == {"2026": -6_304, "2025": -8_116}
    assert _row(parsed, "fair_value_movement")["values"] == {"2026": 394, "2025": -3_522}
    assert _row(parsed, "pbt")["values"] == {"2026": 8_152, "2025": -94_416}
    assert _row(parsed, "net_profit")["values"] == {"2026": 7_743, "2025": -104_759}
    assert _row(parsed, "total_assets")["values"] == {"2026": 164_881, "2025": 173_347}
    assert _row(parsed, "shareholders_equity")["values"] == {"2026": 96_826, "2025": 54_898}
    assert _row(parsed, "intangible_assets")["values"] == {"2026": 225, "2025": None}
    assert _row(parsed, "biological_assets")["values"] == {"2026": 1_668, "2025": 1_274}
    assert _row(parsed, "other_current_assets")["values"] == {"2026": 10_812, "2025": 11_645}
    assert _row(parsed, "short_term_debt")["values"] == {"2026": 5_711, "2025": 53_034}
    assert _row(parsed, "long_term_debt")["values"] == {"2026": 24_833, "2025": 38_668}
    assert _row(parsed, "other_current_liab")["values"] == {"2026": 3_652, "2025": 1_141}
    assert _row(parsed, "other_noncurrent_liab")["values"] == {"2026": 1_690, "2025": 378}
    assert _row(parsed, "trade_and_other_payables")["values"] == {"2026": 32_169, "2025": 25_228}
    assert _row(parsed, "total_current_liab")["values"] == {"2026": 41_532, "2025": 79_403}
    assert _row(parsed, "total_noncurrent_liab")["values"] == {"2026": 26_523, "2025": 39_046}
    assert _row(parsed, "operating_cashflow")["values"] == {"2026": 40_260, "2025": 34_136}
    assert _row(parsed, "investing_cashflow")["values"] == {"2026": -1_447, "2025": -1_664}
    assert _row(parsed, "financing_cashflow")["values"] == {"2026": -35_466, "2025": -31_646}
    assert _row(parsed, "net_change_in_cash")["values"] == {"2026": 3_347, "2025": 826}
    assert _row(parsed, "effect_of_exchange_rate_changes")["values"] == {"2026": 654, "2025": 19}
    assert _row(parsed, "depreciation_addback")["values"] == {"2026": 8_992, "2025": 12_294}
    assert _row(parsed, "revenue")["period_labels"] == {
        "2026": "For the year ended 30 June 2026",
        "2025": "For the year ended 30 June 2025",
    }
    assert _row(parsed, "cash_and_bank")["period_labels"] == {
        "2026": "As at 30 June 2026",
        "2025": "As at 30 June 2025",
    }
    from financial_metrics import derive_ebitda_values
    warnings = []
    assert derive_ebitda_values(parsed["rows"], warnings=warnings) == {
        "2026": 23_010.0,
        "2025": -16_692.0,
    }
    assert any("supporting cash-flow reconciliation" in warning for warning in warnings)
