"""Reconcile financial rows selected from one or more uploaded statements.

The wizard permits a user to upload a pack of statements (for example, an
annual report plus management accounts).  This module keeps the source trail
intact, normalises equivalent fiscal-year labels and units, and makes a user
choose whenever materially different overlapping figures are found.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime
import math
import re


_UNIT_MULTIPLIERS = {
    "whole": 1.0,
    "ones": 1.0,
    "unit": 1.0,
    "units": 1.0,
    "thousand": 1_000.0,
    "thousands": 1_000.0,
    "000": 1_000.0,
    "000s": 1_000.0,
    "$000": 1_000.0,
    "million": 1_000_000.0,
    "millions": 1_000_000.0,
    "m": 1_000_000.0,
    "$m": 1_000_000.0,
}

# Whole currency units above this boundary cannot be represented exactly by
# the binary floating-point calculations used throughout the report models.
MAX_EXACT_FINANCIAL_UNITS = 2**53 - 1


BALANCE_SHEET_CLASSIFICATIONS = {
    "cash_and_bank": "Cash and bank",
    "customer_funds_cash": "Cash held for customers",
    "customer_funds_current_deposits": "Current deposits held for customers",
    "customer_funds_noncurrent_deposits": "Non-current deposits held for customers",
    "customer_funds_liabilities": "Amounts due to customers / authorities",
    "trade_debtors": "Accounts receivable",
    "trade_and_other_receivables": "Trade and other receivables (combined)",
    "inventory": "Stock / inventory",
    "other_current_assets": "Other current assets",
    "total_current_assets": "Total current assets",
    "fixed_assets_net": "Fixed assets",
    "property_plant_equipment": "Fixed assets",
    "total_fixed_assets": "Fixed assets",
    "right_of_use_assets": "Right-of-use assets",
    "intangible_assets": "Intangible assets and goodwill",
    "biological_assets": "Biological assets",
    "other_noncurrent_assets": "Other non-current assets",
    "total_noncurrent_assets": "Total non-current assets",
    "total_assets": "Total assets",
    "trade_creditors": "Accounts payable",
    "trade_and_other_payables": "Trade and other payables (combined)",
    "short_term_debt": "Current debt / borrowings",
    "other_current_liab": "Other current liabilities",
    "total_current_liab": "Total current liabilities",
    "long_term_debt": "Non-current debt / borrowings",
    "total_debt": "Reported total debt",
    "debt_maturity_unspecified": "Debt component (maturity not stated)",
    "other_noncurrent_liab": "Other non-current liabilities",
    "total_noncurrent_liab": "Total non-current liabilities",
    "total_liabilities": "Total liabilities",
    "shareholders_equity": "Shareholders' equity / net assets",
}

CUSTOMER_FUNDS_KEYS = frozenset({
    "customer_funds_cash", "customer_funds_current_deposits",
    "customer_funds_noncurrent_deposits", "customer_funds_liabilities",
})


def has_customer_funds(values: dict) -> bool:
    return any(values.get(key) is not None and values.get(key) != 0 for key in CUSTOMER_FUNDS_KEYS)

BALANCE_SHEET_ALIAS_GROUPS = {
    "cash_and_bank": ("cash_and_bank", "cash_and_equivalents", "cash"),
    "total_current_assets": ("total_current_assets", "current_assets"),
    "total_current_liabilities": ("total_current_liab", "total_current_liabilities"),
    "trade_debtors": ("trade_debtors", "accounts_receivable", "debtors"),
    "inventory": ("inventory", "stock"),
    "fixed_assets": ("fixed_assets_net", "fixed_assets", "property_plant_equipment"),
    "trade_creditors": ("trade_creditors", "accounts_payable", "creditors"),
    "short_term_debt": ("short_term_debt", "current_debt", "current_borrowings"),
    "long_term_debt": (
        "long_term_debt", "non_current_debt", "noncurrent_debt", "non_current_borrowings",
    ),
    "total_debt": ("total_debt", "borrowings", "bank_debt"),
    "other_current_liabilities": ("other_current_liab", "other_current_liabilities"),
    "shareholders_equity": ("shareholders_equity", "net_assets"),
}

BALANCE_SHEET_ALIAS_LABELS = {
    "cash_and_bank": "cash and bank",
    "total_current_assets": "total current assets",
    "total_current_liabilities": "total current liabilities",
    "trade_debtors": "trade receivables",
    "inventory": "inventory",
    "fixed_assets": "fixed assets",
    "trade_creditors": "trade payables",
    "short_term_debt": "short-term debt",
    "long_term_debt": "long-term debt",
    "total_debt": "total interest-bearing debt",
    "other_current_liabilities": "other current liabilities",
    "shareholders_equity": "shareholders' equity",
}

CASH_FLOW_CLASSIFICATIONS = {
    "operating_cashflow": "Net cash from operating activities",
    "investing_cashflow": "Net cash from investing activities",
    "financing_cashflow": "Net cash from financing activities",
    "effect_of_exchange_rate_changes": "Effect of exchange rate changes on cash",
    "net_change_in_cash": "Net change in cash",
}

EBITDA_BRIDGE_CAUTION_LABELS = {
    "fair_value_movement": "a separate fair-value movement",
    "imputed_interest_income": "separate imputed interest income",
    "imputed_interest_charge": "a separate imputed interest charge",
    "finance_income": "a separate finance-income line",
    "other_finance_gain_loss": "a separate other-finance gain or loss",
}


def financial_source_identity(row: dict, period: str | None = None) -> tuple[int | None, str | None]:
    """Read source identity from a flat row or a grouped report row."""
    details = row.get("source_details")
    detail = details.get(period) if isinstance(details, dict) and period else None
    detail = detail if isinstance(detail, dict) else {}
    raw_id = (detail.get("calculation_source_document_id") or row.get("calculation_source_document_id")
              or detail.get("document_id", row.get("document_id")))
    try:
        document_id = int(raw_id) if raw_id is not None else 0
    except (TypeError, ValueError):
        document_id = 0
    filename = str(
        detail.get("calculation_source_filename") or row.get("calculation_source_filename")
        or detail.get("filename") or row.get("source_filename") or row.get("filename") or ""
    ).strip()
    return (document_id if document_id > 0 else None, filename or None)


def financial_sources_compatible(identities: list[tuple[int | None, str | None]]) -> bool:
    """Require a shared source for each pair when source metadata is available.

    Older calculation callers may supply rows without provenance. A mixture of
    known and unknown sources cannot establish a common statement.
    """
    if not any(document_id or filename for document_id, filename in identities):
        return True
    for index, (left_id, left_name) in enumerate(identities):
        for right_id, right_name in identities[index + 1:]:
            if left_id and right_id and left_id != right_id:
                return False
            if left_name and right_name and left_name != right_name:
                return False
            if not ((left_id and right_id) or (left_name and right_name)):
                return False
    return True


def normalise_financial_period(value: object) -> str:
    """Return one stable fiscal-year label for common account-period formats."""
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    if not text:
        return "Unspecified period"

    # An opening balance-sheet snapshot can share a calendar year with the
    # year-end balance sheet. Keep that explicit date distinct from the annual
    # period key so downstream joins cannot merge the two snapshots.
    snapshot_match = re.fullmatch(
        r"ASAT:(?P<date>(?:19|20)\d{2}-\d{2}-\d{2})", text, re.IGNORECASE
    )
    if snapshot_match:
        try:
            return f"ASAT:{date.fromisoformat(snapshot_match.group('date')).isoformat()}"
        except ValueError:
            pass

    range_match = re.search(r"(?<!\d)((?:19|20)\d{2})\s*[/\-.]\s*(\d{2})(?!\d)", text)
    if range_match:
        start_year = int(range_match.group(1))
        end_suffix = int(range_match.group(2))
        century = start_year - (start_year % 100)
        end_year = century + end_suffix
        if end_year < start_year:
            end_year += 100
        return f"FY{end_year}"

    years = re.findall(r"(?<!\d)((?:19|20)\d{2})(?!\d)", text)
    if years:
        return f"FY{int(years[-1])}"

    short_years = re.findall(r"(?<!\d)(\d{2})(?!\d)", text)
    if short_years and re.search(r"(?:fy|year|ended|march|june|september|december|jan|feb|mar|apr|may|jul|aug|sep|oct|nov|dec)", text.lower()):
        year = int(short_years[-1])
        return f"FY{2000 + year if year < 80 else 1900 + year}"
    return text


def is_explicit_annual_period(label: object) -> bool:
    text = re.sub(r"\s+", " ", str(label or "")).strip()
    if not text or is_explicit_interim_period({"period_label": text}):
        return False
    return bool(
        re.fullmatch(r"(?:FY\s*)?(?:19|20)\d{2}|FY\s*\d{2}", text, re.IGNORECASE)
        or re.fullmatch(r"(?:19|20)\d{2}\s*[/.-]\s*\d{2}", text)
        or re.search(
            r"\b(?:financial year|fiscal year|calendar year|year ended|annual)\b|\b12\s+months?\b",
            text,
            re.IGNORECASE,
        )
    )


def financial_period_end_date(label: object) -> date | None:
    """Read an explicit period-end date when a source label supplies one."""
    text = str(label or "")
    patterns = (
        (r"(?<!\d)(\d{4})-(\d{1,2})-(\d{1,2})(?!\d)", "%Y-%m-%d"),
        (r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)", "%d/%m/%Y"),
    )
    for pattern, date_format in patterns:
        match = re.search(pattern, text)
        if match:
            try:
                return datetime.strptime(match.group(0), date_format).date()
            except ValueError:
                pass

    month_names = (
        "January|February|March|April|May|June|July|August|September|October|November|December|"
        "Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec"
    )
    patterns = (
        (rf"(?<!\w)(\d{{1,2}})\s+({month_names})\.?[,]?\s+(\d{{4}})(?!\d)", "%d %B %Y"),
        (rf"(?<!\w)({month_names})\.?\s+(\d{{1,2}}),?\s+(\d{{4}})(?!\d)", "%B %d %Y"),
    )
    for pattern, date_format in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if not match:
            continue
        normalized = re.sub(r"\s+", " ", match.group(0).replace(",", " ").replace(".", " ")).strip()
        for candidate_format in (date_format, date_format.replace("%B", "%b")):
            try:
                return datetime.strptime(normalized.title(), candidate_format).date()
            except ValueError:
                continue
    return None


def expand_mixed_source_period_label(label: object) -> set[str]:
    """Recover retained source labels from the extractor's combined label."""
    text = re.sub(r"\s+", " ", str(label or "")).strip()
    match = re.fullmatch(r"mixed source periods:\s*(.+)", text, re.IGNORECASE)
    if not match:
        return {text} if text else set()
    candidates = {part.strip() for part in match.group(1).split(";") if part.strip()}
    return candidates or {text}


def _balance_sheet_snapshot_period(label: object) -> bool:
    text = str(label or "")
    return bool(
        re.search(r"\b(?:as at|as of|balance sheet date|position at)\b", text, re.IGNORECASE)
        and financial_period_end_date(text)
    )


def financial_period_labels_compatible(
    label_sets: list[set[str]], period: str, *, require_annual: bool = False,
    allow_annual_continuation: bool = False,
) -> bool:
    """Check that extracted rows cover a common period, not just a common year.

    A fiscal-year key can contain both quarterly and annual values, or year-end
    statements with different end dates. Those rows stay visible but cannot be
    combined in a derived measure.
    """
    canonical_period = normalise_financial_period(period)
    labels = {
        re.sub(r"\s+", " ", str(label or "")).strip()
        for label_set in label_sets
        for label in label_set
        if str(label or "").strip()
    }
    if not labels:
        return not require_annual

    if canonical_period.startswith("ASAT:"):
        if require_annual:
            return False
        snapshot_date = financial_period_end_date(canonical_period)
        return bool(snapshot_date) and all(
            financial_period_end_date(label) == snapshot_date
            for label in labels
        )

    if any(normalise_financial_period(label) != canonical_period for label in labels):
        return False
    if require_annual and not all(is_explicit_annual_period(label) for label in labels):
        return False

    # A normalized fiscal-year key is not enough to establish an exact match
    # when only some source labels include a period-end date. Keep those rows
    # visible, but do not combine dated balances or annual flows with an
    # undated value that may refer to a different cutoff.
    dates_by_label = {
        label: financial_period_end_date(label)
        for label in labels
    }
    source_dates = list(dates_by_label.values())
    if any(source_dates) and any(source_date is None for source_date in source_dates):
        if not allow_annual_continuation:
            return False
        undated_labels = [
            label for label, source_date in dates_by_label.items()
            if source_date is None
        ]
        has_explicit_fiscal_year_label = any(
            re.fullmatch(
                r"FY\s*(?:(?:19|20)\d{2}|\d{2})", label, re.IGNORECASE
            )
            for label in undated_labels
        )
        dated_labels = [
            label for label, source_date in dates_by_label.items()
            if source_date is not None
        ]
        bare_year_continuation = all(
            re.fullmatch(r"(?:19|20)\d{2}", label)
            or re.fullmatch(
                r"FY\s*(?:(?:19|20)\d{2}|\d{2})", label, re.IGNORECASE
            )
            for label in undated_labels
        )
        dated_annual_or_snapshot = all(
            is_explicit_annual_period(label)
            or (
                not has_explicit_fiscal_year_label
                and _balance_sheet_snapshot_period(label)
            )
            for label in dated_labels
        )
        known_dates = set(source_dates) - {None}
        if not bare_year_continuation or not dated_annual_or_snapshot or len(known_dates) > 1:
            return False

    annual_labels = [is_explicit_annual_period(label) for label in labels]
    if all(annual_labels):
        end_dates = {end_date for end_date in (financial_period_end_date(label) for label in labels) if end_date}
        return len(end_dates) <= 1

    annual_or_snapshot = all(
        is_explicit_annual_period(label) or _balance_sheet_snapshot_period(label)
        for label in labels
    )
    if annual_or_snapshot:
        end_dates = {end_date for end_date in (financial_period_end_date(label) for label in labels) if end_date}
        return len(end_dates) <= 1

    # Identical interim labels describe a common interval (for example, two
    # cash-flow lines for the same quarter). Different duration labels never
    # become comparable merely because they share a fiscal-year key.
    normalized = {re.sub(r"[^a-z0-9]", "", label.lower()) for label in labels}
    return not require_annual and len(normalized) == 1


def _period_sort_key(value: object) -> tuple[int, str]:
    """Sort canonical fiscal-year labels chronologically, with safe fallbacks."""
    text = str(value or "")
    match = re.fullmatch(r"FY(\d{4})", text)
    return (int(match.group(1)), text) if match else (0, text)


def is_explicit_interim_period(row: dict) -> bool:
    """Return whether a row's source label explicitly describes an interim period.

    Reconciliation can normalize a label such as ``Quarter ended 31 March
    2025`` to FY2025 for matching. Readiness checks must still inspect the
    source label so quarterly results are not mistaken for annual earnings.
    """
    label = str(row.get("period_label") or row.get("period") or "")
    return bool(
        re.search(
            r"\b(?:quarter|quarterly|q[1-4]|monthly|month\s+ended|"
            r"(?:[1-9]|1[01]|three|six|nine)\s+months?\s+ended|"
            r"year-to-date|ytd|half-year|half year)\b",
            label,
            re.IGNORECASE,
        )
    )


def is_ambiguous_date_only_period(row: dict) -> bool:
    """Return whether a period label is a date without stating its duration."""
    label = re.sub(r"\s+", " ", str(row.get("period_label") or row.get("period") or "")).strip()
    if re.search(
        r"\b(?:year ended|financial year|fiscal year|calendar year|annual|12 months?)\b",
        label,
        re.IGNORECASE,
    ) or is_explicit_interim_period(row):
        return False
    return bool(
        re.fullmatch(
            r"(?:\d{1,2}\s+[A-Za-z]+\s+\d{4}|\d{4}-\d{2}-\d{2}|"
            r"\d{1,2}[/-]\d{1,2}[/-]\d{4}|"
            r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
            r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|"
            r"Dec(?:ember)?)\s+\d{4})",
            label,
        )
    )


def annual_pnl_confirmation_periods(rows: list[dict]) -> list[dict[str, str]]:
    """List unique date-only P&L periods using their exact reconciled labels."""
    periods = {
        (
            str(row.get("period") or "").strip(),
            re.sub(r"\s+", " ", str(row.get("period_label") or row.get("period") or "")).strip(),
        )
        for row in rows
        if isinstance(row, dict)
        and str(row.get("statement") or "").lower() == "pnl"
        and is_ambiguous_date_only_period(row)
    }
    return [
        {"period": period, "label": label}
        for period, label in sorted(periods)
        if period and label
    ]


def is_confirmed_annual_pnl_period(row: dict, confirmations: object = None) -> bool:
    """Match a user confirmation to one exact canonical period and source label."""
    period = str(row.get("period") or "").strip()
    label = re.sub(r"\s+", " ", str(row.get("period_label") or row.get("period") or "")).strip()
    if not period or not label or not isinstance(confirmations, (list, tuple, set)):
        return False
    for confirmation in confirmations:
        if isinstance(confirmation, dict):
            confirmed_period = str(confirmation.get("period") or "").strip()
            confirmed_label = re.sub(r"\s+", " ", str(confirmation.get("label") or "")).strip()
        elif isinstance(confirmation, (list, tuple)) and len(confirmation) == 2:
            confirmed_period = str(confirmation[0] or "").strip()
            confirmed_label = re.sub(r"\s+", " ", str(confirmation[1] or "")).strip()
        else:
            continue
        if (period, label) == (confirmed_period, confirmed_label):
            return True
    return False


def exclude_unconfirmed_ambiguous_pnl_rows(
    rows: list[dict],
    confirmations: object = None,
) -> list[dict]:
    """Exclude date-only P&L rows until their exact coverage is confirmed."""
    return [
        row for row in rows
        if not (
            str(row.get("statement") or "").lower() == "pnl"
            and is_ambiguous_date_only_period(row)
            and not is_confirmed_annual_pnl_period(row, confirmations)
        )
    ]


def exclude_explicit_interim_pnl_rows(rows: list[dict]) -> list[dict]:
    """Return report-model rows without interim P&L amounts.

    Source rows remain intact in the reconciliation response for owner review.
    This helper is for annual valuation and credit calculations only.
    """
    return [
        row for row in rows
        if not (
            str(row.get("statement") or "").lower() == "pnl"
            and is_explicit_interim_period(row)
        )
    ]


def _adjacent_prior_annual_period(period: str, source_period: object) -> str | None:
    """Return a prior-year label only when the source identifies an annual period."""
    period_match = re.fullmatch(r"FY(\d{4})", str(period or ""))
    if not period_match:
        return None

    source_label = re.sub(r"\s+", " ", str(source_period or "")).strip()
    if not source_label or re.search(
        r"\b(?:quarter|quarterly|month\s+ended|monthly|q[1-4]|(?:[1-9]|1[01])\s+months?)\b",
        source_label,
        re.IGNORECASE,
    ):
        return None

    fiscal_range = re.fullmatch(
        r"(?:FY\s*)?((?:19|20)\d{2})\s*[/.-]\s*(\d{2})",
        source_label,
        re.IGNORECASE,
    )
    is_adjacent_fiscal_range = bool(
        fiscal_range
        and int(fiscal_range.group(2)) == (int(fiscal_range.group(1)) + 1) % 100
    )
    explicitly_annual = bool(
        re.fullmatch(r"(?:FY\s*)?(?:19|20)\d{2}", source_label, re.IGNORECASE)
        or re.fullmatch(r"FY\s*\d{2}", source_label, re.IGNORECASE)
        or is_adjacent_fiscal_range
        or re.search(
            r"\b(?:financial year|fiscal year|calendar year|year ended|annual)\b|\b12\s+months?\b",
            source_label,
            re.IGNORECASE,
        )
    )
    if not explicitly_annual:
        return None
    return f"FY{int(period_match.group(1)) - 1}"


def _display_period_label(period: str, source_periods: list[object]) -> str:
    """Retain descriptive source periods and standardize compact year labels."""
    labels = set()
    for source_period in source_periods:
        label = re.sub(r"\s+", " ", str(source_period or period)).strip()
        compact_annual = bool(
            re.fullmatch(r"(?:FY\s*)?(?:19|20)\d{2}|FY\s*\d{2}", label, re.IGNORECASE)
            or re.fullmatch(r"(?:19|20)\d{2}\s*[/.-]\s*\d{2}", label)
        )
        labels.add(period if compact_annual else label)
    if not labels:
        return period
    if len(labels) == 1:
        return next(iter(labels))
    return f"{period} (mixed source periods)"


def _source_period_label(row: dict | None, fallback: str) -> str:
    if not row:
        return fallback
    return str(row.get("source_period") or row.get("period_label") or fallback)


def _adjacent_balance_sheet_dates(current: dict, previous: dict) -> bool:
    current_date = financial_period_end_date(_source_period_label(current, ""))
    previous_date = financial_period_end_date(_source_period_label(previous, ""))
    if current_date is None or previous_date is None:
        return True
    return (
        current_date.year - previous_date.year == 1
        and (current_date.month, current_date.day)
        == (previous_date.month, previous_date.day)
    )


def _unit_multiplier(unit: object) -> float | None:
    cleaned = re.sub(r"\s+", "", str(unit or "").lower())
    return _UNIT_MULTIPLIERS.get(cleaned)


def _normalised_value(value: object, unit: object) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(number):
        return None
    multiplier = _unit_multiplier(unit)
    if multiplier is None:
        return None
    normalised = number * multiplier
    if not math.isfinite(normalised) or abs(normalised) > MAX_EXACT_FINANCIAL_UNITS:
        return None
    return normalised


def _format_signed_amount(value: float) -> str:
    """Format a reconciliation variance with conventional accounting signs."""
    return f"(${abs(value):,.0f})" if value < 0 else f"${value:,.0f}"


def _values_agree(candidates: list[dict], *, relative_tolerance: float = 0.001) -> bool:
    values = [float(candidate["value"]) for candidate in candidates]
    if not values:
        return True
    spread = max(values) - min(values)
    # Keep harmless dollar rounding, but surface source differences at 0.1%:
    # a half-percent tolerance can hide a cost-line mismatch that breaks a
    # gross-profit bridge when figures are selected from different statements.
    tolerance = max(1.0, max(abs(value) for value in values) * relative_tolerance)
    currencies = {str(candidate.get("currency") or "").upper() for candidate in candidates}
    return spread <= tolerance and len(currencies) <= 1


def financial_alias_conflict_reasons(candidates: list[dict], period: str) -> list[str]:
    """Explain when recognised aliases cannot safely represent one source line.

    ``candidates`` should contain one entry for each recognized row-key alias
    found for the same statement period. Value and currency agreement use the
    same 0.1% tolerance as financial-source reconciliation. Exact source dates
    must also be compatible before the aliases can be treated as duplicates.
    """
    if len(candidates) < 2:
        return []

    reasons: list[str] = []
    values = [float(candidate["value"]) for candidate in candidates]
    spread = max(values) - min(values)
    tolerance = max(1.0, max(abs(value) for value in values) * 0.001)
    if spread > tolerance:
        reasons.append("values")

    currencies = {str(candidate.get("currency") or "").strip().upper() for candidate in candidates}
    if len(currencies) > 1:
        reasons.append("currencies")

    labels = []
    for candidate in candidates:
        raw_labels = (
            candidate.get("source_period")
            or candidate.get("period_label")
            or candidate.get("label")
            or period
        )
        if isinstance(raw_labels, (list, tuple, set)):
            labels.append({str(label).strip() for label in raw_labels if str(label).strip()})
        else:
            labels.append({str(raw_labels).strip()})
    if not financial_period_labels_compatible(labels, period):
        reasons.append("reporting dates")

    return reasons


REPORTING_CURRENCY_ISSUE = "one NZD reporting currency"
REPORTING_UNIT_ISSUE = "one verified statement scale"


def currencies_compatible(currencies: list[object]) -> bool:
    """Return true only when all known calculation inputs share one currency."""
    normalised = [str(currency or "").strip().upper() or None for currency in currencies]
    known = {currency for currency in normalised if currency is not None}
    return not known or (len(known) == 1 and all(currency is not None for currency in normalised))


def reported_total_debt_component_check(
    reported_total: object,
    short_term: object,
    long_term: object,
) -> dict | None:
    """Compare reported borrowings with the separately classified debt lines.

    Maturity-unspecified liabilities are excluded: they can include leases or
    other items that are not part of a statement's reported borrowings total.
    Callers must first establish that all three inputs share one reporting
    date and currency.
    """
    try:
        total = abs(float(reported_total))
        components = abs(float(short_term)) + abs(float(long_term))
    except (TypeError, ValueError):
        return None
    if not all(math.isfinite(value) for value in (total, components)):
        return None
    difference = total - components
    tolerance = max(1.0, total * 0.01)
    return {
        "status": "reconciled" if abs(difference) <= tolerance else "review",
        "difference": round(difference, 2),
        "tolerance": round(tolerance, 2),
    }


def assess_reporting_currency(financial_rows: list[dict]) -> dict:
    """Check whether statement rows can be combined in AccountIQ's NZD reports."""
    currencies: set[str] = set()
    has_unidentified_currency = False
    has_source_conflict = False
    has_currency_metadata = False
    unidentified_sources: dict[int, str] = {}
    user_confirmed_sources: dict[int, str] = {}

    def record_currency(raw_currency: object, row: dict) -> None:
        nonlocal has_unidentified_currency, has_source_conflict, has_currency_metadata
        has_currency_metadata = True
        currency = str(raw_currency or "").strip().upper()
        try:
            document_id = int(row.get("document_id") or 0)
        except (TypeError, ValueError):
            document_id = 0
        filename = str(row.get("source_filename") or row.get("filename") or "Uploaded statement")
        if row.get("currency_source") == "source_conflict":
            has_source_conflict = True
        if currency:
            currencies.add(currency)
            if row.get("currency_source") == "user_confirmed" and document_id:
                user_confirmed_sources[document_id] = filename
        else:
            has_unidentified_currency = True
            if document_id:
                unidentified_sources[document_id] = filename

    for row in financial_rows or []:
        if not isinstance(row, dict):
            continue
        values = row.get("values")
        row_currencies = row.get("currencies")
        if isinstance(values, dict):
            for period, value in values.items():
                if value in (None, ""):
                    continue
                currency = (
                    row_currencies.get(str(period))
                    if isinstance(row_currencies, dict) and str(period) in row_currencies
                    else row.get("currency")
                )
                if isinstance(row_currencies, dict):
                    if str(period) not in row_currencies and "currency" not in row:
                        continue
                elif "currency" not in row:
                    continue
                record_currency(currency, row)
        elif row.get("value") not in (None, ""):
            if "currency" not in row:
                continue
            record_currency(row.get("currency"), row)

    observed = sorted(currencies)
    issue = None
    if has_source_conflict or len(observed) > 1 or has_unidentified_currency:
        issue = "one consistent reporting currency"
        source_names = ", ".join(sorted(unidentified_sources.values()))
        if has_source_conflict:
            detail = (
                "The source headings identify different reporting currencies within the selected statements. "
                "AccountIQ does not convert currencies. Upload a complete statement pack using one reporting currency."
            )
        elif not observed:
            detail = (
                "AccountIQ could not identify the reporting currency in the selected statements"
                f"{f' ({source_names})' if source_names else ''}. Check each original file and confirm NZD in the extraction review only if all amounts are in NZD. "
                "Otherwise, upload a complete NZD translation."
            )
        else:
            detail = (
                f"The selected statements include multiple or unidentified reporting currencies ({', '.join(observed)}). "
                f"Check {source_names} in the extraction review and confirm NZD only if the source shows NZD. "
                "AccountIQ does not convert currencies; upload a complete NZD translation for any foreign-currency statements."
            )
    elif observed and observed[0] != "NZD":
        issue = REPORTING_CURRENCY_ISSUE
        detail = (
            f"The selected statements are in {observed[0]}. AccountIQ reports valuations and credit papers in NZD "
            "and does not convert currencies. Upload NZD statements or obtain a supported NZD translation first."
        )
    elif has_currency_metadata:
        detail = "All identified statement amounts use NZD."
    else:
        # Some callers use this helper only to check earnings periods and do
        # not supply currency at all. That is distinct from reconciled report
        # rows, which always carry a currency key (possibly null) and therefore
        # fail closed when source currency is unidentified.
        detail = "Reporting currency was not included in this financial review."
    return {
        "ready": issue is None and (has_currency_metadata or not has_unidentified_currency),
        "currency": observed[0] if len(observed) == 1 else None,
        "currencies": observed,
        "unidentified_sources": [
            {"document_id": document_id, "filename": filename}
            for document_id, filename in sorted(unidentified_sources.items())
        ],
        "user_confirmed_sources": [
            {"document_id": document_id, "filename": filename}
            for document_id, filename in sorted(user_confirmed_sources.items())
        ],
        "issues": [issue] if issue else [],
        "message": detail,
    }


def assess_reporting_unit(financial_rows: list[dict]) -> dict:
    """Require each source statement's whole/thousands/millions scale to be known."""
    valid_units = set(_UNIT_MULTIPLIERS)
    unidentified: dict[int, str] = {}
    conflicts: dict[int, str] = {}
    seen_units: dict[int, set[str]] = defaultdict(set)
    for row in financial_rows or []:
        if not isinstance(row, dict):
            continue
        try:
            document_id = int(row.get("document_id") or 0)
        except (TypeError, ValueError):
            document_id = 0
        filename = str(row.get("source_filename") or row.get("filename") or "Uploaded statement")
        unit = re.sub(r"\s+", "", str(row.get("unit") or "").lower())
        unit_source = str(row.get("unit_source") or "").lower()
        if unit_source == "source_conflict":
            conflicts[document_id] = filename
        elif unit_source in {"unidentified", "legacy_unverified"} or unit not in valid_units:
            unidentified[document_id] = filename
        else:
            seen_units[document_id].add(unit)
    for document_id, units in seen_units.items():
        if len(units) > 1:
            conflicts[document_id] = next(
                (str(row.get("source_filename") or row.get("filename") or "Uploaded statement")
                 for row in financial_rows or []
                 if isinstance(row, dict) and int(row.get("document_id") or 0) == document_id),
                "Uploaded statement",
            )
    unidentified_sources = [
        {"document_id": document_id, "filename": filename}
        for document_id, filename in sorted(unidentified.items())
    ]
    conflicting_sources = [
        {"document_id": document_id, "filename": filename}
        for document_id, filename in sorted(conflicts.items())
    ]
    ready = not unidentified_sources and not conflicting_sources
    message = ""
    if conflicting_sources:
        message = (
            "Different reporting scales appear in these financial statements. "
            "AccountIQ cannot combine them safely. Upload a complete statement pack using one consistent scale: "
            + ", ".join(source["filename"] for source in conflicting_sources)
            + "."
        )
    elif unidentified_sources:
        message = (
            "Confirm whether each statement is reported in whole currency units, thousands, or millions before "
            "AccountIQ calculates financial amounts. Check the original pages for: "
            + ", ".join(source["filename"] for source in unidentified_sources)
            + "."
        )
    return {
        "ready": ready,
        "issue": None if ready else REPORTING_UNIT_ISSUE,
        "unidentified_sources": unidentified_sources,
        "conflicting_sources": conflicting_sources,
        "message": message,
    }


def _candidate_sort_key(candidate: dict) -> tuple[float, int, str]:
    try:
        confidence = float(candidate.get("confidence") or 0.0)
    except (TypeError, ValueError):
        confidence = 0.0
    return (-confidence, int(candidate.get("document_id") or 0), str(candidate.get("filename") or ""))


def _conflict_id(statement: str, row_key: str, period: str) -> str:
    return f"{statement}:{row_key}:{period}"


def _balance_sheet_review(rows: list[dict]) -> dict:
    by_period: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        if str(row.get("statement") or "").lower() == "bs":
            by_period[str(row.get("period") or "Unspecified period")].append(row)

    period_reviews: list[dict] = []
    warnings: list[str] = []
    issues: list[str] = []
    required_categories = (
        "cash_and_bank",
        "trade_debtors",
        "inventory",
        "fixed_assets_net",
        "trade_creditors",
        "short_term_debt",
        "long_term_debt",
    )

    for period in sorted(by_period):
        entries = by_period[period]
        by_key = {str(entry.get("row_key") or "").lower(): entry for entry in entries}
        if has_customer_funds({key: entry.get("value") for key, entry in by_key.items()}):
            warnings.append(
                f"{period}: the statement identifies customer funds. These balances are excluded from "
                "available cash and operating working capital. Confirm the cash-flow perimeter and restrictions before reliance."
            )
        currency_consistent = currencies_compatible(
            [entry.get("currency") for entry in entries if entry.get("value") is not None]
        )
        if not currency_consistent:
            warnings.append(
                f"{period}: balance-sheet lines use different or unidentified currencies; accounting totals were not compared."
            )
        unclassified = [
            str(entry.get("row_label") or entry.get("row_key") or "Unknown line")
            for entry in entries
            if str(entry.get("row_key") or "").lower() not in BALANCE_SHEET_CLASSIFICATIONS
        ]
        missing = [key for key in required_categories if key not in by_key]
        classifications = [
            {
                "key": key,
                "label": BALANCE_SHEET_CLASSIFICATIONS.get(key, str(entry.get("row_label") or key)),
                "value": entry.get("value"),
                "source_filename": entry.get("source_filename"),
            }
            for key, entry in sorted(by_key.items())
            if key in BALANCE_SHEET_CLASSIFICATIONS
        ]

        assets_row = by_key.get("total_assets")
        liabilities_row = by_key.get("total_liabilities")
        equity_row = by_key.get("shareholders_equity")
        assets = assets_row.get("value") if assets_row else None
        liabilities = liabilities_row.get("value") if liabilities_row else None
        equity = equity_row.get("value") if equity_row else None
        checks: list[dict] = []
        if assets is not None and liabilities is not None and equity is not None:
            identity_rows = [assets_row, liabilities_row, equity_row]
            identity_labels = [
                {str(entry.get("source_period") or entry.get("period_label") or period)}
                for entry in identity_rows
            ]
            if not financial_period_labels_compatible(identity_labels, period):
                warnings.append(
                    f"{period}: assets, liabilities and equity were not reconciled because the source balances have different reporting dates."
                )
            elif currency_consistent:
                # Balance-sheet exports sometimes retain credit balances as
                # negative numbers. Assets and equity have their own source
                # sign rules, so use the reported liability magnitude for the
                # accounting identity while preserving the extracted amount.
                difference = float(assets) - abs(float(liabilities)) - float(equity)
                tolerance = max(1.0, abs(float(assets)) * 0.005)
                if abs(difference) > tolerance:
                    status = "unbalanced"
                elif abs(difference) > 1.0:
                    status = "within_review_tolerance"
                else:
                    status = "balanced"
                check = {
                    "name": "Assets = liabilities + equity",
                    "status": status,
                    "difference": round(difference, 2),
                    "tolerance": round(tolerance, 2),
                }
                if float(liabilities) < 0:
                    check["liability_presentation"] = "negative_credit_balances"
                checks.append(check)
                if status == "within_review_tolerance":
                    warnings.append(
                        f"{period}: total assets differ from total liabilities plus equity by "
                        f"{_format_signed_amount(difference)}; this is within the 0.5% review tolerance "
                        f"of {_format_signed_amount(tolerance)}, but the identity is not exact. "
                        "Check the reported totals and rounding before relying on this balance sheet."
                    )
                elif status == "unbalanced":
                    issues.append(f"{period}: total assets do not reconcile to total liabilities plus equity.")

        reported_debt_row = by_key.get("total_debt")
        short_term_debt_row = by_key.get("short_term_debt")
        long_term_debt_row = by_key.get("long_term_debt")
        if all((reported_debt_row, short_term_debt_row, long_term_debt_row)):
            debt_rows = [reported_debt_row, short_term_debt_row, long_term_debt_row]
            debt_period_labels = [
                {_source_period_label(entry, period)} for entry in debt_rows
            ]
            if not financial_period_labels_compatible(debt_period_labels, period):
                warnings.append(
                    f"{period}: reported total debt was not reconciled to current and non-current debt components because their source dates differ."
                )
            elif not currencies_compatible(
                [entry.get("currency") for entry in debt_rows]
            ):
                warnings.append(
                    f"{period}: reported total debt was not reconciled to current and non-current debt components because their currencies differ or are unidentified."
                )
            else:
                # Keep maturity-unspecified lines out of this comparison:
                # they may be separate lease liabilities that are not included
                # in the source's reported borrowings total.
                debt_check = reported_total_debt_component_check(
                    reported_debt_row.get("value"),
                    short_term_debt_row.get("value"),
                    long_term_debt_row.get("value"),
                )
                if debt_check is not None:
                    checks.append(
                        {
                            "name": "Reported total debt vs current + non-current debt",
                            "status": debt_check["status"],
                            "difference": debt_check["difference"],
                        }
                    )
                if debt_check and debt_check["status"] == "review":
                    warnings.append(
                        f"{period}: reported total debt and current/non-current debt components differ by "
                        f"{_format_signed_amount(debt_check['difference'])}; confirm debt coverage and classification before relying on total debt, net debt or leverage."
                    )

        current_asset_total_row = by_key.get("total_current_assets")
        current_asset_total = current_asset_total_row.get("value") if current_asset_total_row else None
        current_asset_component_keys = (
            "cash_and_bank", "trade_debtors", "trade_and_other_receivables",
            "inventory", "other_current_assets", "customer_funds_cash", "customer_funds_current_deposits"
        )
        current_asset_components = sum(
            float(by_key[key]["value"])
            for key in current_asset_component_keys
            if key in by_key
        )
        present_current_asset_components = [
            by_key[key] for key in current_asset_component_keys if key in by_key
        ]
        current_asset_labels = [
            {str(entry.get("source_period") or entry.get("period_label") or period)}
            for entry in ([current_asset_total_row] if current_asset_total_row else [])
            + present_current_asset_components
        ]
        current_asset_periods_aligned = financial_period_labels_compatible(
            current_asset_labels, period
        )
        if (
            current_asset_total is not None
            and present_current_asset_components
            and not current_asset_periods_aligned
        ):
            warnings.append(
                f"{period}: current assets were not reconciled because the total and component lines have different reporting dates."
            )
        elif (
            currency_consistent
            and current_asset_total is not None
            and present_current_asset_components
        ):
            difference = float(current_asset_total) - current_asset_components
            tolerance = max(1.0, abs(float(current_asset_total)) * 0.01)
            status = "reconciled" if abs(difference) <= tolerance else "review"
            checks.append(
                {
                    "name": "Current-asset components",
                    "status": status,
                    "difference": round(difference, 2),
                }
            )
            if status == "review":
                warnings.append(
                    f"{period}: reported current assets less extracted components differ by "
                    f"{_format_signed_amount(difference)}; review missing or unclassified lines."
                )
            elif abs(difference) > 1:
                warnings.append(
                    f"{period}: reported current assets less extracted components differ by "
                    f"{_format_signed_amount(difference)} within the 1% review tolerance; "
                    "check rounding and missing or unclassified lines."
                )

        noncurrent_asset_total_row = by_key.get("total_noncurrent_assets")
        noncurrent_asset_total = (
            noncurrent_asset_total_row.get("value")
            if noncurrent_asset_total_row else None
        )
        fixed_asset_key = next(
            (
                key for key in ("fixed_assets_net", "property_plant_equipment", "total_fixed_assets")
                if key in by_key
            ),
            None,
        )
        noncurrent_asset_component_keys = tuple(
            key for key in (
                fixed_asset_key,
                "right_of_use_assets",
                "intangible_assets",
                "biological_assets",
                "other_noncurrent_assets",
                "customer_funds_noncurrent_deposits",
            )
            if key
        )
        present_noncurrent_asset_components = [
            by_key[key] for key in noncurrent_asset_component_keys if key in by_key
        ]
        noncurrent_asset_components = sum(
            float(by_key[key]["value"])
            for key in noncurrent_asset_component_keys
            if key in by_key
        )
        noncurrent_asset_labels = [
            {str(entry.get("source_period") or entry.get("period_label") or period)}
            for entry in ([noncurrent_asset_total_row] if noncurrent_asset_total_row else [])
            + present_noncurrent_asset_components
        ]
        noncurrent_asset_periods_aligned = financial_period_labels_compatible(
            noncurrent_asset_labels, period
        )
        if (
            noncurrent_asset_total is not None
            and present_noncurrent_asset_components
            and not noncurrent_asset_periods_aligned
        ):
            warnings.append(
                f"{period}: non-current assets were not reconciled because the total and component lines have different reporting dates."
            )
        elif (
            currency_consistent
            and noncurrent_asset_total is not None
            and present_noncurrent_asset_components
        ):
            difference = float(noncurrent_asset_total) - noncurrent_asset_components
            tolerance = max(1.0, abs(float(noncurrent_asset_total)) * 0.01)
            status = "reconciled" if abs(difference) <= tolerance else "review"
            checks.append(
                {
                    "name": "Non-current asset components",
                    "status": status,
                    "difference": round(difference, 2),
                }
            )
            if status == "review":
                warnings.append(
                    f"{period}: reported non-current assets less extracted components differ by "
                    f"{_format_signed_amount(difference)}; review missing or unclassified lines."
                )
            elif abs(difference) > 1:
                warnings.append(
                    f"{period}: reported non-current assets less extracted components differ by "
                    f"{_format_signed_amount(difference)} within the 1% review tolerance; "
                    "check rounding and missing or unclassified lines."
                )

        current_liability_total_row = by_key.get("total_current_liab")
        current_liability_total = current_liability_total_row.get("value") if current_liability_total_row else None
        current_liability_component_keys = (
            "trade_creditors", "trade_and_other_payables", "short_term_debt",
            "other_current_liab", "customer_funds_liabilities"
        )
        current_liability_components = sum(
            float(by_key[key]["value"])
            for key in current_liability_component_keys
            if key in by_key
        )
        present_current_liability_components = [
            by_key[key] for key in current_liability_component_keys if key in by_key
        ]
        current_liability_labels = [
            {str(entry.get("source_period") or entry.get("period_label") or period)}
            for entry in ([current_liability_total_row] if current_liability_total_row else [])
            + present_current_liability_components
        ]
        current_liability_periods_aligned = financial_period_labels_compatible(
            current_liability_labels, period
        )
        if (
            current_liability_total is not None
            and present_current_liability_components
            and not current_liability_periods_aligned
        ):
            warnings.append(
                f"{period}: current liabilities were not reconciled because the total and component lines have different reporting dates."
            )
        elif (
            currency_consistent
            and current_liability_total is not None
            and present_current_liability_components
        ):
            difference = float(current_liability_total) - current_liability_components
            tolerance = max(1.0, abs(float(current_liability_total)) * 0.01)
            status = "reconciled" if abs(difference) <= tolerance else "review"
            checks.append(
                {
                    "name": "Current-liability components",
                    "status": status,
                    "difference": round(difference, 2),
                }
            )
            if status == "review":
                warnings.append(
                    f"{period}: reported current liabilities less extracted components differ by "
                    f"{_format_signed_amount(difference)}; review missing or unclassified lines."
                )
            elif abs(difference) > 1:
                warnings.append(
                    f"{period}: reported current liabilities less extracted components differ by "
                    f"{_format_signed_amount(difference)} within the 1% review tolerance; "
                    "check rounding and missing or unclassified lines."
                )

        debt_maturity_unsplit = (
            "debt_maturity_unspecified" in by_key
            and "short_term_debt" in missing
            and "long_term_debt" in missing
        )
        if missing:
            if debt_maturity_unsplit:
                warnings.append(
                    f"{period}: debt components were extracted, but the balance-sheet presentation does not state their current or non-current maturities; confirm against the notes and debt schedule."
                )
            missing_labels = [
                (
                    "trade receivables breakdown (the combined trade-and-other-receivables line is shown separately)"
                    if key == "trade_debtors" and "trade_and_other_receivables" in by_key
                    else "trade payables breakdown (the combined trade-and-other-payables line is shown separately)"
                    if key == "trade_creditors" and "trade_and_other_payables" in by_key
                    else BALANCE_SHEET_CLASSIFICATIONS.get(key, key.replace("_", " ")).lower()
                )
                for key in missing
                if not (debt_maturity_unsplit and key in {"short_term_debt", "long_term_debt"})
            ]
            if missing_labels:
                warnings.append(
                    f"{period}: no extracted line found for {', '.join(missing_labels)}."
                )
        combined_caption_keys = {
            "trade_and_other_receivables",
            "trade_and_other_payables",
        }.intersection(by_key)
        if combined_caption_keys:
            captions = " and ".join(
                BALANCE_SHEET_CLASSIFICATIONS[key].lower()
                for key in sorted(combined_caption_keys)
            )
            warnings.append(
                f"{period}: {captions} are retained as combined captions and are not treated as pure trade receivables or payables; obtain a breakdown before including them in borrowing-base, working-capital or NTOA calculations."
            )
        if "debt_maturity_unspecified" in by_key and not debt_maturity_unsplit:
            warnings.append(
                f"{period}: a debt component has no stated current or non-current maturity; confirm against the notes and debt schedule."
            )
        if unclassified:
            warnings.append(f"{period}: unclassified balance-sheet lines need review ({', '.join(unclassified)}).")
        period_reviews.append(
            {
                "period": period,
                "period_label": _display_period_label(
                    period,
                    [entry.get("source_period") for entry in entries],
                ),
                "classifications": classifications,
                "missing_categories": missing,
                "unclassified_lines": unclassified,
                "checks": checks,
            }
        )

    return {
        "ready": bool(period_reviews) and not issues and not warnings,
        "periods": period_reviews,
        "warnings": warnings,
        "issues": issues,
    }


def _income_statement_review(rows: list[dict]) -> dict:
    """Check P&L alias agreement and reported gross-profit arithmetic.

    These checks do not derive or replace a financial value. P&L captions that
    downstream models treat as alternatives must agree for the same period and
    currency. Revenue, cost of sales and gross profit are also compared, allowing
    for rounding. A material mismatch can indicate an OCR error, a caption-scope
    issue or an inconsistent source statement and must be reviewed.
    """
    by_period: dict[str, dict[str, dict]] = defaultdict(dict)
    rows_by_period: dict[str, list[dict]] = defaultdict(list)
    alias_groups = (
        ("revenue", "Revenue", {"revenue", "sales", "net_sales", "turnover", "operating_revenue"}),
        ("operating profit", "Operating profit / EBIT", {"ebit", "operating_profit"}),
        ("profit before tax", "Profit before tax", {"pbt", "profit_before_tax", "net_profit_before_tax"}),
        ("net profit after tax", "Net profit after tax", {"net_profit", "net_profit_after_tax"}),
    )
    for row in rows:
        if str(row.get("statement") or "").lower() != "pnl":
            continue
        key = str(row.get("row_key") or "").lower()
        period = str(row.get("period") or "Unspecified period")
        rows_by_period[period].append(row)
        if key in {"revenue", "cogs", "gross_profit"}:
            by_period[period][key] = row

    period_reviews: list[dict] = []
    warnings: list[str] = []
    issues: list[str] = []
    alias_conflicts: list[dict] = []
    checks_by_period: dict[str, list[dict]] = defaultdict(list)
    for period, period_rows in sorted(rows_by_period.items()):
        for group_key, label, aliases in alias_groups:
            candidates = [
                row for row in period_rows
                if str(row.get("row_key") or "").lower() in aliases
                and row.get("value") is not None
            ]
            if len(candidates) < 2:
                continue
            reasons = financial_alias_conflict_reasons(
                [
                    {
                        "value": row.get("value"),
                        "currency": row.get("currency"),
                        "source_period": _source_period_label(row, period),
                    }
                    for row in candidates
                ],
                period,
            )
            try:
                amounts = [float(row["value"]) for row in candidates]
                difference = round(max(amounts) - min(amounts), 2)
            except (KeyError, TypeError, ValueError):
                difference = 0.0
            check = {
                "name": f"{label} captions agree",
                "status": "review" if reasons else "reconciled",
                "difference": difference,
                "input_keys": [str(row.get("row_key") or "") for row in candidates],
                "reasons": reasons,
            }
            checks_by_period[period].append(check)
            if reasons:
                source_rows = [
                    {
                        "row_key": str(row.get("row_key") or ""),
                        "row_label": str(row.get("row_label") or row.get("row_key") or label),
                        "raw_label": str(row.get("raw_label") or row.get("row_label") or row.get("row_key") or label),
                        "source_filename": str(row.get("source_filename") or "Uploaded statement"),
                        "value": row.get("value"),
                        "currency": row.get("currency"),
                        **({"source_page": row["source_page"]} if row.get("source_page") else {}),
                    }
                    for row in candidates
                ]
                alias_conflicts.append({
                    "period": period,
                    "period_label": _display_period_label(
                        period,
                        [_source_period_label(row, period) for row in candidates],
                    ),
                    "group": group_key,
                    "label": label,
                    "reasons": reasons,
                    "source_rows": source_rows,
                })
                issues.append(
                    f"{period}: {label} captions conflict ({', '.join(reasons)}); "
                    "confirm the source line before using this figure."
                )

    for period, entries in sorted(by_period.items()):
        required = ("revenue", "cogs", "gross_profit")
        missing = [key for key in required if key not in entries or entries[key].get("value") is None]
        if missing:
            if len(missing) < len(required):
                warnings.append(
                    f"{period}: gross-profit arithmetic was not checked because "
                    f"{', '.join(missing)} were not available as reconciled statement lines."
                )
            continue
        source_rows = [entries[key] for key in required]
        if not financial_sources_compatible([
            financial_source_identity(row, period) for row in source_rows
        ]):
            warnings.append(
                f"{period}: revenue, cost of sales and gross profit were not compared because they come from different source files."
            )
            continue
        source_periods = [
            {_source_period_label(row, period)} for row in source_rows
        ]
        if not financial_period_labels_compatible(source_periods, period):
            warnings.append(
                f"{period}: revenue, cost of sales and gross profit were not compared because their source reporting periods differ."
            )
            continue
        currencies = [row.get("currency") for row in source_rows]
        if not currencies_compatible(currencies):
            warnings.append(
                f"{period}: revenue, cost of sales and gross profit were not compared because their currencies differ or are unidentified."
            )
            continue
        try:
            revenue = float(entries["revenue"]["value"])
            cost_of_sales = abs(float(entries["cogs"]["value"]))
            reported_gross_profit = float(entries["gross_profit"]["value"])
        except (TypeError, ValueError, KeyError):
            continue
        if not all(math.isfinite(value) for value in (revenue, cost_of_sales, reported_gross_profit)):
            continue

        calculated_gross_profit = revenue - cost_of_sales
        difference = reported_gross_profit - calculated_gross_profit
        tolerance = max(1.0, abs(revenue) * 0.005)
        status = "reconciled" if abs(difference) <= tolerance else "review"
        check = {
            "name": "Revenue less cost of sales = gross profit",
            "status": status,
            "difference": round(difference, 2),
            "tolerance": round(tolerance, 2),
            "input_keys": list(required),
        }
        checks_by_period[period].append(check)
        if status == "review":
            issue = (
                f"{period}: the extracted revenue, cost of sales and gross profit do not reconcile "
                f"(difference {_format_signed_amount(difference)})."
            )
            issues.append(issue)

    for period, checks in sorted(checks_by_period.items()):
        candidates = rows_by_period.get(period, [])
        period_reviews.append({
            "period": period,
            "period_label": _display_period_label(
                period,
                [_source_period_label(row, period) for row in candidates],
            ),
            "checks": checks,
        })

    return {
        "ready": not issues,
        "periods": period_reviews,
        "warnings": warnings,
        "issues": issues,
        "alias_conflicts": alias_conflicts,
    }


def _cash_flow_review(rows: list[dict]) -> dict:
    """Validate an extracted cash-flow statement without inventing missing lines.

    Cash-flow totals are checked against their three activity categories.  When
    adjacent balance-sheet periods expose cash balances, the reported cash
    movement is also reconciled to that balance-sheet movement.  Both checks
    are deliberately review signals: a statement can contain restricted cash,
    foreign-exchange movements, or a different reporting perimeter.
    """
    cash_flows: dict[str, dict[str, dict]] = defaultdict(dict)
    balance_sheet_cash: dict[str, list[dict]] = defaultdict(list)
    net_profit: dict[str, list[dict]] = defaultdict(list)

    for row in rows:
        period = str(row.get("period") or "Unspecified period")
        key = str(row.get("row_key") or "").lower()
        statement = str(row.get("statement") or "").lower()
        value = row.get("value")
        if value is None:
            continue
        try:
            amount = float(value)
        except (TypeError, ValueError):
            continue
        if statement == "cf" and key in CASH_FLOW_CLASSIFICATIONS:
            cash_flows[period][key] = row
        elif statement == "bs" and key in {"cash_and_bank", "cash_and_equivalents", "cash"}:
            balance_sheet_cash[period].append(row)
        elif statement == "pnl" and key in {"net_profit", "net_profit_after_tax"}:
            net_profit[period].append(row)

    period_reviews: list[dict] = []
    warnings: list[str] = []
    issues: list[str] = []

    cash_alias_priority = {
        key: index
        for index, key in enumerate(BALANCE_SHEET_ALIAS_GROUPS["cash_and_bank"])
    }
    net_profit_alias_priority = {"net_profit": 0, "net_profit_after_tax": 1}

    def select_financial_alias(
        candidates: list[dict], period: str, priority: dict[str, int]
    ) -> tuple[dict | None, list[str]]:
        reasons = financial_alias_conflict_reasons(
            [
                {
                    "value": candidate.get("value"),
                    "currency": candidate.get("currency"),
                    "source_period": (
                        candidate.get("source_period")
                        or candidate.get("period_label")
                        or period
                    ),
                }
                for candidate in candidates
            ],
            period,
        )
        if reasons:
            return None, reasons
        if not candidates:
            return None, []
        selected = min(
            candidates,
            key=lambda candidate: priority.get(
                str(candidate.get("row_key") or "").lower(), len(priority)
            ),
        )
        return selected, []

    def select_balance_sheet_cash(period: str) -> tuple[dict | None, list[str]]:
        return select_financial_alias(
            balance_sheet_cash.get(period, []), period, cash_alias_priority
        )

    def select_net_profit(period: str) -> tuple[dict | None, list[str]]:
        return select_financial_alias(
            net_profit.get(period, []), period, net_profit_alias_priority
        )

    ordered_periods = sorted(cash_flows, key=_period_sort_key)
    for period in ordered_periods:
        entries = cash_flows[period]
        exchange_rate_effect = entries.get("effect_of_exchange_rate_changes")
        reported_cash_movement_includes_exchange_effect = True if exchange_rate_effect is None else None
        exchange_basis_ambiguous = False
        missing = [
            key
            for key in ("operating_cashflow", "investing_cashflow", "financing_cashflow", "net_change_in_cash")
            if key not in entries
        ]
        checks: list[dict] = []
        activity_keys = (
            "operating_cashflow",
            "investing_cashflow",
            "financing_cashflow",
            "effect_of_exchange_rate_changes",
            "net_change_in_cash",
        )
        required_activity_keys = (
            "operating_cashflow",
            "investing_cashflow",
            "financing_cashflow",
            "net_change_in_cash",
        )
        activity_period_consistent = financial_period_labels_compatible(
            [
                {_source_period_label(entries.get(key), period)}
                for key in activity_keys
                if key in entries
            ],
            period,
        )
        activity_currency_consistent = currencies_compatible(
            [entries[key].get("currency") for key in activity_keys if key in entries]
        )
        activity_sources_consistent = financial_sources_compatible([
            financial_source_identity(entries[key], period) for key in required_activity_keys if key in entries
        ])
        separate_exchange_source = (
            exchange_rate_effect is not None and "net_change_in_cash" in entries
            and not financial_sources_compatible([
                financial_source_identity(entries["net_change_in_cash"], period),
                financial_source_identity(exchange_rate_effect, period),
            ])
        )
        if not activity_sources_consistent:
            warnings.append(
                f"{period}: cash-flow activity lines come from different source files; activity totals were not compared."
            )
            if exchange_rate_effect is not None:
                reported_cash_movement_includes_exchange_effect = None
        elif separate_exchange_source:
            warnings.append(
                f"{period}: the exchange-rate effect comes from a separate source file. "
                "Confirm it covers the same cash-flow statement and reporting perimeter "
                "before comparing cash movements."
            )
            reported_cash_movement_includes_exchange_effect = None
        if not activity_currency_consistent:
            warnings.append(f"{period}: cash-flow lines use different or unidentified currencies; activity totals were not compared.")
        if not activity_period_consistent:
            warnings.append(
                f"{period}: cash-flow lines use different reporting periods; activity totals were not compared."
            )
        if (
            all(key in entries for key in required_activity_keys)
            and activity_currency_consistent
            and activity_period_consistent
            and activity_sources_consistent
            and not separate_exchange_source
        ):
            activity_total = sum(
                float(entries[key]["value"])
                for key in ("operating_cashflow", "investing_cashflow", "financing_cashflow")
            )
            reported_change = float(entries["net_change_in_cash"]["value"])
            if exchange_rate_effect is not None:
                with_exchange = activity_total + float(exchange_rate_effect["value"])
                before_exchange_difference = reported_change - activity_total
                with_exchange_difference = reported_change - with_exchange
                if with_exchange == activity_total:
                    reported_cash_movement_includes_exchange_effect = True
                elif abs(with_exchange_difference) != abs(before_exchange_difference):
                    reported_cash_movement_includes_exchange_effect = (
                        abs(with_exchange_difference) < abs(before_exchange_difference)
                    )
                else:
                    exchange_basis_ambiguous = True
                expected_reported_change = (
                    with_exchange if reported_cash_movement_includes_exchange_effect else activity_total
                )
                difference = (
                    reported_change - expected_reported_change
                    if reported_cash_movement_includes_exchange_effect is not None
                    else min((before_exchange_difference, with_exchange_difference), key=abs)
                )
            else:
                difference = reported_change - activity_total
            tolerance = max(1.0, abs(reported_change) * 0.005)
            status = "reconciled" if abs(difference) <= tolerance else "review"
            if status == "review" and exchange_rate_effect is not None:
                reported_cash_movement_includes_exchange_effect = None
            if exchange_rate_effect is not None and reported_cash_movement_includes_exchange_effect is None:
                status = "review"
            if exchange_rate_effect is None:
                check_name = "Operating + investing + financing = net cash movement"
            elif reported_cash_movement_includes_exchange_effect is None:
                check_name = "Operating, investing, financing and exchange-rate effect versus net cash movement"
            elif reported_cash_movement_includes_exchange_effect:
                check_name = "Operating + investing + financing + exchange-rate effect = net cash movement"
            else:
                check_name = "Operating + investing + financing = net increase before exchange-rate effect"
            checks.append(
                {
                    "name": check_name,
                    "status": status,
                    "difference": round(difference, 2),
                }
            )
            if status == "review":
                issues.append(
                    f"{period}: the reported net cash movement does not establish whether it includes the exchange-rate effect."
                    if exchange_basis_ambiguous else
                    f"{period}: cash-flow activity totals do not reconcile to the reported net cash movement."
                )

        if (period in balance_sheet_cash and "net_change_in_cash" in entries
                and exchange_rate_effect is not None and reported_cash_movement_includes_exchange_effect is None):
            warnings.append(
                f"{period}: net cash movement was not compared with balance-sheet cash because "
                "the exchange-rate effect's inclusion in the reported movement could not be established."
            )
        if (period in balance_sheet_cash and "net_change_in_cash" in entries
                and (exchange_rate_effect is None or reported_cash_movement_includes_exchange_effect is not None)):
            current_cash_row, current_cash_conflicts = select_balance_sheet_cash(period)
            if current_cash_conflicts:
                warnings.append(
                    f"{period}: balance-sheet cash aliases conflict on "
                    f"{', '.join(current_cash_conflicts)}; net cash movement was not compared with balance-sheet cash."
                )
            else:
                prior_balance_sheet_period = _adjacent_prior_annual_period(
                    period,
                    entries["net_change_in_cash"].get("source_period"),
                )
                if not prior_balance_sheet_period:
                    warnings.append(
                        f"{period}: source cash-flow period '{entries['net_change_in_cash'].get('source_period') or period}' "
                        "was not compared with annual balance-sheet cash because it is not explicitly annual."
                    )
                elif prior_balance_sheet_period not in balance_sheet_cash:
                    warnings.append(
                        f"{period}: net cash movement was not compared with balance-sheet cash because "
                        f"the adjacent prior-period cash balance ({prior_balance_sheet_period}) is unavailable."
                    )
                else:
                    previous_cash_row, previous_cash_conflicts = select_balance_sheet_cash(
                        prior_balance_sheet_period
                    )
                    if previous_cash_conflicts:
                        warnings.append(
                            f"{period}: balance-sheet cash aliases conflict on "
                            f"{', '.join(previous_cash_conflicts)} for adjacent period "
                            f"{prior_balance_sheet_period}; net cash movement was not compared with balance-sheet cash."
                        )
                    elif previous_cash_row is not None:
                        cash_flow_period_label = _source_period_label(
                            entries["net_change_in_cash"], period
                        )
                        if not financial_period_labels_compatible(
                            [
                                {cash_flow_period_label},
                                {_source_period_label(current_cash_row, period)},
                            ],
                            period,
                        ):
                            warnings.append(
                                f"{period}: net cash movement was not compared with balance-sheet cash because the reporting dates differ."
                            )
                        elif not _adjacent_balance_sheet_dates(current_cash_row, previous_cash_row):
                            warnings.append(
                                f"{period}: net cash movement was not compared with balance-sheet cash because the adjacent balance-sheet dates differ."
                            )
                        else:
                            cash_currency_consistent = currencies_compatible([
                                current_cash_row.get("currency"),
                                previous_cash_row.get("currency"),
                                entries["net_change_in_cash"].get("currency"),
                            ])
                            if not cash_currency_consistent:
                                warnings.append(f"{period}: cash-flow and balance-sheet cash use different or unidentified currencies; cash movement was not compared.")
                            else:
                                balance_sheet_change = float(current_cash_row["value"]) - float(previous_cash_row["value"])
                                reported_change = float(entries["net_change_in_cash"]["value"])
                                if (
                                    not reported_cash_movement_includes_exchange_effect
                                    and entries.get("effect_of_exchange_rate_changes") is not None
                                ):
                                    reported_change += float(
                                        entries["effect_of_exchange_rate_changes"]["value"]
                                    )
                                difference = reported_change - balance_sheet_change
                                tolerance = max(1.0, abs(reported_change) * 0.01)
                                status = "reconciled" if abs(difference) <= tolerance else "review"
                                checks.append(
                                    {
                                        "name": (
                                            "Net increase + exchange-rate effect = change in balance-sheet cash"
                                            if (
                                                not reported_cash_movement_includes_exchange_effect
                                                and entries.get("effect_of_exchange_rate_changes") is not None
                                            )
                                            else "Net cash movement = change in balance-sheet cash"
                                        ),
                                        "status": status,
                                        "difference": round(difference, 2),
                                    }
                                )
                                if status == "review":
                                    warnings.append(
                                        f"{period}: cash-flow movement differs from the change in extracted balance-sheet cash; review restricted cash, FX and reporting-perimeter differences."
                                    )

        operating_cash = entries.get("operating_cashflow", {}).get("value")
        profit_row, profit_alias_conflicts = select_net_profit(period)
        period_profit = profit_row.get("value") if profit_row else None
        operating_cash_conversion = None
        operating_cash_conversion_status = "not_available"
        cash_conversion_periods_match = financial_period_labels_compatible(
            [
                {_source_period_label(entries.get("operating_cashflow"), period)},
                {_source_period_label(profit_row, period)} if profit_row else set(),
            ],
            period,
            # A comparative column may contain only its fiscal year while
            # the other statement retains the full annual end date. Allow
            # this annual continuation, but keep interim and conflicting
            # dated periods non-comparable.
            allow_annual_continuation=True,
        )
        if profit_alias_conflicts:
            operating_cash_conversion_status = "source_conflict"
            warnings.append(
                f"{period}: operating cash conversion was not calculated because "
                f"net-profit aliases conflict on {', '.join(profit_alias_conflicts)}."
            )
        elif operating_cash is not None and period_profit is not None:
            if not cash_conversion_periods_match:
                operating_cash_conversion_status = "period_mismatch"
                warnings.append(
                    f"{period}: operating cash conversion was not calculated because the cash-flow and net-profit periods differ."
                )
            elif not currencies_compatible([
                entries.get("operating_cashflow", {}).get("currency"),
                profit_row.get("currency") if profit_row else None,
            ]):
                operating_cash_conversion_status = "currency_mismatch"
                warnings.append(f"{period}: operating cash flow and net profit use different or unidentified currencies; cash conversion was not calculated.")
            elif not financial_sources_compatible([
                financial_source_identity(entries["operating_cashflow"], period),
                financial_source_identity(profit_row, period),
            ]):
                operating_cash_conversion_status = "source_mismatch"
                warnings.append(
                    f"{period}: operating cash conversion was not calculated because operating cash flow "
                    "and net profit come from different source files. Confirm the reporting entity and scope."
                )
            elif period_profit <= 0.0:
                operating_cash_conversion_status = "not_meaningful"
            else:
                operating_cash_conversion = round(float(operating_cash) / float(period_profit), 4)
                operating_cash_conversion_status = "available"

        if missing:
            missing_labels = [CASH_FLOW_CLASSIFICATIONS[key].lower() for key in missing]
            warnings.append(
                f"{period}: no extracted line found for {', '.join(missing_labels)}."
            )
        period_reviews.append(
            {
                "period": period,
                "period_label": _display_period_label(
                    period,
                    [entry.get("source_period") for entry in entries.values()],
                ),
                "classifications": [
                    {
                        "key": key,
                        "label": CASH_FLOW_CLASSIFICATIONS[key],
                        "value": entry.get("value"),
                        "source_filename": entry.get("source_filename"),
                    }
                    for key, entry in sorted(entries.items())
                ],
                "missing_categories": missing,
                "checks": checks,
                "activity_periods_aligned": activity_period_consistent,
                "activity_sources_aligned": activity_sources_consistent,
                "separate_exchange_source": separate_exchange_source,
                "reported_cash_movement_includes_exchange_effect": reported_cash_movement_includes_exchange_effect,
                "operating_cash_conversion": operating_cash_conversion,
                "operating_cash_conversion_status": operating_cash_conversion_status,
            }
        )

    return {
        "ready": bool(period_reviews) and not issues and not warnings,
        "periods": period_reviews,
        "warnings": warnings,
        "issues": issues,
    }


def _reconcile_financial_rows_once(
    financial_rows: list[dict],
    *,
    overrides: dict[str, int] | None = None,
) -> dict:
    """Consolidate selected source rows and expose material overlaps for review.

    ``overrides`` maps a stable conflict ID to the document ID chosen by the
    user.  It is intentionally source-level rather than value-level so the
    resulting valuation and credit paper retain an auditable source path.
    """
    overrides = overrides or {}
    grouped: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
    warnings: list[str] = []
    invalid_numeric_sources: list[dict] = []
    unit_review = assess_reporting_unit(financial_rows)

    # A P&L can continue across pages. The extractor may retain a bare annual
    # header (for example, FY2025) on the continuation page while the first
    # page carries the statement's exact year end. Fill that label only from
    # an annual period in the same uploaded document and same normalized year;
    # never borrow a date from another file or resolve conflicting dates.
    annual_period_context: dict[tuple[int, str, str], dict[date, set[str]]] = defaultdict(
        lambda: defaultdict(set)
    )
    for source_row in financial_rows:
        if not isinstance(source_row, dict):
            continue
        statement = str(source_row.get("statement") or "").strip().lower()
        if statement != "pnl":
            continue
        try:
            document_id = int(source_row.get("document_id") or 0)
        except (TypeError, ValueError):
            continue
        source_period = str(
            source_row.get("source_period") or source_row.get("period") or ""
        ).strip()
        period = normalise_financial_period(source_row.get("period"))
        for context_label in expand_mixed_source_period_label(source_period):
            end_date = financial_period_end_date(context_label)
            if (
                is_explicit_annual_period(context_label)
                and not is_explicit_interim_period({"period_label": context_label})
                and end_date
            ):
                annual_period_context[(document_id, statement, period)][end_date].add(
                    context_label
                )

    for source_row in financial_rows:
        if not isinstance(source_row, dict):
            continue
        statement = str(source_row.get("statement") or "").strip().lower()
        row_key = str(source_row.get("row_key") or source_row.get("canonical_key") or "").strip().lower()
        if not statement or not row_key:
            continue
        value = _normalised_value(source_row.get("value"), source_row.get("unit"))
        if value is None:
            if source_row.get("value") not in (None, "") and _unit_multiplier(source_row.get("unit")) is not None:
                invalid_numeric_sources.append({
                    "document_id": source_row.get("document_id"),
                    "filename": str(source_row.get("filename") or source_row.get("source_filename") or "Uploaded statement"),
                    "statement": statement, "row_key": row_key,
                    "period": normalise_financial_period(source_row.get("period")),
                    **({"source_page": source_row["source_page"]} if type(source_row.get("source_page")) is int
                       and source_row["source_page"] > 0 else {}),
                })
            continue
        period = normalise_financial_period(source_row.get("period"))
        try:
            document_id = int(source_row.get("document_id") or 0)
        except (TypeError, ValueError):
            document_id = 0
        source_period = str(
            source_row.get("source_period") or source_row.get("period") or ""
        ).strip()
        dated_context = annual_period_context.get((document_id, statement, period), {})
        if (
            statement == "pnl"
            and is_explicit_annual_period(source_period)
            and not is_explicit_interim_period({"period_label": source_period})
            and not financial_period_end_date(source_period)
            and len(dated_context) == 1
        ):
            context_labels = next(iter(dated_context.values()))
            source_period = sorted(context_labels, key=lambda label: (-len(label), label))[0]

        candidate = {
            "document_id": document_id,
            "filename": str(source_row.get("filename") or source_row.get("source_filename") or "Uploaded statement"),
            "statement": statement,
            "row_key": row_key,
            "row_label": str(source_row.get("row_label") or row_key.replace("_", " ").title()),
            "raw_label": str(
                source_row.get("raw_label")
                or source_row.get("source_text")
                or source_row.get("row_label")
                or row_key.replace("_", " ").title()
            ),
            "period": period,
            "source_period": source_period,
            "value": value,
            "currency": str(source_row.get("currency")).strip().upper() if source_row.get("currency") else None,
            "unit": source_row.get("unit"),
            "unit_source": source_row.get("unit_source"),
            "confidence": source_row.get("confidence"),
        }
        if source_row.get("review_original_value") is not None:
            candidate["value_review"] = {
                "original": source_row["review_original_value"],
                "corrected": source_row["value"],
                "unit": source_row.get("unit"),
                "reason": source_row.get("value_review_reason"),
                "reviewed_at": source_row.get("value_reviewed_at"),
            }
        for field in ("calculation_source_document_id", "calculation_source_filename"):
            if source_row.get(field) is not None:
                candidate[field] = source_row[field]
        if source_row.get("currency_source") in {"user_confirmed", "source_conflict"}:
            candidate["currency_source"] = source_row["currency_source"]
        try:
            source_page = int(source_row.get("source_page"))
        except (TypeError, ValueError):
            source_page = 0
        if source_page > 0:
            candidate["source_page"] = source_page
        grouped[(statement, row_key, period)].append(candidate)

    reconciled_rows: list[dict] = []
    conflicts: list[dict] = []
    unresolved_conflicts: list[str] = []
    unresolved_source_line_conflicts: list[dict] = []
    invalid_overrides: list[str] = []

    for (statement, row_key, period), source_candidates in sorted(grouped.items()):
        candidates_by_document: dict[int, dict] = {}
        source_line_conflict = False
        for candidate in sorted(source_candidates, key=_candidate_sort_key):
            document_id = int(candidate.get("document_id") or 0)
            existing = candidates_by_document.get(document_id)
            if existing is None:
                candidates_by_document[document_id] = candidate
            elif not _values_agree([existing, candidate]):
                source_line_conflict = True
                warnings.append(
                    f"{candidate['filename']} contains conflicting extracted values for "
                    f"{candidate['row_label']} in {period}. Review the source lines before continuing."
                )
        if source_line_conflict:
            by_document: dict[int, list[dict]] = defaultdict(list)
            for candidate in source_candidates:
                by_document[int(candidate.get("document_id") or 0)].append(candidate)
            for document_id, candidates in by_document.items():
                if _values_agree(candidates):
                    continue
                ordered_candidates = sorted(candidates, key=_candidate_sort_key)
                conflict_id = f"source-lines:{_conflict_id(statement, row_key, period)}:{document_id}"
                unresolved_source_line_conflicts.append(
                    {
                        "id": conflict_id,
                        "document_id": document_id,
                        "filename": ordered_candidates[0]["filename"],
                        "statement": statement,
                        "row_key": row_key,
                        "row_label": ordered_candidates[0]["row_label"],
                        "period": period,
                        "source_lines": [
                            {
                                "raw_label": candidate["raw_label"],
                                "value": candidate["value"],
                                "currency": candidate["currency"],
                                "confidence": candidate["confidence"],
                                **(
                                    {"source_page": candidate["source_page"]}
                                    if candidate.get("source_page")
                                    else {}
                                ),
                            }
                            for candidate in ordered_candidates
                        ],
                    }
                )
            # Do not expose an arbitrary extraction in the review model or let
            # report compilers treat it as a reconciled financial figure.
            continue
        candidates = list(candidates_by_document.values())
        preferred = sorted(candidates, key=_candidate_sort_key)[0]
        conflict_id = _conflict_id(statement, row_key, period)
        material_conflict = len(candidates) > 1 and not _values_agree(candidates)
        selected = preferred

        if material_conflict:
            requested_document_id = overrides.get(conflict_id)
            if requested_document_id is not None:
                selected_candidate = candidates_by_document.get(int(requested_document_id))
                if selected_candidate is None:
                    invalid_overrides.append(conflict_id)
                else:
                    selected = selected_candidate
            else:
                unresolved_conflicts.append(conflict_id)
            conflicts.append(
                {
                    "id": conflict_id,
                    "statement": statement,
                    "row_key": row_key,
                    "row_label": preferred["row_label"],
                    "period": period,
                    "suggested_document_id": preferred["document_id"],
                    "selected_document_id": selected["document_id"],
                    "resolved": conflict_id not in unresolved_conflicts and conflict_id not in invalid_overrides,
                    "sources": [
                        {
                            "document_id": candidate["document_id"],
                            "filename": candidate["filename"],
                            "value": candidate["value"],
                            "currency": candidate["currency"],
                            "confidence": candidate["confidence"],
                            **({"source_page": candidate["source_page"]} if candidate.get("source_page") else {}),
                        }
                        for candidate in sorted(candidates, key=_candidate_sort_key)
                    ],
                }
            )

        reconciled_row = {
            "document_id": selected["document_id"],
            "source_filename": selected["filename"],
            "statement": statement,
            "row_key": row_key,
            "row_label": selected["row_label"],
            "raw_label": selected["raw_label"],
            "period": period,
            "period_label": _display_period_label(period, [selected["source_period"]]),
            "source_period": selected["source_period"],
            "value": selected["value"],
            "currency": selected["currency"],
            "confidence": selected["confidence"],
        }
        for field in ("calculation_source_document_id", "calculation_source_filename"):
            if selected.get(field) is not None:
                reconciled_row[field] = selected[field]
        if selected.get("currency_source") in {"user_confirmed", "source_conflict"}:
            reconciled_row["currency_source"] = selected["currency_source"]
        if selected.get("source_page"):
            reconciled_row["source_page"] = selected["source_page"]
        if selected.get("value_review"):
            reconciled_row["value_review"] = selected["value_review"]
        reconciled_rows.append(reconciled_row)

    for override_id in overrides:
        if override_id not in {conflict["id"] for conflict in conflicts}:
            invalid_overrides.append(override_id)

    numeric_review = {"ready": not invalid_numeric_sources, "sources": invalid_numeric_sources, "message": ""}
    if invalid_numeric_sources:
        numeric_review["message"] = (
            "An extracted financial amount is invalid or exceeds the model's reliable whole-unit range. "
            "Check the original line and reporting scale. Correct the extracted figure in source review where available, "
            "or upload a corrected statement before preparing a report."
        )
        warnings.append(numeric_review["message"])
        reconciled_rows = []
    if not unit_review["ready"]:
        warnings.append(unit_review["message"])
        # Do not expose numbers normalized with an assumed multiplier. The
        # source-line review remains available so the owner can confirm scale.
        reconciled_rows = []
    # A conflicting reporting-currency declaration is document-level source
    # evidence. Preserve it even when an unresolved scale conflict removes
    # unnormalised rows from the reconciled output.
    currency_evidence_rows = (
        financial_rows
        if any(
            isinstance(row, dict) and row.get("currency_source") == "source_conflict"
            for row in financial_rows or []
        )
        else reconciled_rows
    )
    currency_review = assess_reporting_currency(currency_evidence_rows)
    if not currency_review["ready"]:
        warnings.append(currency_review["message"])
    income_statement = _income_statement_review(reconciled_rows)
    warnings.extend(income_statement["warnings"])
    balance_sheet = _balance_sheet_review(reconciled_rows)
    cash_flow = _cash_flow_review(reconciled_rows)
    for row in reconciled_rows:
        row.pop("source_period", None)
    return {
        "status": "needs_review" if unresolved_conflicts or unresolved_source_line_conflicts or invalid_overrides or not numeric_review["ready"] or not currency_review["ready"] or not unit_review["ready"] or income_statement["issues"] or balance_sheet["issues"] or cash_flow["issues"] else "ready",
        "rows": reconciled_rows,
        "currency_review": currency_review,
        "unit_review": unit_review,
        "numeric_review": numeric_review,
        "conflicts": conflicts,
        "unresolved_conflict_ids": unresolved_conflicts,
        "unresolved_source_line_conflicts": unresolved_source_line_conflicts,
        "invalid_override_ids": sorted(set(invalid_overrides)),
        "warnings": warnings,
        "income_statement": income_statement,
        "balance_sheet": balance_sheet,
        "cash_flow": cash_flow,
    }


def _calculated_ebitda_alternatives(rows: list[dict]) -> list[dict]:
    """Build a review option when reported EBITDA differs from selected statements.

    This deliberately requires a pre-tax-profit, finance-cost and depreciation
    bridge. Net profit plus a single tax line is not enough because compiled
    statements can include tax adjustments that do not appear in that line.
    """
    by_period: dict[str, dict[str, dict]] = defaultdict(dict)
    supplemental_depreciation: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        statement = str(row.get("statement") or "").lower()
        key = str(row.get("row_key") or row.get("canonical_key") or "").lower()
        if statement == "cf" and key == "depreciation_addback":
            supplemental_depreciation[str(row.get("period") or "Unspecified period")].append(row)
            continue
        if statement != "pnl":
            continue
        by_period[str(row.get("period") or "Unspecified period")][
            key
        ] = row

    alternatives = []
    for period, values in by_period.items():
        reported = values.get("ebitda")
        # These lines require classification before a pre-tax earnings bridge
        # can be treated as EBITDA. Match the calculation used by the model.
        if any(
            abs(float(values[key].get("value") or 0)) > 1e-9
            for key in EBITDA_BRIDGE_CAUTION_LABELS if key in values
        ):
            continue
        pbt_keys = ("pbt", "profit_before_tax", "net_profit_before_tax")
        pbt_candidates = [values[key] for key in pbt_keys if values.get(key) is not None]
        if financial_alias_conflict_reasons(
            [
                {
                    "value": candidate.get("value"),
                    "currency": candidate.get("currency"),
                    "source_period": (
                        candidate.get("source_period")
                        or candidate.get("period_label")
                        or period
                    ),
                }
                for candidate in pbt_candidates
            ],
            period,
        ):
            continue
        pbt = pbt_candidates[0] if pbt_candidates else None
        interest = values.get("interest_expense")
        depreciation = next((values[key] for key in ("depreciation_amortisation", "depreciation") if values.get(key) is not None), None)
        if depreciation is None:
            candidates = supplemental_depreciation.get(period, [])
            if len(candidates) == 1:
                depreciation = candidates[0]
        if any(item is None for item in (reported, pbt, interest, depreciation)):
            continue
        components = [reported, pbt, interest, depreciation]
        if values.get("interest_income"):
            components.append(values["interest_income"])
        if not currencies_compatible([item.get("currency") for item in components]):
            continue
        bridge_components = components[1:]
        if not financial_sources_compatible([
            financial_source_identity(item, period) for item in bridge_components
        ]):
            continue
        component_period_labels = [
            expand_mixed_source_period_label(
                item.get("source_period") or item.get("period_label") or period
            )
            for item in components
        ]
        uses_supplemental_depreciation = depreciation in supplemental_depreciation.get(period, [])
        if not financial_period_labels_compatible(
            component_period_labels,
            period,
            require_annual=not uses_supplemental_depreciation,
            allow_annual_continuation=uses_supplemental_depreciation,
        ):
            continue
        try:
            bridge = (
                float(pbt["value"])
                + abs(float(interest["value"]))
                + abs(float(depreciation["value"]))
                - float((values.get("interest_income") or {}).get("value") or 0.0)
            )
            stated = float(reported["value"])
        except (KeyError, TypeError, ValueError):
            continue
        if not math.isfinite(bridge) or not math.isfinite(stated):
            continue
        # The EBITDA calculation is a derived cross-check. Allow a wider 0.5%
        # margin for rounding than we allow when choosing between source rows.
        if _values_agree([{"value": stated}, {"value": bridge}], relative_tolerance=0.005):
            continue

        bridge_components = [pbt, interest, depreciation]
        if values.get("interest_income"):
            bridge_components.append(values["interest_income"])
        source_period_labels = [
            next(iter(labels))
            for labels in component_period_labels[1:]
            if len(labels) == 1
        ]
        bridge_period_label = _display_period_label(period, source_period_labels)
        source_names = sorted({str(item.get("source_filename") or "uploaded statements") for item in bridge_components})
        source_text = ", ".join(source_names)
        bridge_document_id, bridge_filename = financial_source_identity(pbt, period)
        alternatives.append(
            {
                "document_id": 0,
                "filename": (
                    "Calculated EBITDA (pre-tax profit + finance costs + depreciation"
                    " - interest income) from selected statements"
                    + (" including D&A from a supporting cash-flow reconciliation" if depreciation in supplemental_depreciation.get(period, []) else "")
                    + (f": {source_text}" if source_text else "")
                ),
                "statement": "pnl",
                "row_key": "ebitda",
                "row_label": "EBITDA (calculated bridge)",
                "period": period,
                "source_period": bridge_period_label,
                "value": bridge,
                "currency": str(reported.get("currency") or pbt.get("currency")).upper()
                if reported.get("currency") or pbt.get("currency") else None,
                "unit": "whole",
                "confidence": 0.0,
                "calculation_source_document_id": bridge_document_id,
                "calculation_source_filename": bridge_filename,
                "source_text": (
                    "Calculated from selected pre-tax profit, finance cost and interest-income lines plus depreciation from a supporting cash-flow reconciliation; this is supplemental note data, not a P&L subtotal."
                    if depreciation in supplemental_depreciation.get(period, [])
                    else "Calculated from the selected pre-tax profit, finance cost, depreciation and interest-income lines."
                ),
            }
        )
    return alternatives


def reconcile_financial_rows(
    financial_rows: list[dict],
    *,
    overrides: dict[str, int] | None = None,
) -> dict:
    """Reconcile overlapping figures and expose material EBITDA bridge choices.

    A stated EBITDA is often a management measure, while an annual statement may
    support a different calculation from pre-tax profit, finance costs and
    depreciation. Where both can be established and the difference is material,
    the user must choose which measure to carry into the report.
    """
    selected_overrides = overrides or {}
    preliminary = _reconcile_financial_rows_once(financial_rows, overrides=selected_overrides)
    alternatives = _calculated_ebitda_alternatives(preliminary["rows"])
    if not alternatives:
        return preliminary

    result = _reconcile_financial_rows_once(
        [*financial_rows, *alternatives],
        overrides=selected_overrides,
    )
    for conflict in result["conflicts"]:
        if conflict.get("row_key") == "ebitda":
            conflict["row_label"] = "EBITDA (reported or calculated bridge)"
            conflict["resolution_note"] = (
                "Choose the reported EBITDA line or the calculation from the selected "
                "statement lines."
            )
    return result
