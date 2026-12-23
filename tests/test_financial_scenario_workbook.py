import io
import random
import shutil
import subprocess
from pathlib import Path

import pytest
from openpyxl import load_workbook

from financial_scenario import build_financial_cash_flow_scenario
from financial_scenario_report import build_financial_scenario_report_appendix
from financial_scenario_workbook import build_financial_scenario_workbook
from test_financial_scenario import (
    _cash_rounding_boundary_payload, _scenario_payload, _tax_interest_schedule_payload, _working_capital_schedule_payload,
)
from test_wizard_endpoints import _register_and_create_company


FORECAST_ROWS = {
    22: "revenue", 23: "ebitda", 24: "depreciation_amortisation", 25: "ebit",
    26: "opening_interest_bearing_debt", 27: "new_borrowing", 28: "principal_repayment",
    29: "closing_interest_bearing_debt", 30: "interest", 31: "profit_before_tax",
    32: "estimated_cash_tax", 33: "net_profit_after_tax", 35: "closing_operating_current_assets",
    36: "closing_operating_current_liabilities", 37: "closing_operating_working_capital",
    38: "change_in_operating_working_capital", 40: "cash_flow_from_operations",
    41: "cash_flow_from_investing", 42: "cash_flow_from_financing", 43: "net_cash_movement",
    44: "opening_cash", 45: "closing_cash", 46: "cash_available_for_debt_service",
    47: "modelled_debt_service", 48: "cash_available_to_debt_service_coverage",
}
BALANCE_ROWS = {
    50: "closing_fixed_assets", 51: "opening_equity", 52: "net_profit_after_tax",
    53: "owner_capital_contributions", 54: "owner_distributions", 55: "closing_equity",
    56: "total_assets", 57: "total_liabilities", 58: "balance_check", 59: "balance_tolerance",
}


def scenario_with_schedules():
    payload = _working_capital_schedule_payload()
    payload["downside_sensitivity"] = {"revenue_growth_reduction_pp": 5,
                                      "ebitda_margin_reduction_pp": 2, "interest_rate_increase_pp": 2}
    del payload["assumptions"]["annual_principal_repayment"]
    payload["repayment_schedule"] = [
        {"principal_repayment": 20_000, "owner_distributions": 0},
        {"principal_repayment": 0, "owner_distributions": 10_000},
        {"principal_repayment": 40_000, "owner_distributions": 15_000},
    ]
    payload["funding_schedule"] = [
        {"new_borrowing": 60_000, "owner_capital_contributions": 25_000},
        {"new_borrowing": 0, "owner_capital_contributions": 0},
        {"new_borrowing": 10_000, "owner_capital_contributions": 5_000},
    ]
    for key in ("revenue_growth_pct", "ebitda_margin_pct", "capex_pct"):
        del payload["assumptions"][key]
    payload["operating_schedule"] = [
        {"revenue_growth_pct": 10, "ebitda_margin_pct": 20, "capex_pct": 3},
        {"revenue_growth_pct": -10, "ebitda_margin_pct": 15, "capex_pct": 0},
        {"revenue_growth_pct": 20, "ebitda_margin_pct": 25, "capex_pct": 8},
    ]
    return payload


def test_workbook_uses_yearly_depreciation_inputs():
    payload = _scenario_payload()
    del payload["assumptions"]["depreciation_pct"]
    payload["depreciation_schedule"] = [{"depreciation_pct": rate} for rate in (2, 4, 6)]
    workbook = load_workbook(io.BytesIO(build_financial_scenario_workbook(payload)))
    assert [workbook["Inputs"][f"{col}28"].value for col in "CDE"] == pytest.approx([0.02, 0.04, 0.06])
    assert workbook["Forecast"]["E10"].value == '=IF(Inputs!$C$45<>"Ready","",Inputs!D28)'
    assert workbook["Forecast"]["E24"].value == '=IF(Inputs!$C$45<>"Ready","",E22*E10)'


@pytest.mark.skipif(not shutil.which("soffice"), reason="LibreOffice is needed to recalculate the exported workbook")
def test_recalculated_workbook_checks_gross_and_net_working_capital(tmp_path):
    input_dir, output_dir = tmp_path / "inputs", tmp_path / "recalculated"
    input_dir.mkdir()
    output_dir.mkdir()
    cases = []
    for index, net_pct in enumerate((10, 10.0001, 10.00000001)):
        payload = _scenario_payload()
        payload["base"].update(total_assets=1_000_000, total_liabilities=500_000,
                               equity=500_000, fixed_assets=680_000)
        payload["assumptions"]["operating_working_capital_pct"] = net_pct
        path = input_dir / f"working-capital-{index}.xlsx"
        path.write_bytes(build_financial_scenario_workbook(payload))
        cases.append((path, build_financial_cash_flow_scenario(payload)["balance_sheet_projection"]))
    command = [shutil.which("soffice"), "--headless", f"-env:UserInstallation={(tmp_path / 'profile').as_uri()}",
               "--convert-to", "xlsx", "--outdir", str(output_dir), *[str(path) for path, _ in cases]]
    completed = subprocess.run(command, capture_output=True, text=True, timeout=120)
    assert completed.returncode == 0, completed.stderr
    for path, balance in cases:
        sheet = load_workbook(output_dir / path.name, data_only=True)["Forecast"]
        assert (sheet["C61"].value == "Available") is balance["available"], (path.name, sheet["C61"].value)
        if not balance["available"]:
            assert sheet["C61"].value == "Working capital does not reconcile"
            assert sheet["D56"].value in (None, "")


def test_workbook_has_editable_inputs_formulas_and_literal_labels():
    payload = scenario_with_schedules()
    payload["base"]["pnl_period"] = '=HYPERLINK("https://example.invalid","label")'
    workbook = load_workbook(io.BytesIO(build_financial_scenario_workbook(payload)))
    assert workbook.sheetnames == ["Inputs", "Forecast", "Case comparison", "Base calculation", "Downside calculation"]
    assert workbook["Base calculation"].sheet_state == "hidden"
    assert workbook["Downside calculation"].sheet_state == "hidden"
    assert workbook["Case comparison"]["C12"].data_type == "f"
    assert workbook["Inputs"]["C7"].data_type == "s"
    assert workbook["Inputs"]["C5"].value == "Base"
    assert workbook["Inputs"]["D32"].value == pytest.approx(0.18)
    assert workbook["Forecast"]["D45"].data_type == "f"
    assert workbook["Forecast"]["C61"].data_type == "f"
    assert "D63<-0.005,E63<-0.005,F63<-0.005" in workbook["Forecast"]["C61"].value
    assert "0.00" in workbook["Inputs"]["C12"].number_format
    assert "0.00" in workbook["Forecast"]["D45"].number_format
    assert workbook.calculation.fullCalcOnLoad
    assert workbook["Inputs"].data_validations.count >= 5


def test_leap_year_month_end_is_consistent_in_workbook_and_report():
    payload = _scenario_payload()
    payload["base"].update(pnl_period="Year ended 28 February 2023",
                           balance_sheet_period="As at 28 February 2023",
                           total_assets=980_000, total_liabilities=400_000,
                           equity=580_000, fixed_assets=680_000)
    book = load_workbook(io.BytesIO(build_financial_scenario_workbook(payload)))
    report = build_financial_scenario_report_appendix(payload)

    assert book["Inputs"]["C23"].value == "Year ending 29 February 2024"
    assert book["Forecast"]["D6"].value == "Year ending 29 February 2024"
    for key in ("income_scenario_table", "cash_flow_scenario_table", "selected_balance_sheet_scenario_table"):
        assert report[key]["headers"][1] == "Year ending 29 February 2024"


def test_workbook_rejects_unvalidated_payload():
    payload = _scenario_payload()
    payload["results"] = {"closing_cash": 999}
    with pytest.raises(ValueError, match="only base"):
        build_financial_scenario_workbook(payload)


def test_workbook_without_downside_omits_comparison():
    workbook = load_workbook(io.BytesIO(build_financial_scenario_workbook(_scenario_payload())))
    assert workbook.sheetnames == ["Inputs", "Forecast"]


@pytest.mark.skipif(not shutil.which("soffice"), reason="LibreOffice is needed to recalculate the exported workbook")
def test_case_comparison_recalculates_independently_of_selected_case(tmp_path):
    payload = scenario_with_schedules()
    expected = build_financial_cash_flow_scenario(payload)
    input_dir, output_dir = tmp_path / "inputs", tmp_path / "recalculated"
    input_dir.mkdir()
    output_dir.mkdir()
    for case in ("Base", "Downside"):
        book = load_workbook(io.BytesIO(build_financial_scenario_workbook(payload)))
        book["Inputs"]["C5"] = case
        book.save(input_dir / f"{case}.xlsx")
    book = load_workbook(io.BytesIO(build_financial_scenario_workbook(payload)))
    book["Inputs"]["C40"] = None
    book.save(input_dir / "missing-downside.xlsx")
    book = load_workbook(io.BytesIO(build_financial_scenario_workbook(payload)))
    for col in "CDE":
        book["Inputs"][f"{col}26"] = -0.2
    book.save(input_dir / "shortfall.xlsx")
    command = [shutil.which("soffice"), "--headless", f"-env:UserInstallation={(tmp_path / 'profile').as_uri()}",
               "--convert-to", "xlsx", "--outdir", str(output_dir), *map(str, input_dir.glob("*.xlsx"))]
    completed = subprocess.run(command, capture_output=True, text=True, timeout=120)
    assert completed.returncode == 0, completed.stderr
    for name in ("Base", "Downside"):
        sheet = load_workbook(output_dir / f"{name}.xlsx", data_only=True)["Case comparison"]
        assert sheet["C7"].value == sheet["D7"].value == "Ready"
        for index, col in enumerate("CEG"):
            for offset, result in enumerate((expected, expected["downside_sensitivity"]["result"])):
                column = chr(ord(col) + offset)
                projection = result["projections"][index]
                for row, key in ((12, "revenue"), (13, "ebitda"), (15, "cash_flow_from_operations"),
                                 (18, "closing_cash"), (19, "closing_cash_shortfall"),
                                 (21, "closing_interest_bearing_debt"), (22, "net_debt")):
                    actual = sheet[f"{column}{row}"].value
                    if projection[key] is None:
                        assert actual in (None, "")
                    else:
                        assert actual == pytest.approx(projection[key], abs=0.02, rel=0)
        for index, column in enumerate("CDE"):
            base = expected["projections"][index]
            downside = expected["downside_sensitivity"]["result"]["projections"][index]
            for row, key in ((40, "opening_cash"), (41, "cash_flow_from_operations"),
                             (42, "cash_flow_from_investing"), (43, "cash_flow_from_financing"),
                             (45, "closing_cash")):
                assert sheet[f"{column}{row}"].value == pytest.approx(downside[key] - base[key], abs=0.02, rel=0)
            assert sheet[f"{column}44"].value == pytest.approx(0, abs=0.06, rel=0)
    missing = load_workbook(output_dir / "missing-downside.xlsx", data_only=True)["Case comparison"]
    assert missing["C7"].value == "Ready"
    assert missing["D7"].value == "Check required inputs"
    assert missing["C12"].value == pytest.approx(expected["projections"][0]["revenue"])
    assert missing["D12"].value in (None, "")
    assert missing["C40"].value in (None, "") and missing["C45"].value in (None, "")
    shortfall = load_workbook(output_dir / "shortfall.xlsx", data_only=True)["Case comparison"]
    assert shortfall["C8"].value == shortfall["D8"].value == "Cash shortfall"
    assert shortfall["C19"].value > 0 and shortfall["D19"].value > 0
    assert shortfall["C22"].value in (None, "") and shortfall["D22"].value in (None, "")
    assert shortfall["C27"].value in (None, "") and shortfall["D27"].value in (None, "")


@pytest.mark.asyncio
async def test_workbook_download_requires_authentication_and_revalidates(client, fresh_all_db):
    endpoint = "/wizard/financial-scenario/workbook"
    assert (await client.post(endpoint, json=_scenario_payload())).status_code == 401
    await _register_and_create_company(client, email="workbook-owner@example.com")
    invalid = await client.post(endpoint, json={"base": {}, "assumptions": {}})
    assert invalid.status_code == 400
    response = await client.post(endpoint, json=scenario_with_schedules())
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert 'attachment; filename="accountiq-financial-scenario.xlsx"' == response.headers["content-disposition"]
    assert load_workbook(io.BytesIO(response.content))["Inputs"]["C5"].value == "Base"


@pytest.mark.skipif(not shutil.which("soffice"), reason="LibreOffice is needed to recalculate the exported workbook")
def test_recalculated_workbooks_match_application_in_both_cases(tmp_path):
    payloads = [_scenario_payload(), scenario_with_schedules(), _tax_interest_schedule_payload()]
    payloads[2]["downside_sensitivity"] = {"revenue_growth_reduction_pp": 5,
                                          "ebitda_margin_reduction_pp": 2, "interest_rate_increase_pp": 2}
    payloads[0]["base"].update(total_assets=1_000_000, total_liabilities=-500_000,
                               equity=500_000, fixed_assets=680_000)
    payloads[0]["downside_sensitivity"] = {"revenue_growth_reduction_pp": 5,
                                         "ebitda_margin_reduction_pp": 2, "interest_rate_increase_pp": 2}
    input_dir, output_dir = tmp_path / "inputs", tmp_path / "recalculated"
    input_dir.mkdir()
    output_dir.mkdir()
    files = []
    for index, payload in enumerate(payloads):
        for case in ("Base", "Downside"):
            book = load_workbook(io.BytesIO(build_financial_scenario_workbook(payload)))
            book["Inputs"]["C5"] = case
            path = input_dir / f"case-{index}-{case}.xlsx"
            book.save(path)
            files.append((path, payload, case))
    command = [shutil.which("soffice"), "--headless", f"-env:UserInstallation={(tmp_path / 'profile').as_uri()}",
               "--convert-to", "xlsx", "--outdir", str(output_dir), *[str(path) for path, _, _ in files]]
    completed = subprocess.run(command, capture_output=True, text=True, timeout=120)
    assert completed.returncode == 0, completed.stderr
    for path, payload, case in files:
        book = load_workbook(output_dir / path.name, data_only=True)
        sheet = book["Forecast"]
        result = build_financial_cash_flow_scenario(payload)
        if case == "Downside":
            result = result["downside_sensitivity"]["result"]
        assert sheet["C61"].value == "Available", (path.name, sheet["C61"].value)
        for col, projection, balance in zip("DEF", result["projections"], result["balance_sheet_projection"]["projections"], strict=True):
            for row, key in {**FORECAST_ROWS, **BALANCE_ROWS}.items():
                expected = (projection if row in FORECAST_ROWS else balance)[key]
                actual = sheet[f"{col}{row}"].value
                assert actual == pytest.approx(expected, abs=0.02, rel=0), (path.name, col, row, actual, expected)
            for row, expected in ((91, projection["net_profit_after_tax"]),
                                  (92, projection["depreciation_amortisation"]),
                                  (93, projection["interest_expense"]),
                                  (94, -projection["change_in_operating_working_capital"]),
                                  (96, projection["cash_flow_from_operations"])):
                assert sheet[f"{col}{row}"].value == pytest.approx(expected, abs=0.02, rel=0)
            assert abs(sheet[f"{col}95"].value) <= 0.03


@pytest.mark.skipif(not shutil.which("soffice"), reason="LibreOffice is needed to recalculate the exported workbook")
def test_recalculated_workbook_stress_and_cash_boundaries(tmp_path):
    rng = random.Random(1216)
    payloads = [_cash_rounding_boundary_payload(cash) for cash in (22_676.35, 22_676.36, 22_676.37)]
    for index in range(12):
        payload = (scenario_with_schedules() if index % 3 == 0 else
                   _working_capital_schedule_payload() if index % 3 == 1 else _scenario_payload())
        payload["base"].update(total_assets=1_000_000, total_liabilities=(-500_000 if index % 2 else 500_000),
                               equity=500_000, fixed_assets=680_000)
        assumptions = payload["assumptions"]
        assumptions.update(depreciation_pct=rng.choice([0, 2, 5, 12, 30]),
                           cash_tax_rate_pct=rng.choice([0, 15, 28, 40]),
                           interest_rate_pct=rng.choice([0, 3, 10, 25]))
        for operating in payload.get("operating_schedule", [assumptions]):
            operating.update(revenue_growth_pct=rng.choice([-100, -50, -10, 0, 20, 60]),
                             ebitda_margin_pct=rng.choice([-20, 0, 8, 20, 45]),
                             capex_pct=rng.choice([0, 3, 15]))
        minimum_growth = min(item["revenue_growth_pct"] for item in payload.get("operating_schedule", [assumptions]))
        payload["downside_sensitivity"] = {
            "revenue_growth_reduction_pp": 0 if minimum_growth == -100 else 5,
            "ebitda_margin_reduction_pp": 2, "interest_rate_increase_pp": 2,
        }
        payloads.append(payload)

    # A small negative fixed-asset balance used to be hidden by the
    # balance-sheet identity tolerance in the exported workbook.
    boundary = _scenario_payload()
    boundary["base"].update(total_assets=1_000_000, total_liabilities=500_000,
                            equity=500_000, fixed_assets=1_000)
    boundary["assumptions"].update(depreciation_pct=0.15, capex_pct=0)
    boundary["downside_sensitivity"] = {"revenue_growth_reduction_pp": 5,
                                        "ebitda_margin_reduction_pp": 2, "interest_rate_increase_pp": 2}
    payloads.append(boundary)

    input_dir, output_dir = tmp_path / "inputs", tmp_path / "recalculated"
    input_dir.mkdir()
    output_dir.mkdir()
    cases = []
    for index, payload in enumerate(payloads):
        for case in (("Base",) if index < 3 else ("Base", "Downside")):
            book = load_workbook(io.BytesIO(build_financial_scenario_workbook(payload)))
            book["Inputs"]["C5"] = case
            path = input_dir / f"{index}-{case}.xlsx"
            book.save(path)
            cases.append((path, payload, case))
    command = [shutil.which("soffice"), "--headless", f"-env:UserInstallation={(tmp_path / 'profile').as_uri()}",
               "--convert-to", "xlsx", "--outdir", str(output_dir), *[str(path) for path, _, _ in cases]]
    completed = subprocess.run(command, capture_output=True, text=True, timeout=180)
    assert completed.returncode == 0, completed.stderr
    for path, payload, case in cases:
        sheet = load_workbook(output_dir / path.name, data_only=True)["Forecast"]
        result = build_financial_cash_flow_scenario(payload)
        if case == "Downside":
            result = result["downside_sensitivity"]["result"]
        balance = result["balance_sheet_projection"]
        assert (sheet["C61"].value == "Available") is balance["available"], (path.name, sheet["C61"].value, balance["status"])
        for col, projection in zip("DEF", result["projections"], strict=True):
            for row, key in FORECAST_ROWS.items():
                actual, expected = sheet[f"{col}{row}"].value, projection[key]
                if expected is None:
                    assert actual in (None, "", "N/M"), (path.name, col, row, actual)
                else:
                    tolerance = 0.00006 if row == 48 else 0.02
                    assert actual == pytest.approx(expected, abs=tolerance, rel=0), (path.name, col, row, actual, expected)
            for row, key in ((76, "net_debt"), (77, "closing_net_debt_to_ebitda"),
                             (78, "closing_gross_debt_to_ebitda")):
                actual, expected = sheet[f"{col}{row}"].value, projection[key]
                if expected is None:
                    assert actual in (None, ""), (path.name, col, row, actual)
                else:
                    tolerance = 0.00006 if row in (77, 78) else 0.02
                    assert actual == pytest.approx(expected, abs=tolerance, rel=0), (path.name, col, row, actual, expected)
        if balance["available"]:
            for col, projection in zip("DEF", balance["projections"], strict=True):
                for row, key in BALANCE_ROWS.items():
                    assert sheet[f"{col}{row}"].value == pytest.approx(projection[key], abs=0.02, rel=0), (path.name, col, row)
        else:
            assert sheet["D56"].value in (None, "")


@pytest.mark.skipif(not shutil.which("soffice"), reason="LibreOffice is needed to recalculate the exported workbook")
def test_recalculated_workbook_flags_missing_inputs_shortfalls_and_mismatches(tmp_path):
    payload = _scenario_payload()
    payload["base"].update(total_assets=1_000_000, total_liabilities=500_000,
                           equity=500_000, fixed_assets=680_000)
    payload["downside_sensitivity"] = {"revenue_growth_reduction_pp": 5,
                                      "ebitda_margin_reduction_pp": 2, "interest_rate_increase_pp": 2}
    edits = {
        "missing": {"C25": None},
        "shortfall": {"C26": -2},
        "later-funding": {"C26": -2, "D34": 9_000_000},
        "mismatch": {"C32": 0.5},
        "capped-repayment": {"C36": 9_000_000, "D36": 0},
        "unused-downside": {"C40": None},
        "missing-downside": {"C40": None, "C5": "Downside"},
    }
    input_dir, output_dir = tmp_path / "inputs", tmp_path / "recalculated"
    input_dir.mkdir()
    output_dir.mkdir()
    for name, changes in edits.items():
        book = load_workbook(io.BytesIO(build_financial_scenario_workbook(payload)))
        for address, value in changes.items():
            book["Inputs"][address] = value
        book.save(input_dir / f"{name}.xlsx")
    command = [shutil.which("soffice"), "--headless", f"-env:UserInstallation={(tmp_path / 'profile').as_uri()}",
               "--convert-to", "xlsx", "--outdir", str(output_dir), *map(str, input_dir.glob("*.xlsx"))]
    completed = subprocess.run(command, capture_output=True, text=True, timeout=120)
    assert completed.returncode == 0, completed.stderr
    sheets = {name: load_workbook(output_dir / f"{name}.xlsx", data_only=True)["Forecast"] for name in edits}
    assert sheets["missing"]["C61"].value == "Check required inputs"
    assert sheets["missing"]["D22"].value in (None, "")
    assert sheets["shortfall"]["C61"].value == "Cash shortfall"
    assert sheets["shortfall"]["D45"].value < 0
    assert sheets["shortfall"]["D75"].value == pytest.approx(-sheets["shortfall"]["D45"].value)
    assert sheets["missing"]["D75"].value in (None, "")
    assert sheets["shortfall"]["D56"].value in (None, "")
    assert sheets["shortfall"]["D76"].value in (None, "")
    assert sheets["shortfall"]["D77"].value in (None, "")
    assert sheets["later-funding"]["D45"].value < 0
    assert sheets["later-funding"]["E45"].value > 0
    for col in "DEF":
        assert sheets["later-funding"][f"{col}76"].value in (None, "")
        assert sheets["later-funding"][f"{col}77"].value in (None, "")
    assert sheets["mismatch"]["C61"].value == "Working capital does not reconcile"
    assert sheets["mismatch"]["D56"].value in (None, "")
    assert sheets["capped-repayment"]["D60"].value == "Capped at opening debt"
    assert sheets["capped-repayment"]["D28"].value == 300_000
    assert sheets["capped-repayment"]["E60"].value == "Within opening debt"
    assert sheets["unused-downside"]["C61"].value == "Available"
    assert sheets["missing-downside"]["C61"].value == "Check required inputs"
