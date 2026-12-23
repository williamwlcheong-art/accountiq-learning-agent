"""Forecast working capital remains separate from historical balance-sheet values."""
import pytest

import main
from valuation import (
    assess_valuation_financial_readiness, build_assumption_source_trail, build_balance_sheet_summary_table, compute_dcf,
    derive_reinvestment_assumptions, working_capital_source_label,
)
from valuation_working_capital import normalise_valuation_working_capital


@pytest.mark.parametrize("ratio", [.10, -.10])
def test_dcf_zero_revenue_preserves_first_year_working_capital_movement(ratio):
    result = compute_dcf(
        ebitda=100_000, revenue=500_000, depreciation_per_year=10_000,
        capex_per_year=10_000, working_capital_ratio=ratio,
        wacc=.12, growth_rate=-1, terminal_growth=0, tax_rate=.28, years=3,
    )
    first, second, _ = result["yearly"]
    assert first["revenue"] == 0
    assert first["change_nwc"] == -500_000 * ratio
    assert first["fcff"] == 500_000 * ratio
    assert second["change_nwc"] == 0


PREMISE = {
    "ratio_pct": -5, "source": "Reviewed fictional operating balance budget.",
    "as_of": "2026-11-01", "confirmed": True,
}


def test_working_capital_assumption_is_signed_and_idempotent():
    result = normalise_valuation_working_capital(PREMISE, "2026-11-28")
    assert result == PREMISE
    assert normalise_valuation_working_capital(result, "2026-11-28") == result
    assert normalise_valuation_working_capital(None) is None
    assert normalise_valuation_working_capital({**PREMISE, "ratio_pct": 0}, "2026-11-28")["ratio_pct"] == 0


@pytest.mark.parametrize("change", [
    {"ratio_pct": True}, {"ratio_pct": float("nan")}, {"ratio_pct": float("inf")},
    {"ratio_pct": -101}, {"ratio_pct": 101}, {"ratio_pct": None}, {"ratio_pct": 15.123},
    {"source": "unknown"}, {"source": "x" * 601}, {"confirmed": "true"},
    {"as_of": "2026-12-01"}, {"as_of": "invalid"}, {"unexpected": 1},
])
def test_working_capital_rejects_invalid_premises(change):
    with pytest.raises(ValueError):
        normalise_valuation_working_capital({**PREMISE, **change}, "2026-11-28")


def test_api_rejects_unconfirmed_working_capital():
    with pytest.raises(main.HTTPException) as err:
        main._validate_valuation_intake_answers({
            "valuation_date": "2026-11-28",
            "valuation_working_capital": {**PREMISE, "confirmed": False},
        })
    assert err.value.status_code == 422
    assert "excludes cash" in err.value.detail


def test_missing_working_capital_requires_a_documented_premise():
    required = {"working_capital_review_required": True}
    with pytest.raises(ValueError, match="documented forecast"):
        main._require_valuation_working_capital(required, {})
    with pytest.raises(ValueError, match="excludes cash"):
        main._require_valuation_working_capital(required, {
            "valuation_date": "2026-11-28",
            "valuation_working_capital": {**PREMISE, "confirmed": False},
        })
    # An evidenced zero is a valid assumption, and a usable statement basis
    # does not require an adviser override.
    main._require_valuation_working_capital(required, {
        "valuation_date": "2026-11-28",
        "valuation_working_capital": {**PREMISE, "ratio_pct": 0},
    })
    main._require_valuation_working_capital({"working_capital_review_required": False}, {})


@pytest.mark.asyncio
async def test_uploaded_partial_accounts_require_working_capital_evidence(client, fresh_all_db, tmp_path, monkeypatch):
    from openpyxl import Workbook

    monkeypatch.setattr(main, "PDF_DIR", tmp_path)
    monkeypatch.setattr(main, "E2E_MODE", True)
    monkeypatch.setenv("ACCOUNTIQ_DEMO_MODE", "true")
    monkeypatch.setenv("ACCOUNTIQ_E2E_REAL_INGESTION", "true")
    book = Workbook()
    sheet = book.active
    sheet.title = "Profit and loss"
    for row in [
        ["Fictional Limited"], ["Statement of profit or loss"], ["NZD whole dollars"],
        ["Year ended 31 March", 2026], ["Revenue", 1_000_000],
        ["EBITDA", 200_000], ["Depreciation", 25_000],
    ]:
        sheet.append(row)
    sheet = book.create_sheet("Balance sheet")
    for row in [
        ["Fictional Limited"], ["Statement of financial position"], ["NZD whole dollars"],
        ["As at 31 March", 2026], ["Cash and bank", 50_000],
        ["Trade debtors", 100_000], ["Trade creditors", 40_000],
        ["Short-term debt", 0], ["Long-term debt", 0],
    ]:
        sheet.append(row)
    path = tmp_path / "partial.xlsx"
    book.save(path)
    await client.post("/auth/register", data={"email": "partial-wc@example.invalid", "password": "password123"})
    upload = await client.post("/wizard/upload", data={"business_name": "Fictional Limited"},
                               files={"files": (path.name, path.read_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert upload.status_code == 201, upload.text
    company_id, document_id = upload.json()["company_id"], upload.json()["document_id"]
    review = await client.post("/wizard/financial-review", json={
        "company_id": company_id, "source_document_ids": [document_id],
    })
    assert review.status_code == 200, review.text
    readiness = review.json()["readiness"]["valuation_advisory"]
    assert readiness["ready"] and readiness["working_capital_review_required"], (readiness, review.json()["rows"])
    payload = {"company_id": company_id, "source_document_id": document_id,
               "report_type": "valuation_advisory", "intake_answers": {
                   "valuation_purpose": "understand_value", "owner_dependency": "shared",
                   "customer_concentration": "10_to_25", "revenue_quality": "mixed",
                   "revenue_outlook": "not_sure", "normalisations": [],
               }}
    rejected = await client.post("/wizard/report/generate", json=payload)
    assert rejected.status_code == 422, rejected.text
    assert "documented forecast operating working-capital ratio" in rejected.json()["detail"]
    payload["intake_answers"].update({"valuation_date": "2026-11-28", "valuation_working_capital": PREMISE})
    accepted = await client.post("/wizard/report/generate", json=payload)
    assert accepted.status_code == 201, accepted.text
    import aiosqlite
    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute("SELECT status, content, error_message FROM reports WHERE id=?",
                              (accepted.json()["report_id"],)) as cursor:
            status, content, error = await cursor.fetchone()
    assert status == "done", error
    assert "Documented estimate as at 2026-11-01" in content
    assert PREMISE["source"] in content


def test_assumption_disclosure_and_dcf_use_the_same_signed_ratio():
    trail = build_assumption_source_trail(
        normalised_ebitda=100_000, forecast_years=5, revenue_growth_pct=10,
        growth_assumption_source="management_custom_override", terminal_growth_pct=2,
        wacc_by_valuation_scenario_pct={"high": 10, "mid": 12, "low": 14},
        maintenance_capex=10_000, working_capital_ratio_pct=PREMISE["ratio_pct"],
        working_capital_source="adviser_estimate", working_capital_evidence=PREMISE,
        gross_debt=0, cash=0, surplus_assets=0,
    )
    row = next(row for row in trail["rows"] if row[0] == "Operating working capital ratio")
    assert row[1] == "-5.0%"
    assert PREMISE["source"] in row[2] and PREMISE["as_of"] in row[2]
    dcf = compute_dcf(
        ebitda=100_000, revenue=500_000, depreciation_per_year=10_000,
        capex_per_year=10_000, working_capital_ratio=PREMISE["ratio_pct"] / 100,
        wacc=.12, growth_rate=.10, terminal_growth=.02, tax_rate=.28, years=5,
    )
    assert dcf["yearly"][0]["change_nwc"] == pytest.approx(-2_500)
    assert dcf["terminal_year"]["change_nwc"] == pytest.approx(500_000 * 1.1**5 * .02 * -.05, abs=.01)


def test_documented_ratio_keeps_its_precision_in_report_tables():
    from valuation import _working_capital_percentage_cell

    assert normalise_valuation_working_capital({**PREMISE, "ratio_pct": 15.25}, "2026-11-28")["ratio_pct"] == 15.25
    assert _working_capital_percentage_cell(15.25, precise=True) == "15.25%"
    assert _working_capital_percentage_cell(-5, precise=True) == "-5.0%"


@pytest.mark.parametrize(("balances", "source"), [
    ({"trade_and_other_receivables": 250_000, "trade_creditors": 100_000},
     "combined_receivables_payables_review_required"),
    ({"trade_debtors": 200_000, "trade_and_other_payables": 80_000},
     "combined_receivables_payables_review_required"),
    ({"trade_debtors": 200_000}, "incomplete_operating_working_capital"),
    ({"total_current_assets": 400_000, "total_current_liab": 100_000},
     "incomplete_operating_working_capital"),
    ({"total_current_assets": 40_000, "cash_and_bank": 50_000,
      "total_current_liab": 100_000, "short_term_debt": 20_000},
     "inconsistent_operating_working_capital"),
    ({"total_current_assets": 400_000, "cash_and_bank": 50_000,
      "total_current_liab": 10_000, "short_term_debt": 20_000},
     "inconsistent_operating_working_capital"),
    ({"trade_debtors": 100_000, "trade_creditors": 50_000, "total_current_assets": 400_000,
      "cash_and_bank": 50_000, "total_current_liab": 100_000, "short_term_debt": 20_000},
     "incomplete_operating_working_capital"),
])
def test_partial_or_inconsistent_balances_do_not_become_forecast_working_capital(balances, source):
    for revenue in (1_000_000, None):
        result = derive_reinvestment_assumptions(balances, revenue, 20_000)
        assert result["working_capital_source"] == source
        assert result["working_capital_ratio"] == 0
        assert result["operating_working_capital"] == 0
        assert "zero" in working_capital_source_label(source)

    rows = [{"statement": "bs", "row_key": key, "period": "FY2025", "value": value}
            for key, value in balances.items()]
    rows.append({"statement": "bs", "row_key": "fixed_assets_net", "period": "FY2025", "value": 300_000})
    table = build_balance_sheet_summary_table(
        rows, gross_debt=0, cash=0, surplus_assets=0, midpoint_enterprise_value=500_000,
        operating_working_capital=0, working_capital_source=source,
    )
    summary = {row[0]: row for row in table["rows"]}
    assert summary["Operating working capital"][1] == "Not available"
    assert summary["Net tangible operating assets (NTOA)"][1] == "Not available"


def test_current_totals_require_explicit_cash_and_debt_including_reported_zero():
    result = derive_reinvestment_assumptions({
        "total_current_assets": 400_000, "cash_and_bank": 0,
        "total_current_liab": 100_000, "short_term_debt": 0,
    }, 1_000_000, 20_000)
    assert result["working_capital_source"] == "extracted_current_totals"
    assert result["operating_working_capital"] == 300_000
    assert result["working_capital_ratio"] == 0.3


@pytest.mark.parametrize("missing", [
    "trade_debtors", "inventory", "other_current_assets", "trade_creditors", "other_current_liab",
])
def test_missing_operating_line_is_not_assumed_zero(missing):
    balances = {
        "trade_debtors": 150_000, "inventory": 50_000, "other_current_assets": 20_000,
        "trade_creditors": 80_000, "other_current_liab": 40_000,
    }
    del balances[missing]
    result = derive_reinvestment_assumptions(balances, 1_000_000, 20_000)
    assert result["working_capital_source"] == "incomplete_operating_working_capital"
    assert result["operating_working_capital"] == 0
    assert result["working_capital_ratio"] == 0


def test_explicit_zero_operating_lines_are_usable():
    result = derive_reinvestment_assumptions({
        "trade_debtors": 150_000, "inventory": 0, "other_current_assets": 0,
        "trade_creditors": 50_000, "other_current_liab": 0,
    }, 1_000_000, 20_000)
    assert result["working_capital_source"] == "extracted_operating_line_items"
    assert result["working_capital_ratio"] == 0.1


def test_partial_detail_exceeding_current_totals_is_inconsistent():
    result = derive_reinvestment_assumptions({
        "trade_debtors": 500_000, "total_current_assets": 400_000,
        "cash_and_bank": 50_000, "total_current_liab": 100_000, "short_term_debt": 20_000,
    }, 1_000_000, 20_000)
    assert result["working_capital_source"] == "inconsistent_operating_working_capital"
    assert result["working_capital_ratio"] == 0


def test_partial_detail_that_does_not_reconcile_with_totals_is_withheld():
    result = derive_reinvestment_assumptions({
        "trade_debtors": 200_000, "trade_creditors": 50_000,
        "total_current_assets": 400_000, "cash_and_bank": 50_000,
        "total_current_liab": 100_000, "short_term_debt": 20_000,
    }, 1_000_000, 20_000)
    assert result["working_capital_source"] == "incomplete_operating_working_capital"
    assert result["operating_working_capital"] == 0


def test_valuation_review_warns_before_using_partial_working_capital():
    rows = [
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "value": 1_000_000},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "value": 200_000},
        {"statement": "bs", "row_key": "trade_and_other_receivables", "period": "FY2025", "value": 250_000},
        {"statement": "bs", "row_key": "trade_creditors", "period": "FY2025", "value": 100_000},
    ]
    readiness = assess_valuation_financial_readiness(rows)
    assert readiness["working_capital_review_required"] is True
    assert any("supported forecast ratio is required" in warning for warning in readiness["warnings"])


def test_complete_working_capital_does_not_trigger_review_prompt():
    rows = [
        {"statement": "pnl", "row_key": key, "period": "FY2025", "value": value}
        for key, value in (("revenue", 1_000_000), ("ebitda", 200_000))
    ] + [
        {"statement": "bs", "row_key": key, "period": "FY2025", "value": value}
        for key, value in (("trade_debtors", 150_000), ("inventory", 50_000),
                           ("other_current_assets", 20_000), ("trade_creditors", 80_000),
                           ("other_current_liab", 40_000))
    ]
    assert assess_valuation_financial_readiness(rows)["working_capital_review_required"] is False


def test_valuation_review_explains_missing_matching_revenue_cutoff():
    rows = [
        {"statement": "pnl", "row_key": key, "period": "FY2025", "value": value,
         "period_label": "Year ended 31 March 2025"}
        for key, value in (("revenue", 1_000_000), ("ebitda", 200_000))
    ] + [
        {"statement": "bs", "row_key": key, "period": "FY2025", "value": value,
         "period_label": "As at 30 June 2025"}
            for key, value in (("trade_debtors", 100_000), ("trade_creditors", 25_000),
                               ("inventory", 0), ("other_current_assets", 0), ("other_current_liab", 0))
    ]
    readiness = assess_valuation_financial_readiness(rows)
    assert any("no matching positive annual revenue" in warning
               and "supported forecast ratio" in warning
               for warning in readiness["warnings"])
