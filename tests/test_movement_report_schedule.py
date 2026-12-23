import copy

import pdfplumber
import pytest

from historical_movements import attach_movement_report_schedule, validate_movement_report_schedule
from main import _render_report_sections_html
from report_rendering import write_report_pdf


def accounts():
    return [{"statement": "bs", "canonical_key": "cash_and_bank", "values": {"FY2024": 100, "FY2025": 125},
             "currencies": {"FY2024": "NZD", "FY2025": "NZD"},
             "period_labels": {"FY2024": "FY2024", "FY2025": "As at 31 March 2025"},
             "source_details": {year: {"document_id": 7} for year in ("FY2024", "FY2025")}}]


@pytest.mark.parametrize("report_type,section", [("valuation_advisory", "financial_performance"),
                                                 ("bank_credit_paper", "financial_performance_forecast")])
def test_checked_movements_render_and_reject_changes(tmp_path, report_type, section):
    content = {section: {"narrative": "Historical financial statements for review.",
                         "table": {"headers": ["Measure", "Value"], "rows": [["Cash", "NZD 125"]]},
                         "historical_movement_table": {"headers": ["Untrusted"], "rows": [["Wrong"]]}}}
    table, note = attach_movement_report_schedule(content, report_type, accounts())
    assert table["rows"] == [["Cash and bank", "NZD 100.00", "NZD 125.00", "NZD 25.00", "25.00%"]]
    assert "prior cutoff is unconfirmed" in note
    validate_movement_report_schedule(content, report_type, table, note)
    html = _render_report_sections_html(content, [section], report_type)
    assert "Historical financial movements" in html
    assert "prior cutoff is unconfirmed" in html and "NZD 25.00" in html
    path = tmp_path / f"{report_type}.pdf"
    write_report_pdf(path, company_name="Fictional Limited", report_label="Illustrative report", report_type=report_type,
                     intake_answers={}, sections=content, section_order=[section], section_titles={section: "Financial performance"},
                     report_id=1, generated_at="2026-12-21")
    with pdfplumber.open(path) as pdf:
        text = " ".join(" ".join((page.extract_text() or "").split()) for page in pdf.pages)
    assert "Historical financial movements" in text
    assert "prior cutoff is unconfirmed" in text and "NZD 25.00" in text
    changed = copy.deepcopy(content)
    changed[section]["historical_movement_table"]["rows"][0][3] = "NZD 99.00"
    with pytest.raises(ValueError, match="differs"):
        validate_movement_report_schedule(changed, report_type, table, note)
    changed = copy.deepcopy(content)
    changed[section]["narrative"] = "No disclosure."
    with pytest.raises(ValueError, match="disclosure"):
        validate_movement_report_schedule(changed, report_type, table, note)


def test_no_checked_movements_removes_untrusted_schedule():
    content = {"financial_performance": {"narrative": "Existing narrative.", "historical_movement_table": {"rows": [["Wrong"]]}}}
    table, note = attach_movement_report_schedule(content, "valuation_advisory", [])
    assert table is None and not note
    assert "historical_movement_table" not in content["financial_performance"]
    validate_movement_report_schedule(content, "valuation_advisory", table, note)
