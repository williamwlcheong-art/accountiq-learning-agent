"""An overdrawn bank balance must never become positive cash in credit or valuation."""
import pytest

from financial_metrics import build_balance_sheet_cash_flow_model
from report_prompts import compute_bank_credit_figures
from rule_extractor import rule_based_extract
from valuation import assess_valuation_financial_readiness, derive_reinvestment_assumptions


def rows(cash):
    return [
        {"statement": "pnl", "canonical_key": "revenue", "values": {"FY2025": 1_000_000}, "currency": "NZD"},
        {"statement": "pnl", "canonical_key": "ebitda", "values": {"FY2025": 200_000}, "currency": "NZD"},
        *[{"statement": "bs", "canonical_key": key, "values": {"FY2025": value}, "currency": "NZD"}
          for key, value in {"cash_and_bank": cash, "short_term_debt": 30_000, "long_term_debt": 70_000,
                             "total_current_assets": 200_000, "total_current_liab": 100_000}.items()],
    ]


def test_negative_cash_requires_confirmation_and_is_never_a_positive_credit_offset():
    source = rows(-25_000)
    readiness = assess_valuation_financial_readiness(source)
    assert readiness["requires_cash_confirmation"] is True
    assert readiness["requires_debt_confirmation"] is True
    assert derive_reinvestment_assumptions({}, 1_000_000, 20_000, cash_review_required=True)[
        "working_capital_source"
    ] == "cash_classification_review_required"
    assert any("overdraft" in warning for warning in readiness["warnings"])
    reinvestment = derive_reinvestment_assumptions({
        "cash_and_bank": -25_000, "total_current_assets": 200_000,
        "total_current_liab": 100_000, "short_term_debt": 30_000,
    }, 1_000_000, 20_000)
    assert reinvestment["working_capital_source"] == "cash_classification_review_required"
    assert reinvestment["working_capital_ratio"] == 0

    model = build_balance_sheet_cash_flow_model(source)
    metrics = {metric["key"]: metric for metric in model["metrics"]}
    assert metrics["cash"]["values"]["FY2025"] == -25_000
    for key in ("cash_ratio", "net_debt", "net_debt_to_ebitda"):
        assert metrics[key]["values"]["FY2025"] is None
        assert metrics[key]["statuses"]["FY2025"] == "source_conflict"
    assert metrics["gross_debt"]["values"]["FY2025"] == 100_000
    assert any("overdraft" in warning for warning in model["warnings"])

    credit = compute_bank_credit_figures(source, {})
    assert credit["balance_sheet_strength"]["cash"] == "($25,000)"
    assert credit["balance_sheet_strength"]["net_debt"] == "Not available"
    assert credit["balance_sheet_strength"]["operating_working_capital"] == "Not available"
    assert "overdraft" in str(credit["balance_sheet_strength_table"])


def test_positive_cash_still_offsets_debt():
    source = rows(25_000)
    readiness = assess_valuation_financial_readiness(source)
    assert readiness["requires_cash_confirmation"] is False
    assert readiness["requires_debt_confirmation"] is False
    metrics = {metric["key"]: metric for metric in build_balance_sheet_cash_flow_model(source)["metrics"]}
    assert metrics["net_debt"]["values"]["FY2025"] == 75_000
    assert compute_bank_credit_figures(source, {})["balance_sheet_strength"]["net_debt"] == "$75,000"


def test_conflicting_cash_aliases_require_both_bridge_confirmations():
    source = rows(25_000)
    source.append({"statement": "bs", "canonical_key": "cash_and_equivalents",
                   "values": {"FY2025": -25_000}, "currency": "NZD"})
    readiness = assess_valuation_financial_readiness(source)
    assert readiness["requires_cash_confirmation"] is True
    assert readiness["requires_debt_confirmation"] is True
    assert compute_bank_credit_figures(source, {})["balance_sheet_strength"]["net_debt"] == "Not available"


@pytest.mark.parametrize("caption_amount", ["(25,000)", "-25,000"])
def test_extracted_overdraft_sign_reaches_review(caption_amount):
    parsed = rule_based_extract([f"""Balance Sheet
As at 31 March 2025
2025
Cash and bank {caption_amount}
Total current assets 200,000
Current borrowings 30,000
Non-current borrowings 70,000
"""])
    cash = next(row for row in parsed["rows"] if row["canonical_key"] == "cash_and_bank")
    assert cash["values"]["2025"] == -25_000
    readiness = assess_valuation_financial_readiness(rows(0)[:2] + parsed["rows"])
    assert readiness["requires_cash_confirmation"] is True
    assert readiness["requires_debt_confirmation"] is True
