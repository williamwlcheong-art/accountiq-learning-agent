import copy

import pdfplumber
import pytest

from financial_scenario_report import (
    build_financial_scenario_report_appendix, normalise_financial_scenario_payload,
    validate_financial_scenario_report_appendix,
)
from main import _render_report_sections_html
from report_rendering import write_report_pdf
from scenario_reverse_stress import reverse_stress_cash_reserve
from test_monthly_cash_timing import schedule
from test_scenario_reverse_stress import simple_payload


@pytest.mark.parametrize("flag", ["true", 1, None, {}])
def test_reverse_stress_flag_requires_boolean(flag):
    with pytest.raises(ValueError, match="true or false"):
        normalise_financial_scenario_payload({**simple_payload(), "include_reverse_stress": flag})


def test_reverse_stress_requires_reserve_and_is_opt_in():
    payload = simple_payload()
    assert "cash_reserve_reverse_stress_table" not in build_financial_scenario_report_appendix(payload)
    del payload["minimum_cash_reserve"]
    with pytest.raises(ValueError, match="minimum cash reserve"):
        normalise_financial_scenario_payload({**payload, "include_reverse_stress": True})


@pytest.mark.parametrize("report_type", ["valuation_advisory", "bank_credit_paper"])
@pytest.mark.parametrize("monthly", [False, True])
def test_reverse_stress_recalculated_and_rendered_in_both_reports(tmp_path, report_type, monthly):
    payload = simple_payload()
    payload["include_reverse_stress"] = True
    if monthly:
        payload["monthly_cash_timing_schedule"] = schedule()
        payload["monthly_cash_timing_schedule"][0]["operations"] = [0] * 11 + [10000]
    original = copy.deepcopy(payload)
    expected = reverse_stress_cash_reserve({k: v for k, v in payload.items() if k != "include_reverse_stress"})
    appendix = build_financial_scenario_report_appendix(payload)
    assert payload == original
    assert validate_financial_scenario_report_appendix(appendix)
    rows = dict(appendix["cash_reserve_reverse_stress_table"]["rows"])
    assert rows["Cash observation basis"] == ("Month-end" if monthly else "Year-end")
    assert rows["First breaching EBITDA margin reduction"] == f"{expected['margin_reduction_pp']:.2f} percentage points"
    section = "financial_scenario_appendix"
    html = _render_report_sections_html({section: appendix}, [section], report_type)
    assert "Cash reserve reverse stress" in html
    assert rows["First breaching EBITDA margin reduction"] in html
    path = tmp_path / "report.pdf"
    write_report_pdf(path, company_name="Fictional Limited", report_label="Illustrative report", report_type=report_type,
                     intake_answers={}, sections={section: appendix}, section_order=[section],
                     section_titles={section: "Financial scenario"}, report_id=1, generated_at="2026-12-22")
    with pdfplumber.open(path) as pdf:
        text = " ".join(" ".join((page.extract_text() or "").split()) for page in pdf.pages)
    assert "Cash reserve reverse stress" in text
    assert rows["First breaching EBITDA margin reduction"] in text
