"""
Rule-based financial extractor — no API credits needed.
Uses synonym dictionaries + column detection, same approach as the AccountIQ SPA.
Falls back gracefully when live AI extraction is unavailable.
"""
import math
import re
from typing import Optional

from financial_reconciliation import (
    financial_period_end_date,
    financial_period_labels_compatible,
    normalise_financial_period,
)


# ---------------------------------------------------------------------------
# Synonym dictionaries
# ---------------------------------------------------------------------------

PNL_SYNS: dict[str, list[str]] = {
    "revenue": [
        "total revenue", "total revenues", "total operating revenue", "total operating revenues",
        "revenue", "revenues", "net revenue", "net revenues", "sales", "net sales",
        "operating revenue", "operating revenues", "total income", "total sales",
        "gross revenue", "turnover", "total turnover", "net turnover",
        "total fees", "fee revenue", "service revenue", "contract revenue",
        "service receipts", "workshop service receipts",
        # AU/NZ SME income additions
        "trading income", "total trading income",
    ],
    "cogs": [
        "cost of goods sold", "cost of sales", "cost of revenue", "cost of services",
        "direct costs", "direct cost of sales", "cogs", "cost of products sold",
        "cost of providing services", "cost of materials", "materials and direct costs",
        # AU/NZ SME trade/construction additions
        "subcontractors", "subcontract costs", "contract labour",
    ],
    "gross_profit": [
        "gross profit", "gross margin", "gross profit margin", "gross income",
    ],
    "other_income": [
        "total other income",
    ],
    "wages_salaries": [
        "wages", "wages and salaries", "salaries and wages", "salaries", "wages & salaries",
        "staff costs", "employee costs", "payroll", "payroll expenses",
        "employee benefits", "employee expenses", "contract wages",
    ],
    "owner_remuneration": [
        "shareholder employee salaries", "shareholder employee salary",
        "shareholder salaries", "shareholder salary", "shareholder remuneration",
        "owners salaries", "owner salaries", "owners remuneration", "owner remuneration",
        "owner manager remuneration", "owner manager salary",
    ],
    "rent_occupancy": [
        "rent", "rent expense", "rental expense", "premises rent",
        "occupancy costs", "lease costs", "property rent", "factory rent",
        "warehouse rent", "office rent",
    ],
    "advertising_marketing": [
        "advertising", "marketing", "advertising and marketing",
        "promotion", "promotional expenses", "sales and marketing",
    ],
    "insurance": [
        "insurance", "insurance expense", "business insurance",
        "vehicle insurance", "public liability insurance",
    ],
    "motor_vehicle_expenses": [
        "motor vehicle expenses", "vehicle costs", "vehicle expenses",
        "fuel", "fuel and oil", "repairs motor vehicle",
    ],
    "repairs_maintenance": [
        "repairs and maintenance", "repairs", "maintenance",
        "plant repairs", "equipment repairs", "repairs & maintenance",
    ],
    "admin_professional_fees": [
        "administration expenses", "admin expenses", "accounting fees",
        "legal fees", "professional fees", "consulting fees", "office expenses",
        "office administration",
    ],
    "other_operating_expenses": [
        "other operating expenses", "other expenses", "sundry expenses",
        "miscellaneous expenses", "general expenses",
        # Director fees are expense detail, never a reported total.
        "director fees", "directors fees", "director remuneration",
        "directors remuneration",
    ],
    "operating_expenses": [
        "total operating expenses", "total operating costs",
        "operating expenses", "operating expenditure", "total expenditure", "total costs",
        "operating costs", "expenses", "total administration expenses",
    ],
    # Keep a statement-wide expense aggregate separate from operating
    # expenses when both captions are presented. For simpler statements that
    # only report "Total expenses", _extract_statement retains the historical
    # operating_expenses mapping for compatibility.
    "reported_total_expenses": ["total expenses"],
    "ebitda": [
        "ebitda", "earnings before interest tax depreciation amortisation",
        "earnings before interest taxes depreciation and amortization",
        "operating profit before depreciation", "operating earnings ebitda",
    ],
    "profit_before_depreciation": [
        "net profit loss before depreciation", "net profit before depreciation",
    ],
    "depreciation": [
        "depreciation and amortisation", "depreciation and amortization",
        "depreciation amortisation", "depreciation", "amortisation", "amortization",
        "d&a", "depreciation & amortisation",
    ],
    "ebit": [
        "ebit", "operating profit", "profit from operations", "loss from operations",
        "earnings before interest and tax", "earnings before interest and taxes",
        "operating income", "operating loss", "operating profit before financing costs",
        "operating profit loss before financing costs",
    ],
    "interest_expense": [
        "interest expense", "finance costs", "finance cost", "finance expenses", "finance expense", "interest costs",
        "net interest expense", "borrowing costs", "interest and finance charges",
        "interest paid", "net finance costs", "interest", "interest expenses",
        "interest ird", "ird interest", "interest bank overdraft",
        "bank overdraft interest", "interest overdraft", "interest on overdraft",
        "interest on bank overdraft",
    ],
    "interest_income": [
        "interest received", "interest income",
    ],
    "finance_income": [
        "finance income", "other finance income", "non-operating finance income",
    ],
    "other_finance_gain_loss": [
        "other finance gain loss", "other finance gains losses",
        "other financing gain loss", "other financing gains losses",
    ],
    "imputed_interest_income": [
        "imputed interest income on refundable accommodation deposits",
        "imputed interest income",
    ],
    "pbt": [
        "profit before tax", "loss before tax", "profit before income tax",
        "profit loss before income tax",
        "loss before income tax", "earnings before tax", "net profit before tax", "net profit before income tax",
        "profit before taxation", "net income before tax", "surplus before tax",
        "net profit loss before taxation", "net profit loss before tax",
    ],
    "tax": [
        "income tax expense", "income tax", "tax expense", "income tax benefit", "tax benefit",
        "income tax expense credit",
        "tax on profit", "tax on continuing operations", "tax charge",
        "current tax", "deferred tax", "income taxes", "tax",
    ],
    "total_taxation_adjustments": [
        "total taxation and adjustments", "total tax and adjustments",
        "total taxation adjustments",
    ],
    "profit_before_fair_value": [
        "profit loss before income tax and fair value movements",
        "profit loss before income tax and fair value movements pbtf",
    ],
    "fair_value_movement": [
        "fair value movement of investment properties",
        "fair value movement in biological assets", "fair value movement", "fair value movements",
    ],
    "impairment_losses": ["impairment losses", "impairment loss"],
    "imputed_interest_charge": [
        "imputed interest charge on refundable accommodation deposits",
        "imputed interest charge",
    ],
    "net_profit": [
        "net profit", "net loss", "profit for the year", "loss for the year",
        "profit after tax", "profit loss after tax", "net profit after tax", "npat", "net income",
        "profit attributable",
        "profit for the period", "net profit for the period", "net earnings", "net profit for the year",
        "net profit loss for the year",
        "net profit loss after tax npat",
    ],
}

BS_SYNS: dict[str, list[str]] = {
    "customer_funds_cash": ["cash and cash equivalents customer funds", "cash held for customers"],
    "customer_funds_current_deposits": ["term deposits customer funds"],
    "customer_funds_noncurrent_deposits": [],
    "customer_funds_liabilities": ["funds due to customers and ird", "funds due to customers"],
    "cash_and_bank": [
        "cash and cash equivalents", "cash and bank", "cash at bank",
        "total cash and bank", "cash on hand", "cash and bank balances",
        "bank accounts", "bank current account", "cash",
    ],
    "trade_debtors": [
        "trade receivables", "trade debtors",
        "accounts receivable", "debtors", "receivables", "net receivables",
    ],
    "trade_and_other_receivables": [
        "trade and other receivables", "trade and other receivable",
        "trade receivables and other debtors", "trade receivable and other debtor",
        "trade and other debtors",
    ],
    "inventory": [
        "inventories", "inventory", "stock", "stock on hand",
        "total inventory",
    ],
    "other_current_assets": [
        "other current assets", "prepayments and other current assets",
        "current investments", "short term investments",
    ],
    "total_current_assets": [
        "total current assets", "total currentassets", "current assets total",
    ],
    "fixed_assets_net": [
        "property plant and equipment", "property, plant and equipment",
        "total property plant and equipment", "fixed assets", "net book value",
        "plant equipment and vehicles", "capital assets",
    ],
    "right_of_use_assets": [
        "right of use assets", "right-of-use assets", "right of use asset",
        "right-of-use asset",
    ],
    "intangible_assets": [
        "intangible assets and goodwill", "intangible assets", "intangibles",
    ],
    "biological_assets": ["biological assets", "biological asset"],
    "other_noncurrent_assets": [
        "other non-current assets", "deferred tax assets",
    ],
    "total_noncurrent_assets": [
        "total non current assets",
        "total noncurrent assets",
    ],
    "total_assets": [
        "total assets",
    ],
    "trade_creditors": [
        "trade payables", "trade creditors",
        "accounts payable", "creditors", "payables",
    ],
    "trade_and_other_payables": [
        "trade and other payables", "trade and other payable",
    ],
    "short_term_debt": [
        "current portion of long term debt", "current portion of long term borrowings",
        "current portion of borrowings", "current borrowings",
        "bank overdraft", "overdraft", "current portion of loans",
        "current debt", "short term debt", "short-term debt",
    ],
    "other_current_liab": [
        "other current liabilities", "gst payable", "income tax payable", "tax payable",
        "current provisions", "current accrued liabilities",
        "current accrued expenses", "current employee entitlements",
        "current deferred revenue", "current contract liabilities",
    ],
    "total_current_liab": [
        "total current liabilities", "total currentliabilities", "current liabilities total",
    ],
    "long_term_debt": [
        "non-current borrowings", "non current borrowings",
        "long term borrowings", "long-term borrowings",
        "non-current debt", "non current debt", "long term debt", "long-term debt",
        "non-current loans", "non current loans", "long term loans", "long-term loans",
    ],
    "total_debt": [
        "total interest bearing debt", "total interest-bearing debt",
        "interest bearing debt", "interest-bearing debt", "total debt",
        "interest-bearing loans and borrowings",
        "total borrowings", "borrowings total", "total loans and borrowings",
        "total loans",
    ],
    "debt_maturity_unspecified": [
        "term loans", "term loan", "borrowings", "borrowing", "loans and borrowings", "loans payable",
        "loans and hire purchase", "loans hire purchase", "shareholder loans",
        "related party loan", "related party loans", "interest bearing liabilities", "finance lease", "finance leases", "lease liabilities",
        "hire purchase", "mortgage", "loans", "loan",
    ],
    "other_noncurrent_liab": [
        "other non-current liabilities", "deferred tax liability", "deferred tax liabilities",
        "non-current provisions",
        "non-current accrued liabilities", "non-current accrued expenses",
        "non-current employee entitlements", "non-current deferred revenue",
        "non-current contract liabilities",
    ],
    "total_noncurrent_liab": [
        "total non current liabilities",
        "total noncurrent liabilities",
    ],
    "total_liabilities": [
        "total liabilities",
    ],
    "shareholders_equity": [
        "total equity", "net assets", "shareholders equity", "shareholders funds",
        "owners equity", "total shareholders equity", "total owners equity",
        "share capital and retained earnings", "retained earnings and share capital",
        "equity attributable to owners",
    ],
}

CF_SYNS: dict[str, list[str]] = {
    "operating_cashflow": [
        "cash flows from operating activities", "net cash from operations",
        "net operating cash flows",
        "operating activities",
        "net cash flows from operating activities", "net cash from operating activities", "net cash generated from operating activities",
        "net cash provided by operating activities",
        "net cash used in operating activities", "cash provided by operating activities",
        "net cash outflow inflow from operating activities",
    ],
    "investing_cashflow": [
        "cash flows from investing activities", "investing activities",
        "net investing cash flows",
        "net cash flows from investing activities", "net cash used in investing", "net cash used in investing activities",
        "net cash from investing activities", "net cash provided by investing activities",
        "net cash outflow from investing activities",
    ],
    "financing_cashflow": [
        "cash flows from financing activities", "financing activities",
        "net financing cash flows",
        "net cash flows from financing activities", "net cash from financing", "net cash from financing activities",
        "net cash provided by financing activities", "net cash used in financing activities",
        "net cash inflow outflow from financing activities",
    ],
    "effect_of_exchange_rate_changes": [
        "effect of exchange rate changes on cash and cash equivalents",
        "effects of exchange rate changes on cash and cash equivalents",
        "effect of exchange rate changes on cash",
        "effects of exchange rate changes on cash",
        "effect of foreign exchange rate changes on cash",
        "effect of exchange rates on cash and cash equivalents",
        "exchange rate effect on cash and cash equivalents",
        "effect of exchange rate movements on cash",
        "effect of exchange rate fluctuations on cash held",
        "impact of foreign exchange on cash and cash equivalents",
    ],
    "net_change_in_cash": [
        "net increase in cash", "net decrease in cash",
        "net increase decrease in cash",
        "net change in cash and cash equivalents",
        "increase in cash held", "decrease in cash held",
        "net increase in cash and cash equivalents", "net decrease in cash and cash equivalents",
        "increase in cash and cash equivalents", "decrease in cash and cash equivalents",
        "net increase decrease in cash and cash equivalents",
        "net movement in cash and cash equivalents",
    ],
}

# Read D&A only from an explicitly titled cash-flow reconciliation note. These
# lines support the EBITDA bridge, but are not cash-flow activity totals and
# must stay separate from operating, investing and financing cash flow.
CF_RECON_SYNS: dict[str, list[str]] = {
    "depreciation_addback": [
        "depreciation", "depreciation expense",
        "depreciation rou assets", "depreciation of rou assets",
        "depreciation of right of use assets", "depreciation of right-of-use assets",
        "depreciation of right to use assets",
        "amortisation", "amortisation expense", "amortisation of intangible assets",
        "amortization", "amortization expense", "amortization of intangible assets",
        "total depreciation and amortisation", "total depreciation and amortization",
        "depreciation and amortisation", "depreciation and amortization",
    ],
}

EQ_SYNS: dict[str, list[str]] = {
    "opening_equity": [
        "balance at beginning", "opening balance", "balance brought forward",
        "equity at start of year",
    ],
    "net_profit": [
        "profit for the year", "net profit", "net income",
    ],
    "dividends_paid": [
        "dividends paid", "distributions paid", "drawings paid",
        "dividends declared", "owner distributions",
    ],
    "other_equity_movements": [
        "other comprehensive income", "other movements",
        "share capital issued",
    ],
    "closing_equity": [
        "balance at end", "closing balance", "equity at end of year",
        "total equity",
    ],
}

# Rows that should SUM multiple matched lines (not last-wins)
SUM_KEYS = {
    "other_current_assets", "other_current_liab", "other_noncurrent_assets",
    "other_noncurrent_liab", "short_term_debt", "long_term_debt", "total_debt",
    "debt_maturity_unspecified", "trade_and_other_payables",
    "interest_expense",
    "depreciation_addback",
}
SUM_TOTAL_LABELS = {
    "interest_expense": {
        "interestexpense", "interestexpenses", "financecost", "financecosts",
        "netinterestexpense", "netfinancecosts", "borrowingcosts",
        "interestandfinancecharges",
    },
    "total_debt": {
        "interestbearingloansandborrowings",
    },
    "depreciation_addback": {
        "totaldepreciationandamortisation", "totaldepreciationandamortization",
        "depreciationandamortisation", "depreciationandamortization",
    },
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _norm(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _extract_numbers(line: str) -> list[Optional[float]]:
    """Extract numbers preserving None for dashes (null values)."""
    tokens = re.findall(
        r'\([\d,]+(?:\.\d+)?\)|[-\u2013\u2014](?=\s|$)|-?\d[\d,]*(?:\.\d+)?',
        line,
    )
    result = []
    for t in tokens:
        if re.match(r'^[-\u2013\u2014]$', t):
            result.append(None)
        elif t.startswith('(') and t.endswith(')'):
            num = float(t[1:-1].replace(',', ''))
            result.append(-num)
        else:
            result.append(float(t.replace(',', '')))
    return result


def _account_label(line: str) -> str:
    # Percentage columns and OCR punctuation belong to the amount suffix, not
    # to the account name. Keep a percentage sign attached to a label so ratio
    # rows (e.g. Gross Profit %) can be excluded from monetary classifications.
    match = re.search(r"\s+(?=[\d(\-\u2013\u2014])(?:[\d,.()\-\u2013\u2014\s%/|:;'\"\u2018\u2019\u201c\u201d\u2122]|[A-Za-z]+(?=%))*$", line)
    label = line[:match.start()].strip() if match else re.sub(r'[\d,.()\-\u2013\u2014\s]+$', '', line).strip()
    # PDF text layers often place a superscript note number directly after a
    # parenthesized label, e.g. "Operating earnings (EBITDA)2 51,689". The
    # marker is not part of the account name; numeric extraction still reads
    # the suffix and selects the rightmost financial columns below.
    return re.sub(r"(?<=\))[0-9⁰¹²³⁴⁵⁶⁷⁸⁹]{1,2}$", "", label).strip()


def _account_numbers(line: str, n_cols: int, percentage_columns: bool) -> list[Optional[float]]:
    # OCR-corrupted percentages are discarded, never interpreted as money.
    line = re.sub(r'-?\d*[A-Za-z\u2122]+%', '0%', line)
    if percentage_columns:
        tokens = re.findall(r'\([\d,]+(?:\.\d+)?\)|[-\u2013\u2014](?=\s|$)|-?\d[\d,]*(?:\.\d+)?\s*%?', line)
        cells = tokens[-2 * n_cols:]
        if len(cells) == 2 * n_cols and all(
            token.strip().endswith('%') or token.strip() in {'-', '\u2013', '\u2014'}
            for token in cells[1::2]
        ):
            return [_extract_numbers(token)[0] for token in cells[::2]]
    # Without a paired header, explicitly marked percentages are still never
    # amounts. Notes references are discarded later by selecting the last N.
    return _extract_numbers(re.sub(r'-?\d[\d,]*(?:\.\d+)?\s*%', '', line))


def _has_notes_column(page_text: str) -> bool:
    """Detect a Notes column explicitly printed alongside statement years."""
    lines = page_text.splitlines()[:24]
    year_re = re.compile(r"(?<!\d)(?:FY\s?\d{2,4}|20\d{2})(?!\d)", re.I)
    for index, line in enumerate(lines):
        if not re.fullmatch(r"\s*notes?\s*", line, re.I):
            continue
        if any(year_re.search(candidate) for candidate in lines[index:index + 3]):
            return True
    return any(
        re.match(r"\s*notes?\s+(?=.*(?<!\d)(?:FY\s?\d{2,4}|20\d{2})(?!\d))", line, re.I)
        for line in lines
    )


def _starts_with_note_reference(amount_text: str) -> bool:
    """Recognize a small, unformatted note reference before statement values."""
    match = re.match(r"\s*(\d{1,2})(?=\s+)", amount_text)
    return bool(match and int(match.group(1)) > 0)


def _period_column_headers(page_text: str) -> tuple[list[str], list[tuple[str, str, str]]]:
    """Read a financial table's year columns and any aligned date headings."""
    # Some accountant PDFs remove spaces: e.g. "31MAR2025 31MAR2024".
    year_re = re.compile(r'(?<!\d)(FY\s?\d{2,4}|20\d{2})(?!\d)', re.I)
    lines = page_text.splitlines()

    def clean_year(raw_year: str) -> str:
        normalized = raw_year.replace(' ', '').upper()
        return '20' + normalized[-2:] if normalized.startswith('FY') else normalized

    candidates: list[tuple[int, list[str]]] = []
    for index, line in enumerate(lines[:24]):
        year_matches = list(year_re.finditer(line))
        matches = [clean_year(match.group(0)) for match in year_matches]
        if len(matches) >= 2:
            if len(set(matches)) == 1:
                # Repeated signature dates are not comparative columns. A
                # same-year balance sheet requires distinct printed dates.
                nearby_dates = [
                    re.findall(_SOURCE_DATE, nearby, flags=re.IGNORECASE)
                    for nearby in lines[max(0, index - 3):index + 4]
                ]
                if not any(len(dates) == len(matches) and len(set(dates)) == len(dates)
                           for dates in nearby_dates):
                    continue
            separators = [
                line[left.end():right.start()]
                for left, right in zip(year_matches, year_matches[1:])
            ]
            # Section labels such as "Financial statements 2024-2025" are
            # report-year ranges, not ordered table columns. Accept the
            # actual column row later in the header block instead of treating
            # the range endpoints as current/comparative data labels.
            if any(re.fullmatch(r"\s*[-‐‑‒–—/]\s*", separator) for separator in separators):
                continue
            candidates.append((index, matches))

    for index, years in candidates:
        for date_index in range(max(0, index - 3), min(len(lines), index + 4)):
            raw_dates = re.findall(_SOURCE_DATE, lines[date_index], flags=re.IGNORECASE)
            if len(raw_dates) == len(years):
                header_dates = [_normalized_header_date(raw_date) for raw_date in raw_dates]
                if not any(item is None for item in header_dates):
                    normalized_dates = [item for item in header_dates if item is not None]
                    if [item[0] for item in normalized_dates] == years:
                        return years, normalized_dates

            # Many PDF text layers place day/month headers on one line and
            # their years on the next (for example, "31 December 31 December
            # 1 January" followed by "2025 2024 2024"). Pair those columns
            # only when the count and year order match exactly.
            month_names = (
                r"Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
                r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?"
            )
            day_month_parts = re.findall(
                rf"(?<!\w)(\d{{1,2}})\s+({month_names})(?!\w)",
                lines[date_index],
                flags=re.IGNORECASE,
            )
            if len(day_month_parts) != len(years):
                continue
            normalized_dates = [
                _normalized_header_date(f"{day} {month} {year}")
                for (day, month), year in zip(day_month_parts, years)
            ]
            if not any(item is None for item in normalized_dates):
                return years, [item for item in normalized_dates if item is not None]

    # Some PDFs interleave comparative columns across several text lines. A
    # common pattern is the reporting date on one line, comparative years on
    # the next, then the current-year note/year on another line. When the
    # statement header also prints one explicit $000/$'000 marker per amount
    # column, reconstruct the ordered years from that header block. De-duping
    # preserves the first (current-period) occurrence from the reporting date.
    unit_marker_re = re.compile(r"\$\s*(?:['’`´]\s*)?0{3}\b", re.I)
    for unit_index, line in enumerate(lines[:24]):
        unit_count = len(unit_marker_re.findall(line))
        if unit_count < 2:
            continue
        header_years: list[str] = []
        for header_line in lines[:unit_index]:
            line_year_matches = list(year_re.finditer(header_line))
            line_years = [clean_year(match.group(0)) for match in line_year_matches]
            separators = [
                header_line[left.end():right.start()]
                for left, right in zip(line_year_matches, line_year_matches[1:])
            ]
            if any(re.fullmatch(r"\s*[-‐‑‒–—/]\s*", separator) for separator in separators):
                continue
            for year in line_years:
                if year not in header_years:
                    header_years.append(year)
        if len(header_years) == unit_count:
            return header_years, []

    if candidates:
        return candidates[0][1], []

    # A separate single-year statement can also use compact date headings.
    header_years = []
    for line in page_text.splitlines()[:12]:
        if re.search(r'year|ended|as\s*at|fy|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)', line, re.I):
            for raw_year in year_re.findall(line):
                cleaned = raw_year.replace(' ', '').upper()
                year = '20' + cleaned[-2:] if cleaned.startswith('FY') else cleaned
                if year not in header_years:
                    header_years.append(year)
    if header_years:
        return header_years, []
    # Fallback: find any 4-digit years >= 2000
    all_years = sorted(set(re.findall(r'\b(20\d{2})\b', page_text)), reverse=True)
    return (all_years[:3] if all_years else []), []


def _detect_periods(page_text: str, *, statement: str = "") -> list[str]:
    """Find fiscal-year columns without collapsing repeated balance-sheet dates."""
    years, dated_columns = _period_column_headers(page_text)
    if not years:
        return []
    if statement != "bs" or not dated_columns:
        return list(dict.fromkeys(years))

    seen_years: set[str] = set()
    periods: list[str] = []
    for year, (_date_year, _date_label, iso_date) in zip(years, dated_columns):
        if year in seen_years:
            periods.append(f"ASAT:{iso_date}")
        else:
            periods.append(year)
            seen_years.add(year)
    return periods


_SOURCE_DATE = (
    r"(?:\d{1,2}\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|"
    r"Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|"
    r"Dec(?:ember)?)\.?[,]?\s+\d{4}|"
    r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|"
    r"Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?\s+"
    r"\d{1,2}[,]?\s+\d{4}|\d{1,2}[/-]\d{1,2}[/-]\d{4}|\d{4}-\d{1,2}-\d{1,2})"
    r"|\d{1,2}(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\d{4}"
)
_SOURCE_PERIOD_CLAUSE = re.compile(
    rf"(?P<label>(?:for\s+)?(?:the\s+)?(?:(?:financial|fiscal)\s+)?"
    rf"(?:year|quarter|half[- ]year|six months?|nine months?|three months?|"
    rf"twelve months?|12 months?|period)\s+ended\s+(?:{_SOURCE_DATE})|"
    rf"as\s+(?:at|of)\s+(?:{_SOURCE_DATE}))",
    re.IGNORECASE,
)


def _normalized_header_date(raw_date: str) -> tuple[str, str, str] | None:
    compact = re.fullmatch(
        r"(?P<day>\d{1,2})(?P<month>Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)(?P<year>\d{4})",
        raw_date,
        re.IGNORECASE,
    )
    if compact:
        raw_date = f"{compact.group('day')} {compact.group('month')} {compact.group('year')}"

    parsed_date = financial_period_end_date(raw_date)
    if not parsed_date:
        return None
    label = f"{parsed_date.day} {parsed_date.strftime('%B')} {parsed_date.year}"
    return str(parsed_date.year), label, parsed_date.isoformat()


def _source_period_labels(
    page_text: str,
    periods: list[str],
    *,
    statement: str = "",
) -> dict[str, str]:
    """Copy explicit duration/date labels onto the matching year columns.

    Comparative years remain year-only unless their own date is printed. For a
    balance sheet, a header line that explicitly prints one compact date per
    year column is also a source date for every column on a continuation page.
    This avoids inventing a reporting date for a first-year or short-period
    account while retaining dates printed as, for example, 31MAR2025.
    """
    labels_by_year: dict[str, set[str]] = {}

    def apply_split_restatement_labels(labels: dict[str, str]) -> dict[str, str]:
        # In some PDFs, comparative years and their "(restated)" markers are
        # split across adjacent header lines. Preserve that source qualifier
        # only when the number of markers exactly matches every comparative
        # column and the column count is corroborated by repeated $000 units.
        lines = page_text.splitlines()[:24]
        unit_pattern = re.compile(r"\$\s*(?:['’`´]\s*)?0{3}\b", re.I)
        header_lines: list[str] = []
        unit_count = 0
        for line in lines:
            header_lines.append(line)
            unit_count = len(unit_pattern.findall(line))
            if unit_count >= 2:
                break
        restated_count = len(re.findall(r"\(\s*restated\s*\)", "\n".join(header_lines), re.I))
        if (
            len(periods) > 1
            and unit_count == len(periods)
            and restated_count == len(periods) - 1
        ):
            for period in periods[1:]:
                label = labels.get(str(period), str(period))
                if "restated" not in label.lower():
                    labels[str(period)] = f"{label} (restated)"
        return labels

    for match in _SOURCE_PERIOD_CLAUSE.finditer(page_text):
        label = re.sub(r"\s+", " ", match.group("label")).strip()
        date_match = re.search(_SOURCE_DATE, label, flags=re.IGNORECASE)
        if date_match:
            normalized_date = _normalized_header_date(date_match.group(0))
            if normalized_date:
                label = (
                    label[:date_match.start()]
                    + normalized_date[1]
                    + label[date_match.end():]
                )
        year_match = re.search(r"(?:19|20)\d{2}", label)
        if not year_match:
            continue
        labels_by_year.setdefault(year_match.group(0), set()).add(label)

    if statement == "bs" and periods:
        years, dated_columns = _period_column_headers(page_text)
        if len(dated_columns) == len(periods) and years == [
            (re.search(r"(?:19|20)\d{2}", str(period)).group(0)
             if re.search(r"(?:19|20)\d{2}", str(period)) else "")
            for period in periods
        ]:
            column_labels: dict[str, str] = {}
            seen_years: set[str] = set()
            for period, (year, date_label, iso_date) in zip(periods, dated_columns):
                if str(period).startswith("ASAT:"):
                    column_labels[str(period)] = f"As at {date_label}"
                elif year not in seen_years:
                    column_labels[str(period)] = f"As at {date_label}"
                    seen_years.add(year)
            if len(column_labels) == len(periods):
                return apply_split_restatement_labels(column_labels)

    if statement in {"pnl", "cf"} and periods:
        years, dated_columns = _period_column_headers(page_text)
        expected_years = [
            match.group(0) if (match := re.search(r"(?:19|20)\d{2}", str(period))) else ""
            for period in periods
        ]
        if len(dated_columns) == len(periods) and years == expected_years:
            header_text = " ".join(page_text.splitlines()[:12]).lower()
            has_year_end_header = bool(
                re.search(r"\bfor\s+the\s+year\s+ended\b", header_text)
                or re.search(
                    r"(?im)^\s*(?:(?:financial|fiscal)\s+)?year\s+ended\b",
                    "\n".join(page_text.splitlines()[:12]),
                )
            )
            is_year_reconciliation = bool(
                statement == "cf"
                and re.search(r"reconciliation of the?\s*profit.*for the year", header_text)
            )
            if has_year_end_header or is_year_reconciliation:
                return apply_split_restatement_labels({
                    str(period): f"For the year ended {date_label}"
                    for period, (_year, date_label, _iso_date) in zip(periods, dated_columns)
                })

    labels: dict[str, str] = {}
    for period in periods:
        year_match = re.search(r"(?:19|20)\d{2}", str(period))
        year = year_match.group(0) if year_match else None
        candidates = labels_by_year.get(year or "", set())
        if len(candidates) == 1:
            labels[str(period)] = next(iter(candidates))
        elif len(candidates) > 1:
            labels[str(period)] = "Mixed source periods: " + "; ".join(sorted(candidates))
        else:
            labels[str(period)] = str(period)
    return apply_split_restatement_labels(labels)


_DEBT_UNIT_SCALE = {"whole": 1.0, "thousands": 1_000.0, "millions": 1_000_000.0}
_BORROWINGS_NOTE_TITLE = re.compile(
    r"^\s*(?:note\s*)?(?P<note>\d+(?:\.\d+)*)\.?\s+(?P<title>borrowings?|lease\s+liabilities?)\b",
    re.IGNORECASE,
)


def _period_identity(period: object) -> str:
    return normalise_financial_period(period)


def _borrowings_note_unit(text: str, fallback: str) -> str:
    normalized = str(text or "").replace("’", "'").replace("`", "'").replace("´", "'")
    if re.search(r"(?:\$|NZD|AUD|USD)\s*'?\s*m(?:illion)?s?\b|\bin\s+millions?\b", normalized, re.I):
        return "millions"
    if re.search(
        r"(?:\$|NZD|AUD|USD)\s*'?\s*0{3}\b|\bin\s+thousands?(?:\s+of\s+(?:dollars?|NZD|AUD|USD))?\b",
        normalized,
        re.I,
    ):
        return "thousands"
    return fallback if fallback in _DEBT_UNIT_SCALE else "whole"


def _borrowings_note_row(line: str, period_count: int) -> tuple[str | None, str, list[Optional[float]]]:
    clean = line.strip()
    label = _account_label(clean)
    label_key = _norm(label)
    if label_key in {"total borrowings", "total borrowing", "lease liabilities", "lease liability"}:
        kind = "total"
    elif label_key in {"total borrowings current", "total borrowing current"}:
        kind = "current"
    elif label_key in {
        "total borrowings non current", "total borrowings noncurrent",
        "total borrowing non current", "total borrowing noncurrent",
    }:
        kind = "non_current"
    elif label_key in {
        "current", "current borrowings", "current borrowing", "current debt",
        "current portion", "current portion of borrowings", "current portion of debt",
    }:
        kind = "current"
    elif label_key in {
        "non current", "noncurrent", "non current borrowings", "noncurrent borrowings",
        "non current borrowing", "noncurrent borrowing", "non current debt", "noncurrent debt",
        "non current portion", "noncurrent portion", "non current portion of borrowings",
        "noncurrent portion of borrowings", "non current portion of debt",
    }:
        kind = "non_current"
    else:
        return None, label, []

    numbers = _account_numbers(clean[len(label):], period_count, False)
    if len(numbers) < period_count:
        return None, label, []
    return kind, label, numbers[-period_count:]


def _extract_borrowings_note_schedules(text_pages: list[str], document_unit: str) -> list[dict]:
    """Read explicit, numbered debt-note tables with a tying total.

    A maturity schedule is accepted only when the note labels the current and
    non-current rows, gives an explicit total borrowings/lease-liability row,
    and those values reconcile. This deliberately ignores fair-value and
    contractual-repricing tables that can appear later in the same note.
    """
    schedules = []
    for page_index, page_text in enumerate(text_pages):
        lines = (page_text or "").splitlines()
        for title_index, line in enumerate(lines):
            title_match = _BORROWINGS_NOTE_TITLE.match(line)
            if not title_match:
                continue

            header_index = None
            periods: list[str] = []
            for candidate_index in range(title_index + 1, min(title_index + 9, len(lines))):
                detected = _detect_periods(lines[candidate_index])
                if detected and all(re.fullmatch(r"(?:FY\s*)?(?:19|20)\d{2}", value, re.I) for value in detected):
                    header_index = candidate_index
                    periods = detected
                    break
            if header_index is None or not periods:
                continue

            total_index = None
            total_label = ""
            total_values: list[Optional[float]] = []
            for candidate_index in range(header_index + 1, min(header_index + 14, len(lines))):
                kind, label, values = _borrowings_note_row(lines[candidate_index], len(periods))
                if kind == "total" and all(value is not None for value in values):
                    total_index = candidate_index
                    total_label = label
                    total_values = values
                    break
            if total_index is None:
                continue

            current_label = ""
            non_current_label = ""
            current_values: list[Optional[float]] = []
            non_current_values: list[Optional[float]] = []
            for candidate_index in range(total_index + 1, min(total_index + 7, len(lines))):
                kind, label, values = _borrowings_note_row(lines[candidate_index], len(periods))
                if kind == "current" and not current_values and all(value is not None for value in values):
                    current_label, current_values = label, values
                elif kind == "non_current" and not non_current_values and all(value is not None for value in values):
                    non_current_label, non_current_values = label, values
            if not current_values or not non_current_values:
                continue

            note_unit = _borrowings_note_unit(
                "\n".join(lines[max(title_index, header_index - 2):total_index + 1]),
                document_unit,
            )
            rounding_tolerance = 0.0015 if note_unit == "millions" else 1.5
            valid_periods = {}
            for index, period in enumerate(periods):
                total = total_values[index]
                current = current_values[index]
                non_current = non_current_values[index]
                if total is None or current is None or non_current is None:
                    continue
                if not math.isclose(
                    abs(current) + abs(non_current),
                    abs(total),
                    rel_tol=0.0,
                    abs_tol=rounding_tolerance,
                ):
                    continue
                valid_periods[period] = {
                    "total": total,
                    "current": current,
                    "non_current": non_current,
                }
            if not valid_periods:
                continue

            # A note page can contain other dates after the debt table (for
            # example, a covenant paragraph beginning "As at 31 March ...").
            # Keep the debt schedule tied to the heading and table above its
            # total so those later dates cannot make the note period ambiguous.
            context_start = 0
            for candidate_index in range(title_index - 1, -1, -1):
                if _SOURCE_PERIOD_CLAUSE.search(lines[candidate_index]):
                    context_start = candidate_index
                    break
            period_context = "\n".join(lines[context_start:total_index + 1])
            period_labels = _source_period_labels(period_context, periods)
            schedules.append({
                "note": title_match.group("note"),
                "title": title_match.group("title"),
                "section": f"borrowings_note_{title_match.group('note').replace('.', '_')}",
                "source_page": page_index + 1,
                "periods": valid_periods,
                "period_labels": period_labels,
                "unit": note_unit,
                "total_label": total_label,
                "current_label": current_label,
                "non_current_label": non_current_label,
            })
    return schedules


def _apply_borrowings_note_schedules(
    parsed: dict,
    text_pages: list[str],
    confirmed_mappings: list[dict] | None = None,
) -> None:
    """Promote maturity splits only when a numbered note ties to one source line."""
    rows = parsed.get("rows")
    line_items = parsed.get("line_items")
    if not isinstance(rows, list) or not isinstance(line_items, list):
        return

    document_unit = str(parsed.get("unit") or "").lower()
    if document_unit not in _DEBT_UNIT_SCALE:
        return
    schedules = _extract_borrowings_note_schedules(text_pages, document_unit)
    if not schedules:
        return

    confirmed = {
        (str(item.get("section") or ""), _norm(item.get("raw_label") or "").replace(" ", "")): item.get("canonical_key")
        for item in (confirmed_mappings or [])
        if item.get("statement") == "bs"
    }
    matched_sources: set[tuple[int, str]] = set()
    applied_by_schedule: dict[int, dict[str, dict[str, object]]] = {}
    note_line_items: list[dict] = []
    document_rounding_tolerance = 0.0015 if document_unit == "millions" else 1.5

    for schedule_index, schedule in enumerate(schedules):
        expected_current = confirmed.get(
            (schedule["section"], _norm(schedule["current_label"]).replace(" ", "")),
            "short_term_debt",
        )
        expected_non_current = confirmed.get(
            (schedule["section"], _norm(schedule["non_current_label"]).replace(" ", "")),
            "long_term_debt",
        )
        if expected_current != "short_term_debt" or expected_non_current != "long_term_debt":
            continue

        conversion = _DEBT_UNIT_SCALE[schedule["unit"]] / _DEBT_UNIT_SCALE[document_unit]
        for note_period, note_values in schedule["periods"].items():
            note_period_identity = _period_identity(note_period)
            note_label = str(schedule["period_labels"].get(note_period) or note_period)
            note_total = float(note_values["total"]) * conversion
            candidates = []
            for item_index, item in enumerate(line_items):
                if (
                    str(item.get("statement") or "").lower() != "bs"
                    or item.get("canonical_key") not in {"debt_maturity_unspecified", "total_debt"}
                ):
                    continue
                values = item.get("values")
                if not isinstance(values, dict):
                    continue
                labels = item.get("period_labels") if isinstance(item.get("period_labels"), dict) else {}
                for item_period, raw_value in values.items():
                    if _period_identity(item_period) != note_period_identity or raw_value is None:
                        continue
                    source_label = str(labels.get(str(item_period)) or item_period)
                    if not financial_period_labels_compatible(
                        [{source_label}, {note_label}], str(item_period)
                    ):
                        continue
                    try:
                        source_value = float(raw_value)
                    except (TypeError, ValueError):
                        continue
                    if math.isclose(
                        abs(source_value),
                        abs(note_total),
                        rel_tol=0.0,
                        abs_tol=document_rounding_tolerance,
                    ):
                        candidates.append((item_index, str(item_period), source_value, source_label))

            if len(candidates) != 1:
                continue
            item_index, source_period, source_value, _source_label = candidates[0]
            if (item_index, source_period) in matched_sources:
                continue

            # This enrichment exists to disaggregate one otherwise-unclassified
            # balance-sheet line. If either maturity bucket is already present
            # for the same period, adding the note rows could count that debt a
            # second time, so leave this period untouched.
            existing_components = [
                row for row in rows
                if row.get("statement") == "bs"
                and row.get("canonical_key") in {"short_term_debt", "long_term_debt"}
            ]
            if any(
                (row.get("values") or {}).get(source_period) is not None
                for row in existing_components
            ):
                continue

            sign = -1.0 if source_value < 0 else 1.0
            current_value = sign * float(note_values["current"]) * conversion
            non_current_value = sign * float(note_values["non_current"]) * conversion
            applied_by_schedule.setdefault(schedule_index, {
                "short_term_debt": {}, "long_term_debt": {}, "total": {}, "period_labels": {},
            })
            applied_by_schedule[schedule_index]["short_term_debt"][source_period] = current_value
            applied_by_schedule[schedule_index]["long_term_debt"][source_period] = non_current_value
            applied_by_schedule[schedule_index]["total"][source_period] = float(note_values["total"]) * conversion
            applied_by_schedule[schedule_index]["period_labels"][source_period] = _source_label
            matched_sources.add((item_index, source_period))

    if not applied_by_schedule:
        return

    # The unclassified balance-sheet aggregate may contain more than one debt
    # line (for example, borrowings plus lease liabilities). Remove only the
    # source line whose amount tied to this note; retain every other component.
    if any(line_items[index].get("canonical_key") == "debt_maturity_unspecified" for index, _period in matched_sources):
        remaining_values: dict[str, float] = {}
        remaining_labels: dict[str, set[str]] = {}
        remaining_raw_labels = []
        for item_index, item in enumerate(line_items):
            if item.get("statement") != "bs" or item.get("canonical_key") != "debt_maturity_unspecified":
                continue
            values = item.get("values") if isinstance(item.get("values"), dict) else {}
            period_labels = item.get("period_labels") if isinstance(item.get("period_labels"), dict) else {}
            item_has_remaining_value = False
            for period, value in values.items():
                if value is None or (item_index, str(period)) in matched_sources:
                    continue
                try:
                    remaining_values[str(period)] = remaining_values.get(str(period), 0.0) + float(value)
                except (TypeError, ValueError):
                    continue
                remaining_labels.setdefault(str(period), set()).add(
                    str(period_labels.get(str(period)) or period)
                )
                item_has_remaining_value = True
            if item_has_remaining_value:
                remaining_raw_labels.append(str(item.get("raw_label") or ""))

        unspecified_row = next((row for row in rows if row.get("statement") == "bs" and row.get("canonical_key") == "debt_maturity_unspecified"), None)
        if unspecified_row:
            if remaining_values:
                unspecified_row["values"] = remaining_values
                unspecified_row["period_labels"] = {
                    period: next(iter(labels)) if len(labels) == 1 else "; ".join(sorted(labels))
                    for period, labels in remaining_labels.items()
                }
                unspecified_row["raw_label"] = "; ".join(dict.fromkeys(label for label in remaining_raw_labels if label))
            else:
                rows.remove(unspecified_row)

    # Add verified note splits to the canonical debt rows used by the report
    # and the balance-sheet / cash-flow model.
    for schedule_index, by_key in applied_by_schedule.items():
        schedule = schedules[schedule_index]
        for key, label_key in (("short_term_debt", "current_label"), ("long_term_debt", "non_current_label")):
            row = next((entry for entry in rows if entry.get("statement") == "bs" and entry.get("canonical_key") == key), None)
            if row is None:
                row = {
                    "statement": "bs", "canonical_key": key, "raw_label": "",
                    "values": {}, "period_labels": {}, "confidence": 0.70,
                }
                rows.append(row)
            values = row.setdefault("values", {})
            period_labels = row.setdefault("period_labels", {})
            for period, amount in by_key[key].items():
                values[period] = float(values.get(period) or 0.0) + amount
                source_label = str(
                    by_key.get("period_labels", {}).get(period)
                    or schedule["period_labels"].get(
                        next(note_period for note_period in schedule["periods"] if _period_identity(note_period) == _period_identity(period)),
                        period,
                    )
                )
                period_labels.setdefault(period, source_label)
            raw_label = str(schedule[label_key])
            existing_labels = [part.strip() for part in str(row.get("raw_label") or "").split(";") if part.strip()]
            if raw_label not in existing_labels:
                row["raw_label"] = "; ".join([*existing_labels, raw_label])

        current_values = by_key["short_term_debt"]
        non_current_values = by_key["long_term_debt"]
        total_values = by_key["total"]
        for key, label_key, values in (
            ("short_term_debt", "current_label", current_values),
            ("long_term_debt", "non_current_label", non_current_values),
            ("ignore", "total_label", total_values),
        ):
            if not values:
                continue
            note_line_items.append({
                "statement": "bs",
                "section": schedule["section"],
                "raw_label": str(schedule[label_key]),
                "source_page": schedule["source_page"],
                "values": dict(values),
                "period_labels": {
                    period: str(
                        by_key.get("period_labels", {}).get(period)
                        or next(
                            (schedule["period_labels"].get(note_period) or note_period
                             for note_period in schedule["periods"]
                             if _period_identity(note_period) == _period_identity(period)),
                            period,
                        )
                    )
                    for period in values
                },
                "canonical_key": key,
                "mapping_status": "suggested",
                "source_type": "borrowings_note_schedule",
            })

    line_items.extend(note_line_items)


def _match_row(label_norm: str, syns: dict[str, list[str]]) -> Optional[str]:
    """Match full labels before bounded variants, including missing PDF spaces.

    Arbitrary compact substring matching is unsafe: D&A becomes 'da' and
    matches TaxationAndAdjustments; 'rent' matches CurrentAssets.
    """
    best_key = None
    best_len = 0
    label_compact = label_norm.replace(" ", "")
    for key, synonyms in syns.items():
        for syn in synonyms:
            sn = _norm(syn)
            sn_compact = sn.replace(" ", "")
            exact = label_compact in {sn_compact, "total" + sn_compact}
            # Explicit, narrowly bounded suffixes cover Expense(s) variants.
            variant = label_compact in {
                sn_compact + suffix for suffix in ("expense", "expenses", "cost", "costs")
            }
            if exact or variant:
                if len(sn) > best_len:
                    best_len = len(sn)
                    best_key = key
    return best_key


_FINANCIAL_STATEMENT_HEADER_PATTERN = re.compile(
    r"statement of (?:comprehensive income|financial position|financial performance|cash flows?|profit)|"
    r"balance sheet|profit and loss|income statement",
    re.I,
)


_STATEMENT_SCOPE_PREFIX = re.compile(
    r"^(?:(?:group|consolidated|company|parent(?: company)?|separate|combined)\s+)+",
    re.I,
)

_STATEMENT_COLUMN_BREAK = "\n[[ACCOUNTIQ STATEMENT COLUMN BREAK]]\n"


def _expand_statement_columns(pages: list[str]) -> tuple[list[str], list[int]]:
    """Expand PDF pages that ingestion has split into independent columns.

    The parallel text pages retain their original PDF page number so source
    citations do not drift when a page contributes two statement columns.
    """
    expanded: list[str] = []
    source_page_numbers: list[int] = []
    for source_page_number, page in enumerate(pages, start=1):
        parts = str(page or "").split(_STATEMENT_COLUMN_BREAK)
        expanded.extend(parts)
        source_page_numbers.extend([source_page_number] * len(parts))
    return expanded, source_page_numbers


def _heading_matches_lines(lines: list[str], headings: tuple[str, ...]) -> bool:
    """Match statement titles that PDF text extraction wraps across lines."""
    return _heading_match_width(lines, headings) is not None


def _heading_match_width(lines: list[str], headings: tuple[str, ...]) -> int | None:
    """Return the line count used by the first exact or wrapped title match."""
    for start in range(len(lines)):
        for width in range(1, min(3, len(lines) - start) + 1):
            if _is_statement_heading(" ".join(lines[start:start + width]), headings):
                return width
    return None


def _is_statement_heading(line: str, headings: tuple[str, ...]) -> bool:
    """Recognize a formal statement title with an optional entity-scope prefix."""
    raw_line = re.sub(r"\s+", " ", str(line or "")).strip()
    normalized_line = _STATEMENT_SCOPE_PREFIX.sub("", raw_line.lower())

    def matches(candidate: str) -> bool:
        for heading in headings:
            normalized_heading = re.sub(r"\s+", " ", heading).strip().lower()
            if candidate.replace(" ", "") == normalized_heading.replace(" ", ""):
                return True
            escaped = re.escape(normalized_heading).replace(r"\ ", r"\s+")
            if re.match(
                rf"^{escaped}(?:\s*$|\s*[:(]|\s+(?:for|as|year|period)\b)",
                candidate,
                re.I,
            ):
                return True
        return False

    if matches(normalized_line):
        return True

    # Tesseract occasionally joins a low-confidence, distant page-logo mark
    # onto a complete statement title (for example, "... Profit or Loss ALN").
    # Ignore only a short all-caps suffix while identifying the page heading;
    # retain the original OCR text for row values and source review.
    artifact = re.fullmatch(r"(.+?)\s+([A-Z]{2,3})", raw_line)
    if artifact and artifact.group(2) not in {"NZD", "AUD", "USD"}:
        candidate = _STATEMENT_SCOPE_PREFIX.sub("", artifact.group(1).lower())
        return matches(candidate)
    return False


def _statement_scope(line: str) -> str:
    match = _STATEMENT_SCOPE_PREFIX.match(re.sub(r"\s+", " ", str(line or "")).strip())
    if not match:
        return "unspecified"
    prefix = match.group(0).strip().lower()
    return "company" if prefix in {"company", "parent", "parent company", "separate"} else "group"


def _is_restatement_schedule(page_text: str) -> bool:
    compact = re.sub(r"[^a-z0-9]", "", str(page_text or "").lower())
    return all(marker in compact for marker in ("previouslyreported", "adjustment", "restated"))


def _financial_statement_header_contexts(
    text_pages: list[str], *, lines_before: int = 1, lines_after: int = 4
) -> list[str]:
    """Return local text around every financial-statement heading in a file."""
    contexts: list[str] = []
    headings = tuple(dict.fromkeys(
        (*_statement_headings(PNL_SYNS), *_statement_headings(BS_SYNS),
         *_statement_headings(CF_SYNS), *_statement_headings(CF_RECON_SYNS))
    ))
    for page in text_pages:
        lines = page.splitlines()
        for index in range(len(lines)):
            width = _heading_match_width(lines[index:index + 3], headings)
            if width is not None:
                contexts.append(
                    "\n".join(
                        lines[max(0, index - lines_before):min(len(lines), index + width + lines_after)]
                    )
                )
    return contexts


def _detect_financial_unit_scale(text_pages: list[str]) -> tuple[str | None, bool]:
    """Return a scale only when statement text supports one consistent basis.

    Absence of a thousands/millions marker does not prove that figures are in
    whole currency units. Callers must retain that uncertainty for owner
    review instead of silently multiplying source values by one.
    """
    contexts = _financial_statement_header_contexts(
        text_pages, lines_before=1, lines_after=4
    )

    unit_patterns = {
        "whole": re.compile(r"\bwhole\b.{0,16}\b(?:currency\s+)?(?:units?|dollars?)\b", re.I),
        "millions": re.compile(r"(?:\$\s*(?:m|million|millions)\b|\bin\s+millions?\b)", re.I),
        "thousands": re.compile(
            r"(?:\$\s*(?:['’`´]\s*)?0{3}(?:s\b|\b)|\bin\s+thousands?(?:\s+of\s+(?:dollars?|NZD|AUD|USD))?\b)",
            re.I,
        ),
    }
    context_units = [
        {
            unit
            for unit, pattern in unit_patterns.items()
            if pattern.search(context)
        }
        for context in contexts
    ]
    # Narrative notes can repeat a statement title (for example, a note that
    # starts "Statement of cash flows") without repeating its table's unit
    # header. Ignore only those unmarked duplicate contexts when another
    # context for the same statement type carries an explicit unit. An
    # unmarked statement type still keeps the overall scale uncertain, and
    # conflicting explicit units still remain a conflict.
    statement_headings = {
        "pnl": _statement_headings(PNL_SYNS),
        "bs": _statement_headings(BS_SYNS),
        "cf": (*_statement_headings(CF_SYNS), *_statement_headings(CF_RECON_SYNS)),
    }
    context_types: list[str | None] = []
    for context in contexts:
        lines = context.splitlines()
        statement_type = next(
            (
                kind
                for kind, headings in statement_headings.items()
                if _heading_matches_lines(lines, headings)
            ),
            None,
        )
        context_types.append(statement_type)
    marked_types = {
        statement_type
        for statement_type, units in zip(context_types, context_units)
        if statement_type is not None and units
    }
    effective_context_units = [
        units
        for statement_type, units in zip(context_types, context_units)
        if units or statement_type not in marked_types
    ]
    explicit_units = set().union(*effective_context_units) if effective_context_units else set()
    combined = "\n".join(text_pages)
    # Some accounting PDFs have a text layer with every word concatenated.
    # Match only explicit report-wide rounding declarations after removing
    # separators; do not use compact substring matching for arbitrary text.
    compact = re.sub(r"[^a-z0-9]", "", combined.lower())
    compact_thousand_rounding = bool(re.search(
        r"(?:all)?(?:values|figures|amounts)are(?:rounded|rounding)tothenearestthousands?(?:except|unless|$)",
        compact,
    ))
    compact_whole_rounding = bool(re.search(
        r"(?:all)?(?:values|figures|amounts)are(?:rounded|rounding)tothenearest(?:nzd|nz|dollars?)(?:except|unless|$)",
        compact,
    ))
    has_report_wide_rounding = bool(
        re.search(r"\b(?:rounded|rounding)\s+to\s+the\s+nearest\s+thousands?\b", combined, re.I)
    ) or compact_thousand_rounding
    has_whole_dollar_rounding = bool(
        re.search(r"\b(?:rounded|rounding)\s+to\s+the\s+nearest\s+(?:NZ\s*\$(?!\w)|NZD\b|dollars?\b)", combined, re.I)
    ) or compact_whole_rounding
    # OCR can read the dollar sign in an explicit NZD presentation note as S.
    # Accept this only alongside the full currency declaration and an all-values
    # rounding statement. Explicit statement-header scales still take part in
    # the conflict check below.
    if not has_whole_dollar_rounding:
        nz_presentation = re.search(
            r"\bpresented\s+in\s+New\s+Zealand\s+dollars\b", combined, re.I
        )
        nz_ocr_rounding = re.search(
            r"\ball\s+(?:values|figures|amounts)\s+are\s+rounded\s+to\s+the\s+nearest\s+NZS\s*,\s*except\s+when\s+otherwise\s+indicated\b",
            combined, re.I,
        )
        has_whole_dollar_rounding = bool(nz_presentation and nz_ocr_rounding)
    if has_report_wide_rounding:
        explicit_units.add("thousands")
    if has_whole_dollar_rounding:
        explicit_units.add("whole")
    if len(explicit_units) > 1:
        return None, True
    if not (has_report_wide_rounding or has_whole_dollar_rounding) and explicit_units and any(not units for units in effective_context_units):
        return None, False
    if not explicit_units:
        return None, False
    return next(iter(explicit_units)), False


def _detect_currency_and_unit(text_pages: list[str]) -> tuple[str | None, str | None, bool]:
    """Prefer stated reporting currency and financial-statement unit evidence.

    Foreign currencies commonly appear in notes even when consolidated
    statements use NZD. Currency evidence is read from the report's presentation
    currency declaration first, then from statement headers.
    """
    combined = "\n".join(text_pages)
    declarations = [
        ("NZD", re.compile(
            r"(?:presented|reported|expressed)\s+in\s+(?:(?:whole|hundreds?|thousands?|millions?)\s+of\s+)?(?:new\s+zealand\s+dollars?|NZ\s+dollars?|NZD)\b|"
            r"\bpresentation\s+currency\s+(?:is|:)\s*(?:NZD|NZ\s+dollars?|new\s+zealand\s+dollars?)\b|"
            r"\b(?:all\s+)?(?:values|figures|amounts)\s+(?:are\s+)?(?:stated\s+|expressed\s+)?(?:in\s+)?(?:NZD|NZ\s+dollars?|new\s+zealand\s+dollars?)\b",
            re.I,
        )),
        ("AUD", re.compile(
            r"(?:presented|reported|expressed)\s+in\s+(?:australian\s+dollars?|AUD)\b|"
            r"\bpresentation\s+currency\s+(?:is|:)\s*(?:AUD|australian\s+dollars?)\b|"
            r"\b(?:all\s+)?(?:values|figures|amounts)\s+(?:are\s+)?(?:stated\s+|expressed\s+)?(?:in\s+)?(?:AUD|australian\s+dollars?)\b",
            re.I,
        )),
        ("USD", re.compile(
            r"(?:presented|reported|expressed)\s+in\s+(?:US\s+dollars?|USD)\b|"
            r"\bpresentation\s+currency\s+(?:is|:)\s*(?:USD|US\s+dollars?)\b|"
            r"\b(?:all\s+)?(?:values|figures|amounts)\s+(?:are\s+)?(?:stated\s+|expressed\s+)?(?:in\s+)?(?:USD|US\s+dollars?)\b",
            re.I,
        )),
    ]
    declared = [
        (match.start(), currency)
        for currency, pattern in declarations
        for match in pattern.finditer(combined)
    ]
    declared_currencies = {currency for _, currency in declared}
    # PyMuPDF/pdfplumber can return accounting statement text without spaces
    # between words. Recognize explicit reporting-currency declarations in
    # that representation while keeping the accepted phrases narrow.
    compact = re.sub(r"[^a-z0-9]", "", combined.lower())
    if "presentedinnewzealandnz" in compact:
        declared_currencies.add("NZD")
    if "presentedinaustraliandollarsaud" in compact:
        declared_currencies.add("AUD")
    if "presentedinusdollarsusd" in compact:
        declared_currencies.add("USD")

    currency_headers = _financial_statement_header_contexts(
        text_pages, lines_before=1, lines_after=3
    )
    marker_patterns = {
        "NZD": re.compile(r"(?:\bNZD\b|NZ\s*\$|\$\s*NZD|new\s+zealand\s+dollars?|NZ\s+dollars?)", re.I),
        "AUD": re.compile(r"(?:\bAUD\b|A\s*\$|\$\s*AUD|australian\s+dollars?)", re.I),
        "USD": re.compile(r"(?:\bUSD\b|US\s*\$|\$\s*USD|US\s+dollars?)", re.I),
    }
    header_currencies = {
        currency
        for header in currency_headers
        for currency, pattern in marker_patterns.items()
        if pattern.search(header)
    }
    all_explicit_currencies = declared_currencies | header_currencies
    currency_conflict = len(all_explicit_currencies) > 1
    currency = next(iter(all_explicit_currencies)) if len(all_explicit_currencies) == 1 else None

    unit, _unit_conflict = _detect_financial_unit_scale(text_pages)
    return currency, unit, currency_conflict


# ---------------------------------------------------------------------------
# Score pages to find P&L and BS pages
# ---------------------------------------------------------------------------

def _score_page(page_text: str, syns: dict) -> int:
    score = 0
    nums = _extract_numbers(page_text)
    if not any(v is not None and abs(v) >= 1000 for v in nums):
        return 0
    for line in page_text.split('\n'):
        ln = _norm(line)
        label = _account_label(line)
        if _match_row(_norm(label), syns):
            score += 1
    return score


# ---------------------------------------------------------------------------
# Core extraction
# ---------------------------------------------------------------------------

def _statement_headings(syns: dict[str, list[str]]) -> tuple[str, ...]:
    """Return headings that identify pages belonging to a statement."""
    if syns is PNL_SYNS:
        return (
            "statement of profit or loss",
            "statement of profit and loss",
            "statement of comprehensive income",
            "profit and loss",
            "profit loss",
            "income statement",
            "statement of operations",
            "statement of financial performance",
        )
    if syns is BS_SYNS:
        return (
            "balance sheet",
            "statement of financial position",
            "financial position",
        )
    if syns is CF_SYNS:
        return (
            "statement of cash flows",
            "statement of cash flow",
            "cash flow statement",
            "cash flows statement",
        )
    if syns is CF_RECON_SYNS:
        return (
            "reconciliation of the profit/(loss) for the year with the net cash from operating activities",
            "reconciliation of the profit for the year with the net cash from operating activities",
            "reconciliation of profit after tax with net cash flow from operating activities",
            "reconciliation of profit after taxation with net cash flow from operating activities",
            "reconciliation of profit before tax with net cash flow from operating activities",
            "reconciliation of profit for the year with net cash flow from operating activities",
            "reconciliation of profit after tax to net cash flow from operating activities",
            "reconciliation of profit before tax to net cash flow from operating activities",
        )
    return ()


def _extract_statement(
    pages: list[str], syns: dict[str, list[str]], *,
    statement: str = "", confirmed_mappings: list[dict] | None = None,
    line_items: list[dict] | None = None, provenance: dict | None = None,
    source_periods: dict[tuple[str, str, str], str] | None = None,
    source_page_numbers: list[int] | None = None,
) -> dict:
    """
    Find statement pages, extract values, return:
    { canonical_key: { period: value } }
    """
    source_page_numbers = source_page_numbers or list(range(1, len(pages) + 1))
    # Score all pages
    scores = [_score_page(p, syns) for p in pages]
    if not scores:
        return {}
    best_idx = max(range(len(scores)), key=lambda i: scores[i]) if scores else 0

    headings = _statement_headings(syns)
    heading_candidates = [
        (index, line, _statement_scope(line))
        for index, page in enumerate(pages)
        if not _is_restatement_schedule(page)
        if _heading_matches_lines(page.splitlines()[:10], headings)
        for line in [next(
            (candidate for candidate in page.splitlines()[:10]
             if _is_statement_heading(candidate, headings)),
            next((" ".join(page.splitlines()[start:start + width])
                  for start in range(min(10, len(page.splitlines())))
                  for width in range(2, min(3, len(page.splitlines()) - start) + 1)
                  if _is_statement_heading(" ".join(page.splitlines()[start:start + width]), headings)),
                 ""),
        )]
    ]
    available_scopes = {scope for _, _, scope in heading_candidates}
    preferred_scope = (
        "group" if "group" in available_scopes
        else "company" if "company" in available_scopes
        else "unspecified"
    )
    heading_pages = [
        index for index, _line, scope in heading_candidates
        if scope == preferred_scope or preferred_scope == "unspecified"
    ]
    heading_pages = list(dict.fromkeys(heading_pages))
    if not heading_pages and scores[best_idx] < 2:
        return {}
    selected_page_indexes = heading_pages or [best_idx]
    selected_pages = [pages[i] for i in selected_page_indexes]

    periods = _detect_periods("\n".join(selected_pages), statement=statement)
    if not periods:
        return {}

    n_cols = len(periods)
    rows: dict[str, dict[str, Optional[float]]] = {k: {} for k in syns}
    sum_totals: dict[str, dict[str, float]] = {}
    row_period_labels: dict[tuple[str, str], set[str]] = {}
    section = ""
    confirmed = {
        (item.get("section", ""), _norm(item["raw_label"]).replace(" ", "")): item["canonical_key"]
        for item in (confirmed_mappings or []) if item["statement"] == statement
    }
    section_headers = {
        "currentassets": "current_assets", "noncurrentassets": "noncurrent_assets",
        "currentliabilities": "current_liabilities", "noncurrentliabilities": "noncurrent_liabilities",
        # A generic Assets/Liabilities heading does not establish maturity or
        # liquidity. The block can be assigned only when the statement prints
        # the relevant non-current subtotal; explicit current/non-current
        # headings continue to take precedence.
        "assets": "assets",
        "liabilities": "liabilities",
        "equity": "equity", "tradingincome": "trading_income", "otherincome": "other_income",
        "costofsales": "cost_of_sales", "expenses": "expenses", "operatingexpenses": "expenses",
    }
    has_noncurrent_assets_subtotal = any(
        _norm(_account_label(line)).replace(" ", "")
        in {"totalnoncurrentassets", "totalnoncurrentasset"}
        for page in selected_pages
        for line in page.splitlines()
    )
    has_noncurrent_liabilities_subtotal = any(
        _norm(_account_label(line)).replace(" ", "")
        in {"totalnoncurrentliabilities", "totalnoncurrentliability", "totalnoncurrentliab"}
        for page in selected_pages
        for line in page.splitlines()
    )
    has_explicit_operating_expenses = statement == "pnl" and any(
        _norm(_account_label(line)).replace(" ", "")
        in {"operatingexpenses", "totaloperatingexpenses"}
        for page in selected_pages
        for line in page.splitlines()
    )

    previous_source_page_number: int | None = None
    previous_page_periods: list[str] = []
    previous_page_source_periods: dict[str, str] = {}
    for page_index, page in zip(selected_page_indexes, selected_pages):
        source_page_number = source_page_numbers[page_index]
        page_periods = _detect_periods(page, statement=statement) or periods
        if (
            previous_source_page_number is not None
            and source_page_number == previous_source_page_number + 1
            and len(page_periods) != len(periods)
            and len(previous_page_periods) == len(periods)
            and len(_period_column_headers(page)[0]) < len(periods)
            and not (
                page_periods and page_periods[0] != previous_page_periods[0]
                and _SOURCE_PERIOD_CLAUSE.search(page)
                and _heading_matches_lines(page.splitlines()[:10], headings)
            )
        ):
            # Continuations often print only a signing date below the table.
            # Retain preceding columns unless a repeated statement heading
            # explicitly introduces a different reporting year.
            page_periods = list(previous_page_periods)
        if (
            len(page_periods) == len(periods)
            and any(str(period).startswith("ASAT:") for period in periods)
            and not any(str(period).startswith("ASAT:") for period in page_periods)
        ):
            page_periods = periods
        page_source_periods = _source_period_labels(
            page, page_periods, statement=statement
        )
        if (
            previous_source_page_number is not None
            and source_page_number == previous_source_page_number + 1
            and page_periods == previous_page_periods
        ):
            for period in page_periods:
                current_label = page_source_periods.get(str(period), str(period))
                previous_label = previous_page_source_periods.get(str(period), str(period))
                if (
                    current_label == str(period)
                    and not previous_label.lower().startswith("mixed source periods:")
                    and re.search(_SOURCE_DATE, previous_label, re.IGNORECASE)
                ):
                    page_source_periods[str(period)] = previous_label

        previous_source_page_number = source_page_number
        previous_page_periods = list(page_periods)
        previous_page_source_periods = dict(page_source_periods)
        n_cols = len(page_periods)
        has_notes_column = _has_notes_column(page)
        percentage_columns = any(
            len(re.findall(r'\b20\d{2}\b', line)) >= n_cols and line.count('%') >= n_cols
            for line in page.splitlines()
        )
        # Repair observed statement-label wraps only when their exact
        # continuation word follows; leave other line breaks separate.
        parse_page = re.sub(
            r"(?m)^(\s*Imputed interest (?:charge|income) on refundable accommodation)(?:\s+\d{1,2})?\s*\n\s*(deposits\b[^\n]*)",
            r"\1 \2",
            page,
            flags=re.I,
        )
        parse_page = re.sub(
            r"(?m)^(\s*Profit/\(loss\) before income tax and fair-value)\s*\n\s*(movements\b[^\n]*)",
            r"\1 \2",
            parse_page,
            flags=re.I,
        )
        parse_page = re.sub(
            r'(?m)^et Profit\s*\(Loss\)\s*Before\s*\nN\s*',
            'Net Profit (Loss) Before\n', parse_page,
        )
        parse_page = re.sub(
            r'(Net Profit\s*\(Loss\)\s*Before)([^\n]*)\n\s*(Taxation|Tax)\b',
            r'\1 \3\2', parse_page, flags=re.I,
        )
        parse_page = re.sub(
            r'(Net Profit\s*\(Loss\)\s*Before)\s*\n([\d,%.()\-\u2013\u2014 \t]+)\n\s*(Taxation|Tax)\b',
            r'\1 \3 \2', parse_page, flags=re.I,
        )
        # Repair a decimal-looking thousands separator only when the exact
        # comma-formatted amount also appears on the same source page.
        parse_page = re.sub(
            r'(?<![\d.])(\d{1,3})\.(\d{3})(?!\d)',
            lambda m: m[1] + ',' + m[2] if re.search(
                r'(?<!\d)' + re.escape(m[1] + ',' + m[2]) + r'(?!\d)', page
            ) else m[0], parse_page,
        )
        for line in parse_page.split('\n'):
            clean = line.strip()
            if not clean:
                continue
            compact = _norm(clean).replace(" ", "")
            # Scanner speckle sometimes becomes a run of identical letters on
            # otherwise standalone section headings (e.g. CurrentAssets ee ee).
            for header in section_headers:
                suffix = compact[len(header):] if compact.startswith(header) else ""
                if suffix and re.fullmatch(r'([a-z])\1{1,5}', suffix):
                    compact = header
                    break
            if compact in section_headers:
                section = section_headers[compact]
                if statement == "bs" and compact == "assets" and has_noncurrent_assets_subtotal:
                    section = "noncurrent_assets"
                elif statement == "bs" and compact == "liabilities" and has_noncurrent_liabilities_subtotal:
                    section = "noncurrent_liabilities"
                continue
            # Strip trailing numbers to get label
            label_only = _account_label(clean)
            if label_only.endswith('%'):
                continue
            label_norm = _norm(label_only or clean)
            if not label_norm:
                continue

            original_key = _match_row(label_norm, syns)
            if (
                statement == "pnl"
                and label_norm.replace(" ", "") == "totalexpenses"
                and not has_explicit_operating_expenses
            ):
                # Preserve legacy SME handling when this is the only
                # statement-wide expense caption. If an explicit operating
                # subtotal exists alongside it, the separate aggregate has
                # its own canonical key and cannot overwrite the subtotal.
                original_key = "operating_expenses"
            if statement == "bs" and label_norm.replace(" ", "") in {
                "otherassets", "prepayments", "otherreceivables",
                "sundryreceivables", "derivatives", "taxreceivable", "deferredtaxasset",
                "accruedincome", "contractassets", "investments",
            }:
                # These descriptions do not establish liquidity by themselves.
                # Use the statement's current/non-current section when printed;
                # otherwise require the reviewer to classify the source line.
                if section == "current_assets":
                    original_key = "other_current_assets"
                elif section == "noncurrent_assets":
                    original_key = "other_noncurrent_assets"
                else:
                    original_key = None
            if statement == "bs" and label_norm.replace(" ", "") == "termdepositscustomerfunds":
                original_key = (
                    "customer_funds_current_deposits" if section == "current_assets"
                    else "customer_funds_noncurrent_deposits" if section == "noncurrent_assets"
                    else None
                )
            if statement == "bs" and label_norm.replace(" ", "") in {
                "otherliabilities", "accruedliabilities", "accruedexpenses",
                "employeeentitlements", "provisions", "deferredrevenue",
                "contractliabilities",
            }:
                # Generic liability captions also need section context before
                # they can be used in current-liability and coverage analysis.
                if section == "current_liabilities":
                    original_key = "other_current_liab"
                elif section == "noncurrent_liabilities":
                    original_key = "other_noncurrent_liab"
                else:
                    original_key = None
            if statement == "bs" and label_norm.replace(" ", "") == "derivatives":
                if section == "current_liabilities":
                    original_key = "other_current_liab"
                elif section == "noncurrent_liabilities":
                    original_key = "other_noncurrent_liab"
            if (
                statement == "bs"
                and label_norm.replace(" ", "") in {"tradeandotherpayables", "tradeandotherpayable"}
                and section == "noncurrent_liabilities"
            ):
                # Preserve the source caption in evidence while keeping a
                # non-current payable out of current working-capital buckets.
                original_key = "other_noncurrent_liab"
            if statement == "bs" and original_key == "debt_maturity_unspecified":
                # A generic debt label carries no maturity by itself. Use an
                # explicit current/non-current statement section only when it
                # supplies that classification; liquidity-based layouts stay
                # as total debt with maturity unspecified.
                if section == "current_liabilities":
                    original_key = "short_term_debt"
                elif section == "noncurrent_liabilities":
                    original_key = "long_term_debt"
            mapping_key = (section, label_norm.replace(" ", ""))
            was_confirmed = mapping_key in confirmed
            key = confirmed.get(mapping_key, original_key)

            amount_text = clean[len(label_only):]
            nums = _account_numbers(amount_text, n_cols, percentage_columns)
            if (
                has_notes_column
                and not percentage_columns
                and len(nums) == n_cols
                and _starts_with_note_reference(amount_text)
            ):
                # With an explicit Notes column, N values can mean one note
                # number followed by N-1 reported periods when one period is
                # blank. Preserve that missing cell instead of promoting the
                # footnote number into a financial amount.
                nums = [None, *nums[1:]]
            if not nums:
                continue
            # Date/column headings and footer prose are not account lines.
            label_compact = label_norm.replace(" ", "")
            currency_period_heading = bool(re.search(
                r"\b(?:NZD|NZ\s*dollars?|AUD|A\$|Australian\s+dollars?|USD|US\s*dollars?)\b.*"
                r"\b(?:year|period)\s+ended\b",
                label_only,
                re.I,
            ))
            if (
                not re.search(r'[a-z]', label_norm)
                or currency_period_heading
                or label_compact.startswith((
                    "notes", "page", "financialstatements", "yearended", "fortheyearended",
                    "fortheperiodended", "asat", "profitandloss", "incomestatement",
                    "balancesheet", "statementoffinancialposition",
                ))
                or re.match(r'^\W*\d{1,2}\s*(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)', clean, re.I)
                or re.match(r'^[\d.]+\s*(?:AUD|USD|NZD)\b', clean)
            ):
                continue

            # Take the last N columns
            cols = nums[-n_cols:] if len(nums) >= n_cols else nums

            # Pad left with None if fewer cols than periods
            while len(cols) < n_cols:
                cols = [None] + cols

            # Zero and small amounts are financial evidence too.
            real_vals = [v for v in cols if v is not None]
            if not real_vals:
                continue

            if line_items is not None:
                line_items.append({
                    "statement": statement, "section": section,
                    "raw_label": label_only, "source_page": source_page_number,
                    "values": dict(zip(page_periods, cols)), "canonical_key": key,
                    "period_labels": page_source_periods,
                    "mapping_status": "confirmed" if was_confirmed else ("suggested" if key else "unmapped"),
                })
            if not key or key == "ignore":
                continue

            for i, period in enumerate(page_periods):
                if i < len(cols) and cols[i] is not None:
                    row_period_labels.setdefault((key, period), set()).add(
                        page_source_periods.get(period, period)
                    )

            label_compact = label_norm.replace(" ", "")
            is_total = label_compact.startswith("total") or label_compact in SUM_TOTAL_LABELS.get(key, set())
            # A confirmed lender-specific subtotal is a component of debt;
            # only a recognised overall total replaces its category.
            if key in SUM_KEYS and is_total and original_key == key:
                # Prefer an explicit total over its detail rows regardless of
                # whether OCR places that total before or after the components.
                for i, period in enumerate(page_periods):
                    if i < len(cols) and cols[i] is not None:
                        sum_totals.setdefault(key, {})[period] = cols[i]
            elif key in SUM_KEYS:
                # Accumulate
                for i, period in enumerate(page_periods):
                    if i < len(cols) and cols[i] is not None:
                        rows[key][period] = (rows[key].get(period) or 0) + cols[i]
            else:
                # Last-match for totals, first-match otherwise
                existing = rows[key]
                for i, period in enumerate(page_periods):
                    if is_total or period not in existing:
                        if i < len(cols):
                            rows[key][period] = cols[i]
            if provenance is not None:
                provenance.setdefault((statement, key), []).append(label_only)

            if (
                statement == "bs"
                and label_compact in {"totalnoncurrentassets", "totalnoncurrentasset"}
            ):
                section = "current_assets"
            if (
                statement == "bs"
                and label_compact in {"totalnoncurrentliabilities", "totalnoncurrentliab"}
            ):
                # Some audited layouts omit a separate current-liabilities
                # heading. The explicit non-current subtotal closes that
                # block, so subsequent components belong to current liabilities.
                section = "current_liabilities"

    for key, totals in sum_totals.items():
        rows[key].update(totals)

    if source_periods is not None:
        for key, values in rows.items():
            for period in values:
                labels = row_period_labels.get((key, period), set())
                if len(labels) == 1:
                    source_periods[(statement, key, period)] = next(iter(labels))
                elif labels:
                    source_periods[(statement, key, period)] = (
                        "Mixed source periods: " + "; ".join(sorted(labels))
                    )
                else:
                    source_periods[(statement, key, period)] = period

    return {k: v for k, v in rows.items() if v}


def _append_conflicting_source_line_rows(rows: list[dict], line_items: list[dict]) -> list[dict]:
    """Keep conflicting non-aggregated source captions visible to reconciliation.

    The statement reader retains every source caption in ``line_items`` but
    normally collapses aliases such as "Profit before tax" and "Net profit
    before tax" into one canonical row. If those captions carry different
    values for the same period, retaining only the selected value would hide a
    source conflict from the report safeguards. Preserve each differing line
    as an additional canonical row; reconciliation will withhold the figure
    until the owner reviews the source lines.
    """
    canonical_rows = {
        (str(row.get("statement") or ""), str(row.get("canonical_key") or "")): row
        for row in rows
        if isinstance(row, dict)
    }
    conflicting_rows: list[dict] = []
    for item in line_items:
        if not isinstance(item, dict):
            continue
        statement = str(item.get("statement") or "")
        key = str(item.get("canonical_key") or "")
        if not key or key == "ignore" or key in SUM_KEYS:
            continue
        canonical = canonical_rows.get((statement, key))
        source_values = item.get("values")
        if canonical is None or not isinstance(source_values, dict):
            continue

        canonical_values = canonical.get("values")
        if not isinstance(canonical_values, dict):
            continue
        different_values: dict[str, float] = {}
        for period, source_value in source_values.items():
            if source_value is None or period not in canonical_values:
                continue
            try:
                source_amount = float(source_value)
                canonical_amount = float(canonical_values[period])
            except (TypeError, ValueError):
                continue
            if not math.isfinite(source_amount) or not math.isfinite(canonical_amount):
                continue
            if not math.isclose(source_amount, canonical_amount, rel_tol=1e-9, abs_tol=0.01):
                different_values[str(period)] = source_amount

        if different_values:
            source_period_labels = item.get("period_labels")
            source_period_labels = source_period_labels if isinstance(source_period_labels, dict) else {}
            conflicting_rows.append({
                "statement": statement,
                "canonical_key": key,
                "raw_label": str(item.get("raw_label") or key.replace("_", " ")),
                "values": different_values,
                "period_labels": {
                    period: source_period_labels.get(period, period)
                    for period in different_values
                },
                "confidence": 0.70,
            })

    return [*rows, *conflicting_rows]


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def rule_based_extract(text_pages: list[str], confirmed_mappings: list[dict] | None = None) -> dict:
    """
    Run rule-based extraction on all pages.
    Returns a dict shaped like the live extraction response.
    """
    # Keep the metadata periods aligned with values actually extracted from
    # financial statements. Company history charts and notes can mention older
    # years before the current statements in document order.
    combined = "\n".join(text_pages)

    statement_pages, source_page_numbers = _expand_statement_columns(text_pages)

    # Extract P&L, balance sheet and cash-flow statements
    line_items: list[dict] = []
    provenance: dict = {}
    source_periods: dict[tuple[str, str, str], str] = {}
    pnl_data = _extract_statement(statement_pages, PNL_SYNS, statement="pnl", confirmed_mappings=confirmed_mappings, line_items=line_items, provenance=provenance, source_periods=source_periods, source_page_numbers=source_page_numbers)
    bs_data  = _extract_statement(statement_pages, BS_SYNS, statement="bs", confirmed_mappings=confirmed_mappings, line_items=line_items, provenance=provenance, source_periods=source_periods, source_page_numbers=source_page_numbers)
    cf_data  = _extract_statement(statement_pages, CF_SYNS, statement="cf", confirmed_mappings=confirmed_mappings, line_items=line_items, provenance=provenance, source_periods=source_periods, source_page_numbers=source_page_numbers)
    cf_reconciliation_data = _extract_statement(
        statement_pages, CF_RECON_SYNS, statement="cf",
        confirmed_mappings=confirmed_mappings, line_items=line_items,
        provenance=provenance, source_periods=source_periods,
        source_page_numbers=source_page_numbers,
    )

    row_periods = {
        period
        for statement_data in (pnl_data, bs_data, cf_data, cf_reconciliation_data)
        for values in statement_data.values()
        for period in values
    }
    periods = sorted(
        row_periods,
        key=lambda period: (
            int(re.search(r"(?:19|20)\d{2}", str(period)).group(0))
            if re.search(r"(?:19|20)\d{2}", str(period)) else -1,
            0 if str(period).startswith("ASAT:") else 1,
            str(period),
        ),
        reverse=True,
    ) if row_periods else _detect_periods(combined)

    currency, unit, currency_conflict = _detect_currency_and_unit(text_pages)
    _detected_unit, unit_conflict = _detect_financial_unit_scale(text_pages)

    rows = []
    for key, vals in pnl_data.items():
        if vals:
            rows.append({
                "statement":     "pnl",
                "canonical_key": key,
                "raw_label":     "; ".join(dict.fromkeys(provenance.get(("pnl", key), [key.replace("_", " ")]))),
                "values":        vals,
                "period_labels": {period: source_periods.get(("pnl", key, period), period) for period in vals},
                "confidence":    0.70,
            })
    for key, vals in bs_data.items():
        if vals:
            rows.append({
                "statement":     "bs",
                "canonical_key": key,
                "raw_label":     "; ".join(dict.fromkeys(provenance.get(("bs", key), [key.replace("_", " ")]))),
                "values":        vals,
                "period_labels": {period: source_periods.get(("bs", key, period), period) for period in vals},
                "confidence":    0.70,
            })
    for key, vals in cf_data.items():
        if vals:
            rows.append({
                "statement":     "cf",
                "canonical_key": key,
                "raw_label":     "; ".join(dict.fromkeys(provenance.get(("cf", key), [key.replace("_", " ")]))),
                "values":        vals,
                "period_labels": {period: source_periods.get(("cf", key, period), period) for period in vals},
                "confidence":    0.70,
            })
    for key, vals in cf_reconciliation_data.items():
        if vals:
            rows.append({
                "statement":     "cf",
                "canonical_key": key,
                "raw_label":     "; ".join(dict.fromkeys(provenance.get(("cf", key), [key.replace("_", " ")]))),
                "values":        vals,
                "period_labels": {period: source_periods.get(("cf", key, period), period) for period in vals},
                "confidence":    0.70,
            })

    parsed = {
        "periods":           periods,
        "currency":          currency,
        "currency_conflict": currency_conflict,
        "unit":              unit,
        "source_unit":       unit,
        "unit_conflict":     unit_conflict,
        "rows":              rows,
        "line_items":        line_items,
        "extraction_notes":  "Rule-based deterministic extraction with no commercial AI provider. Review the extracted figures and source statements before relying on a report.",
    }
    parsed["rows"] = _append_conflicting_source_line_rows(rows, line_items)
    _apply_borrowings_note_schedules(parsed, text_pages, confirmed_mappings=confirmed_mappings)
    return parsed
