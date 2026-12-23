import io
import shutil
import subprocess
from datetime import date

import pytest
from openpyxl import load_workbook

from financial_scenario import build_financial_cash_flow_scenario
from financial_scenario_report import (
    build_financial_scenario_report_appendix, normalise_financial_scenario_payload,
    validate_financial_scenario_report_appendix,
)
from financial_scenario_workbook import build_financial_scenario_workbook
from monthly_cash_timing import (
    ACTIVITIES, FINANCING_COMPONENTS, calculate_monthly_cash_timing, fiscal_month_labels,
    normalise_monthly_cash_timing, normalise_monthly_financing_timing,
    summarize_monthly_cash_timing,
)
from test_financial_scenario import _scenario_payload


def schedule():
    return [{key: [833] * 11 + [837] for key in ACTIVITIES} for _ in range(3)]


def payload_with_timing():
    payload = _scenario_payload()
    payload["monthly_cash_timing_schedule"] = schedule()
    payload["monthly_cash_timing_schedule"][0]["investing"] = [10000] + [0] * 11
    payload["downside_sensitivity"] = {
        "revenue_growth_reduction_pp": 5, "ebitda_margin_reduction_pp": 2,
        "interest_rate_increase_pp": 2,
    }
    return payload


def test_fiscal_month_labels_follow_source_cutoff_and_avoid_unknown_dates():
    assert fiscal_month_labels(date(2025, 3, 31), 1)[::11] == ["April 2025", "March 2026"]
    assert fiscal_month_labels(date(2024, 2, 29), 2)[::11] == ["March 2025", "February 2026"]
    assert fiscal_month_labels(date(2025, 3, 15), 1) is None
    assert fiscal_month_labels(None, 1) is None
    assert fiscal_month_labels(date(9999, 12, 31), 1) is None


def test_monthly_cash_rounds_signed_half_cents_away_from_zero():
    weights = {key: [10000] + [0] * 11 for key in ACTIVITIES}
    projection = {
        "year": 1, "opening_cash": -1.005, "closing_cash": -1.005,
        "cash_flow_from_operations": 1.005, "cash_flow_from_investing": -1.005,
        "cash_flow_from_financing": 0,
    }
    first = calculate_monthly_cash_timing([projection], [weights])[0]["months"][0]
    assert (first["opening"], first["operations"], first["investing"], first["closing"]) == (
        -1.01, 1.01, -1.01, -1.01,
    )


def financing_schedule():
    return [{key: [833] * 11 + [837] for key in FINANCING_COMPONENTS} for _ in range(3)]


def test_gross_financing_timing_exposes_offsetting_annual_flows():
    annual = {"year": 1, "opening_cash": 10, "closing_cash": 10,
              "cash_flow_from_operations": 0, "cash_flow_from_investing": 0,
              "cash_flow_from_financing": 0, "new_borrowing": 100,
              "owner_capital_contributions": 0, "interest": 0,
              "principal_repayment": 100, "owner_distributions": 0}
    gross = financing_schedule()
    gross[0]["new_borrowing"] = [0] * 11 + [10000]
    gross[0]["principal_repayment"] = [10000] + [0] * 11
    net = calculate_monthly_cash_timing([annual], schedule())[0]
    detailed = calculate_monthly_cash_timing([annual], schedule(), gross)[0]
    assert net["lowest_cash"] == 10
    assert detailed["lowest_cash"] == -90
    assert detailed["first_shortfall_month"] == 1
    assert detailed["cash_needed_to_avoid_shortfall"] == 90
    assert detailed["months"][0]["financing_components"]["principal_repayment"] == -100
    assert detailed["months"][-1]["financing_components"]["new_borrowing"] == 100
    assert detailed["months"][-1]["closing"] == 10


def test_financing_timing_round_trips_report_and_workbook():
    payload = payload_with_timing()
    payload["monthly_financing_timing_schedule"] = financing_schedule()
    assert normalise_financial_scenario_payload(payload)["monthly_financing_timing_schedule"] == financing_schedule()
    result = build_financial_cash_flow_scenario(payload)
    for case in (result, result["downside_sensitivity"]["result"]):
        for timing, annual in zip(case["monthly_cash_timing"], case["projections"]):
            assert timing["status"] == "available"
            assert timing["months"][-1]["closing"] == annual["closing_cash"]
            for month in timing["months"]:
                assert sum(month["financing_components"].values()) == pytest.approx(month["financing"], abs=.001)
    appendix = build_financial_scenario_report_appendix(payload)
    assert len(appendix["monthly_financing_allocation_table"]["rows"]) == 36
    assert validate_financial_scenario_report_appendix(appendix)
    book = load_workbook(io.BytesIO(build_financial_scenario_workbook(payload)))
    assert "Monthly financing timing" in book.sheetnames
    assert "Monthly financing timing" in book["Monthly cash timing"]["I8"].value
    assert "Forecast!D27" in book["Monthly financing timing"]["H8"].value
    assert "Forecast!D28" in book["Monthly financing timing"]["K8"].value
    payload.pop("monthly_cash_timing_schedule")
    with pytest.raises(ValueError, match="requires a monthly cash timing"):
        normalise_financial_scenario_payload(payload)
    bad = financing_schedule()
    bad[0]["interest"][0] = 0
    with pytest.raises(ValueError):
        normalise_monthly_financing_timing(bad)


def test_fiscal_month_labels_reach_report_and_workbook():
    payload = payload_with_timing()
    result = build_financial_cash_flow_scenario(payload)
    assert result["projections"][0]["cash_timing_month_labels"][0] == "April 2025"
    appendix = build_financial_scenario_report_appendix(payload)
    assert appendix["monthly_cash_allocation_table"]["rows"][0][1] == "Month 1 · April 2025"
    book = load_workbook(io.BytesIO(build_financial_scenario_workbook(payload)))
    assert book["Monthly cash timing"]["B8"].value == "Month 1 · April 2025"
    payload["base"]["pnl_period"] = "FY2025"
    payload["base"]["balance_sheet_period"] = "FY2025"
    assert build_financial_cash_flow_scenario(payload)["projections"][0]["cash_timing_month_labels"] is None


@pytest.mark.parametrize("mutate", [
    lambda s: s.pop(),
    lambda s: s[0].pop("operations"),
    lambda s: s[0]["operations"].__setitem__(0, True),
    lambda s: s[0]["operations"].__setitem__(0, 1.5),
    lambda s: s[0]["operations"].__setitem__(0, -1),
    lambda s: s[0]["operations"].__setitem__(0, 10001),
    lambda s: s[0]["operations"].__setitem__(0, 832),
    lambda s: s[0]["operations"].pop(),
    lambda s: s[0].update(results=[]),
])
def test_invalid_allocations_are_rejected(mutate):
    value = schedule()
    mutate(value)
    with pytest.raises(ValueError):
        normalise_monthly_cash_timing(value)


def test_monthly_cash_reconciles_both_cases_and_report():
    payload = payload_with_timing()
    result = build_financial_cash_flow_scenario(payload)
    assert normalise_financial_scenario_payload(payload)["monthly_cash_timing_schedule"] == payload["monthly_cash_timing_schedule"]
    for case in (result, result["downside_sensitivity"]["result"]):
        for timing, annual in zip(case["monthly_cash_timing"], case["projections"]):
            assert timing["status"] == "available"
            assert timing["months"][0]["opening"] == annual["opening_cash"]
            assert timing["months"][-1]["closing"] == annual["closing_cash"]
            for activity, field in zip(ACTIVITIES, (
                "cash_flow_from_operations", "cash_flow_from_investing", "cash_flow_from_financing",
            )):
                assert sum(round(month[activity] * 100) for month in timing["months"]) == round(annual[field] * 100)
            assert timing["lowest_cash"] == min(month["closing"] for month in timing["months"])
            assert timing["cash_needed_to_avoid_shortfall"] == max(0, -timing["lowest_cash"])
    appendix = build_financial_scenario_report_appendix(payload)
    assert validate_financial_scenario_report_appendix(appendix)
    assert len(appendix["monthly_cash_allocation_table"]["rows"]) == 36
    assert len(appendix["monthly_cash_timing_table"]["rows"]) == 6
    assert appendix["monthly_cash_allocation_table"]["rows"][0][-2] == "100.00%"
    rows = appendix["monthly_funding_summary_table"]["rows"]
    assert [row[0] for row in rows] == ["Base", "Downside"]
    for row, case in zip(rows, (result, result["downside_sensitivity"]["result"])):
        timings = case["monthly_cash_timing"]
        lowest = min(timings, key=lambda item: item["lowest_cash"])
        first = next((item for item in timings if item["first_shortfall_month"]), None)
        assert row[2].startswith(f"Year {lowest['year']} · Month {lowest['lowest_month']}")
        assert row[3].startswith(f"Year {first['year']} · Month {first['first_shortfall_month']}") if first else row[3] == "None"


def test_three_year_funding_summary_uses_peak_need_and_requires_complete_data():
    timings = [
        {"year": 1, "status": "available", "lowest_cash": -10, "lowest_month": 2,
         "first_shortfall_month": 2, "cash_needed_to_avoid_shortfall": 10},
        {"year": 2, "status": "available", "lowest_cash": -50, "lowest_month": 4,
         "first_shortfall_month": 1, "cash_needed_to_avoid_shortfall": 50},
        {"year": 3, "status": "available", "lowest_cash": 30, "lowest_month": 1,
         "first_shortfall_month": None, "cash_needed_to_avoid_shortfall": 0},
    ]
    assert summarize_monthly_cash_timing(timings) == {
        "status": "available", "lowest_cash": -50, "lowest_year": 2, "lowest_month": 4,
        "first_shortfall_year": 1, "first_shortfall_month": 2, "cash_needed": 50,
    }
    assert summarize_monthly_cash_timing([])["status"] == "unavailable"
    assert summarize_monthly_cash_timing([*timings[:2], {"status": "unavailable"}])["status"] == "unavailable"


def test_front_loaded_shortfall_and_rounding_and_unavailable():
    weights = schedule()
    weights[0]["investing"] = [10000] + [0] * 11
    annual = {"year": 1, "opening_cash": 100, "closing_cash": 120,
              "cash_flow_from_operations": 120, "cash_flow_from_investing": -180,
              "cash_flow_from_financing": 80}
    timing = calculate_monthly_cash_timing([annual], weights)[0]
    assert timing["first_shortfall_month"] == 1
    assert timing["lowest_cash"] < 0
    assert timing["cash_needed_to_avoid_shortfall"] == -timing["lowest_cash"]
    assert timing["months"][-1]["closing"] == 120
    adjusted = calculate_monthly_cash_timing([{**annual, "closing_cash": 120.01}], weights)[0]
    assert adjusted["rounding_adjustment"] == 0.01
    assert adjusted["months"][-1]["closing"] == 120.01
    for change in ({"closing_cash": 125}, {"opening_cash": float("inf")}, {"opening_cash": 1e100}):
        assert calculate_monthly_cash_timing([{**annual, **change}], weights)[0]["status"] == "unavailable"


def test_workbook_contains_editable_linked_monthly_schedule():
    book = load_workbook(io.BytesIO(build_financial_scenario_workbook(payload_with_timing())))
    sheet = book["Monthly cash timing"]
    assert sheet["D8"].value == 1
    assert sheet["D8"].number_format == "0.00%"
    assert sheet["K5"].data_type == "f"
    assert "Forecast!D40" in sheet["G8"].value
    assert sheet["K19"].data_type == "f"
    assert sheet["C20"].value == "=SUM(C8:C19)"
    assert sheet["C62"].value == '=IF(K5<>"Ready","",MIN(K8:K19))'
    assert sheet["D62"].value == '=IF(K5<>"Ready","",MAX(0,-C62))'
    assert sheet["B71"].value == '=IF(COUNT(C62:C64)=3,MIN(C62:C64),"")'
    assert sheet["D71"].value == '=IF(COUNT(D62:D64)=3,MAX(D62:D64),"")'
    assert sheet.data_validations.count == 3
    assert "Monthly cash timing" not in load_workbook(io.BytesIO(build_financial_scenario_workbook(_scenario_payload()))).sheetnames


@pytest.mark.skipif(not shutil.which("soffice"), reason="LibreOffice is needed to recalculate the workbook")
@pytest.mark.parametrize("detailed", [False, True])
def test_recalculated_workbook_matches_monthly_model(tmp_path, detailed):
    payload = payload_with_timing()
    if detailed:
        payload["monthly_financing_timing_schedule"] = financing_schedule()
        payload["monthly_financing_timing_schedule"][0]["new_borrowing"] = [0] * 11 + [10000]
        payload["monthly_financing_timing_schedule"][0]["principal_repayment"] = [10000] + [0] * 11
    expected = build_financial_cash_flow_scenario(payload)
    source, output = tmp_path / "source", tmp_path / "output"
    source.mkdir()
    output.mkdir()
    for case in ("Base", "Downside"):
        book = load_workbook(io.BytesIO(build_financial_scenario_workbook(payload)))
        book["Inputs"]["C5"] = case
        book.save(source / f"{case}.xlsx")
    book = load_workbook(io.BytesIO(build_financial_scenario_workbook(payload)))
    book["Monthly cash timing"]["C8"] = 0
    book.save(source / "invalid.xlsx")
    if detailed:
        book = load_workbook(io.BytesIO(build_financial_scenario_workbook(payload)))
        book["Monthly financing timing"]["C8"] = 0.1
        book.save(source / "invalid-gross.xlsx")
    for name, first, second in (("negative", -0.01, 0.1766), ("precision", 0.08331, 0.08329)):
        book = load_workbook(io.BytesIO(build_financial_scenario_workbook(payload)))
        sheet = book["Monthly cash timing"]
        sheet["C8"], sheet["C9"] = first, second
        book.save(source / f"{name}.xlsx")
    completed = subprocess.run([
        shutil.which("soffice"), "--headless", f"-env:UserInstallation={(tmp_path / 'profile').as_uri()}",
        "--convert-to", "xlsx", "--outdir", str(output), *map(str, source.glob("*.xlsx")),
    ], capture_output=True, text=True, timeout=120)
    assert completed.returncode == 0, completed.stderr
    for case, result in (("Base", expected), ("Downside", expected["downside_sensitivity"]["result"])):
        book = load_workbook(output / f"{case}.xlsx", data_only=True)
        sheet = book["Monthly cash timing"]
        lowest = min(result["monthly_cash_timing"], key=lambda item: item["lowest_cash"])
        assert sheet["B71"].value == pytest.approx(lowest["lowest_cash"], abs=0.01, rel=0)
        assert sheet["D71"].value == pytest.approx(lowest["cash_needed_to_avoid_shortfall"], abs=0.01, rel=0)
        assert sheet["C71"].value == sheet.cell(62 + lowest["year"] - 1, 2).value
        for year, timing in enumerate(result["monthly_cash_timing"]):
            assert sheet.cell(5 + year * 16, 11).value == "Ready"
            assert sheet.cell(62 + year, 4).value == pytest.approx(
                timing["cash_needed_to_avoid_shortfall"], abs=0.01, rel=0,
            )
            for index, month in enumerate(timing["months"]):
                row = 8 + year * 16 + index
                for col, key in zip(range(6, 12), ("opening", "operations", "investing", "financing", "rounding", "closing")):
                    assert sheet.cell(row, col).value == pytest.approx(month[key], abs=0.01, rel=0)
                if detailed:
                    gross = book["Monthly financing timing"]
                    for col, key in zip(range(8, 13), FINANCING_COMPONENTS):
                        assert gross.cell(row, col).value == pytest.approx(month["financing_components"][key], abs=0.01, rel=0)
    invalid = load_workbook(output / "invalid.xlsx", data_only=True)["Monthly cash timing"]
    assert invalid["K5"].value == "Check inputs"
    assert invalid["K8"].value in ("", None)
    if detailed:
        invalid_gross = load_workbook(output / "invalid-gross.xlsx", data_only=True)
        assert invalid_gross["Monthly financing timing"]["N5"].value == "Check inputs"
        assert invalid_gross["Monthly cash timing"]["K5"].value == "Check inputs"
    for name in ("negative", "precision"):
        sheet = load_workbook(output / f"{name}.xlsx", data_only=True)["Monthly cash timing"]
        assert sheet["K5"].value == "Check inputs"


@pytest.mark.parametrize("detailed", [False, True])
def test_monthly_timing_is_visible_in_both_report_formats(tmp_path, detailed):
    import pdfplumber
    from main import _render_report_sections_html
    from report_rendering import write_report_pdf

    payload = payload_with_timing()
    if detailed:
        payload["monthly_financing_timing_schedule"] = financing_schedule()
    appendix = build_financial_scenario_report_appendix(payload)
    sections = {"financial_scenario_appendix": appendix}
    for report_type, label in (("valuation_advisory", "Valuation Advisory"), ("bank_credit_paper", "Bank Credit Paper")):
        output = tmp_path / f"{report_type}.pdf"
        write_report_pdf(
            output, company_name="Fictional Timing Limited", report_label=label, report_type=report_type,
            intake_answers={}, sections=sections, section_order=list(sections),
            section_titles={"financial_scenario_appendix": "Management Financial Scenario"},
            report_id=1, generated_at="2026-12-18",
        )
        with pdfplumber.open(output) as pdf:
            text = " ".join(" ".join(page.extract_text() or "" for page in pdf.pages).split())
        html = _render_report_sections_html(sections, list(sections), report_type)
        financing_note = ("Financing is allocated by component" if detailed
                          else "Net financing allocations can conceal")
        for phrase in ("Month 12", "100.00%", "month-end", "Cash needed", "Three-year funding overview",
                       "profit to operating cash", "Add interest classified in financing", financing_note):
            assert phrase in text
            assert phrase in html
        if detailed:
            for phrase in ("Monthly financing component allocations", "Principal", "Distributions"):
                assert phrase in text
                assert phrase in html
