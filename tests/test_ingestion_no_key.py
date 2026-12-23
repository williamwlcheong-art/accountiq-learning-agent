"""Integration coverage for local and private-pilot financial-statement ingestion."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import aiosqlite
import pytest
from PIL import Image, ImageDraw, ImageFont
import reportlab
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas


BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import ingestion
import main as main_module
from rule_extractor import rule_based_extract


def test_source_page_mapping_uses_unique_value_to_resolve_duplicate_labels():
    parsed = {
        "source_pages": ["page one", "page two"],
        "source_page_links_available": True,
        "line_items": [
            {
                "statement": "pnl", "raw_label": "Revenue", "source_page": 1,
                "values": {"2025": 900_000},
                "period_labels": {"2025": "For the year ended 31 March 2025"},
            },
            {
                "statement": "pnl", "raw_label": "Revenue", "source_page": 2,
                "values": {"2025": 1_000_000},
                "period_labels": {"2025": "For the year ended 31 March 2025"},
            },
        ],
    }
    options = {
        "statement": "pnl", "raw_label": "Revenue", "period": "FY2025",
        "source_period": "For the year ended 31 March 2025",
    }

    assert ingestion._source_page_for_financial_row(parsed, **options, value=1_000_000) == 2
    assert ingestion._source_page_for_financial_row(parsed, **options, value=1_100_000) is None

    parsed["line_items"][0]["values"]["2025"] = 1_000_000
    assert ingestion._source_page_for_financial_row(parsed, **options, value=1_000_000) is None

    parsed["source_pages"] = [
        "Consolidated Income Statement Revenue Profit after tax",
        "Consolidated Statement of Comprehensive Income Profit after tax",
    ]
    assert ingestion._source_page_for_financial_row(parsed, **options, value=1_000_000) == 1

    parsed["source_page_links_available"] = False
    assert ingestion._source_page_for_financial_row(parsed, **options, value=1_000_000) is None


def test_e2e_statement_extraction_stays_local_even_if_a_key_is_configured(monkeypatch):
    monkeypatch.setenv("ACCOUNTIQ_E2E_MODE", "true")
    monkeypatch.setenv("ACCOUNTIQ_PILOT_MODE", "false")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-e2e-placeholder")

    assert ingestion.openai_extraction_enabled() is False


def _write_statement_pdf(path: Path, pages: list[str]) -> None:
    """Build a text PDF fixture so ingestion exercises pdfplumber itself."""
    document = canvas.Canvas(str(path), pagesize=letter)
    document.setTitle("Synthetic three-statement pack")
    for page_text in pages:
        text = document.beginText(44, 748)
        text.setFont("Courier", 10)
        text.setLeading(15)
        for line in page_text.strip().splitlines():
            text.textLine(line.rstrip())
        document.drawText(text)
        document.showPage()
    document.save()


@pytest.mark.asyncio
async def test_loss_making_statement_reaches_evidence_credit_paper(
    client, fresh_all_db, tmp_path, monkeypatch
):
    import io
    import pdfplumber

    monkeypatch.setenv("ACCOUNTIQ_E2E_MODE", "false")
    monkeypatch.setenv("ACCOUNTIQ_DEMO_MODE", "false")
    monkeypatch.setenv("ACCOUNTIQ_PILOT_MODE", "false")
    monkeypatch.setenv("ACCOUNTIQ_REPORT_GENERATION_MODE", "evidence")
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setattr(ingestion, "OPENAI_API_KEY", "")
    monkeypatch.setenv("SMTP_HOST", "")
    statement = tmp_path / "fictional-loss.pdf"
    _write_statement_pdf(statement, [
        """SYNTHETIC SAMPLE - Fictional Loss Workshop Ltd
Profit and Loss
Year ended 31 March 2025
All figures are rounded to the nearest NZD.
2025
Revenue 1,000,000
Gross profit 400,000
Operating expenses 500,000
EBITDA (100,000)
Depreciation 20,000
Interest expense 10,000
Profit before tax (130,000)
Income tax expense 0
Net profit (130,000)
""",
        """SYNTHETIC SAMPLE - Fictional Loss Workshop Ltd
Balance Sheet
Year ended 31 March 2025
All figures are rounded to the nearest NZD.
2025
Cash and bank 80,000
Trade debtors 180,000
Inventory 80,000
Total current assets 340,000
Property plant and equipment 360,000
Total assets 700,000
Trade creditors 100,000
Current portion of long term debt 20,000
Other current liabilities 40,000
Total current liabilities 160,000
Long term debt 140,000
Total liabilities 300,000
Total equity 400,000
""",
    ])
    registered = await client.post("/auth/register", data={
        "email": "credit-loss-test@example.invalid", "password": "synthetic-test-password",
    })
    assert registered.status_code == 201, registered.text
    upload = await client.post(
        "/wizard/upload",
        data={"business_name": "SYNTHETIC SAMPLE - Fictional Loss Workshop Ltd"},
        files={"files": (statement.name, statement.read_bytes(), "application/pdf")},
    )
    assert upload.status_code == 201, upload.text
    uploaded = upload.json()
    assert uploaded["demo_mode"] is False
    doc_id = uploaded["document_ids"][0]
    extraction = await client.get(f"/wizard/document/{doc_id}/status")
    assert extraction.json()["extraction_status"] == "done"
    payload = {"company_id": uploaded["company_id"], "source_document_ids": uploaded["document_ids"]}
    review = await client.post("/wizard/financial-review", json=payload)
    assert review.status_code == 200, review.text
    assert any(
        row["statement"] == "pnl" and row["row_key"] == "ebitda" and row["value"] == -100_000
        for row in review.json()["rows"]
    )
    intake = {
        "loan_purpose": "Fictional working capital review", "amount_requested": 300_000,
        "proposed_term_years": 5, "conservative_funding_cost_pct": 8, "lvr_percent": 60,
        "security_package": "general_security", "repayment_profile": "principal_and_interest",
        "source_of_repayment": "Fictional forecast subject to lender review.",
        "public_source_urls": [], "public_source_unavailable": True,
    }
    generated = await client.post("/wizard/report/generate", json={
        **payload, "report_type": "bank_credit_paper", "intake_answers": intake,
    })
    assert generated.status_code == 201, generated.text
    report_id = generated.json()["report_id"]
    status = await client.get(f"/wizard/report/{report_id}/status")
    assert status.json()["status"] == "done", status.text
    assert status.json()["generation_mode"] == "evidence"
    assert status.json()["demo_mode"] is False
    html = await client.get(f"/wizard/report/{report_id}/view")
    pdf = await client.get(f"/wizard/report/{report_id}/pdf")
    assert html.status_code == pdf.status_code == 200
    with pdfplumber.open(io.BytesIO(pdf.content)) as document:
        pdf_text = " ".join(page.extract_text() or "" for page in document.pages)
    for rendered in (html.text, pdf_text):
        for term in ("absolute base amount", "-1.31x", "-1.43x"):
            assert term in rendered
    assert "($0.110m)" in pdf_text and "($0.120m)" in pdf_text


@pytest.mark.asyncio
async def test_pdf_ingestion_keeps_distinct_source_pages_when_text_is_identical(
    client, fresh_all_db, tmp_path, monkeypatch
):
    page = """Profit and Loss (NZD, whole dollars)
For the year ended 31 March 2026
2026 2025
Revenue 100,000 90,000
Gross profit 40,000 35,000
Operating expenses (20,000) (18,000)
EBITDA 20,000 17,000
"""
    statement_pdf = tmp_path / "repeated-pages.pdf"
    _write_statement_pdf(statement_pdf, [page, page])
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(ingestion, "OPENAI_API_KEY", "")
    registered = await client.post(
        "/auth/register",
        data={
            "email": "repeated-page-source@example.invalid",
            "password": "synthetic-test-password",
        },
    )
    assert registered.status_code == 201, registered.text
    user_id = registered.json()["id"]

    async with aiosqlite.connect(main_module.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        await db.execute("PRAGMA foreign_keys=ON")
        async with db.execute(
            "INSERT INTO companies (name, exchange, user_id) VALUES (?, 'Private', ?)",
            ("Repeated Page Source Limited", user_id),
        ) as cur:
            company_id = cur.lastrowid
        async with db.execute(
            """INSERT INTO documents
               (company_id, user_id, filename, filepath, entity_type, extraction_status)
               VALUES (?, ?, ?, ?, 'sme', 'pending')""",
            (company_id, user_id, statement_pdf.name, str(statement_pdf)),
        ) as cur:
            document_id = cur.lastrowid
        await db.commit()

        result = await ingestion.ingest_document(
            db,
            document_id,
            company_id,
            str(statement_pdf),
            "sme",
            "Private",
            "2026-03-31",
        )
        async with db.execute(
            "SELECT extraction_status, raw_provider_response FROM documents WHERE id=?",
            (document_id,),
        ) as cur:
            document = await cur.fetchone()

    parsed = json.loads(document["raw_provider_response"])
    reviewed = await client.get(f"/wizard/document/{document_id}/line-items")
    assert reviewed.status_code == 200, reviewed.text
    revenue_pages = [
        line["source_page"]
        for line in reviewed.json()["line_items"]
        if line["canonical_key"] == "revenue"
    ]
    assert result["error"] is None
    assert document["extraction_status"] == "done"
    assert parsed["source_pages"] == [page.strip(), page.strip()]
    assert revenue_pages == [1, 2]


def _write_scanned_cash_flow_pdf(path: Path) -> None:
    """Build a crisp image-only statement page for the real OCR path."""
    font_path = Path(reportlab.__file__).parent / "fonts" / "Vera.ttf"
    image = Image.new("RGB", (2550, 3300), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(str(font_path), 62)
    lines = [
        "STATEMENT OF CASH FLOWS (NZD, WHOLE DOLLARS)",
        "For the year ended 31 March 2025",
        "",
        "Net cash from operations                  120,000",
        "Net cash used in investing activities      (35,000)",
        "Net cash from financing activities         (50,000)",
        "Net increase in cash                       35,000",
    ]
    y = 280
    for line in lines:
        draw.text((170, y), line, font=font, fill="black")
        y += 130

    document = canvas.Canvas(str(path), pagesize=letter)
    document.setTitle("Synthetic scanned cash-flow statement")
    document.drawImage(ImageReader(image), 0, 0, width=letter[0], height=letter[1])
    document.showPage()
    document.save()


def _write_scanned_three_statement_pdf(path: Path) -> None:
    """Build a synthetic three-page image-only NZD-thousands accounts pack."""
    font_path = Path(reportlab.__file__).parent / "fonts" / "Vera.ttf"
    title_font = ImageFont.truetype(str(font_path), 58)
    body_font = ImageFont.truetype(str(font_path), 54)
    pages = [
        (
            "STATEMENT OF FINANCIAL PERFORMANCE (NZD)",
            "For the year ended 31 March 2025",
            [
                ("Revenue", "1,000", "900"),
                ("Cost of sales", "(300)", "(270)"),
                ("Gross profit", "700", "630"),
                ("Operating expenses", "(400)", "(360)"),
                ("EBITDA", "300", "270"),
                ("Depreciation", "(60)", "(50)"),
                ("Finance costs", "(20)", "(15)"),
                ("Profit before tax", "220", "205"),
                ("Income tax expense", "(62)", "(57)"),
                ("Net profit", "158", "148"),
            ],
        ),
        (
            "STATEMENT OF FINANCIAL POSITION (NZD)",
            "As at 31 March 2025",
            [
                ("Cash and bank", "80", "65"),
                ("Trade debtors", "120", "110"),
                ("Inventory", "50", "45"),
                ("Total current assets", "250", "220"),
                ("Property plant and equipment", "360", "345"),
                ("Total assets", "610", "565"),
                ("Trade creditors", "(90)", "(80)"),
                ("Current portion of long term debt", "(20)", "(20)"),
                ("Other current liabilities", "(25)", "(20)"),
                ("Total current liabilities", "(135)", "(120)"),
                ("Long term debt", "(100)", "(110)"),
                ("Total liabilities", "(235)", "(230)"),
                ("Total equity", "375", "335"),
            ],
        ),
        (
            "STATEMENT OF CASH FLOWS (NZD)",
            "For the year ended 31 March 2025",
            [
                ("Net cash from operating activities", "230", "210"),
                ("Net cash used in investing activities", "(60)", "(50)"),
                ("Net cash used in financing activities", "(155)", "(135)"),
                ("Net increase in cash and cash equivalents", "15", "25"),
            ],
        ),
    ]

    document = canvas.Canvas(str(path), pagesize=letter)
    document.setTitle("Fictional scanned three-statement pack")
    for title, period, rows in pages:
        image = Image.new("RGB", (2550, 3300), "white")
        draw = ImageDraw.Draw(image)
        draw.text((150, 180), title, font=title_font, fill="black")
        draw.text((150, 300), "All amounts in thousands.", font=body_font, fill="black")
        draw.text((150, 430), period, font=body_font, fill="black")
        draw.text((150, 590), "Description", font=body_font, fill="black")
        draw.text((1720, 590), "2025", font=body_font, fill="black")
        draw.text((2240, 590), "2024", font=body_font, fill="black")
        for index, (label, value_2025, value_2024) in enumerate(rows):
            y = 730 + index * 145
            draw.text((150, y), label, font=body_font, fill="black")
            draw.text((1870, y), value_2025, font=body_font, fill="black", anchor="ra")
            draw.text((2390, y), value_2024, font=body_font, fill="black", anchor="ra")

        document.drawImage(ImageReader(image), 0, 0, width=letter[0], height=letter[1])
        document.showPage()
    document.save()


def test_conflicting_statement_years_trigger_ocr_replacement(tmp_path, monkeypatch):
    statement_pdf = tmp_path / "mixed-text-layer.pdf"
    _write_statement_pdf(statement_pdf, ["""
Consolidated statement of financial position
As at 31 March 2026
2026 2025 2016 2015
Cash and cash equivalents                 20,000  18,000
Total assets                              100,000  90,000
This synthetic native text layer contains a stale historical copy of a prior report.
"""])
    corrected_text = """Consolidated statement of financial position
As at 31 March 2026
2026 2025
Cash and cash equivalents 20,000 18,000
Total assets 100,000 90,000
"""
    monkeypatch.setattr(ingestion, "_ocr_page", lambda page: corrected_text)

    _, pages, page_count, used_ocr = ingestion.extract_pdf_text(str(statement_pdf))

    assert page_count == 1
    assert used_ocr is True
    assert pages == [corrected_text]
    from rule_extractor import rule_based_extract
    parsed = rule_based_extract(pages)
    total_assets = next(row for row in parsed["rows"] if row["canonical_key"] == "total_assets")
    assert total_assets["values"] == {"2026": 100_000.0, "2025": 90_000.0}


def test_balance_sheet_continuation_page_keeps_compact_column_dates(tmp_path):
    statement_pdf = tmp_path / "dated-balance-sheet-continuation.pdf"
    _write_statement_pdf(statement_pdf, [
        """
Balance Sheet
As at 31 March 2025
NOTES 31MAR2025 31MAR2024
Current Liabilities
Trade and other payables 40,000 35,000
GST payable 10,000 9,000
Total current liabilities 50,000 44,000
""",
        """
Balance Sheet
NOTES 31MAR2025 31MAR2024
Non-Current Liabilities
Long-term loans 100,000 120,000
Total non-current liabilities 100,000 120,000
""",
    ])

    _source_pages, pages, page_count, used_ocr = ingestion.extract_pdf_text(str(statement_pdf))
    parsed = rule_based_extract(pages)
    debt = next(
        row for row in parsed["rows"]
        if row["statement"] == "bs" and row["canonical_key"] == "long_term_debt"
    )

    assert page_count == 2
    assert used_ocr is False
    assert debt["values"] == {"2025": 100_000.0, "2024": 120_000.0}
    assert debt["period_labels"] == {
        "2025": "As at 31 March 2025",
        "2024": "As at 31 March 2024",
    }


def test_annual_pnl_period_context_carries_to_adjacent_continuation_page():
    pages = [
        """Statement of Profit or Loss
For the year ended 31 March 2025
NOTES 2025 2024
Sales 1,000,000 900,000
""",
        """Statement of Profit or Loss
NOTES 2025 2024
Profit before tax 100,000 90,000
""",
    ]

    parsed = rule_based_extract(pages)
    profit_before_tax = next(
        row for row in parsed["rows"]
        if row["statement"] == "pnl" and row["canonical_key"] == "pbt"
    )

    assert profit_before_tax["period_labels"] == {
        "2025": "For the year ended 31 March 2025",
        "2024": "2024",
    }


@pytest.mark.asyncio
async def test_pilot_ingestion_stays_local_with_an_openai_key_configured(
    fresh_all_db, tmp_path, monkeypatch
):
    income_statement = """
Profit and Loss (NZD, whole dollars)
For the year ended 31 March 2025  2025       2024
Revenue                         1,000,000   900,000
EBITDA                            220,000   180,000
Net profit                        145,000   110,000
"""
    cash_flow_statement = """
Statement of Cash Flows (NZD, whole dollars)
For the quarter ended 31 March 2025
For the quarter ended 31 March 2024
2025 2024
Net cash from operations             35,000    30,000
Net cash used in investing            (5,000)   (4,000)
Net cash from financing               (8,000)   (6,000)
Net increase in cash                  22,000    20,000
"""
    balance_sheet = """
Statement of Financial Position (NZD, whole dollars)
As at 31 December 2025
2025
Cash at bank                       80,000
Total current assets              120,000
Bank overdraft                    100,000
Term loans                              0
Total current liabilities         100,000
"""
    statement_pages = [income_statement, cash_flow_statement, balance_sheet]
    statement_pdf = tmp_path / "accounts.pdf"
    _write_statement_pdf(statement_pdf, statement_pages)
    monkeypatch.setenv("ACCOUNTIQ_PILOT_MODE", "true")
    monkeypatch.delenv("ACCOUNTIQ_PILOT_OPENAI_EXTRACTION_ENABLED", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-synthetic-pilot-extraction-test")
    monkeypatch.setattr(ingestion, "OPENAI_API_KEY", "")

    async def unexpected_provider_call(*_args, **_kwargs):
        raise AssertionError("private-pilot statement text must stay local by default")

    monkeypatch.setattr(ingestion, "call_openai", unexpected_provider_call)

    async with aiosqlite.connect(main_module.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        await db.execute("PRAGMA foreign_keys=ON")
        async with db.execute(
            "INSERT INTO users (email, hashed_pw) VALUES (?, ?)",
            ("no-key-ingestion@example.com", "unused"),
        ) as cur:
            user_id = cur.lastrowid
        async with db.execute(
            "INSERT INTO companies (name, exchange, user_id) VALUES (?, ?, ?)",
            ("No-key Ingestion Limited", "Private", user_id),
        ) as cur:
            company_id = cur.lastrowid
        async with db.execute(
            """
            INSERT INTO documents (company_id, user_id, filename, filepath, entity_type, extraction_status)
            VALUES (?, ?, ?, ?, 'sme', 'pending')
            """,
            (company_id, user_id, statement_pdf.name, str(statement_pdf)),
        ) as cur:
            document_id = cur.lastrowid
        await db.commit()

        result = await ingestion.ingest_document(
            db,
            document_id,
            company_id,
            str(statement_pdf),
            "sme",
            "Private",
            "2025-03-31",
        )

        async with db.execute(
            "SELECT extraction_status, extraction_model, narrative FROM documents WHERE id=?",
            (document_id,),
        ) as cur:
            document = await cur.fetchone()
        async with db.execute(
            "SELECT row_key, period, source_period, source_page, value FROM financial_rows WHERE document_id=? ORDER BY row_key, period DESC",
            (document_id,),
        ) as cur:
            rows = [dict(row) for row in await cur.fetchall()]
        reconciliation = await main_module._reconcile_selected_financials(
            db,
            company_id=company_id,
            user_id=user_id,
            source_document_ids=[document_id],
        )

    from financial_metrics import build_balance_sheet_cash_flow_model
    model = {
        item["key"]: item
        for item in build_balance_sheet_cash_flow_model(reconciliation["rows"])["metrics"]
    }
    from report_prompts import compute_bank_credit_figures
    grouped_rows = {}
    for row in reconciliation["rows"]:
        grouped = grouped_rows.setdefault(
            (row["statement"], row["row_key"]),
            {
                "statement": row["statement"],
                "canonical_key": row["row_key"],
                "values": {},
                "period_labels": {},
                "currencies": {},
            },
        )
        grouped["values"][row["period"]] = row["value"]
        grouped["period_labels"][row["period"]] = row["period_label"]
        grouped["currencies"][row["period"]] = row["currency"]
    credit_figures = compute_bank_credit_figures(
        list(grouped_rows.values()),
        {},
        cash_flow_review=reconciliation["cash_flow"],
    )

    assert result["rows_saved"] >= 3
    assert document["extraction_status"] == "done"
    assert document["extraction_model"] == "rule_based"
    assert any(row["row_key"] == "revenue" and row["period"] == "2025" and row["value"] == 1_000_000.0 for row in rows)
    assert any(row["row_key"] == "ebitda" and row["period"] == "2025" and row["value"] == 220_000.0 for row in rows)
    assert any(row["row_key"] == "operating_cashflow" and row["value"] == 35_000.0 for row in rows)
    assert any(row["row_key"] == "investing_cashflow" and row["value"] == -5_000.0 for row in rows)
    assert any(row["row_key"] == "financing_cashflow" and row["value"] == -8_000.0 for row in rows)
    assert any(row["row_key"] == "net_change_in_cash" and row["value"] == 22_000.0 for row in rows)
    assert next(row["source_page"] for row in rows if row["row_key"] == "revenue" and row["period"] == "2025") == 1
    assert next(row["source_page"] for row in rows if row["row_key"] == "operating_cashflow") == 2
    assert next(row["source_page"] for row in rows if row["row_key"] == "cash_and_bank") == 3
    assert any(
        row["row_key"] == "ebitda" and row["source_period"] == "For the year ended 31 March 2025"
        for row in rows
    )
    assert any(
        row["row_key"] == "cash_and_bank" and row["source_period"] == "As at 31 December 2025"
        for row in rows
    )
    assert any(
        row["row_key"] == "operating_cashflow" and row["source_period"] == "For the quarter ended 31 March 2025"
        for row in rows
    )
    assert model["working_capital"]["values"]["FY2025"] == 20_000
    assert model["net_debt"]["values"]["FY2025"] == 20_000
    assert model["gross_debt_to_ebitda"]["values"]["FY2025"] is None
    assert model["gross_debt_to_ebitda"]["statuses"]["FY2025"] == "period_mismatch"
    assert model["operating_plus_investing_cash_flow"]["values"]["FY2025"] == 30_000
    assert model["operating_cash_flow_to_ebitda"]["values"]["FY2025"] is None
    assert model["operating_cash_flow_to_ebitda"]["statuses"]["FY2025"] == "period_mismatch"
    q1_row = next(
        row for row in credit_figures["historical_cash_flow_table"]["rows"]
        if row[0] == "For the quarter ended 31 March 2025"
    )
    assert q1_row[1:5] == ["$35,000", "($5,000)", "($8,000)", "$22,000"]
    assert q1_row[5] == "Not comparable"
    assert q1_row[6] == "Reconciled"


@pytest.mark.asyncio
async def test_real_ingestion_surfaces_conflicting_profit_captions_before_report_use(
    fresh_all_db, tmp_path, monkeypatch
):
    statement = """Statement of Financial Performance (NZD, whole dollars)
For the year ended 31 March 2025
2025
Revenue 1,000,000
Profit before tax 150,000
Net profit before tax 50,000
"""
    statement_pdf = tmp_path / "conflicting-pbt-accounts.pdf"
    _write_statement_pdf(statement_pdf, [statement])
    monkeypatch.setenv("ACCOUNTIQ_PILOT_MODE", "true")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(ingestion, "OPENAI_API_KEY", "")

    async with aiosqlite.connect(main_module.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        await db.execute("PRAGMA foreign_keys=ON")
        async with db.execute(
            "INSERT INTO users (email, hashed_pw) VALUES (?, ?)",
            ("pbt-caption-conflict@example.com", "unused"),
        ) as cur:
            user_id = cur.lastrowid
        async with db.execute(
            "INSERT INTO companies (name, exchange, user_id) VALUES (?, 'Private', ?)",
            ("PBT Caption Conflict Limited", user_id),
        ) as cur:
            company_id = cur.lastrowid
        async with db.execute(
            """
            INSERT INTO documents (company_id, user_id, filename, filepath, entity_type, extraction_status)
            VALUES (?, ?, ?, ?, 'sme', 'pending')
            """,
            (company_id, user_id, statement_pdf.name, str(statement_pdf)),
        ) as cur:
            document_id = cur.lastrowid
        await db.commit()

        result = await ingestion.ingest_document(
            db,
            document_id,
            company_id,
            str(statement_pdf),
            "sme",
            "Private",
            "2025-03-31",
        )
        async with db.execute(
            """SELECT row_key, period, value, source_text FROM financial_rows
               WHERE document_id=? AND row_key='pbt' ORDER BY value""",
            (document_id,),
        ) as cur:
            pbt_rows = [dict(row) for row in await cur.fetchall()]
        reconciliation = await main_module._reconcile_selected_financials(
            db,
            company_id=company_id,
            user_id=user_id,
            source_document_ids=[document_id],
        )

    assert result["rows_saved"] >= 3
    assert [row["value"] for row in pbt_rows] == [50_000.0, 150_000.0]
    assert {row["source_text"] for row in pbt_rows} >= {
        "Profit before tax; Net profit before tax",
        "Net profit before tax",
    }
    assert reconciliation["status"] == "needs_review"
    assert not any(row["row_key"] == "pbt" for row in reconciliation["rows"])
    assert reconciliation["unresolved_source_line_conflicts"][0]["row_key"] == "pbt"


@pytest.mark.skipif(
    not ingestion.HAS_TESSERACT or shutil.which("tesseract") is None,
    reason="Tesseract Python bindings and executable are required for the OCR integration test",
)
@pytest.mark.asyncio
async def test_scanned_cash_flow_pdf_runs_through_ocr_persistence_and_credit_model(
    fresh_all_db, tmp_path, monkeypatch
):
    statement_pdf = tmp_path / "scanned-cash-flow.pdf"
    _write_scanned_cash_flow_pdf(statement_pdf)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(ingestion, "OPENAI_API_KEY", "")

    async with aiosqlite.connect(main_module.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        await db.execute("PRAGMA foreign_keys=ON")
        async with db.execute(
            "INSERT INTO users (email, hashed_pw) VALUES (?, ?)",
            ("scanned-cash-flow@example.invalid", "unused"),
        ) as cur:
            user_id = cur.lastrowid
        async with db.execute(
            "INSERT INTO companies (name, exchange, user_id) VALUES (?, ?, ?)",
            ("Scanned Cash Flow Example Limited", "Private", user_id),
        ) as cur:
            company_id = cur.lastrowid
        async with db.execute(
            """
            INSERT INTO documents (company_id, user_id, filename, filepath, entity_type, extraction_status)
            VALUES (?, ?, ?, ?, 'sme', 'pending')
            """,
            (company_id, user_id, statement_pdf.name, str(statement_pdf)),
        ) as cur:
            document_id = cur.lastrowid
        await db.commit()

        result = await ingestion.ingest_document(
            db,
            document_id,
            company_id,
            str(statement_pdf),
            "sme",
            "Private",
            "2025-03-31",
        )
        async with db.execute(
            "SELECT extraction_status, extraction_model, has_ocr FROM documents WHERE id=?",
            (document_id,),
        ) as cur:
            document = await cur.fetchone()
        async with db.execute(
            "SELECT row_key, period, source_period, value FROM financial_rows WHERE document_id=?",
            (document_id,),
        ) as cur:
            persisted_rows = [dict(row) for row in await cur.fetchall()]
        reconciliation = await main_module._reconcile_selected_financials(
            db,
            company_id=company_id,
            user_id=user_id,
            source_document_ids=[document_id],
        )

    assert result["error"] is None
    assert document["extraction_status"] == "done"
    assert document["extraction_model"] == "rule_based"
    assert document["has_ocr"] == 1
    extracted = {row["row_key"]: row for row in persisted_rows}
    assert {key: extracted[key]["value"] for key in (
        "operating_cashflow", "investing_cashflow", "financing_cashflow", "net_change_in_cash"
    )} == {
        "operating_cashflow": 120_000.0,
        "investing_cashflow": -35_000.0,
        "financing_cashflow": -50_000.0,
        "net_change_in_cash": 35_000.0,
    }
    assert all(
        row["source_period"] == "For the year ended 31 March 2025"
        for row in persisted_rows
    )

    cash_review = reconciliation["cash_flow"]
    assert cash_review["ready"] is True
    assert cash_review["issues"] == []
    assert cash_review["periods"][0]["missing_categories"] == []
    assert cash_review["periods"][0]["checks"][0]["status"] == "reconciled"

    from financial_metrics import build_balance_sheet_cash_flow_model
    metrics = {
        item["key"]: item
        for item in build_balance_sheet_cash_flow_model(reconciliation["rows"])["metrics"]
    }
    assert metrics["operating_cash_flow"]["values"]["FY2025"] == 120_000
    assert metrics["operating_plus_investing_cash_flow"]["values"]["FY2025"] == 85_000
    assert metrics["operating_cash_flow_to_ebitda"]["statuses"]["FY2025"] == "not_available"

    from report_prompts import compute_bank_credit_figures
    grouped_rows = {}
    for row in reconciliation["rows"]:
        grouped = grouped_rows.setdefault(
            (row["statement"], row["row_key"]),
            {
                "statement": row["statement"],
                "canonical_key": row["row_key"],
                "values": {},
                "period_labels": {},
                "currencies": {},
            },
        )
        grouped["values"][row["period"]] = row["value"]
        grouped["period_labels"][row["period"]] = row["period_label"]
        grouped["currencies"][row["period"]] = row["currency"]
    credit_figures = compute_bank_credit_figures(
        list(grouped_rows.values()),
        {},
        cash_flow_review=cash_review,
    )
    annual_row = next(
        row for row in credit_figures["historical_cash_flow_table"]["rows"]
        if row[0] == "For the year ended 31 March 2025"
    )
    assert annual_row[1:5] == ["$120,000", "($35,000)", "($50,000)", "$35,000"]
    assert annual_row[6] == "Reconciled"


@pytest.mark.skipif(
    not ingestion.HAS_TESSERACT or shutil.which("tesseract") is None,
    reason="Tesseract Python bindings and executable are required for the OCR integration test",
)
@pytest.mark.asyncio
async def test_scanned_three_statement_pack_preserves_periods_scales_signs_and_checks(
    fresh_all_db, tmp_path, monkeypatch
):
    statement_pdf = tmp_path / "scanned-three-statement-pack.pdf"
    _write_scanned_three_statement_pdf(statement_pdf)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(ingestion, "OPENAI_API_KEY", "")

    async with aiosqlite.connect(main_module.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        await db.execute("PRAGMA foreign_keys=ON")
        async with db.execute(
            "INSERT INTO users (email, hashed_pw) VALUES (?, ?)",
            ("scanned-statements@example.invalid", "unused"),
        ) as cur:
            user_id = cur.lastrowid
        async with db.execute(
            "INSERT INTO companies (name, exchange, user_id) VALUES (?, ?, ?)",
            ("Fictional Scanned Statements Limited", "Private", user_id),
        ) as cur:
            company_id = cur.lastrowid
        async with db.execute(
            """
            INSERT INTO documents (company_id, user_id, filename, filepath, entity_type, extraction_status)
            VALUES (?, ?, ?, ?, 'sme', 'pending')
            """,
            (company_id, user_id, statement_pdf.name, str(statement_pdf)),
        ) as cur:
            document_id = cur.lastrowid
        await db.commit()

        result = await ingestion.ingest_document(
            db,
            document_id,
            company_id,
            str(statement_pdf),
            "sme",
            "Private",
            "2025-03-31",
        )
        async with db.execute(
            "SELECT extraction_status, extraction_model, has_ocr, source_currency, currency_source, source_unit, unit_source FROM documents WHERE id=?",
            (document_id,),
        ) as cur:
            document = await cur.fetchone()
        async with db.execute(
            "SELECT statement, row_key, period, source_period, value, currency, unit FROM financial_rows WHERE document_id=?",
            (document_id,),
        ) as cur:
            stored_rows = [dict(row) for row in await cur.fetchall()]
        reconciliation = await main_module._reconcile_selected_financials(
            db,
            company_id=company_id,
            user_id=user_id,
            source_document_ids=[document_id],
        )

    assert result["error"] is None
    assert document["extraction_status"] == "done"
    assert document["extraction_model"] == "rule_based"
    assert document["has_ocr"] == 1
    assert document["source_currency"] == "NZD"
    assert document["currency_source"] == "source_identified"
    assert document["source_unit"] == "thousands"
    assert document["unit_source"] == "source_identified"

    stored = {(row["statement"], row["period"], row["row_key"]): row for row in stored_rows}
    assert stored[("pnl", "2025", "revenue")]["value"] == 1_000
    assert stored[("pnl", "2025", "revenue")]["unit"] == "thousands"
    assert stored[("pnl", "2025", "cogs")]["value"] == -300
    assert stored[("pnl", "2025", "interest_expense")]["value"] == -20
    assert stored[("bs", "2025", "short_term_debt")]["value"] == -20
    assert stored[("bs", "2025", "total_liabilities")]["value"] == -235
    assert stored[("cf", "2025", "investing_cashflow")]["value"] == -60

    observed = {
        (row["statement"], row["period"], row["row_key"]): row
        for row in reconciliation["rows"]
    }
    for statement, period, key, expected in [
        ("pnl", "FY2025", "revenue", 1_000_000),
        ("pnl", "FY2025", "ebitda", 300_000),
        ("pnl", "FY2025", "pbt", 220_000),
        ("pnl", "FY2025", "net_profit", 158_000),
        ("bs", "FY2025", "total_assets", 610_000),
        ("bs", "FY2025", "total_liabilities", -235_000),
        ("bs", "FY2025", "shareholders_equity", 375_000),
        ("bs", "FY2025", "short_term_debt", -20_000),
        ("bs", "FY2025", "long_term_debt", -100_000),
        ("cf", "FY2025", "operating_cashflow", 230_000),
        ("cf", "FY2025", "investing_cashflow", -60_000),
        ("cf", "FY2025", "financing_cashflow", -155_000),
        ("cf", "FY2025", "net_change_in_cash", 15_000),
    ]:
        assert observed[(statement, period, key)]["value"] == expected

    assert observed[("pnl", "FY2025", "revenue")]["period_label"] == "For the year ended 31 March 2025"
    assert observed[("bs", "FY2025", "total_assets")]["period_label"] == "As at 31 March 2025"
    balance_sheet_checks = next(
        period for period in reconciliation["balance_sheet"]["periods"]
        if period["period"] == "FY2025"
    )["checks"]
    assert {check["name"]: check["status"] for check in balance_sheet_checks} == {
        "Assets = liabilities + equity": "balanced",
        "Current-asset components": "reconciled",
        "Current-liability components": "reconciled",
    }, balance_sheet_checks
    assert all(
        check["status"] == "reconciled"
        for check in next(
            period for period in reconciliation["cash_flow"]["periods"]
            if period["period"] == "FY2025"
        )["checks"]
    )

    from report_prompts import compute_bank_credit_figures

    grouped_rows = {}
    for row in reconciliation["rows"]:
        grouped = grouped_rows.setdefault(
            (row["statement"], row["row_key"]),
            {
                "statement": row["statement"],
                "canonical_key": row["row_key"],
                "values": {},
                "period_labels": {},
                "currencies": {},
            },
        )
        grouped["values"][row["period"]] = row["value"]
        grouped["period_labels"][row["period"]] = row["period_label"]
        grouped["currencies"][row["period"]] = row["currency"]

    credit_figures = compute_bank_credit_figures(
        list(grouped_rows.values()),
        {},
        cash_flow_review=reconciliation["cash_flow"],
        balance_sheet_review=reconciliation["balance_sheet"],
    )
    balance = credit_figures["balance_sheet_strength"]
    assert balance["short_term_debt"] == "$20,000"
    assert balance["long_term_debt"] == "$100,000"
    assert balance["interest_bearing_debt"] == "$120,000"
    debt_rows = {
        row[0]: row for row in credit_figures["balance_sheet_strength_table"]["rows"]
    }
    assert debt_rows["Short-term debt"][1:3] == ["$20,000", "As at 31 March 2025"]
    assert debt_rows["Long-term debt"][1:3] == ["$100,000", "As at 31 March 2025"]
    assert debt_rows["Gross interest-bearing debt"][1:3] == [
        "$120,000", "As at 31 March 2025",
    ]
