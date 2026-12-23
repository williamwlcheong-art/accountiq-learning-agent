from __future__ import annotations

from itertools import product
from io import BytesIO
import shutil
import subprocess

import pytest
from openpyxl import load_workbook

from financial_scenario import build_financial_cash_flow_scenario
from public_sample_scenario import (
    PublicSampleChoices, _sample_payload, build_public_sample_scenario, build_public_sample_stress, public_sample_timing_schedule,
)
from scenario_reverse_stress import reverse_stress_cash_reserve


def test_public_stress_matches_fixed_model_for_all_choices():
    for growth, margin, investment in product(("slower", "steady", "faster"),
                                              ("lower", "current", "higher"),
                                              ("lower", "standard", "higher")):
        choices = PublicSampleChoices(growth=growth, margin=margin, investment=investment)
        payload, _ = _sample_payload(choices)
        payload["minimum_cash_reserve"] = 100_000
        result = build_public_sample_stress(choices)
        assert result == reverse_stress_cash_reserve(payload)
        assert result["frequency"] == "year_end"
        assert result["status"] in ("baseline_below_reserve", "breach_found", "no_breach_in_range")


@pytest.mark.asyncio
async def test_public_stress_rejects_arbitrary_inputs(client):
    response = await client.post("/public/sample-scenario/reverse-stress", json={
        "growth": "steady", "margin": "current", "investment": "standard", "revenue": 1,
    })
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_public_sample_scenario_is_fixed_fictional_and_reconciles_without_login(client):
    response = await client.get("/public/sample-scenario")

    assert response.status_code == 200
    sample = response.json()
    assert sample["fictional"] is True
    assert sample["currency"] == "NZD"
    assert sample["source_period"] == "Year ended 31 March 2026"
    assert sample["balance_sheet_period"] == "As at 31 March 2026"
    assert sample["opening_figures"] == {
        "revenue": 1_440_000,
        "ebitda": 210_000,
        "cash": 80_000,
        "debt": 140_000,
        "operating_working_capital": 120_000,
        "total_assets": 700_000,
        "total_liabilities": 300_000,
        "equity": 400_000,
    }
    assert sample["downside_changes"] == {
        "revenue_growth_percentage_points": -5,
        "ebitda_margin_percentage_points": -2,
        "interest_rate_percentage_points": 2,
    }
    assert sample == build_public_sample_scenario()

    expected = {
        "base": (171_204, 3.9373, 807_564, 11_050, 0.5442, -0.2322, 16.1538),
        "downside": (148_636, 3.0397, 771_836, 13_650, 0.6623, -0.1580, 10.3443),
    }
    for label, (closing_cash, coverage, total_assets, interest, gross_leverage, net_leverage, interest_cover) in expected.items():
        scenario = sample["scenarios"][label]
        assert len(scenario["income_statement"]) == 3
        for income, cash in zip(scenario["income_statement"], scenario["cash_flow"], strict=True):
            assert income["period_label"] == cash["period_label"]
            assert income["revenue"] == cash["revenue"]
            assert income["ebitda"] == cash["ebitda"]
            assert income["interest_expense"] == cash["interest"]
            assert income["ebit"] == pytest.approx(income["ebitda"] - income["depreciation_amortisation"], abs=0.02)
            assert income["profit_before_tax"] == pytest.approx(income["ebit"] - income["interest_expense"], abs=0.02)
            assert income["net_profit_after_tax"] == pytest.approx(income["profit_before_tax"] - income["estimated_cash_tax"], abs=0.02)
            assert cash["cash_flow_from_operations"] == pytest.approx(
                income["net_profit_after_tax"] + income["depreciation_amortisation"]
                + income["interest_expense"] - cash["change_in_operating_working_capital"], abs=0.02
            )
        assert len(scenario["cash_flow"]) == 3
        assert len(scenario["balance_sheet"]["projections"]) == 3
        assert scenario["balance_sheet"]["available"] is True
        first_cash_flow = scenario["cash_flow"][0]
        first_balance_sheet = scenario["balance_sheet"]["projections"][0]
        assert first_cash_flow["period_label"] == "Year ending 31 March 2027"
        assert first_cash_flow["opening_cash"] == 80_000
        for index, cash in enumerate(scenario["cash_flow"]):
            if index:
                assert cash["opening_cash"] == scenario["cash_flow"][index - 1]["closing_cash"]
            assert cash["closing_cash"] == pytest.approx(
                cash["opening_cash"] + cash["cash_flow_from_operations"]
                + cash["cash_flow_from_investing"] + cash["cash_flow_from_financing"], abs=0.02
            )
        assert first_cash_flow["closing_cash"] == closing_cash
        assert first_cash_flow["cash_available_to_debt_service_coverage"] == coverage
        assert first_cash_flow["opening_interest_bearing_debt"] == 140_000
        assert first_cash_flow["interest"] == interest
        assert first_cash_flow["principal_repayment"] == 20_000
        assert first_cash_flow["modelled_debt_service"] == interest + 20_000
        assert first_cash_flow["closing_interest_bearing_debt"] == 120_000
        assert first_cash_flow["closing_gross_debt_to_ebitda"] == gross_leverage
        assert first_cash_flow["closing_net_debt_to_ebitda"] == net_leverage
        assert first_cash_flow["ebit_to_modelled_interest_cover"] == interest_cover
        assert first_cash_flow["net_cash_movement"] == closing_cash - 80_000
        assert first_cash_flow["net_debt"] == 120_000 - closing_cash
        assert first_balance_sheet["total_assets"] == total_assets
        assert first_balance_sheet["balance_check"] == 0
        assert all(row["status"] == "balanced" for row in scenario["balance_sheet"]["projections"])

    assert any("not a complete set of prospective financial statements" in warning
               for warning in sample["model_limitations"])


@pytest.mark.asyncio
async def test_public_exploration_uses_only_predefined_choices_and_preserves_fixed_sample(client):
    original = (await client.get("/public/sample-scenario")).json()
    defaults = {"growth": "steady", "margin": "current", "investment": "standard"}
    response = await client.post("/public/sample-scenario/explore", json=defaults)
    assert response.status_code == 200
    assert response.json() == original

    for growth, margin, investment in product(("slower", "steady", "faster"),
                                               ("lower", "current", "higher"),
                                               ("lower", "standard", "higher")):
        choices = {"growth": growth, "margin": margin, "investment": investment}
        response = await client.post("/public/sample-scenario/explore", json=choices)
        assert response.status_code == 200
        sample = response.json()
        assert sample["exploration"]["selected"] == choices
        assert sample == build_public_sample_scenario(PublicSampleChoices(**choices))
        rate = {"slower": -5, "steady": 5, "faster": 12}[growth] / 100
        margin_rate = 210_000 / 1_440_000 + {"lower": -.02, "current": 0, "higher": .02}[margin]
        capex_rate = {"lower": 0, "standard": .03, "higher": .08}[investment]
        for index, row in enumerate(sample["scenarios"]["base"]["cash_flow"], 1):
            revenue = 1_440_000 * (1 + rate) ** index
            assert row["revenue"] == pytest.approx(revenue, abs=.01)
            assert row["ebitda"] == pytest.approx(revenue * margin_rate, abs=.01)
            assert row["cash_flow_from_investing"] == pytest.approx(-revenue * capex_rate, abs=.01)
        for scenario in sample["scenarios"].values():
            if scenario["balance_sheet"]["available"]:
                assert all(row["balance_check"] == 0 for row in scenario["balance_sheet"]["projections"])
            else:
                assert scenario["balance_sheet"]["status"] == "projected_negative_closing_cash"
                assert scenario["balance_sheet"]["projections"] == []
                assert any("funding shortfall" in alert["message"] for alert in scenario["alerts"])
    assert (await client.get("/public/sample-scenario")).json() == original


@pytest.mark.asyncio
@pytest.mark.parametrize("choices", [
    {}, {"growth": "steady", "margin": "current", "investment": "standard", "revenue": 123},
    {"growth": "100", "margin": "current", "investment": "standard"},
    {"growth": 5, "margin": "current", "investment": "standard"},
    {"growth": "steady", "margin": "current", "investment": "unknown"},
])
async def test_public_exploration_rejects_custom_data(client, choices):
    response = await client.post("/public/sample-scenario/explore", json=choices)
    assert response.status_code == 422
    assert (await client.post("/public/sample-scenario/workbook", json=choices)).status_code == 422


@pytest.mark.asyncio
async def test_public_workbook_matches_applied_fictional_assumptions(client):
    choices = {"growth": "faster", "margin": "lower", "investment": "higher"}
    response = await client.post("/public/sample-scenario/workbook", json=choices)
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert "accountiq-fictional-scenario.xlsx" in response.headers["content-disposition"]
    workbook = load_workbook(BytesIO(response.content))
    inputs = workbook["Inputs"]
    sample = build_public_sample_scenario(PublicSampleChoices(**choices))
    assert inputs["C10"].value == sample["opening_figures"]["revenue"]
    assert inputs["C25"].value == pytest.approx(sample["base_assumptions"]["revenue_growth_pct"] / 100)
    assert inputs["C26"].value == pytest.approx(sample["base_assumptions"]["ebitda_margin_pct"] / 100, abs=1e-6)
    assert inputs["C27"].value == pytest.approx(sample["base_assumptions"]["capex_pct"] / 100)
    assert inputs["C5"].value == "Base"
    assert inputs["C40"].value == pytest.approx(abs(sample["downside_changes"]["revenue_growth_percentage_points"]) / 100)
    assert workbook["Forecast"]["D22"].data_type == "f"
    assert workbook["Case comparison"]["C12"].data_type == "f"
    assert workbook["Case comparison"]["D12"].data_type == "f"


@pytest.mark.asyncio
@pytest.mark.parametrize("timing", ["even", "early"])
async def test_public_workbook_includes_selected_monthly_timing(client, timing):
    choices = {"growth": "faster", "margin": "lower", "investment": "higher", "timing": timing}
    response = await client.post("/public/sample-scenario/workbook", json=choices)
    assert response.status_code == 200
    sheet = load_workbook(BytesIO(response.content))["Monthly cash timing"]
    schedule = public_sample_timing_schedule(timing)
    for year in range(3):
        for month in range(12):
            for col, activity in zip("CDE", ("operations", "investing", "financing")):
                assert sheet[f"{col}{8 + 16 * year + month}"].value == schedule[year][activity][month] / 10000
    assert (await client.post("/public/sample-scenario/explore", json=choices)).status_code == 422
    assert (await client.post("/public/sample-scenario/workbook", json={**choices, "timing": "custom"})).status_code == 422


@pytest.mark.skipif(not shutil.which("soffice"), reason="LibreOffice is needed to recalculate the exported workbook")
def test_public_monthly_workbooks_recalculate_to_model(tmp_path):
    from financial_scenario_workbook import build_financial_scenario_workbook

    inputs, outputs = tmp_path / "inputs", tmp_path / "outputs"
    inputs.mkdir()
    outputs.mkdir()
    expected = {}
    for timing in ("even", "early"):
        payload, _ = _sample_payload(PublicSampleChoices(growth="faster", margin="lower", investment="higher"))
        payload["monthly_cash_timing_schedule"] = public_sample_timing_schedule(timing)
        result = build_financial_cash_flow_scenario(payload)
        for case in ("Base", "Downside"):
            name = f"{timing}-{case}"
            book = load_workbook(BytesIO(build_financial_scenario_workbook(payload)))
            book["Inputs"]["C5"] = case
            book.save(inputs / f"{name}.xlsx")
            expected[name] = (result if case == "Base" else result["downside_sensitivity"]["result"])["monthly_cash_timing"]
    completed = subprocess.run(
        [shutil.which("soffice"), "--headless", f"-env:UserInstallation={(tmp_path / 'profile').as_uri()}",
         "--convert-to", "xlsx", "--outdir", str(outputs), *map(str, inputs.glob("*.xlsx"))],
        capture_output=True, text=True, timeout=120,
    )
    assert completed.returncode == 0, completed.stderr
    for name, years in expected.items():
        sheet = load_workbook(outputs / f"{name}.xlsx", data_only=True)["Monthly cash timing"]
        for year, result in enumerate(years):
            assert result["status"] == "available"
            assert sheet[f"K{5 + year * 16}"].value == "Ready"
            for month, values in enumerate(result["months"]):
                row = 8 + year * 16 + month
                for col, key in zip("FGHIJK", ("opening", "operations", "investing", "financing", "rounding", "closing")):
                    assert sheet[f"{col}{row}"].value == pytest.approx(values[key], abs=0.005)

