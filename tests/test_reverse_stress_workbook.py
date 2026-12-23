import io
import random
import shutil
import subprocess

import pytest
from openpyxl import load_workbook

from financial_scenario_workbook import build_financial_scenario_workbook
from scenario_reverse_stress import reverse_stress_cash_reserve
from test_scenario_reverse_stress import simple_payload
from test_monthly_cash_timing import schedule, financing_schedule, payload_with_timing


def test_reverse_stress_sheet_is_linked_and_hidden_calculation_is_not_editable_by_default():
    book = load_workbook(io.BytesIO(build_financial_scenario_workbook(simple_payload())))
    assert book["Reserve stress calculation"].sheet_state == "hidden"
    assert book["Reserve reverse stress"]["C5"].data_type == "f"
    assert "Reserve reverse stress" in book["Reserve stress calculation"]["A1"].value


@pytest.mark.skipif(not shutil.which("soffice"), reason="LibreOffice is needed to recalculate the workbook")
def test_reverse_stress_recalculates_against_application(tmp_path):
    source, output = tmp_path / "source", tmp_path / "output"
    source.mkdir()
    output.mkdir()
    cases = {}
    for target in (0, 250, 300, 301, 10000):
        payload = simple_payload()
        payload["minimum_cash_reserve"] = target
        cases[f"annual-{target}"] = payload
    monthly = simple_payload()
    monthly["monthly_cash_timing_schedule"] = schedule()
    monthly["monthly_cash_timing_schedule"][0]["operations"] = [0] * 11 + [10000]
    cases["monthly"] = monthly
    gross = payload_with_timing()
    gross["minimum_cash_reserve"] = 95_000
    gross["monthly_financing_timing_schedule"] = financing_schedule()
    cases["gross"] = gross
    rng = random.Random(614)
    for index in range(12):
        payload = payload_with_timing() if index % 2 else simple_payload()
        payload["assumptions"].update(revenue_growth_pct=rng.choice((-20, 0, 15, 40)),
                                      ebitda_margin_pct=rng.choice((-10, 5, 20, 35)),
                                      depreciation_pct=rng.choice((0, 3, 12)),
                                      cash_tax_rate_pct=rng.choice((0, 15, 28, 40)),
                                      capex_pct=rng.choice((0, 3, 15)),
                                      interest_rate_pct=rng.choice((0, 5, 20)))
        payload["minimum_cash_reserve"] = rng.choice((0, 100, 250, 50000, 150000))
        if index % 3 == 0:
            payload["monthly_financing_timing_schedule"] = financing_schedule()
            payload.setdefault("monthly_cash_timing_schedule", schedule())
        cases[f"random-{index}"] = payload
    for name, payload in cases.items():
        book = load_workbook(io.BytesIO(build_financial_scenario_workbook(payload)))
        if "downside_sensitivity" in payload:
            book["Inputs"]["C5"] = "Downside"
        book.save(source / f"{name}.xlsx")
    completed = subprocess.run([
        shutil.which("soffice"), "--headless", f"-env:UserInstallation={(tmp_path / 'profile').as_uri()}",
        "--convert-to", "xlsx", "--outdir", str(output), *map(str, source.glob("*.xlsx")),
    ], capture_output=True, text=True, timeout=180)
    assert completed.returncode == 0, completed.stderr
    for name, payload in cases.items():
        expected = reverse_stress_cash_reserve(payload)
        sheet = load_workbook(output / f"{name}.xlsx", data_only=True)["Reserve reverse stress"]
        assert sheet["C3"].value == "Ready", name
        assert sheet["C4"].value == {"baseline_below_reserve": "Baseline below reserve", "breach_found": "Breach found",
                                      "no_breach_in_range": "No breach in range"}[expected["status"]], name
        if expected["margin_reduction_pp"] is None:
            assert sheet["C5"].value in (None, ""), name
        else:
            assert sheet["C5"].value == pytest.approx(expected["margin_reduction_pp"]), name
        assert sheet["C6"].value == pytest.approx(expected["lowest_cash"], abs=0.01), name
        assert (sheet["C7"].value or None) == expected["first_breach_year"], name
        assert (sheet["C8"].value or None) == expected["first_breach_month"], name
        assert (sheet["C29"].value or None) == expected["maximum_tested_reduction_pp"], name
        assert sheet["C30"].value == expected["lowest_year"], name
        assert (sheet["C31"].value or None) == expected["lowest_month"], name


@pytest.mark.skipif(not shutil.which("soffice"), reason="LibreOffice is needed to recalculate the workbook")
def test_reverse_stress_rechecks_edits_and_withholds_unavailable_timing(tmp_path):
    source, output = tmp_path / "source", tmp_path / "output"
    source.mkdir()
    output.mkdir()
    payload = simple_payload()
    payload["monthly_cash_timing_schedule"] = schedule()
    for name, edits in {
        "invalid-target": (("Cash reserve", "C5", -1),),
        "invalid-timing": (("Monthly cash timing", "C8", 0),),
        "large-cash": (("Inputs", "C12", 1e14),),
        "edited-target": (("Cash reserve", "C5", 301),),
    }.items():
        book = load_workbook(io.BytesIO(build_financial_scenario_workbook(payload)))
        for tab, address, value in edits:
            book[tab][address] = value
        book.save(source / f"{name}.xlsx")
    completed = subprocess.run([
        shutil.which("soffice"), "--headless", f"-env:UserInstallation={(tmp_path / 'profile').as_uri()}",
        "--convert-to", "xlsx", "--outdir", str(output), *map(str, source.glob("*.xlsx")),
    ], capture_output=True, text=True, timeout=120)
    assert completed.returncode == 0, completed.stderr
    for name in ("invalid-target", "invalid-timing", "large-cash"):
        sheet = load_workbook(output / f"{name}.xlsx", data_only=True)["Reserve reverse stress"]
        assert sheet["C4"].value == "Unavailable", name
        assert sheet["C5"].value in (None, ""), name
    sheet = load_workbook(output / "edited-target.xlsx", data_only=True)["Reserve reverse stress"]
    payload["minimum_cash_reserve"] = 301
    expected = reverse_stress_cash_reserve(payload)
    assert sheet["C5"].value == pytest.approx(expected["margin_reduction_pp"])
