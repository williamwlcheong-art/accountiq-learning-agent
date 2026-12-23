from ocr_layout import financial_ocr_text
from rule_extractor import rule_based_extract


def _words(lines):
    data = {field: [] for field in ("text", "left", "width", "block_num", "par_num", "line_num")}
    for line_no, words in enumerate(lines):
        for text, right in words:
            for field, value in zip(data, (text, right - 25, 25, 1, 1, line_no)):
                data[field].append(value)
    return data


def test_missing_and_corrupted_dash_cells_keep_their_financial_year():
    data = _words([
        [("Balance Sheet", 200)],
        [("NOTES", 300), ("2026", 500), ("2025", 650), ("2024", 800)],
        [("Cash and Bank", 220), ("9,000", 500), ("=", 650), ("4,000", 800)],
        [("Inventories", 220), ("3,000", 500), ("2,000", 650)],
        [("Total Assets", 220), ("80,000", 500), ("70,000", 650), ("60,000", 800)],
    ])
    parsed = rule_based_extract([financial_ocr_text(data)])
    rows = {row['canonical_key']: row['values'] for row in parsed['rows']}
    assert rows['cash_and_bank'] == {'2026': 9000, '2025': None, '2024': 4000}
    assert rows['inventory'] == {'2026': 3000, '2025': 2000, '2024': None}


def test_percentage_columns_keep_blank_money_and_note_reference_separate():
    data = _words([
        [("Income Statement", 200)],
        [("NOTES", 300), ("2026", 500), ("%", 575), ("2025", 700), ("%", 775)],
        [("Sales", 180), ("200,000", 500), ("100%", 575), ("150,000", 700), ("100%", 775)],
        [("Income Tax Expense", 200), ("2", 300), ("14,000", 700), ("9%", 775)],
    ])
    parsed = rule_based_extract([financial_ocr_text(data)])
    rows = {row['canonical_key']: row['values'] for row in parsed['rows']}
    assert rows['revenue'] == {'2026': 200000, '2025': 150000}
    assert rows['tax'] == {'2026': None, '2025': 14000}
