"""
PDF / Excel ingestion pipeline:
  1. Extract text (pdfplumber + pytesseract for image pages, pandas for Excel)
  2. Send to OpenAI via structured output with GAAP/IFRS system prompt + pattern hints
  3. Parse structured response → financial_rows + narrative
  4. Record new label patterns for future learning
"""
import os
import json
import asyncio
import math
import re
from typing import Optional

import pdfplumber

try:
    import pytesseract
    HAS_TESSERACT = True
except ImportError:
    HAS_TESSERACT = False

try:
    from docx import Document as DocxDocument
    HAS_PYTHON_DOCX = True
except ImportError:
    HAS_PYTHON_DOCX = False

import aiosqlite
from db import record_patterns, get_pattern_library, normalise_label
from excel_formula_review import scan_excel_formula_cache
from financial_reconciliation import (
    financial_period_end_date,
    is_explicit_interim_period,
    normalise_financial_period,
)
from ocr_layout import financial_ocr_text

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5.4-mini")
MAX_TEXT_CHARS = 60_000
OCR_DPI = 300


def openai_extraction_enabled() -> bool:
    """Whether financial statement text may be sent to OpenAI for extraction.

    Private pilot runs stay local even when an API key is available. Sending
    source text to OpenAI requires a separate, explicit operator opt-in.
    """
    truthy = {"true", "1", "yes", "on"}
    # E2E statements are fixtures. Never send their contents to a provider,
    # even when a placeholder or developer API key is present in the runner.
    if os.getenv("ACCOUNTIQ_E2E_MODE", "false").strip().lower() in truthy:
        return False
    pilot_mode = os.getenv("ACCOUNTIQ_PILOT_MODE", "false").strip().lower() in truthy
    pilot_opt_in = os.getenv(
        "ACCOUNTIQ_PILOT_OPENAI_EXTRACTION_ENABLED", "false"
    ).strip().lower() in truthy
    if pilot_mode and not pilot_opt_in:
        return False

    api_key = os.environ.get("OPENAI_API_KEY") or OPENAI_API_KEY
    return bool(api_key and not api_key.startswith("sk-YOUR"))

# Canonical row definitions (P&L + BS)
PNL_ROWS = [
    ("revenue",              "Revenue / Sales"),
    ("cogs",                 "Cost of goods sold (COGS)"),
    ("gross_profit",         "Gross profit"),
    ("other_income",         "Other income (reported total)"),
    ("wages_salaries",       "Wages, salaries and staff costs"),
    ("owner_remuneration",   "Owner / shareholder remuneration"),
    ("rent_occupancy",       "Rent and occupancy costs"),
    ("advertising_marketing", "Advertising and marketing"),
    ("insurance",            "Insurance"),
    ("motor_vehicle_expenses", "Motor vehicle expenses"),
    ("repairs_maintenance",  "Repairs and maintenance"),
    ("admin_professional_fees", "Administration and professional fees"),
    ("other_operating_expenses", "Other operating expenses"),
    ("operating_expenses",   "Total operating expenses"),
    ("ebitda",               "EBITDA"),
    ("profit_before_depreciation", "Reported profit before depreciation (not EBITDA)"),
    ("depreciation",         "Depreciation & amortisation"),
    ("ebit",                 "EBIT / Operating profit"),
    ("interest_expense",     "Interest / finance costs"),
    ("interest_income",      "Interest income"),
    ("finance_income",       "Finance income"),
    ("other_finance_gain_loss", "Other finance gain / loss"),
    ("pbt",                  "Profit before tax"),
    ("tax",                  "Income tax expense"),
    ("total_taxation_adjustments", "Total taxation and adjustments"),
    ("net_profit",           "Net profit / NPAT"),
]

BS_ROWS = [
    ("cash_and_bank",           "Cash & bank"),
    ("trade_debtors",           "Trade debtors / receivables"),
    ("trade_and_other_receivables", "Trade and other receivables (combined)"),
    ("inventory",               "Inventory / stock"),
    ("other_current_assets",    "Other current assets"),
    ("total_current_assets",    "Total current assets"),
    ("fixed_assets_net",        "Fixed assets (net PP&E)"),
    ("right_of_use_assets",     "Right-of-use assets"),
    ("intangible_assets",       "Intangible assets and goodwill"),
    ("biological_assets",       "Biological assets"),
    ("other_noncurrent_assets", "Other non-current assets"),
    ("total_noncurrent_assets", "Total non-current assets"),
    ("total_assets",            "Total assets"),
    ("trade_creditors",         "Trade creditors / payables"),
    ("trade_and_other_payables", "Trade and other payables (combined)"),
    ("short_term_debt",         "Current debt / borrowings"),
    ("other_current_liab",      "Other current liabilities"),
    ("total_current_liab",      "Total current liabilities"),
    ("long_term_debt",          "Non-current debt / borrowings"),
    ("total_debt",              "Reported total debt"),
    ("debt_maturity_unspecified", "Debt component (maturity not stated)"),
    ("other_noncurrent_liab",   "Other non-current liabilities"),
    ("total_noncurrent_liab",   "Total non-current liabilities"),
    ("total_liabilities",       "Total liabilities"),
    ("shareholders_equity",     "Shareholders equity / net assets"),
]

CF_ROWS = [
    ("operating_cashflow",  "Cash flows from operating activities"),
    ("investing_cashflow",  "Cash flows from investing activities"),
    ("financing_cashflow",  "Cash flows from financing activities"),
    ("effect_of_exchange_rate_changes", "Effect of exchange rate changes on cash"),
    ("net_change_in_cash",  "Net change in cash and cash equivalents"),
]

CF_RECON_ROWS = [
    ("depreciation_addback", "Supplemental depreciation and amortisation from cash-flow reconciliation"),
]

EQ_ROWS = [
    ("opening_equity",          "Opening equity / balance at beginning"),
    ("net_profit",              "Net profit for the period"),
    ("dividends_paid",          "Dividends / distributions paid"),
    ("other_equity_movements",  "Other equity movements"),
    ("closing_equity",          "Closing equity / balance at end"),
]

ALL_ROWS = (
    [("pnl", k, lbl) for k, lbl in PNL_ROWS]
    + [("bs",  k, lbl) for k, lbl in BS_ROWS]
    + [("cf",  k, lbl) for k, lbl in CF_ROWS]
    + [("cf",  k, lbl) for k, lbl in CF_RECON_ROWS]
    + [("eq",  k, lbl) for k, lbl in EQ_ROWS]
)

# ---------------------------------------------------------------------------
# System prompt — GAAP / IFRS methodology
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """You are a financial data extraction specialist with deep expertise in both GAAP (US Generally Accepted Accounting Principles) and IFRS (International Financial Reporting Standards).

## Detecting the Reporting Standard
Look for these signals:

GAAP indicators:
- SEC filings (10-K, 10-Q, 8-K), US-based registrant
- "Common stock", "Additional paid-in capital", "Selling, general and administrative (SG&A)"
- Auditor references to "US GAAP"

IFRS indicators:
- References to IAS/IFRS standard numbers (e.g. IFRS 15, IAS 36)
- "Share capital", "Share premium", "Turnover", "Profit for the year"
- Non-US exchange listings (NZX, ASX, LSE, SGX, etc.)
- Auditor opinion referencing "true and fair view"

## GAAP vs IFRS Terminology (normalise to canonical keys regardless of label used)
| Canonical key       | GAAP labels                        | IFRS labels                              |
|---------------------|------------------------------------|------------------------------------------|
| revenue             | Net revenues, Net sales            | Revenue, Turnover, Net revenue           |
| cogs                | Cost of goods sold                 | Cost of sales, Cost of revenue           |
| gross_profit        | Gross profit                       | Gross profit                             |
| other_income        | Total other income                 | Other income                              |
| ebit                | Operating income, Income from ops  | Operating profit, Profit from operations |
| net_profit          | Net income, Net earnings           | Profit for the year, Net profit, NPAT    |
| shareholders_equity | Total stockholders' equity         | Total equity, Net assets                 |

## Canonical P&L Keys (statement: "pnl")
revenue, cogs, gross_profit, other_income, wages_salaries, owner_remuneration,
rent_occupancy, advertising_marketing, insurance, motor_vehicle_expenses,
repairs_maintenance, admin_professional_fees, other_operating_expenses,
operating_expenses, ebitda, profit_before_depreciation, depreciation, ebit,
interest_expense, interest_income, finance_income, other_finance_gain_loss,
pbt, tax, net_profit

## Canonical Balance Sheet Keys (statement: "bs")
cash_and_bank, trade_debtors, trade_and_other_receivables, inventory, other_current_assets, total_current_assets,
fixed_assets_net, right_of_use_assets, other_noncurrent_assets, total_noncurrent_assets, total_assets, trade_creditors, trade_and_other_payables, short_term_debt,
other_current_liab, total_current_liab, long_term_debt, total_debt,
debt_maturity_unspecified, other_noncurrent_liab,
total_liabilities, shareholders_equity

## Canonical Cash Flow Keys (statement: "cf")
operating_cashflow, investing_cashflow, financing_cashflow,
effect_of_exchange_rate_changes, net_change_in_cash

Map effect_of_exchange_rate_changes only to the separately reported effect of
exchange-rate changes on cash and cash equivalents. Do not map unrealised FX
gains/losses on receivables, payables or other balances to this cash-flow line.

## Canonical Equity Changes Keys (statement: "eq")
opening_equity, net_profit, dividends_paid, other_equity_movements, closing_equity

## Extraction Rules
1. Preserve the exact original label in raw_label — this is used for pattern learning
2. Values as plain numbers — no commas, no currency symbols
3. Negative values use negative numbers; dashes or blanks = null
4. If a statement explicitly states a scale, use that unit and keep values in that unit.
   If the statement does not establish its scale, return null; do not assume whole units.
5. NEVER fabricate values — use null if not found
6. Assign confidence 0–1 based on how clearly the value maps to the canonical key
6a. REPORTING CURRENCY: identify a currency only when the source explicitly declares
    its presentation/reporting currency or a financial-statement heading clearly names
    it (for example NZD, NZ$, AUD, A$ or USD). Return null when the currency is not
    stated or is ambiguous. Never infer it from a '$' alone, the business location,
    exchange-rate notes, or currencies mentioned only in narrative/segment notes.
7. SIGN CONVENTION: Cost/expense keys (cogs, wages_salaries, rent_occupancy,
   advertising_marketing, insurance, motor_vehicle_expenses, repairs_maintenance,
   admin_professional_fees, owner_remuneration, other_operating_expenses,
   operating_expenses, depreciation, interest_expense) must be returned as
   NEGATIVE numbers. For tax and total_taxation_adjustments, preserve the source
   sign and exact label: a positive amount can be an expense or a benefit, and a
   generic tax label does not establish its direction.
   Revenue, other_income and asset/equity keys must be POSITIVE. Preserve the
   source sign for profit_before_depreciation; it is a reported subtotal, not
   automatically EBITDA or adjusted for finance costs.
   A post-processing normalisation layer enforces the stated expense-key signs.
7a. OWNER DRAWS AND DIRECTOR FEES: Owner drawings, dividends and distributions
    are equity movements, not P&L expenses. If one appears on a P&L page, leave
    it unmapped for review; never classify it as operating_expenses. Director
    fees or remuneration are expense detail, not a total. Do not classify them
    as owner_remuneration unless the source explicitly identifies the recipient
    as an owner or shareholder; preserve them as other operating expense detail.
8. BALANCE-SHEET CLASSIFICATION: Map only actual plant, equipment, vehicles or other
   identified tangible operating assets to fixed_assets_net. Map right-of-use assets
   to right_of_use_assets separately; do not combine them with owned fixed assets or
   assume they are available security. Do not map a total
   non-current-assets line to fixed assets; use other_noncurrent_assets unless the
   source breaks out the fixed-asset amount. Map only stated loans, borrowings,
   mortgages, hire purchase, leases or shareholder loans to debt. Use short_term_debt
   or long_term_debt only when the line itself or its current/non-current section
   states the maturity. Use total_debt only when the source explicitly reports a
   total. Otherwise use debt_maturity_unspecified for debt components with no
   stated maturity. Do not map a
   total non-current-liabilities line to long_term_debt; use other_noncurrent_liab
   unless the source identifies the debt component.
8a. Combined working-capital captions: map "trade and other receivables" and
    "trade receivables and other debtors" to trade_and_other_receivables, not
    trade_debtors. Map "trade and other payables" to trade_and_other_payables,
    not trade_creditors. Preserve these combined captions as separate lines;
    do not split or infer their trade-only composition.
8b. ASSET LIQUIDITY: Generic "other assets", prepayments, other receivables,
    accrued income, contract assets and investments do not establish current
    versus non-current classification by themselves. Follow the explicit
    current or non-current asset section when present. If no section identifies
    liquidity, leave the line unmapped for review rather than treating it as
    current. Explicit captions such as "current investments" remain current.
8c. LIABILITY MATURITY: Generic provisions, accrued liabilities/expenses,
    employee entitlements, deferred revenue, contract liabilities and "other
    liabilities" require the current/non-current liability section to establish
    their maturity. If no section identifies maturity, leave them unmapped for
    review instead of assuming they fall due within 12 months. Explicit current
    or non-current liability captions retain their stated classification.
8d. CASH-FLOW SUBTOTALS: "Cash generated from operations" and "cash generated
    from operating activities" are intermediate subtotals, commonly before
    interest or tax paid. Do not map them to operating_cashflow. Leave these
    lines unmapped for review, even when the statement has no final operating
    cash-flow total. Map an explicitly reported final net cash from operating
    activities line to operating_cashflow; never substitute the intermediate
    subtotal for a missing final total.
9. REPORTING PERIOD: For each value, copy the source's exact period duration or
   balance-sheet date into period_labels using the same period key as values.
   Examples: "Year ended 31 March 2025", "Quarter ended 31 March 2025", or
   "As at 31 March 2025". Do not infer that a quarter or year-to-date value is
   annual. If the source gives only a year, use that year. If a comparative date
   is not printed, leave its label as the year rather than inventing a date.
10. BORROWINGS MATURITY NOTES: A clearly numbered borrowings note may give a
    Current and Non-current split for a generic balance-sheet Borrowings line.
    Use those exact maturity rows only when both amounts add to the note's
    explicit Total borrowings and that total ties to one debt component in the
    same reporting period. Do not treat fair-value or contractual-repricing
    tables as maturity splits, and do not count a note total and its components
    twice. If the note is incomplete, does not tie, or matches multiple source
    lines, keep the balance-sheet component as debt_maturity_unspecified.

## Narrative
Write a 3–4 paragraph executive summary covering: revenue performance,
profitability (margins), balance sheet position, key highlights and risks.
Use plain business language. Be concise and specific."""


# ---------------------------------------------------------------------------
# Structured-output schema — financial extraction
# ---------------------------------------------------------------------------

_ROW_SCHEMA = {
    "type": "object",
    "required": ["statement", "canonical_key", "raw_label", "values", "confidence"],
    "properties": {
        "statement":     {"type": "string", "enum": ["pnl", "bs", "cf", "eq"]},
        "canonical_key": {"type": "string", "description": "One of the canonical keys listed in the system prompt"},
        "raw_label":     {"type": "string", "description": "Exact label as it appears in the document"},
        "values":        {"type": "object",  "description": "Period → value map, e.g. {\"2025\": 1234567, \"2024\": null}"},
        "period_labels": {"type": "object", "description": "Optional period key → exact source duration/date label map. Copy wording from the source; do not infer dates."},
        "confidence":    {"type": "number",  "description": "0–1 confidence score for this mapping"},
    },
}

EXTRACT_RESPONSE_SCHEMA = {
    "type": "object",
    "required": ["periods", "currency", "unit", "reporting_standard", "rows", "narrative"],
    "properties": {
        "periods":            {"type": "array", "items": {"type": "string"}, "description": "Fiscal years found, most recent first"},
        "currency":           {"type": ["string", "null"], "description": "ISO 4217 code only when explicitly identified by the source; otherwise null"},
        "unit":               {"type": ["string", "null"], "enum": ["whole", "thousands", "millions", None]},
        "reporting_standard": {"type": "string", "enum": ["GAAP", "IFRS", "UNKNOWN"]},
        "rows":               {"type": "array", "items": _ROW_SCHEMA},
        "extraction_notes":   {"type": "string"},
        "narrative":          {"type": "string", "description": "3–4 paragraph executive summary"},
    },
}


# ---------------------------------------------------------------------------
# Text extraction — PDF
# ---------------------------------------------------------------------------

def _page_has_text(page) -> bool:
    text = page.extract_text() or ""
    if len(text.strip()) <= 100:
        return False

    # Some accounting PDFs expose glyph IDs rather than readable text. Treat
    # repeated CID markers as an extraction failure so the page goes through OCR.
    if text.count("(cid:") >= 3:
        return False

    return True


def _statement_page_has_conflicting_year_headers(text: str) -> bool:
    """Flag statement pages whose native PDF layer mixes different report years.

    Some annual-report PDFs contain an obsolete, invisible text layer over the
    current balance sheet. OCR can recover the printed statement where native
    extraction exposes several incompatible year columns in the page header.
    """
    header = "\n".join((text or "").splitlines()[:15])
    if not re.search(
        r"statement of (?:comprehensive income|financial position|cash flows?|profit)|"
        r"balance sheet|profit and loss|income statement",
        header,
        re.I,
    ):
        return False
    years = set(re.findall(r"(?<!\d)(?:19|20)\d{2}(?!\d)", header))
    return len(years) > 2


def _ocr_page(page) -> str:
    if not HAS_TESSERACT:
        return ""
    img = page.to_image(resolution=OCR_DPI).original
    data = pytesseract.image_to_data(img, config="--psm 6", output_type=pytesseract.Output.DICT)
    return financial_ocr_text(data)


def _financial_statement_title_types(text: str) -> set[str]:
    """Identify statement titles in one cropped PDF column."""
    lines = str(text or "").splitlines()[:10]
    from rule_extractor import (
        BS_SYNS,
        CF_SYNS,
        CF_RECON_SYNS,
        PNL_SYNS,
        _heading_matches_lines,
        _statement_headings,
    )

    matches: set[str] = set()
    if _heading_matches_lines(lines, _statement_headings(PNL_SYNS)):
        matches.add("pnl")
    if _heading_matches_lines(lines, _statement_headings(BS_SYNS)):
        matches.add("bs")
    if _heading_matches_lines(lines, _statement_headings(CF_SYNS)):
        matches.add("cf")
    if _heading_matches_lines(lines, _statement_headings(CF_RECON_SYNS)):
        matches.add("cf_reconciliation")
    if any(
        re.match(r"^\s*(?:note\s*)?\d+(?:\.\d+)*\.?\s+borrowings?\b", line, re.I)
        for line in lines
    ):
        matches.add("borrowings_note")
    return matches


def extract_pdf_text(filepath: str) -> tuple[str, list[str], int, bool]:
    """Returns (extraction_text, all_page_texts, page_count, used_ocr)."""
    all_pages: list[str] = []
    used_ocr = False

    with pdfplumber.open(filepath) as pdf:
        page_count = len(pdf.pages)
        for page in pdf.pages:
            if _page_has_text(page):
                # Diagonal watermarks otherwise interleave letters into account
                # labels (e.g. DepreciationEDxpenses). Keep horizontal content.
                horizontal_page = page.filter(
                    lambda obj: obj.get("object_type") != "char"
                    or abs(obj.get("matrix", (1, 0, 0, 1, 0, 0))[1]) < 0.01
                )
                t = horizontal_page.extract_text(x_tolerance=2, y_tolerance=3) or ""
                if _statement_page_has_conflicting_year_headers(t):
                    ocr_text = _ocr_page(page)
                    if ocr_text.strip():
                        t = ocr_text
                        used_ocr = True
                # Some audited reports print separate statements in parallel
                # columns. Flattening those columns interleaves their labels
                # and values, so retain each column independently for the
                # deterministic reader while preserving the original page.
                midpoint = page.width / 2
                left_text = horizontal_page.crop(
                    (0, 0, midpoint, page.height)
                ).extract_text(x_tolerance=2, y_tolerance=3) or ""
                right_text = horizontal_page.crop(
                    (midpoint, 0, page.width, page.height)
                ).extract_text(x_tolerance=2, y_tolerance=3) or ""
                left_titles = _financial_statement_title_types(left_text)
                right_titles = _financial_statement_title_types(right_text)
                if (
                    (left_titles and right_titles)
                    or (page.width >= 800 and (left_titles or right_titles))
                ):
                    from rule_extractor import _STATEMENT_COLUMN_BREAK
                    t = _STATEMENT_COLUMN_BREAK.join((left_text, right_text))
            else:
                t = _ocr_page(page)
                if t.strip():
                    used_ocr = True
            all_pages.append(t)

    # Score pages — include all with score > 0, in document order (D-05/D-06/D-07)
    try:
        from rule_extractor import _score_page, PNL_SYNS, BS_SYNS, CF_SYNS, EQ_SYNS
        scored = [
            (
                _score_page(pt, PNL_SYNS) + _score_page(pt, BS_SYNS)
                + _score_page(pt, CF_SYNS) + _score_page(pt, EQ_SYNS),
                i, pt
            )
            for i, pt in enumerate(all_pages)
        ]
        # D-05: filter score > 0 (exclude cover pages, directors reports), sort by page index
        selected = [(s, i, pt) for s, i, pt in scored if s > 0]
        selected.sort(key=lambda x: x[1])
        # D-06: if total chars exceed 60K cap, drop lowest-scored pages first
        total_chars = sum(len(f"--- PAGE {i+1} ---\n{pt}") for _, i, pt in selected)
        while total_chars > MAX_TEXT_CHARS and len(selected) > 1:
            min_idx = min(range(len(selected)), key=lambda k: selected[k][0])
            removed = selected.pop(min_idx)
            total_chars -= len(f"--- PAGE {removed[1]+1} ---\n{removed[2]}")
        extraction_parts = [(i, f"--- PAGE {i+1} ---\n{pt}") for _, i, pt in selected]
        extraction_parts.sort(key=lambda x: x[0])
        extraction_text = "\n".join(c for _, c in extraction_parts)
    except ImportError:
        extraction_text = ""

    if not extraction_text:
        extraction_text = "\n".join(f"--- PAGE {i+1} ---\n{p}" for i, p in enumerate(all_pages))
        extraction_text = extraction_text[:MAX_TEXT_CHARS]

    return extraction_text, all_pages, page_count, used_ocr


# ---------------------------------------------------------------------------
# Text extraction — Excel
# ---------------------------------------------------------------------------

def extract_excel_text(filepath: str) -> tuple[str, list[str], int, bool]:
    """Returns (extraction_text, sheet_texts, sheet_count, used_ocr=False)."""
    try:
        import pandas as pd
    except ImportError:
        raise ImportError("pandas is required for Excel ingestion: pip install pandas openpyxl")

    xl = pd.ExcelFile(filepath)
    sheets: list[str] = []
    for sheet_name in xl.sheet_names:
        df = xl.parse(sheet_name, header=None)
        if df.empty:
            continue
        # Preserve the positions of blank comparative cells. The statement
        # parser understands an em dash as missing, while a bare NaN can be
        # skipped and leave the remaining values without a reliable column.
        display = df.astype(object).copy()
        period_columns: list[int] = []
        for row_index, row in df.iterrows():
            years = [column for column, value in row.items()
                     if column > 0 and pd.notna(value)
                     and re.fullmatch(r"(?:FY\s*)?20\d{2}(?:\.0)?", str(value).strip(), re.I)]
            heading = str(row.iloc[0]).strip() if pd.notna(row.iloc[0]) else ""
            if years and (not heading or re.search(r"\b(?:year|years|period|as\s+at|fy|financial)\b", heading, re.I)):
                period_columns = years
                continue
            if not period_columns or not any(pd.notna(row[column]) for column in period_columns):
                continue
            # Only mark blanks within the identified year columns. Other
            # worksheet columns can contain notes or unrelated material.
            for column in period_columns:
                if pd.isna(row[column]):
                    display.at[row_index, column] = "—"
        sheets.append(f"--- SHEET: {sheet_name} ---\n{display.to_string(index=False, na_rep='')}")

    combined = "\n\n".join(sheets)
    return combined[:MAX_TEXT_CHARS], sheets, len(xl.sheet_names), False


# ---------------------------------------------------------------------------
# Text extraction — Word (.docx)
# ---------------------------------------------------------------------------

def extract_docx_text(filepath: str) -> tuple[str, list[str], int, bool]:
    """Returns (extraction_text, [combined], 1, used_ocr=False).
    Table-first extraction: tab-separated cells per row, prefixed with TABLE markers.
    Non-table paragraphs appended after all tables. Merged cells deduplicated by _tc identity.
    """
    if not HAS_PYTHON_DOCX:
        raise ImportError("python-docx is required for Word ingestion: pip install python-docx")

    try:
        doc = DocxDocument(filepath)
        parts: list[str] = []

        for i, table in enumerate(doc.tables):
            parts.append(f"--- TABLE {i+1} ---")
            for row in table.rows:
                # Deduplicate horizontally merged cells by underlying XML element identity.
                # row.cells always returns grid_cols objects — merged cells repeat the same
                # object for each spanned column. Without dedup: "2025\t2025" instead of "2025".
                seen: dict[int, bool] = {}
                cells_text: list[str] = []
                for cell in row.cells:
                    cell_id = id(cell._tc)
                    if cell_id not in seen:
                        seen[cell_id] = True
                        cells_text.append(cell.text.strip())
                parts.append("\t".join(cells_text))

        # Append non-table paragraphs after all tables (D-12)
        for para in doc.paragraphs:
            t = para.text.strip()
            if t:
                parts.append(t)

        combined = "\n".join(parts)
        return combined[:MAX_TEXT_CHARS], [combined], 1, False
    except Exception as e:
        raise RuntimeError(f"Failed to parse Word document: {e}") from e


# ---------------------------------------------------------------------------
# Pattern hints builder
# ---------------------------------------------------------------------------

def _build_pattern_hints(pattern_lib: dict) -> str:
    hints = []
    for stmt in ("pnl", "bs"):
        for key, labels in (pattern_lib.get(stmt) or {}).items():
            top = labels[:6]
            hints.append(f"  {key} ({stmt}): {', '.join(top)}")
    return "\n".join(hints) if hints else "  (none yet — this is the first ingestion)"


# ---------------------------------------------------------------------------
# OpenAI extraction — structured output
# ---------------------------------------------------------------------------

async def call_openai(
    pdf_text: str,
    pattern_lib: dict,
    entity_type: str,
    fiscal_year_end: str,
    model: str = None,
) -> dict:
    """Call OpenAI Responses API and return the validated JSON-shaped output."""
    key = os.environ.get("OPENAI_API_KEY") or OPENAI_API_KEY
    model = model or os.environ.get("OPENAI_MODEL") or OPENAI_MODEL
    if not key:
        raise RuntimeError("OPENAI_API_KEY not set — cannot extract financial statements")
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise RuntimeError(
            "The OpenAI SDK is not installed. Install backend requirements before using live AI extraction."
        ) from exc
    client = OpenAI(api_key=key)

    pattern_hints = _build_pattern_hints(pattern_lib)
    entity_desc = "listed company annual report" if entity_type == "listed" else "SME / private compilation report"

    user_message = f"""Extract all financial data from this {entity_desc}.

Fiscal year end: {fiscal_year_end or 'unknown'}

Learned label patterns (use as hints for mapping raw labels to canonical keys):
{pattern_hints}

Financial statement text:
{pdf_text}"""

    loop = asyncio.get_running_loop()
    response = await loop.run_in_executor(None, lambda: client.responses.create(
        model=model,
        instructions=SYSTEM_PROMPT,
        input=user_message,
        max_output_tokens=4096,
        text={
            "format": {
                "type": "json_schema",
                "name": "financial_extraction",
                "schema": EXTRACT_RESPONSE_SCHEMA,
                "strict": False,
            }
        },
    ))

    raw_text = str(getattr(response, "output_text", "") or "").strip()
    if not raw_text:
        raise RuntimeError("OpenAI did not return a financial extraction")
    try:
        parsed = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise RuntimeError("OpenAI returned invalid financial extraction JSON") from exc
    if not isinstance(parsed, dict):
        raise RuntimeError("OpenAI financial extraction must be a JSON object")
    return parsed


# ---------------------------------------------------------------------------
# Sign normalisation
# ---------------------------------------------------------------------------

_COST_KEYS = frozenset({
    "cogs", "operating_expenses", "depreciation", "interest_expense",
})


def _normalize_signs(rows: list[dict]) -> list[dict]:
    """Return new row dicts with sign-corrected values for known cost keys.

    Tax lines keep the source sign because a positive amount may be a tax
    expense or a tax benefit; consumers resolve direction from the source label.
    Only flips strictly positive values for the other known cost keys; zero and
    None remain unchanged.
    Pure function — does not modify rows in place.
    """
    result = []
    for row in rows:
        key = row.get("canonical_key", "")
        if key in _COST_KEYS:
            new_values = {}
            for period, val in row.get("values", {}).items():
                if val is not None and val > 0:
                    new_values[period] = -val
                else:
                    new_values[period] = val
            result.append({**row, "values": new_values})
        else:
            result.append(row)
    return result


def _sanitize_extracted_financial_values(parsed: dict) -> list[str]:
    """Withhold malformed amounts before they reach SQLite or report prompts.

    A provider response can be valid JSON under Python's permissive parser yet
    still contain NaN or Infinity. Keep the source row and period visible, but
    replace an unusable amount with ``None`` and record an owner-facing warning.
    """
    rows = parsed.get("rows")
    if not isinstance(rows, list):
        return []

    clean_rows: list[dict] = []
    warnings: list[str] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        values = row.get("values")
        if not isinstance(values, dict):
            clean_rows.append(row)
            continue

        clean_values: dict[str, object] = {}
        invalid_periods: list[str] = []
        for period, raw_value in values.items():
            if raw_value in (None, ""):
                clean_values[period] = None
                continue
            if isinstance(raw_value, bool):
                clean_values[period] = None
                invalid_periods.append(str(period))
                continue
            try:
                number = float(raw_value)
            except (TypeError, ValueError, OverflowError):
                clean_values[period] = None
                invalid_periods.append(str(period))
                continue
            if not math.isfinite(number):
                clean_values[period] = None
                invalid_periods.append(str(period))
            else:
                # Preserve integer amounts exactly; calculations coerce them
                # only after the database has safely stored the source value.
                clean_values[period] = raw_value if isinstance(raw_value, int) else number

        clean_rows.append({**row, "values": clean_values})
        if invalid_periods:
            label = str(
                row.get("raw_label") or row.get("row_label") or row.get("canonical_key") or "Financial line"
            ).strip()
            for period in invalid_periods:
                warnings.append(
                    f"{label} ({period}): AccountIQ withheld an unusable extracted amount. "
                    "Check this line against the original statement and upload a clear copy before relying on the analysis."
                )

    parsed["rows"] = clean_rows
    if warnings:
        existing = parsed.get("financial_value_warnings")
        existing_warnings = existing if isinstance(existing, list) else []
        parsed["financial_value_warnings"] = list(dict.fromkeys([
            *(str(item) for item in existing_warnings if str(item).strip()),
            *warnings,
        ]))
    return warnings


# ---------------------------------------------------------------------------
# Database persistence
# ---------------------------------------------------------------------------

def _source_label_key(value: object) -> str:
    return re.sub(r"[^a-z0-9]", "", str(value or "").casefold())


def _source_periods_match(
    period: object,
    source_period: object,
    item_period: object,
    item_source_period: object,
) -> bool:
    left_label = " ".join(str(source_period or period or "").split())
    right_label = " ".join(str(item_source_period or item_period or "").split())
    left_interim = is_explicit_interim_period({"period_label": left_label})
    right_interim = is_explicit_interim_period({"period_label": right_label})
    if left_interim != right_interim:
        return False
    if left_interim and right_interim and left_label.casefold() != right_label.casefold():
        left_end = financial_period_end_date(left_label)
        right_end = financial_period_end_date(right_label)
        if not left_end or not right_end or left_end != right_end:
            return False
    left_end = financial_period_end_date(left_label)
    right_end = financial_period_end_date(right_label)
    if left_end and right_end and left_end != right_end:
        return False
    return normalise_financial_period(period) == normalise_financial_period(item_period)


def _provider_row_matches_source_line(row: dict, line_item: dict) -> bool:
    """Match a provider row to one source caption only when its values agree."""
    if str(row.get("statement") or "").lower() != str(line_item.get("statement") or "").lower():
        return False
    if _source_label_key(row.get("raw_label")) != _source_label_key(line_item.get("raw_label")):
        return False
    provider_values = row.get("values")
    source_values = line_item.get("values")
    if not isinstance(provider_values, dict) or not isinstance(source_values, dict):
        return False
    provider_period_labels = row.get("period_labels")
    if not isinstance(provider_period_labels, dict):
        provider_period_labels = {}
    source_period_labels = line_item.get("period_labels")
    if not isinstance(source_period_labels, dict):
        source_period_labels = {}

    matched_periods = 0
    for period, provider_value in provider_values.items():
        if provider_value is None:
            continue
        try:
            provider_amount = float(provider_value)
        except (TypeError, ValueError):
            return False
        if not math.isfinite(provider_amount):
            return False

        matching_values = []
        for source_period, source_value in source_values.items():
            if source_value is None or not _source_periods_match(
                period,
                str(provider_period_labels.get(str(period)) or period),
                source_period,
                str(source_period_labels.get(str(source_period)) or source_period),
            ):
                continue
            try:
                source_amount = float(source_value)
            except (TypeError, ValueError):
                continue
            if math.isfinite(source_amount) and math.isclose(
                abs(provider_amount), abs(source_amount), rel_tol=1e-9, abs_tol=0.01
            ):
                matching_values.append(source_period)
        if len(matching_values) != 1:
            return False
        matched_periods += 1

    return matched_periods > 0


def _apply_confirmed_mappings_to_provider_rows(
    parsed: dict,
    source_line_items: list[dict],
) -> None:
    """Apply owner-confirmed classifications to provider rows with exact evidence.

    Provider output does not carry the source section. The deterministic source
    reader supplies that context; each provider row must also match its exact
    caption, reporting periods and amounts before a saved mapping is applied.
    Ambiguous or unreproducible rows are left for review.
    """
    rows = parsed.get("rows")
    if not isinstance(rows, list) or not source_line_items:
        return

    confirmed_lines = [
        item for item in source_line_items
        if isinstance(item, dict) and item.get("mapping_status") == "confirmed"
    ]
    if not confirmed_lines:
        return

    remapped_rows = []
    for row in rows:
        if not isinstance(row, dict):
            remapped_rows.append(row)
            continue
        candidates = [
            item for item in confirmed_lines
            if _provider_row_matches_source_line(row, item)
        ]
        categories = {item.get("canonical_key") for item in candidates}
        if len(categories) == 1:
            row = {**row, "canonical_key": next(iter(categories))}
        if row.get("canonical_key") != "ignore":
            remapped_rows.append(row)
    parsed["rows"] = remapped_rows


def _source_page_for_financial_row(
    parsed: dict,
    *,
    statement: object,
    raw_label: object,
    period: object,
    source_period: object,
    value: object,
) -> int | None:
    """Return a PDF page only when source label and period identify it safely."""
    if parsed.get("source_page_links_available") is not True:
        return None
    pages = parsed.get("source_pages")
    if not isinstance(pages, list) or not pages:
        return None
    labels = {_source_label_key(label) for label in str(raw_label or "").split(";")}
    labels.discard("")
    if not labels:
        return None

    candidates: list[tuple[int, float]] = []
    for item in parsed.get("line_items", []):
        if not isinstance(item, dict) or str(item.get("statement") or "").lower() != str(statement or "").lower():
            continue
        if _source_label_key(item.get("raw_label")) not in labels:
            continue
        try:
            source_page = int(item.get("source_page"))
        except (TypeError, ValueError):
            continue
        if source_page < 1 or source_page > len(pages):
            continue
        item_values = item.get("values")
        if not isinstance(item_values, dict):
            continue
        period_labels = item.get("period_labels")
        period_labels = period_labels if isinstance(period_labels, dict) else {}
        for item_period, item_value in item_values.items():
            if not _source_periods_match(
                period,
                source_period,
                item_period,
                period_labels.get(str(item_period)),
            ):
                continue
            try:
                numeric_value = float(item_value)
            except (TypeError, ValueError):
                continue
            if math.isfinite(numeric_value):
                candidates.append((source_page, numeric_value))

    candidate_pages = {page for page, _ in candidates}
    if len(candidate_pages) == 1:
        return next(iter(candidate_pages))

    try:
        target_value = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(target_value):
        return None
    matching_pages = {
        page for page, candidate_value in candidates
        if math.isclose(abs(candidate_value), abs(target_value), rel_tol=1e-9, abs_tol=0.01)
    }
    if len(matching_pages) == 1:
        return next(iter(matching_pages))

    # Annual reports can repeat the same net-profit line in the statement of
    # comprehensive income. Prefer a page with an explicit income-statement
    # title only when that title uniquely distinguishes it; otherwise keep the
    # source link unresolved rather than guessing from page order.
    def has_primary_income_statement_title(page_number: int) -> bool:
        page_text = " ".join(str(pages[page_number - 1] or "").split())[:1000].casefold()
        has_profit_statement_title = re.search(
            r"\b(?:consolidated\s+)?(?:income statement|statement of profit (?:or|and) loss)\b",
            page_text,
        )
        is_comprehensive_income_statement = re.search(
            r"\b(?:consolidated\s+)?statement of comprehensive income\b",
            page_text,
        )
        return bool(has_profit_statement_title) and not bool(is_comprehensive_income_statement)

    titled_pages = {
        page for page in matching_pages
        if has_primary_income_statement_title(page)
    }
    return next(iter(titled_pages)) if len(titled_pages) == 1 else None


async def persist_extraction(
    db: aiosqlite.Connection,
    document_id: int,
    company_id: int,
    parsed: dict,
    entity_type: str,
    exchange: Optional[str],
    *,
    commit: bool = True,
):
    periods  = parsed.get("periods", [])
    currency = parsed.get("currency")
    unit     = parsed.get("unit")
    invalid_value_warnings = _sanitize_extracted_financial_values(parsed)
    for warning in invalid_value_warnings:
        await db.execute(
            "INSERT INTO extraction_log (document_id, level, message) VALUES (?, 'warn', ?)",
            (document_id, warning),
        )
    rows = _normalize_signs(parsed.get("rows", []))

    new_patterns = []

    for row in rows:
        stmt    = row.get("statement", "")
        key     = row.get("canonical_key", "")
        raw_lbl = row.get("raw_label", "")
        values  = row.get("values", {})
        source_periods = row.get("period_labels", {})
        conf    = row.get("confidence", 0.8)

        display_lbl = next((lbl for _, k, lbl in ALL_ROWS if k == key), key)

        for period, value in values.items():
            source_period = str(source_periods.get(str(period)) or period)
            source_page = _source_page_for_financial_row(
                parsed,
                statement=stmt,
                raw_label=raw_lbl,
                period=period,
                source_period=source_period,
                value=value,
            )
            await db.execute("""
                INSERT INTO financial_rows
                    (document_id, company_id, statement, row_key, row_label,
                     period, source_period, source_page, value, currency, unit, source_text, confidence)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (document_id, company_id, stmt, key, display_lbl,
                  period, source_period, source_page, value,
                  currency, unit, raw_lbl, conf))

        if raw_lbl and key:
            new_patterns.append({
                "canonical_key": key,
                "statement":     stmt,
                "raw_label":     raw_lbl,
                "entity_type":   entity_type,
                "exchange":      exchange,
                "source_document_id": document_id,
            })

    # Save narrative and reporting standard
    narrative          = parsed.get("narrative", "")
    reporting_standard = parsed.get("reporting_standard", "UNKNOWN")
    await db.execute("""
        UPDATE documents SET
            narrative          = ?,
            reporting_standard = ?,
            updated_at         = datetime('now')
        WHERE id = ?
    """, (narrative, reporting_standard, document_id))

    await record_patterns(db, new_patterns, commit=False)
    if commit:
        await db.commit()

    return len(rows)


# ---------------------------------------------------------------------------
# Main ingestion entry point
# ---------------------------------------------------------------------------

async def ingest_document(
    db: aiosqlite.Connection,
    document_id: int,
    company_id: int,
    filepath: str,
    entity_type: str,
    exchange: Optional[str],
    fiscal_year_end: str,
) -> dict:
    async def log(level: str, msg: str):
        await db.execute(
            "INSERT INTO extraction_log (document_id, level, message) VALUES (?,?,?)",
            (document_id, level, msg)
        )
        await db.commit()
        print(f"[{level.upper()}] doc={document_id}: {msg}")

    result = {"document_id": document_id, "rows_saved": 0, "error": None}

    try:
        await db.execute(
            "UPDATE documents SET extraction_status='processing', updated_at=datetime('now') WHERE id=?",
            (document_id,)
        )
        await db.commit()

        # 1. Extract text (PDF or Excel)
        await log("info", f"Extracting text from {filepath}")
        fp_lower = filepath.lower()
        loop = asyncio.get_running_loop()
        if fp_lower.endswith((".xlsx", ".xls", ".xlsm")):
            extraction_text, all_page_texts, page_count, used_ocr = await loop.run_in_executor(
                None, extract_excel_text, filepath
            )
        elif fp_lower.endswith(".docx"):
            extraction_text, all_page_texts, page_count, used_ocr = await loop.run_in_executor(
                None, extract_docx_text, filepath
            )
        else:
            extraction_text, all_page_texts, page_count, used_ocr = await loop.run_in_executor(
                None, extract_pdf_text, filepath
            )

        await db.execute(
            "UPDATE documents SET page_count=?, has_ocr=?, updated_at=datetime('now') WHERE id=?",
            (page_count, int(used_ocr), document_id)
        )
        await db.commit()
        await log("info", f"Extracted {page_count} pages/sheets ({len(extraction_text)} chars)")

        # 2. Load pattern library
        from db import get_confirmed_mappings
        async with db.execute("SELECT user_id FROM documents WHERE id=?", (document_id,)) as cur:
            owner = await cur.fetchone()
        confirmed_mappings = await get_confirmed_mappings(db, owner["user_id"]) if owner else []
        pattern_lib = {}
        for mapping in confirmed_mappings:
            if mapping["canonical_key"] != "ignore":
                pattern_lib.setdefault(mapping["statement"], {}).setdefault(mapping["canonical_key"], []).append(
                    f'{mapping["raw_label"]} (within {mapping["section"]})'
                )
        await log("info", f"Pattern library: {sum(len(v) for v in pattern_lib.values())} total patterns")

        # 3. Try OpenAI structured extraction; fall back to rule-based on auth/billing errors
        parsed = None
        extraction_method = "rule_based"
        live_model = os.environ.get("OPENAI_MODEL") or OPENAI_MODEL

        if openai_extraction_enabled():
            try:
                await log("info", f"Calling OpenAI ({live_model}) with structured extraction…")
                parsed = await call_openai(
                    extraction_text, pattern_lib, entity_type, fiscal_year_end, live_model
                )
                for warning in _sanitize_extracted_financial_values(parsed):
                    await log("warn", warning)
                extraction_method = live_model
                periods = parsed.get("periods", [])
                std     = parsed.get("reporting_standard", "UNKNOWN")
                await log("info", f"OpenAI extracted {len(parsed.get('rows',[]))} rows for {periods} [{std}]")

                await db.execute("""
                    UPDATE documents SET
                        raw_provider_response = ?,
                        extraction_model    = ?,
                        updated_at          = datetime('now')
                    WHERE id = ?
                """, (json.dumps(parsed), live_model, document_id))
                await db.commit()

            except Exception as openai_err:
                err_str = str(openai_err)
                if any(x in err_str.lower() for x in ("credit balance", "incorrect api key", "authentication", "insufficient_quota")):
                    await log("warn", f"OpenAI unavailable ({err_str[:120]}) — falling back to rule-based extractor")
                    parsed = None
                else:
                    raise

        # Rule-based fallback
        if parsed is None:
            from rule_extractor import rule_based_extract
            parsed = rule_based_extract(all_page_texts, confirmed_mappings=confirmed_mappings)
            for warning in _sanitize_extracted_financial_values(parsed):
                await log("warn", warning)
            extraction_method = "rule_based"
            periods = parsed.get("periods", [])
            await log("info", f"Rule-based extractor: {len(parsed.get('rows',[]))} rows for {periods}")
            await db.execute(
                "UPDATE documents SET extraction_model=?, updated_at=datetime('now') WHERE id=?",
                (extraction_method, document_id)
            )
            await db.commit()

        # Currency is a hard source-evidence gate. Use the same deterministic
        # declaration/header check for live and no-key extraction so a provider
        # cannot silently infer NZD from a dollar sign or New Zealand context.
        from rule_extractor import _detect_currency_and_unit, _detect_financial_unit_scale
        source_currency, _, currency_conflict = _detect_currency_and_unit(all_page_texts)
        source_unit, unit_conflict = _detect_financial_unit_scale(all_page_texts)
        parsed["currency"] = source_currency
        parsed["currency_conflict"] = currency_conflict
        parsed["source_unit"] = source_unit
        parsed["unit_conflict"] = unit_conflict
        async with db.execute(
            "SELECT confirmed_currency, confirmed_unit FROM documents WHERE id=?", (document_id,)
        ) as cur:
            confirmation_row = await cur.fetchone()
        currency_row = confirmation_row
        confirmed_currency = currency_row["confirmed_currency"] if currency_row else None
        confirmed_unit = confirmation_row["confirmed_unit"] if confirmation_row else None
        currency_source = (
            "source_conflict" if currency_conflict
            else "source_identified" if source_currency
            else "user_confirmed" if confirmed_currency
            else "unidentified"
        )
        unit_source = (
            "source_conflict" if unit_conflict
            else "source_identified" if source_unit
            else "user_confirmed" if confirmed_unit
            else "unidentified"
        )
        effective_unit = (
            source_unit if unit_source == "source_identified"
            else confirmed_unit if unit_source == "user_confirmed"
            else None
        )
        parsed["unit"] = effective_unit
        parsed["unit_source"] = unit_source
        await db.execute(
            "UPDATE documents SET source_currency=?, currency_source=?, source_unit=?, unit_source=?, updated_at=datetime('now') WHERE id=?",
            (source_currency, currency_source, source_unit, unit_source, document_id),
        )
        await db.commit()

        # Retain source candidate lines for owner review. On provider-backed
        # runs, also use the deterministic lines to enforce an owner's earlier
        # classification only when caption, statement context, period and value
        # agree with the provider row.
        from rule_extractor import rule_based_extract
        source_review = None
        if extraction_method != "rule_based" and confirmed_mappings:
            source_review = rule_based_extract(
                all_page_texts, confirmed_mappings=confirmed_mappings
            )
            _apply_confirmed_mappings_to_provider_rows(
                parsed, source_review.get("line_items", [])
            )
        if "line_items" not in parsed:
            if source_review is None:
                source_review = rule_based_extract(
                    all_page_texts, confirmed_mappings=confirmed_mappings
                )
            parsed["line_items"] = source_review["line_items"]
        parsed["source_pages"] = all_page_texts
        parsed["source_page_links_available"] = fp_lower.endswith(".pdf")
        if fp_lower.endswith((".xlsx", ".xlsm")):
            parsed["excel_formula_review"] = await loop.run_in_executor(
                None, scan_excel_formula_cache, filepath
            )
        await db.execute(
            "UPDATE documents SET raw_provider_response=? WHERE id=?",
            (json.dumps(parsed), document_id),
        )

        # 4. Persist rows, patterns, narrative
        rows_saved = await persist_extraction(
            db, document_id, company_id, parsed, entity_type, exchange
        )
        result["rows_saved"] = rows_saved
        result["periods"]    = parsed.get("periods", [])

        # 5. Mark done
        avg_conf = sum(r.get("confidence", 0.8) for r in parsed.get("rows", [])) / max(len(parsed.get("rows", [])), 1)
        await db.execute("""
            UPDATE documents SET
                extraction_status = 'done',
                confidence_score  = ?,
                updated_at        = datetime('now')
            WHERE id = ?
        """, (avg_conf, document_id))
        await db.commit()
        await log("info", f"Done ({extraction_method}). {rows_saved} rows, avg conf {avg_conf:.2f}")

    except Exception as e:
        result["error"] = str(e)
        await db.execute(
            "UPDATE documents SET extraction_status='failed', updated_at=datetime('now') WHERE id=?",
            (document_id,)
        )
        await db.commit()
        await log("error", str(e))
        raise

    return result
