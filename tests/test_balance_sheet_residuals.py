import io

import pytest
from openpyxl import load_workbook

from financial_scenario import build_financial_cash_flow_scenario
from financial_scenario_report import build_financial_scenario_report_appendix
from financial_scenario_workbook import build_financial_scenario_workbook
from test_financial_scenario import _scenario_payload


def balanced_payload():
    payload = _scenario_payload()
    payload["base"].update(total_assets=1_000_000, total_liabilities=500_000,
                           equity=500_000, fixed_assets=500_000)
    return payload


def test_other_balances_are_explicit_and_reconcile_each_year():
    payload = balanced_payload()
    result = build_financial_cash_flow_scenario(payload)
    balance = result["balance_sheet_projection"]
    assert balance["available"]
    for row in balance["projections"]:
        assert row["other_assets_held_constant"] == 200_000
        assert row["other_liabilities_held_constant"] == 100_000
        assert sum(row[key] for key in (
            "closing_cash", "closing_operating_current_assets", "closing_fixed_assets", "other_assets_held_constant",
        )) == pytest.approx(row["total_assets"], abs=0.03)
        assert sum(row[key] for key in (
            "closing_operating_current_liabilities", "gross_interest_bearing_debt", "other_liabilities_held_constant",
        )) == pytest.approx(row["total_liabilities"], abs=0.03)
    appendix = build_financial_scenario_report_appendix(payload)
    labels = [row[0] for row in appendix["selected_balance_sheet_scenario_table"]["rows"]]
    assert "Other assets held constant" in labels
    assert "Other liabilities held constant" in labels
    sheet = load_workbook(io.BytesIO(build_financial_scenario_workbook(payload)))["Forecast"]
    assert sheet["B81"].value == "Other assets held constant"
    assert "Inputs!$C$15" in sheet["D81"].value
    assert "Inputs!$C$16" in sheet["D82"].value


@pytest.mark.parametrize("changes", [
    {"fixed_assets": 700_001},
    {"operating_current_liabilities": 200_001, "operating_working_capital": -1},
])
def test_component_overlap_within_balance_tolerance_is_withheld(changes):
    payload = balanced_payload()
    payload["base"].update(changes)
    result = build_financial_cash_flow_scenario(payload)
    assert len(result["projections"]) == 3
    assert not result["balance_sheet_projection"]["available"]
    assert result["balance_sheet_projection"]["status"] == "inconsistent_opening_balance_sheet_components"
    assert any("categories must be distinct" in warning for warning in result["warnings"])


def test_recalculated_workbook_shows_residuals_and_withholds_overlap(tmp_path):
    import shutil
    import subprocess
    if not shutil.which("soffice"):
        pytest.skip("LibreOffice is needed to recalculate the workbook")
    source, output = tmp_path / "source", tmp_path / "output"
    source.mkdir()
    output.mkdir()
    payload = balanced_payload()
    for name, fixed in (("valid", 500_000), ("overlap", 700_001)):
        book = load_workbook(io.BytesIO(build_financial_scenario_workbook(payload)))
        book["Inputs"]["C18"] = fixed
        book.save(source / f"{name}.xlsx")
    result = subprocess.run([
        shutil.which("soffice"), "--headless", f"-env:UserInstallation={(tmp_path / 'profile').as_uri()}",
        "--convert-to", "xlsx", "--outdir", str(output), *map(str, source.glob("*.xlsx")),
    ], capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stderr
    valid = load_workbook(output / "valid.xlsx", data_only=True)
    assert valid["Inputs"]["C46"].value == "Ready"
    for col in "DEF":
        assert valid["Forecast"][f"{col}81"].value == 200_000
        assert valid["Forecast"][f"{col}82"].value == 100_000
    overlap = load_workbook(output / "overlap.xlsx", data_only=True)
    assert overlap["Inputs"]["C46"].value == "Opening balances need review"
    assert overlap["Forecast"]["D81"].value in (None, "")
