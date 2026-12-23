"""End-to-end OCR regression using a fabricated image-only statement PDF."""
from __future__ import annotations

import shutil
import sys
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from ingestion import HAS_TESSERACT, extract_pdf_text
from financial_reconciliation import reconcile_financial_rows
from financial_metrics import build_balance_sheet_cash_flow_model
from rule_extractor import rule_based_extract


FIXTURE = Path(__file__).parent / "fixtures" / "synthetic-nz-financial-statements-scan.pdf"
DEGRADED_FIXTURE = Path(__file__).parent / "fixtures" / "synthetic-nz-financial-statements-degraded-scan.pdf"


@pytest.mark.skipif(
    not HAS_TESSERACT or shutil.which("tesseract") is None,
    reason="Tesseract is optional; scanned-document OCR is unavailable in this environment",
)
def test_three_page_scanned_statements_match_source_rows_without_inventing_scale():
    _, pages, page_count, used_ocr = extract_pdf_text(str(FIXTURE))
    parsed = rule_based_extract(pages)

    actual = {
        (row["statement"], row["canonical_key"]): row["values"]
        for row in parsed["rows"]
    }
    expected = {
        ("pnl", "revenue"): {"2026": 1_440_000, "2025": 1_350_000},
        ("pnl", "cogs"): {"2026": -720_000, "2025": -675_000},
        ("pnl", "gross_profit"): {"2026": 720_000, "2025": 675_000},
        ("pnl", "operating_expenses"): {"2026": -510_000, "2025": -500_000},
        ("pnl", "ebitda"): {"2026": 210_000, "2025": 175_000},
        ("pnl", "depreciation"): {"2026": -40_000, "2025": -35_000},
        ("pnl", "interest_expense"): {"2026": -12_000, "2025": -14_000},
        ("pnl", "pbt"): {"2026": 158_000, "2025": 126_000},
        ("pnl", "tax"): {"2026": -44_240, "2025": -35_280},
        ("pnl", "net_profit"): {"2026": 113_760, "2025": 90_720},
        ("bs", "cash_and_bank"): {"2026": 80_000, "2025": 65_000},
        ("bs", "trade_debtors"): {"2026": 180_000, "2025": 165_000},
        ("bs", "inventory"): {"2026": 80_000, "2025": 75_000},
        ("bs", "total_current_assets"): {"2026": 340_000, "2025": 305_000},
        ("bs", "fixed_assets_net"): {"2026": 360_000, "2025": 345_000},
        ("bs", "total_assets"): {"2026": 700_000, "2025": 650_000},
        ("bs", "trade_creditors"): {"2026": 100_000, "2025": 90_000},
        ("bs", "short_term_debt"): {"2026": 20_000, "2025": 20_000},
        ("bs", "other_current_liab"): {"2026": 40_000, "2025": 40_000},
        ("bs", "total_current_liab"): {"2026": 160_000, "2025": 150_000},
        ("bs", "long_term_debt"): {"2026": 120_000, "2025": 140_000},
        ("bs", "total_liabilities"): {"2026": 280_000, "2025": 290_000},
        ("bs", "shareholders_equity"): {"2026": 420_000, "2025": 360_000},
        ("cf", "operating_cashflow"): {"2026": 155_000, "2025": 120_000},
        ("cf", "investing_cashflow"): {"2026": -50_000, "2025": -40_000},
        ("cf", "financing_cashflow"): {"2026": -90_000, "2025": -65_000},
        ("cf", "net_change_in_cash"): {"2026": 15_000, "2025": 15_000},
    }

    assert used_ocr is True
    assert page_count == 3
    assert actual == expected
    assert parsed["currency"] == "NZD"
    assert parsed["unit"] is None
    assert parsed["unit_conflict"] is False
    assert any(
        item["raw_label"] == "Cash generated from operations"
        and item["canonical_key"] is None
        for item in parsed["line_items"]
    )
    assert not any(
        "nz dollars" in str(item.get("raw_label", "")).lower()
        and "year ended" in str(item.get("raw_label", "")).lower()
        for item in parsed["line_items"]
    )

    model = build_balance_sheet_cash_flow_model(parsed["rows"])
    metrics = {item["key"]: item for item in model["metrics"]}
    expected_fy2026 = {
        "working_capital": 180_000,
        "cash_ratio": 0.5,
        "gross_debt": 140_000,
        "net_debt": 60_000,
        "gross_debt_to_ebitda": 2 / 3,
        "operating_cash_flow": 155_000,
        "operating_plus_investing_cash_flow": 105_000,
        "operating_cash_flow_to_ebitda": 155_000 / 210_000,
    }
    for key, expected_value in expected_fy2026.items():
        metric = metrics[key]
        assert metric["statuses"]["FY2026"] == "available"
        assert metric["values"]["FY2026"] == pytest.approx(expected_value, abs=0.00005)
    assert model["warnings"] == []


@pytest.mark.skipif(
    not HAS_TESSERACT or shutil.which("tesseract") is None,
    reason="Tesseract is optional; scanned-document OCR is unavailable in this environment",
)
def test_degraded_scan_gross_profit_misread_is_flagged_before_report_readiness():
    _, pages, page_count, used_ocr = extract_pdf_text(str(DEGRADED_FIXTURE))
    parsed = rule_based_extract(pages)
    keys = {"revenue", "cogs", "gross_profit"}
    rows = [
        {
            "document_id": 1,
            "filename": "synthetic-degraded-scan.pdf",
            "statement": source["statement"],
            "row_key": source["canonical_key"],
            "row_label": source["canonical_key"],
            "period": f"FY{period}",
            "period_label": f"Year ended 31 March {period}",
            "source_period": f"Year ended 31 March {period}",
            "value": value,
            "currency": "NZD",
            # Simulate the user-confirmed whole-unit choice made in the wizard.
            "unit": "whole",
            "confidence": 0.9,
        }
        for source in parsed["rows"]
        if source["canonical_key"] in keys
        for period, value in source["values"].items()
        if value is not None
    ]

    result = reconcile_financial_rows(rows)
    review = result["income_statement"]

    assert used_ocr is True
    assert page_count == 3
    assert parsed["currency"] == "NZD"
    assert next(row for row in rows if row["row_key"] == "revenue" and row["period"] == "FY2026")["value"] == 440
    assert review["ready"] is False
    assert any("FY2026" in issue and "do not reconcile" in issue for issue in review["issues"])
    assert next(period for period in review["periods"] if period["period"] == "FY2026")["checks"][0]["status"] == "review"


def _write_scanned_cash_flow_statement(path: Path) -> None:
    """Create a readable image-only cash-flow statement with an FX line."""
    image = Image.new("RGB", (2550, 1650), "white")
    draw = ImageDraw.Draw(image)
    title_font = ImageFont.load_default(size=44)
    body_font = ImageFont.load_default(size=38)

    draw.text((150, 100), "FICTIONAL BUSINESS - SYNTHETIC TEST", font=body_font, fill="black")
    draw.text((150, 190), "Cash Flow Statement", font=title_font, fill="black")
    draw.text((150, 280), "All values NZD", font=body_font, fill="black")
    draw.text((150, 390), "Year ended 31 March 2026", font=body_font, fill="black")
    draw.text((1720, 390), "2026", font=body_font, fill="black")
    draw.text((2220, 390), "2025", font=body_font, fill="black")

    rows = [
        ("Net cash from operating activities", "155,000", "120,000"),
        ("Net cash from investing activities", "(50,000)", "(40,000)"),
        ("Net cash from financing activities", "(94,000)", "(66,000)"),
        (
            "Effect of exchange rate changes on cash and cash equivalents",
            "4,000",
            "1,000",
        ),
        ("Net change in cash and cash equivalents", "15,000", "15,000"),
    ]
    for index, (label, current, prior) in enumerate(rows):
        y = 500 + index * 160
        draw.text((150, y), label, font=body_font, fill="black")
        draw.text((1720, y), current, font=body_font, fill="black")
        draw.text((2220, y), prior, font=body_font, fill="black")

    image_buffer = BytesIO()
    image.save(image_buffer, format="PNG")
    image_buffer.seek(0)
    document = canvas.Canvas(str(path), pagesize=(612, 396))
    document.drawImage(ImageReader(image_buffer), 0, 0, width=612, height=396)
    document.save()


@pytest.mark.skipif(
    not HAS_TESSERACT or shutil.which("tesseract") is None,
    reason="Tesseract is optional; scanned-document OCR is unavailable in this environment",
)
def test_scanned_cash_flow_pdf_extracts_fx_effect_and_reconciles(tmp_path):
    statement_pdf = tmp_path / "synthetic-scanned-cash-flow.pdf"
    _write_scanned_cash_flow_statement(statement_pdf)

    _text, pages, page_count, used_ocr = extract_pdf_text(str(statement_pdf))
    parsed = rule_based_extract(pages)
    actual = {
        row["canonical_key"]: row["values"]
        for row in parsed["rows"]
        if row["statement"] == "cf"
    }

    assert used_ocr is True
    assert page_count == 1
    assert actual == {
        "operating_cashflow": {"2026": 155_000, "2025": 120_000},
        "investing_cashflow": {"2026": -50_000, "2025": -40_000},
        "financing_cashflow": {"2026": -94_000, "2025": -66_000},
        "effect_of_exchange_rate_changes": {"2026": 4_000, "2025": 1_000},
        "net_change_in_cash": {"2026": 15_000, "2025": 15_000},
    }

    review_rows = [
        {
            "document_id": 1,
            "filename": statement_pdf.name,
            "statement": row["statement"],
            "row_key": row["canonical_key"],
            "row_label": row["raw_label"],
            "period": f"FY{period}",
            "period_label": f"Year ended 31 March {period}",
            "source_period": f"Year ended 31 March {period}",
            "value": value,
            "currency": "NZD",
            "unit": "whole",
            "confidence": 0.9,
            "source_page": 1,
        }
        for row in parsed["rows"]
        if row["statement"] == "cf"
        for period, value in row["values"].items()
        if value is not None
    ]
    review = reconcile_financial_rows(review_rows)["cash_flow"]
    assert all(
        period["checks"]
        and period["checks"][0]["name"].endswith("exchange-rate effect = net cash movement")
        and period["checks"][0]["status"] == "reconciled"
        for period in review["periods"]
    )
