import json
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import aiosqlite
import pytest
from fastapi import HTTPException
from openpyxl import Workbook

import main
from excel_formula_review import scan_excel_formula_cache


def make_workbook(path):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Profit and loss"
    for row in [
        ["Fictional Limited"], ["Statement of profit or loss"], ["NZD whole dollars"],
        ["Year ended 31 March", 2026, 2025],
        ["Revenue", "=1000000", 800000],
        ["Cost of sales", 400000, 320000],
        ["Gross profit", 600000, 480000],
    ]:
        sheet.append(row)
    workbook.save(path)


def replace_sheet_xml(source, destination, transform, member="xl/worksheets/sheet1.xml"):
    with ZipFile(source) as original, ZipFile(destination, "w") as updated:
        for entry in original.infolist():
            content = original.read(entry.filename)
            if entry.filename == member:
                content = transform(content)
            updated.writestr(entry, content)


@pytest.mark.parametrize(("setting", "reason"), [
    ({"calcMode": "manual"}, "workbook uses manual calculation"),
    ({"calcCompleted": "0"}, "workbook calculation incomplete"),
])
def test_cached_formulas_in_uncalculated_workbooks_require_review(tmp_path, setting, reason):
    source = tmp_path / "source.xlsx"
    cached = tmp_path / "cached.xlsx"
    flagged = tmp_path / "flagged.xlsx"
    make_workbook(source)
    replace_sheet_xml(source, cached, lambda xml: xml.replace(b"<v></v>", b"<v>1000000</v>"))

    def flag_calculation(xml):
        root = ET.fromstring(xml)
        calculation = root.find("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}calcPr")
        calculation.attrib.update(setting)
        return ET.tostring(root)

    replace_sheet_xml(cached, flagged, flag_calculation, "xl/workbook.xml")
    assert scan_excel_formula_cache(str(flagged)) == {
        "count": 1, "cells": [{"sheet": "Profit and loss", "cell": "B5", "reason": reason}],
    }


def test_formula_cache_distinguishes_missing_saved_and_error_results(tmp_path):
    source = tmp_path / "missing.xlsx"
    make_workbook(source)
    assert scan_excel_formula_cache(str(source)) == {
        "count": 1, "cells": [{"sheet": "Profit and loss", "cell": "B5", "reason": "no saved result"}]
    }
    saved = tmp_path / "saved.xlsx"
    replace_sheet_xml(source, saved, lambda xml: xml.replace(b"<v></v>", b"<v>1000000</v>"))
    assert scan_excel_formula_cache(str(saved)) == {"count": 0, "cells": []}
    error = tmp_path / "error.xlsx"
    replace_sheet_xml(source, error, lambda xml: xml.replace(
        b'<c r="B5">', b'<c r="B5" t="e">'
    ).replace(b"<v></v>", b"<v>#DIV/0!</v>"))
    assert scan_excel_formula_cache(str(error))["cells"][0]["reason"] == "Excel error"


@pytest.mark.asyncio
async def test_upload_without_formula_cache_blocks_both_report_types(client, fresh_all_db, tmp_path, monkeypatch):
    monkeypatch.setattr(main, "PDF_DIR", tmp_path)
    path = tmp_path / "missing.xlsx"
    make_workbook(path)
    await client.post("/auth/register", data={"email": "formula@example.invalid", "password": "password123"})
    upload = await client.post("/wizard/upload", data={"business_name": "Fictional Limited"},
                               files={"files": (path.name, path.read_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert upload.status_code == 201, upload.text
    document_id = upload.json()["document_id"]
    company_id = upload.json()["company_id"]
    review = await client.post("/wizard/financial-review", json={
        "company_id": company_id, "source_document_ids": [document_id],
    })
    assert review.status_code == 200, review.text
    data = review.json()
    assert data["status"] == "needs_review"
    assert data["excel_formula_issues"][0]["cells"][0]["cell"] == "B5"
    assert not data["readiness"]["valuation_advisory"]["ready"]
    assert not data["readiness"]["bank_credit_paper"]["ready"]
    async with aiosqlite.connect(main.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT user_id FROM documents WHERE id=?", (document_id,)) as cursor:
            user_id = (await cursor.fetchone())["user_id"]
        # Existing workbooks without stored scan metadata are checked from disk.
        await db.execute("UPDATE documents SET raw_provider_response=? WHERE id=?", (json.dumps({}), document_id))
        await db.commit()
        assert (await main._selected_excel_formula_issues(
            db, company_id=company_id, user_id=user_id, source_document_ids=[document_id]
        ))[0]["count"] == 1
        assert not await main._selected_excel_formula_issues(
            db, company_id=company_id, user_id=user_id + 1, source_document_ids=[document_id]
        )
        for report_type in ("valuation_advisory", "bank_credit_paper"):
            with pytest.raises(HTTPException) as error:
                await main._ensure_report_generation_ready(
                    db, company_id=company_id, user_id=user_id, report_type=report_type,
                    source_document_ids=[document_id], reconciliation_overrides=None,
                    current_user={"id": user_id},
                )
            assert error.value.status_code == 422
            assert "formula results" in error.value.detail

    corrected = tmp_path / "corrected.xlsx"
    replace_sheet_xml(path, corrected, lambda xml: xml.replace(b"<v></v>", b"<v>1000000</v>"))
    upload = await client.post("/wizard/upload", data={"business_name": "Fictional Limited", "company_id": company_id},
                               files={"files": (corrected.name, corrected.read_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert upload.status_code == 201, upload.text
    corrected_id = upload.json()["document_id"]
    review = await client.post("/wizard/financial-review", json={
        "company_id": company_id, "source_document_ids": [corrected_id],
    })
    assert review.status_code == 200, review.text
    assert review.json()["excel_formula_issues"] == []
    assert any(row["row_key"] == "revenue" and row["period"] == "FY2026" and row["value"] == 1000000
               for row in review.json()["rows"])
    async with aiosqlite.connect(main.DB_PATH) as db:
        await db.execute("UPDATE documents SET filename='legacy.xls' WHERE id=?", (corrected_id,))
        await db.commit()
    legacy = await client.post("/wizard/financial-review", json={
        "company_id": company_id, "source_document_ids": [corrected_id],
    })
    assert legacy.status_code == 200, legacy.text
    assert legacy.json()["excel_formula_issues"][0]["legacy_format"] is True
    assert not legacy.json()["readiness"]["valuation_advisory"]["ready"]
    assert not legacy.json()["readiness"]["bank_credit_paper"]["ready"]


@pytest.mark.asyncio
async def test_manual_calculation_cache_pauses_uploaded_statement(client, fresh_all_db, tmp_path):
    source = tmp_path / "source.xlsx"
    cached = tmp_path / "cached.xlsx"
    manual = tmp_path / "manual.xlsx"
    make_workbook(source)
    replace_sheet_xml(source, cached, lambda xml: xml.replace(b"<v></v>", b"<v>1000000</v>"))

    def manual_calculation(xml):
        root = ET.fromstring(xml)
        root.find("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}calcPr").set("calcMode", "manual")
        return ET.tostring(root)

    replace_sheet_xml(cached, manual, manual_calculation, "xl/workbook.xml")
    await client.post("/auth/register", data={"email": "manual@example.invalid", "password": "password123"})
    upload = await client.post("/wizard/upload", data={"business_name": "Fictional Limited"},
                               files={"files": (manual.name, manual.read_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert upload.status_code == 201, upload.text
    review = await client.post("/wizard/financial-review", json={
        "company_id": upload.json()["company_id"], "source_document_ids": [upload.json()["document_id"]],
    })
    assert review.status_code == 200, review.text
    assert review.json()["excel_formula_issues"][0]["cells"][0]["reason"] == "workbook uses manual calculation"
    assert not review.json()["readiness"]["valuation_advisory"]["ready"]
    assert not review.json()["readiness"]["bank_credit_paper"]["ready"]
