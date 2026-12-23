"""Check reserve headroom against annual and monthly cash, including downside."""
import io
import shutil
import subprocess
from decimal import Decimal

import pytest
from openpyxl import load_workbook

from financial_scenario import build_financial_cash_flow_scenario
from financial_scenario_report import build_financial_scenario_report_appendix, normalise_financial_scenario_payload
from financial_scenario_workbook import build_financial_scenario_workbook
from test_monthly_cash_timing import payload_with_timing
from test_financial_scenario import _scenario_payload


@pytest.mark.parametrize("reserve, expected", [(0.001, 0), (100.005, 100.01), (100.009, 100.01)])
def test_fractional_cent_reserve_uses_consistent_target(reserve, expected):
    payload = payload_with_timing()
    payload["minimum_cash_reserve"] = reserve
    result = build_financial_cash_flow_scenario(payload)
    assert result["cash_reserve"]["minimum_cash_reserve"] == expected
    assert any("rounded to the nearest cent" in warning for warning in result["warnings"])
    for year, timing in zip(result["cash_reserve"]["years"], result["monthly_cash_timing"]):
        assert year["first_month_below_reserve"] == next((month["month"] for month in timing["months"]
                                                        if month["closing"] < expected), None)


@pytest.mark.parametrize("reserve", [0, 100_000, 500_000.25])
def test_reserve_matches_cash_in_both_cases(reserve):
    payload = payload_with_timing()
    payload["minimum_cash_reserve"] = reserve
    result = build_financial_cash_flow_scenario(payload)
    for case in (result, result["downside_sensitivity"]["result"]):
        assert case["cash_reserve"]["minimum_cash_reserve"] == reserve
        for year, flow, timing in zip(case["cash_reserve"]["years"], case["projections"], case["monthly_cash_timing"]):
            assert year["year_end_headroom"] == pytest.approx(flow["closing_cash"] - reserve)
            assert year["year_end_reserve_gap"] == pytest.approx(max(0, reserve - flow["closing_cash"]))
            assert year["lowest_month_end_headroom"] == pytest.approx(timing["lowest_cash"] - reserve)
            assert year["lowest_month"] == timing["lowest_month"]
            expected_first = next((month["month"] for month in timing["months"]
                                   if Decimal(str(month["closing"])) + Decimal("0.005") <= Decimal(str(reserve))), None)
            assert year["first_month_below_reserve"] == expected_first
    appendix = build_financial_scenario_report_appendix(payload)
    assert len(appendix["cash_reserve_table"]["rows"]) == 6
    assert appendix["cash_reserve_table"]["rows"][3][0] == "Downside · Year 1"
    workbook = load_workbook(io.BytesIO(build_financial_scenario_workbook(payload)))
    sheet = workbook["Cash reserve"]
    assert sheet["C5"].value == reserve
    assert "Forecast!D45" in sheet["C8"].value
    assert "Monthly cash timing" in sheet["F8"].value
    assert "'Monthly cash timing'!K8<ROUND($C$5,2),1" in sheet["G8"].value
    assert "K19<ROUND($C$5,2),12" in sheet["G8"].value
    assert appendix["cash_reserve_basis_table"]["rows"][1][0] == "Base · First month below target"


def test_reserve_without_monthly_timing_and_omission():
    payload = _scenario_payload()
    assert "cash_reserve" not in build_financial_cash_flow_scenario(payload)
    payload["minimum_cash_reserve"] = 0
    result = build_financial_cash_flow_scenario(payload)
    assert result["cash_reserve"]["years"][0]["lowest_month_end_headroom"] is None
    assert result["cash_reserve"]["years"][0]["first_month_below_reserve"] is None
    assert build_financial_scenario_report_appendix(payload)["cash_reserve_table"]["rows"][0][-1] == "Not available"
    workbook = load_workbook(io.BytesIO(build_financial_scenario_workbook(payload)))
    assert workbook["Cash reserve"]["F8"].value is None
    assert workbook["Cash reserve"]["G8"].value is None


def test_first_reserve_breach_precedes_lowest_balance():
    payload = payload_with_timing()
    payload["minimum_cash_reserve"] = 95_000
    payload["monthly_cash_timing_schedule"][0]["investing"] = [5000, 5000] + [0] * 10
    payload["monthly_cash_timing_schedule"][0]["operations"] = [0] * 11 + [10000]
    result = build_financial_cash_flow_scenario(payload)
    assert result["cash_reserve"]["years"][0]["first_month_below_reserve"] == 1
    assert result["cash_reserve"]["years"][0]["lowest_month"] == 11
    assert build_financial_scenario_report_appendix(payload)["cash_reserve_basis_table"]["rows"][1] == [
        "Base · First month below target", "Year 1, month 1",
    ]


def test_report_identifies_year_end_breach_without_monthly_timing():
    payload = _scenario_payload()
    payload["minimum_cash_reserve"] = 1_000_000
    rows = build_financial_scenario_report_appendix(payload)["cash_reserve_basis_table"]["rows"]
    assert ["Base · First month below target", "Monthly timing unavailable"] in rows
    assert ["Base · First year-end below target", "Year 1"] in rows
    payload["minimum_cash_reserve"] = 0
    rows = build_financial_scenario_report_appendix(payload)["cash_reserve_basis_table"]["rows"]
    assert ["Base · First year-end below target", "None in modelled year-end balances"] in rows


def test_reserve_does_not_replace_scenario_assumptions():
    payload = _scenario_payload()
    payload["minimum_cash_reserve"] = 95_000
    payload["tax_interest_schedule"] = [
        {"cash_tax_rate_pct": 20, "interest_rate_pct": 12} for _ in range(3)
    ]
    del payload["assumptions"]["cash_tax_rate_pct"]
    del payload["assumptions"]["interest_rate_pct"]
    appendix = build_financial_scenario_report_appendix(payload)
    assert ["Forecast year 3 cash tax rate", "20.00%"] in appendix["table"]["rows"]
    assert ["Forecast year 3 interest rate", "12.00%"] in appendix["table"]["rows"]
    assert len(appendix["cash_reserve_basis_table"]["rows"]) == 3


@pytest.mark.skipif(not shutil.which("soffice"), reason="LibreOffice is needed to recalculate the exported workbook")
def test_year_end_reserve_uses_displayed_cent_precision(tmp_path):
    source, output = tmp_path / "source", tmp_path / "output"
    source.mkdir()
    output.mkdir()
    expected = {}
    for offset in (-0.006, -0.004, 0.004, 0.006):
        payload = _scenario_payload()
        payload["base"]["cash"] += offset
        payload["minimum_cash_reserve"] = 180_280
        result = build_financial_cash_flow_scenario(payload)
        name = f"offset-{offset}.xlsx"
        (source / name).write_bytes(build_financial_scenario_workbook(payload))
        expected[name] = result["cash_reserve"]["years"][0]
    completed = subprocess.run([
        shutil.which("soffice"), "--headless", f"-env:UserInstallation={(tmp_path / 'profile').as_uri()}",
        "--convert-to", "xlsx", "--outdir", str(output), *map(str, source.glob("*.xlsx")),
    ], capture_output=True, text=True, timeout=120)
    assert completed.returncode == 0, completed.stderr
    for name, year in expected.items():
        sheet = load_workbook(output / name, data_only=True)["Cash reserve"]
        assert sheet["D8"].value == pytest.approx(year["year_end_headroom"], abs=0.000001)
        assert sheet["E8"].value == pytest.approx(year["year_end_reserve_gap"], abs=0.000001)


@pytest.mark.skipif(not shutil.which("soffice"), reason="LibreOffice is needed to recalculate the exported workbook")
def test_reserve_first_month_matches_recalculated_workbook(tmp_path):
    source, output = tmp_path / "source", tmp_path / "output"
    source.mkdir()
    output.mkdir()
    expected = {}
    for reserve in (0, 76_436.224, 76_436.225, 95_000, 500_000):
        payload = payload_with_timing()
        payload["minimum_cash_reserve"] = reserve
        result = build_financial_cash_flow_scenario(payload)
        for label, case in (("Base", result), ("Downside", result["downside_sensitivity"]["result"])):
            name = f"{label}-{reserve}.xlsx"
            book = load_workbook(io.BytesIO(build_financial_scenario_workbook(payload)))
            book["Inputs"]["C5"] = label
            book.save(source / name)
            expected[name] = case["cash_reserve"]["years"]
    completed = subprocess.run([
        shutil.which("soffice"), "--headless", f"-env:UserInstallation={(tmp_path / 'profile').as_uri()}",
        "--convert-to", "xlsx", "--outdir", str(output), *map(str, source.glob("*.xlsx")),
    ], capture_output=True, text=True, timeout=120)
    assert completed.returncode == 0, completed.stderr
    for name, years in expected.items():
        sheet = load_workbook(output / name, data_only=True)["Cash reserve"]
        for row, year in zip(range(8, 11), years):
            assert sheet[f"G{row}"].value == (year["first_month_below_reserve"] or "None")
            assert sheet[f"D{row}"].value == pytest.approx(year["year_end_headroom"], abs=0.005)
            assert sheet[f"F{row}"].value == pytest.approx(year["lowest_month_end_headroom"], abs=0.005)


@pytest.mark.skipif(not shutil.which("soffice"), reason="LibreOffice is needed to recalculate the exported workbook")
def test_reserve_summary_matches_model_and_handles_invalid_edits(tmp_path):
    source, output = tmp_path / "source", tmp_path / "output"
    source.mkdir()
    output.mkdir()
    cases = {}
    for monthly in (False, True):
        for target in (0, 95_000, 300_000, 5_000_000):
            payload = payload_with_timing() if monthly else _scenario_payload()
            payload["minimum_cash_reserve"] = target
            result = build_financial_cash_flow_scenario(payload)
            for case_name, case in (("Base", result), ("Downside", result.get("downside_sensitivity", {}).get("result"))):
                if case is None:
                    continue
                name = f"{monthly}-{target}-{case_name}.xlsx"
                book = load_workbook(io.BytesIO(build_financial_scenario_workbook(payload)))
                book["Inputs"]["C5"] = case_name
                book.save(source / name)
                cases[name] = (monthly, case["cash_reserve"]["years"])
    book = load_workbook(io.BytesIO(build_financial_scenario_workbook(payload)))
    book["Inputs"]["C25"] = None
    book.save(source / "invalid.xlsx")
    completed = subprocess.run([
        shutil.which("soffice"), "--headless", f"-env:UserInstallation={(tmp_path / 'profile').as_uri()}",
        "--convert-to", "xlsx", "--outdir", str(output), *map(str, source.glob("*.xlsx")),
    ], capture_output=True, text=True, timeout=120)
    assert completed.returncode == 0, completed.stderr
    for name, (monthly, years) in cases.items():
        sheet = load_workbook(output / name, data_only=True)["Cash reserve"]
        first_year = next((i for i, year in enumerate(years) if year["year_end_headroom"] < 0), None)
        assert sheet["C18"].value == (sheet[f"B{8 + first_year}"].value if first_year is not None else "None"), name
        assert sheet["C20"].value == pytest.approx(max(year["year_end_reserve_gap"] for year in years)), name
        if monthly:
            first = next((i for i, year in enumerate(years) if year["first_month_below_reserve"] is not None), None)
            expected = (f"{sheet[f'B{8 + first}'].value} · month {years[first]['first_month_below_reserve']}"
                        if first is not None else "None")
            assert sheet["C19"].value == expected, name
            assert sheet["C21"].value == pytest.approx(max(year["lowest_month_end_reserve_gap"] for year in years)), name
        else:
            assert sheet["C19"].value == sheet["C21"].value == "Monthly timing unavailable"
    invalid = load_workbook(output / "invalid.xlsx", data_only=True)["Cash reserve"]
    assert all(invalid[f"C{row}"].value == "Unavailable" for row in range(18, 22))


@pytest.mark.parametrize("reserve", [-1, True, float("nan"), float("inf"), "bad"])
def test_invalid_reserve_is_rejected(reserve):
    payload = {**_scenario_payload(), "minimum_cash_reserve": reserve}
    with pytest.raises(ValueError):
        normalise_financial_scenario_payload(payload)
