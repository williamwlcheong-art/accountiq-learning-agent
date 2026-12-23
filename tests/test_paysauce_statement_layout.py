"""Regression for a two-page position statement and repeated signing dates.

Layout observed in the public PaySauce FY2025 report, PDF pages 17–19.
The compact fixture retains only the labels and selected financial facts.
"""
from rule_extractor import _detect_financial_unit_scale, rule_based_extract


def test_thousands_plural_and_tax_benefit_with_position_continuation():
    pages = [
        """Consolidated Statement of Comprehensive Income
For the year ended 31 March 2025
2025 2024
Notes $000s $000s
Operating revenue 4 8,995 7,717
Employee expenses 5 (5,076) (4,470)
Net profit before income tax 460 190
Tax benefit 10 221 1,042
Net profit for the period 681 1,232""",
        """Consolidated Statement of Financial Position
As at 31 March 2025
2025 2024
Notes $000s $000s
Assets
Total assets 43,678 38,634
Current liabilities
Total current liabilities 39,396 35,513""",
        """Consolidated Statement of Financial Position
Non-current liabilities
Lease liabilities 111 77
Total liabilities 39,507 35,590
Net assets 4,171 3,044
For and on behalf of the Board, authorised on 20 May 2025
20 May 2025 20 May 2025""",
        """Consolidated Statement of Cash Flows
For the year ended 31 March 2025
2025 2024
Notes $000s $000s
Net cash from operating activities 17 6,492 2,715""",
    ]
    assert _detect_financial_unit_scale(pages) == ("thousands", False)
    result = rule_based_extract(pages)
    assert result["unit"] == "thousands"
    rows = {row["canonical_key"]: row for row in result["rows"]}
    assert rows["pbt"]["values"] == {"2025": 460, "2024": 190}
    assert rows["tax"]["values"] == {"2025": 221, "2024": 1042}
    assert rows["net_profit"]["values"] == {"2025": 681, "2024": 1232}
    assert rows["total_liabilities"]["values"] == {"2025": 39507, "2024": 35590}
    assert rows["shareholders_equity"]["values"] == {"2025": 4171, "2024": 3044}
    assert set(rows["total_liabilities"]["period_labels"]) == {"2025", "2024"}
