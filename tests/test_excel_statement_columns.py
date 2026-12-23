from datetime import datetime

from openpyxl import Workbook
import pytest
import main

from ingestion import extract_excel_text
from rule_extractor import rule_based_extract


@pytest.mark.parametrize("note_column", [False, True])
def test_native_excel_year_end_dates_keep_comparative_source_periods(tmp_path, note_column):
    workbook = Workbook()
    sheet = workbook.active
    dates = [datetime(2026, 3, 31), datetime(2025, 3, 31)]
    sheet.append(["Statement of profit or loss"])
    sheet.append(["NZD whole dollars"])
    sheet.append(["Year ended", *(["Note"] if note_column else []), *dates])
    sheet.append(["Revenue", *([4] if note_column else []), 1000000, 900000])
    path = tmp_path / "native-dates.xlsx"
    workbook.save(path)
    _, pages, _, _ = extract_excel_text(str(path))
    revenue = next(row for row in rule_based_extract(pages)["rows"] if row["canonical_key"] == "revenue")
    assert revenue["values"] == {"2026": 1000000, "2025": 900000}
    assert revenue["period_labels"] == {
        "2026": "For the year ended 31 March 2026",
        "2025": "For the year ended 31 March 2025",
    }


@pytest.mark.parametrize("heading", ["Half-year ended", "Six months ended"])
def test_native_excel_interim_heading_is_not_treated_as_annual(tmp_path, heading):
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["Statement of profit or loss"])
    sheet.append([heading, datetime(2026, 3, 31), datetime(2025, 3, 31)])
    sheet.append(["Revenue", 1000000, 900000])
    path = tmp_path / "interim.xlsx"
    workbook.save(path)
    _, pages, _, _ = extract_excel_text(str(path))
    revenue = next(row for row in rule_based_extract(pages)["rows"] if row["canonical_key"] == "revenue")
    assert all("For the year ended" not in label for label in revenue["period_labels"].values())


def test_excel_missing_comparatives_keep_their_year_and_zero_values(tmp_path):
    workbook = Workbook()
    pnl = workbook.active
    pnl.title = "Profit and loss"
    for row in [
        ["Fictional Limited"], ["Statement of profit or loss"], ["NZD whole dollars"],
        ["Year ended 31 March", 2026, 2025, 2024],
        ["Revenue", 1000000, None, 800000],
        ["Cost of sales", None, 350000, 320000],
        ["Gross profit", 600000, 550000, None],
        ["EBITDA", 300000, 0, 240000],
    ]:
        pnl.append(row)
    balance = workbook.create_sheet("Balance sheet")
    for row in [
        ["Statement of financial position"], ["NZD whole dollars"],
        ["As at 31 March", 2026, 2025, 2024],
        ["Cash and bank", 100000, None, 90000],
        ["Total assets", 500000, 450000, 400000],
        ["Total liabilities", 200000, 180000, 160000],
        ["Total equity", 300000, 270000, 240000],
    ]:
        balance.append(row)
    path = tmp_path / "fictional.xlsx"
    workbook.save(path)
    _, pages, count, _ = extract_excel_text(str(path))
    assert count == 2
    result = rule_based_extract(pages)
    rows = {(row["statement"], row["canonical_key"]): row["values"] for row in result["rows"]}
    assert rows["pnl", "revenue"] == {"2026": 1000000, "2025": None, "2024": 800000}
    assert rows["pnl", "cogs"] == {"2026": None, "2025": 350000, "2024": 320000}
    assert rows["pnl", "gross_profit"] == {"2026": 600000, "2025": 550000, "2024": None}
    assert rows["pnl", "ebitda"] == {"2026": 300000, "2025": 0, "2024": 240000}
    assert rows["bs", "cash_and_bank"] == {"2026": 100000, "2025": None, "2024": 90000}


@pytest.mark.asyncio
async def test_uploaded_excel_preserves_missing_comparatives_in_financial_review(client, fresh_all_db, tmp_path, monkeypatch):
    monkeypatch.setattr(main, "PDF_DIR", tmp_path)
    workbook = Workbook()
    sheet = workbook.active
    for row in [
        ["Fictional Limited"], ["Statement of profit or loss"], ["NZD whole dollars"],
        ["Year ended 31 March", 2026, 2025, 2024],
        ["Revenue", 1000000, None, 800000], ["Cost of sales", 400000, 350000, 320000],
        ["Gross profit", 600000, None, 480000], ["EBITDA", 300000, 275000, 240000],
    ]:
        sheet.append(row)
    path = tmp_path / "fictional.xlsx"
    workbook.save(path)
    await client.post("/auth/register", data={"email": "excel-columns@example.invalid", "password": "password123"})
    upload = await client.post("/wizard/upload", data={"business_name": "Fictional Limited"},
                               files={"files": (path.name, path.read_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert upload.status_code == 201, upload.text
    document_id = upload.json()["document_id"]
    assert (await client.get(f"/wizard/document/{document_id}/status")).json()["extraction_status"] == "done"
    review = await client.post("/wizard/financial-review", json={
        "company_id": upload.json()["company_id"], "source_document_ids": [document_id],
    })
    assert review.status_code == 200, review.text
    revenue = {row["period"]: row["value"] for row in review.json()["rows"]
               if row["statement"] == "pnl" and row["row_key"] == "revenue"}
    assert revenue == {"FY2026": 1000000, "FY2024": 800000}


@pytest.mark.asyncio
async def test_uploaded_excel_different_year_end_dates_withhold_cash_conversion(client, fresh_all_db, tmp_path, monkeypatch):
    monkeypatch.setattr(main, "PDF_DIR", tmp_path)
    workbook = Workbook()
    pnl = workbook.active
    pnl.title = "Profit and loss"
    for row in [
        ["Fictional Limited"], ["Statement of profit or loss"], ["NZD whole dollars"],
        ["Year ended", datetime(2026, 3, 31), datetime(2025, 3, 31)],
        ["Revenue", 1000000, 900000], ["Net profit after tax", 100000, 90000],
    ]:
        pnl.append(row)
    cash = workbook.create_sheet("Cash flow")
    for row in [
        ["Statement of cash flows"], ["NZD whole dollars"],
        ["Year ended", datetime(2026, 6, 30), datetime(2025, 6, 30)],
        ["Net cash from operating activities", 120000, 110000],
    ]:
        cash.append(row)
    path = tmp_path / "different-year-ends.xlsx"
    workbook.save(path)
    await client.post("/auth/register", data={"email": "excel-periods@example.invalid", "password": "password123"})
    upload = await client.post("/wizard/upload", data={"business_name": "Fictional Limited"},
                               files={"files": (path.name, path.read_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert upload.status_code == 201, upload.text
    document_id = upload.json()["document_id"]
    assert (await client.get(f"/wizard/document/{document_id}/status")).json()["extraction_status"] == "done"
    review = await client.post("/wizard/financial-review", json={
        "company_id": upload.json()["company_id"], "source_document_ids": [document_id],
    })
    assert review.status_code == 200, review.text
    periods = review.json()["cash_flow"]["periods"]
    assert len(periods) == 2
    assert all(period["operating_cash_conversion_status"] == "period_mismatch" for period in periods)
    assert all(period["operating_cash_conversion"] is None for period in periods)
