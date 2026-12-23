"""Customer money remains separate from corporate cash and operating capital."""
from financial_reconciliation import _balance_sheet_review
from report_prompts import compute_bank_credit_figures
from rule_extractor import rule_based_extract
from valuation import build_balance_sheet_summary_table, derive_reinvestment_assumptions


def test_customer_funds_are_extracted_with_maturity_and_excluded_from_models():
    parsed = rule_based_extract(["""Consolidated Statement of Financial Position
As at 31 March 2025
2025 2024
NZD $000s $000s
Current assets
Cash and cash equivalents 100 90
Cash and cash equivalents - customer funds 200 180
Term deposits - customer funds 300 280
Trade receivables 50 40
Total current assets 650 590
Non-current assets
Term deposits - customer funds 40 30
Total non-current assets 40 30
Total assets 690 620
Current liabilities
Funds due to customers and IRD 500 460
Total current liabilities 500 460
Total liabilities 500 460
Net assets 190 160"""])
    rows = {row["canonical_key"]: row for row in parsed["rows"]}
    assert rows["cash_and_bank"]["values"]["2025"] == 100
    assert rows["customer_funds_cash"]["values"]["2025"] == 200
    assert rows["customer_funds_current_deposits"]["values"]["2025"] == 300
    assert rows["customer_funds_noncurrent_deposits"]["values"]["2025"] == 40
    assert rows["customer_funds_liabilities"]["values"]["2025"] == 500

    balances = dict(cash_and_bank=100, trade_debtors=50, inventory=0, other_current_assets=0,
                    trade_creditors=0, other_current_liab=0, short_term_debt=0,
                    total_current_assets=650, total_current_liab=500,
                    customer_funds_cash=200, customer_funds_current_deposits=300,
                    customer_funds_noncurrent_deposits=40, customer_funds_liabilities=500,
                    fixed_assets_net=40)
    result = derive_reinvestment_assumptions(balances, 1000, 10)
    assert result["working_capital_source"] == "customer_funds_review_required"
    assert result["working_capital_ratio"] == 0
    flat = [dict(statement="bs", row_key=key, period="FY2025", value=value, currency="NZD")
            for key, value in balances.items()]
    review = _balance_sheet_review(flat)
    assert any("customer funds" in warning for warning in review["warnings"])
    grouped = [dict(statement="bs", canonical_key=key, values={"FY2025": value}, currency="NZD")
               for key, value in balances.items()]
    credit = compute_bank_credit_figures(grouped, {"amount_requested": 10, "proposed_term_years": 5})
    assert credit["balance_sheet_strength"]["cash"] != "Not available"
    assert credit["balance_sheet_strength"]["operating_working_capital"] == "Not available"
    assert credit["balance_sheet_strength"]["ntoa"] == "Not available"
    assert any(row[0] == "Cash held for customers" for row in credit["balance_sheet_strength_table"]["rows"])
    table = build_balance_sheet_summary_table(flat, gross_debt=0, cash=100, surplus_assets=0,
        midpoint_enterprise_value=1000, operating_working_capital=0,
        working_capital_source=result["working_capital_source"])
    assert any(row[0] == "Cash held for customers" for row in table["rows"])
