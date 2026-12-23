"""Historical valuations must not use later financial statements."""
from datetime import date

import pytest

from main import _require_valuation_source_dates
from valuation import valuation_future_source_issues


def statements(pnl_label, balance_label):
    return [
        {"statement": "pnl", "row_key": "revenue", "values": {"FY2025": 100000},
         "period_labels": {"FY2025": pnl_label}},
        {"statement": "pnl", "row_key": "ebitda", "values": {"FY2025": 20000},
         "period_labels": {"FY2025": pnl_label}},
        {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "value": 10000,
         "period_label": balance_label},
    ]


def test_dated_sources_after_valuation_are_rejected_at_submission():
    rows = statements("Year ended 30 June 2025", "As at 30 June 2025")
    issues = valuation_future_source_issues(rows, "FY2025", date(2025, 5, 31))
    assert len(issues) == 2  # Revenue and EBITDA share the same source period.
    assert any("balance-sheet" in issue for issue in issues)
    with pytest.raises(ValueError, match="Select statements available"):
        _require_valuation_source_dates({"valuation_base_period": "FY2025"}, rows,
                                       {"valuation_date": "2025-05-31"})


def test_same_day_and_earlier_sources_are_accepted():
    rows = statements("Year ended 30 June 2025", "As at 30 June 2025")
    assert not valuation_future_source_issues(rows, "FY2025", date(2025, 6, 30))
    _require_valuation_source_dates({"valuation_base_period": "FY2025"}, rows,
                                   {"valuation_date": "2025-07-01"})


def test_year_only_future_sources_are_rejected_without_inventing_a_day():
    rows = statements("FY2025", "FY2025")
    assert len(valuation_future_source_issues(rows, "FY2025", date(2024, 12, 31))) == 2
    assert not valuation_future_source_issues(rows, "FY2025", date(2025, 6, 30))


def test_only_selected_pnl_period_is_checked_and_optional_date_is_unchanged():
    rows = statements("Year ended 30 June 2025", "As at 30 June 2025")
    rows.append({"statement": "pnl", "row_key": "revenue", "period": "FY2026", "value": 120000})
    assert not valuation_future_source_issues(rows, "FY2025", date(2025, 7, 1))
    _require_valuation_source_dates({"valuation_base_period": "FY2025"}, rows, {})
    with pytest.raises(ValueError, match="valid valuation date"):
        _require_valuation_source_dates({}, rows, {"valuation_date": "invalid"})
