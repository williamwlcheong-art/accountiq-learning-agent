"""
Valuation Advisory algorithm -- AccountIQ Phase 05.1.

Refactored per D-W1/D-W2/D-W5/D-W6:
  - Scoring-based EV/EBITDA logic removed (compute_ev_ebitda_multiple, compute_wacc,
    compute_valuation, SECTOR_STARTING_MULTIPLES, SECTOR_WEIGHTS, etc.)
  - compute_wacc_scenarios() added for High/Mid/Low WACC from researched inputs
  - compute_dcf() and compute_illiquidity_discount() retained verbatim

All computation is deterministic Python. The live provider receives the output dict and writes narrative only.
"""
from __future__ import annotations
import math
import re
from datetime import date
from collections.abc import Callable
from typing import Optional
from urllib.parse import urlparse

from financial_metrics import derive_ebitda_values, tax_adjustment_bridge_direction
from financial_reconciliation import (
    has_customer_funds,
    CUSTOMER_FUNDS_KEYS,
    BALANCE_SHEET_CLASSIFICATIONS,
    BALANCE_SHEET_ALIAS_GROUPS,
    BALANCE_SHEET_ALIAS_LABELS,
    assess_reporting_currency,
    currencies_compatible,
    annual_pnl_confirmation_periods,
    expand_mixed_source_period_label,
    financial_alias_conflict_reasons,
    financial_period_end_date,
    financial_period_labels_compatible,
    financial_source_identity,
    financial_sources_compatible,
    is_confirmed_annual_pnl_period,
    is_ambiguous_date_only_period,
    is_explicit_annual_period,
    is_explicit_interim_period,
    normalise_financial_period,
    reported_total_debt_component_check,
)


VALUATION_REVENUE_KEYS = {
    "revenue",
    "sales",
    "net_sales",
    "turnover",
    "operating_revenue",
}

VALUATION_EARNINGS_KEYS = {
    "ebitda",
    "ebit",
    "pbt",
    "profit_before_tax",
    "operating_profit",
    "net_profit_before_tax",
    "net_profit",
    "net_profit_after_tax",
}

VALUATION_DEBT_KEYS = {
    "borrowings",
    "bank_debt",
    "short_term_debt",
    "long_term_debt",
    "current_debt",
    "current_borrowings",
    "non_current_debt",
    "noncurrent_debt",
    "non_current_borrowings",
    "total_debt",
    "debt_maturity_unspecified",
}
VALUATION_CASH_KEYS = {"cash_and_equivalents", "cash_and_bank", "cash"}


_MANAGEMENT_INTAKE_LABELS = {
    "valuation_purpose": {
        "understand_value": "Understand what the business may be worth",
        "sale_or_transaction": "Prepare for a sale or transaction",
        "shareholder_or_employee_scheme": "Shareholder or employee share scheme",
        "succession_planning": "Succession or estate planning",
        "finance_or_investment": "Finance or investment discussions",
        "other": "Another valuation purpose",
    },
    "owner_dependency": {
        "independent": "Management team runs day-to-day operations",
        "shared": "Responsibility is shared across leadership and team",
        "important": "An owner or key person is important day to day",
        "critical": "Business depends heavily on an owner or key person",
        "unknown": "Not sure",
    },
    "customer_concentration": {
        "under_10": "Less than 10%",
        "10_to_25": "10% to 25%",
        "over_25": "More than 25%",
        "consumer_or_diversified": "Consumer or highly diversified revenue",
        "unknown": "Not sure",
    },
    "revenue_quality": {
        "mostly_contract": "Mostly contracted or recurring revenue",
        "mixed": "A mix of recurring and one-off revenue",
        "mostly_one_off": "Mostly one-off or transactional revenue",
        "unknown": "Not sure",
    },
    "revenue_outlook": {
        "lower": "Likely lower than today",
        "steady": "Broadly steady",
        "modest_growth": "Modest growth",
        "strong_growth": "Strong growth backed by pipeline or contracts",
        "not_sure": "No specific forecast provided; growth derived from uploaded financial history",
    },
}

_GROWTH_ASSUMPTION_SOURCE_LABELS = {
    "management_custom_override": "Management-supplied growth override",
    "management_outlook_lower": "Management outlook: likely lower than today",
    "management_outlook_steady": "Management outlook: broadly steady",
    "management_outlook_modest_growth": "Management outlook: modest growth",
    "management_outlook_strong_growth": "Management outlook: strong growth backed by pipeline or contracts",
    "owner_custom_override": "Management-supplied growth override",
    "owner_outlook_lower": "Management outlook: likely lower than today",
    "owner_outlook_steady": "Management outlook: broadly steady",
    "owner_outlook_modest_growth": "Management outlook: modest growth",
    "owner_outlook_strong_growth": "Management outlook: strong growth backed by pipeline or contracts",
    "historical_revenue_cagr_capped": "Uploaded revenue history: CAGR capped between -5% and 12%",
    "insufficient_history_fallback": "Model fallback: insufficient revenue history",
}

_WORKING_CAPITAL_SOURCE_LABELS = {
    "cash_classification_review_required": "Model fallback: cash and overdraft classification require review; working-capital ratio set to zero pending adviser review",
    "customer_funds_review_required": "Model fallback: customer funds require a separate operating working-capital breakdown; forecast ratio set to zero pending adviser review",
    "extracted_operating_line_items": "Uploaded balance sheet: operating working-capital line items",
    "extracted_operating_line_items_combined_caption_excluded": "Uploaded balance sheet: pure operating lines used; combined receivables/payables captions excluded",
    "extracted_current_totals": "Uploaded balance sheet: current asset and liability totals",
    "combined_receivables_payables_review_required": "Model fallback: combined receivables/payables require breakdown; working-capital ratio set to zero",
    "incomplete_operating_working_capital": "Model fallback: operating working-capital components are incomplete; working-capital ratio set to zero pending adviser review",
    "inconsistent_operating_working_capital": "Model fallback: current balance-sheet components do not reconcile to their totals; working-capital ratio set to zero pending adviser review",
    "insufficient_history_zero_assumption": "Model fallback: no usable working-capital history",
    "missing_matching_revenue_period": "Model fallback: no same-period revenue; working-capital ratio set to zero",
    "adviser_estimate": "Documented forecast assumption; evidence requires independent review",
}


def report_answer_label(field_name: str, value: str) -> str:
    """Return report-ready wording for a short management-intake answer."""
    raw = str(value or "").strip()
    if not raw:
        return "Not supplied"
    return _MANAGEMENT_INTAKE_LABELS.get(field_name, {}).get(raw, raw.replace("_", " "))


def growth_assumption_source_label(source: str) -> str:
    """Return report-ready wording for the source of the DCF growth assumption."""
    raw = str(source or "").strip()
    if not raw:
        return "Not supplied"
    return _GROWTH_ASSUMPTION_SOURCE_LABELS.get(raw, raw.replace("_", " "))


def working_capital_source_label(source: str) -> str:
    """Return report-ready wording for the source of the working-capital assumption."""
    raw = str(source or "").strip()
    if not raw:
        return "Not supplied"
    return _WORKING_CAPITAL_SOURCE_LABELS.get(raw, raw.replace("_", " "))


def debt_cash_surplus_source_label(
    *,
    debt_override_used: bool = False,
    cash_override_used: bool = False,
    surplus_assets_supplied: bool = False,
) -> str:
    """Return transparent source wording for the enterprise-to-equity bridge inputs."""
    debt_source = (
        "Debt: user-supplied debt override"
        if debt_override_used
        else "Debt: uploaded balance sheet borrowings where extracted"
    )
    cash_source = (
        "cash: user-supplied cash override"
        if cash_override_used
        else "cash: uploaded balance sheet cash balance"
    )
    surplus_source = (
        "surplus assets: user-supplied amount"
        if surplus_assets_supplied
        else "surplus assets: no user-supplied amount identified"
    )
    return f"{debt_source}; {cash_source}; {surplus_source}"


def _valuation_revenue_source(rows: list[dict], period: str) -> dict | None:
    """Resolve one unambiguous revenue basis for readiness and the DCF."""
    candidates = []
    for key in ("revenue", "sales", "net_sales", "turnover", "operating_revenue"):
        for row in rows:
            if not isinstance(row, dict) or str(row.get("statement") or "").lower() != "pnl":
                continue
            if str(row.get("row_key") or row.get("canonical_key") or "").lower() != key:
                continue
            values = row.get("values")
            entries = values.items() if isinstance(values, dict) else [(row.get("period"), row.get("value"))]
            for source_period, value in entries:
                if str(source_period) != period:
                    continue
                number = _coerce_financial_value(value)
                if number is None or not math.isfinite(number):
                    continue
                details = row.get("source_details") or {}
                detail = details.get(source_period, {}) if isinstance(details, dict) else {}
                detail = detail if isinstance(detail, dict) else {}
                labels = row.get("period_labels") or {}
                currencies = row.get("currencies") or {}
                label = (detail.get("source_period") or row.get("source_period")
                         or (labels.get(source_period) if isinstance(labels, dict) else None)
                         or row.get("period_label") or source_period)
                currency = currencies.get(source_period) if isinstance(currencies, dict) else None
                candidates.append({
                    "identity": financial_source_identity(row, source_period),
                    "labels": {str(label)}, "currency": currency or row.get("currency"),
                    "value": number,
                })
    if not candidates:
        return None
    # Equal amounts in different documents still have ambiguous provenance.
    # Require agreement before selecting a figure, independent of row order.
    if (len({item["value"] for item in candidates}) != 1
            or not currencies_compatible([item["currency"] for item in candidates])
            or not financial_period_labels_compatible(
                [item["labels"] for item in candidates], period, allow_annual_continuation=True
            )
            or any(not financial_sources_compatible([left["identity"], right["identity"]])
                   for index, left in enumerate(candidates) for right in candidates[index + 1:])
            or candidates[0]["value"] <= 0):
        return None
    selected = candidates[0]
    return {
        **selected,
        "identity": (
            next((item["identity"][0] for item in candidates if item["identity"][0]), None),
            next((item["identity"][1] for item in candidates if item["identity"][1]), None),
        ),
        "labels": set().union(*(item["labels"] for item in candidates)),
    }


def _valuation_depreciation_basis(rows: list[dict], period: str) -> tuple[float | None, str | None, bool]:
    """Select D&A from the same source as the earnings basis for the DCF."""
    candidates = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        values = row.get("values")
        entries = values.items() if isinstance(values, dict) else [(row.get("period"), row.get("value"))]
        for source_period, value in entries:
            if normalise_financial_period(source_period) != normalise_financial_period(period):
                continue
            number = _coerce_financial_value(value)
            if number is None or not math.isfinite(number):
                continue
            details = row.get("source_details") or {}
            detail = details.get(source_period, {}) if isinstance(details, dict) else {}
            detail = detail if isinstance(detail, dict) else {}
            labels = row.get("period_labels") or {}
            label = (detail.get("source_period") or row.get("source_period")
                     or (labels.get(source_period) if isinstance(labels, dict) else None)
                     or row.get("period_label") or source_period)
            currencies = row.get("currencies") or {}
            currency = currencies.get(source_period) if isinstance(currencies, dict) else None
            candidates.append({
                "statement": str(row.get("statement") or "pnl").lower(),
                "key": str(row.get("row_key") or row.get("canonical_key") or "").lower(),
                "value": number,
                "identity": financial_source_identity(row, source_period),
                "label": str(label or period),
                "currency": currency or row.get("currency"),
            })

    earnings_keys = ("ebitda", "ebit", "operating_profit", "pbt", "profit_before_tax",
                     "net_profit_before_tax", "net_profit", "net_profit_after_tax")
    anchor = next((row for key in earnings_keys for row in candidates
                   if row["statement"] == "pnl" and row["key"] == key), None)
    excluded = False
    for statement, key, source in (
        ("pnl", "depreciation_amortisation", "pnl"), ("pnl", "depreciation", "pnl"),
        ("pnl", "amortisation", "pnl"), ("pnl", "amortization", "pnl"),
        ("cf", "depreciation_addback", "cash_flow_reconciliation"),
    ):
        for row in candidates:
            if row["statement"] != statement or row["key"] != key:
                continue
            if anchor is None:
                continue
            if not financial_sources_compatible([anchor["identity"], row["identity"]]):
                excluded = True
                continue
            if not currencies_compatible([anchor["currency"], row["currency"]]):
                continue
            if not financial_period_labels_compatible(
                [{anchor["label"]}, {row["label"]}], period,
                allow_annual_continuation=statement == "cf",
            ):
                continue
            return abs(row["value"]), source, False
    return None, None, excluded


def valuation_future_source_issues(financial_rows: list[dict], base_period: str | None,
                                   valuation_date: date) -> list[str]:
    """Identify source periods that postdate a requested historical valuation."""
    issues = []
    earnings_keys = VALUATION_REVENUE_KEYS | VALUATION_EARNINGS_KEYS
    for row in financial_rows:
        if not isinstance(row, dict) or str(row.get("statement") or "").lower() != "pnl":
            continue
        if str(row.get("row_key") or row.get("canonical_key") or "").lower() not in earnings_keys:
            continue
        values = row.get("values")
        periods = values.keys() if isinstance(values, dict) else [row.get("period")]
        for period in periods:
            if not base_period or normalise_financial_period(period) != normalise_financial_period(base_period):
                continue
            labels = row.get("period_labels") or {}
            details = row.get("source_details") or {}
            detail = details.get(period, {}) if isinstance(details, dict) else {}
            label = ((detail.get("source_period") if isinstance(detail, dict) else None)
                     or row.get("source_period_exact") or row.get("source_period")
                     or (labels.get(period) if isinstance(labels, dict) else None)
                     or row.get("period_label") or period)
            end = financial_period_end_date(label)
            year = _period_year(label)
            if (end and end > valuation_date) or (not end and year is not None and year > valuation_date.year):
                issues.append(f"The valuation P&L source period {label} is after the requested valuation date {valuation_date.isoformat()}.")
    snapshot = latest_balance_sheet_snapshot(financial_rows)
    label = snapshot.get("period_label") or snapshot.get("period")
    end = financial_period_end_date(label)
    year = _period_year(label)
    if (end and end > valuation_date) or (not end and year is not None and year > valuation_date.year):
        issues.append(f"The latest balance-sheet source period {label} is after the requested valuation date {valuation_date.isoformat()}.")
    return list(dict.fromkeys(issues))


def assess_valuation_financial_readiness(
    financial_rows: list[dict],
    confirmed_annual_pnl_periods: object = None,
) -> dict:
    """Check whether extracted rows can support a professional valuation report.

    The owner should not have to compensate for poor extraction by answering
    more valuation questions. Instead, the live report flow needs at least a
    recognisable revenue base and an earnings/profit basis from the uploaded
    statements before a DCF/multiples report can be prepared.
    """
    revenue_periods: set[str] = set()
    earnings_periods: set[str] = set()
    debt_periods: set[str] = set()
    cash_periods: set[str] = set()
    balance_sheet_periods: set[str] = set()
    interim_pnl_rows: list[dict] = []
    ambiguous_pnl_rows = [
        row for row in financial_rows
        if isinstance(row, dict)
        and str(row.get("statement") or "").lower() == "pnl"
        and is_ambiguous_date_only_period(row)
    ]
    unconfirmed_ambiguous_pnl_rows = [
        row for row in ambiguous_pnl_rows
        if not is_confirmed_annual_pnl_period(row, confirmed_annual_pnl_periods)
    ]
    model_financial_rows = []
    for row in financial_rows:
        if not isinstance(row, dict):
            model_financial_rows.append(row)
            continue
        if str(row.get("statement") or "").lower() == "pnl" and is_explicit_interim_period(row):
            interim_pnl_rows.append(row)
            continue
        if (
            str(row.get("statement") or "").lower() == "pnl"
            and is_ambiguous_date_only_period(row)
            and not is_confirmed_annual_pnl_period(row, confirmed_annual_pnl_periods)
        ):
            continue
        model_financial_rows.append(row)

    for row in model_financial_rows:
        statement = str(row.get("statement") or "").lower()
        key = str(row.get("row_key") or row.get("canonical_key") or "").lower()
        period = str(row.get("period") or "")
        value = row.get("value")
        if value is None and isinstance(row.get("values"), dict):
            for nested_period, nested_value in row["values"].items():
                nested_row = {
                    "statement": row.get("statement"),
                    "row_key": key,
                    "period": nested_period,
                    "period_label": row.get("period_label"),
                    "value": nested_value,
                }
                nested = assess_valuation_financial_readiness(
                    [nested_row], confirmed_annual_pnl_periods
                )
                revenue_periods.update(nested.get("revenue_periods", []))
                earnings_periods.update(nested.get("earnings_periods", []))
                debt_periods.update(nested.get("debt_periods", []))
                cash_periods.update(nested.get("cash_periods", []))
                balance_sheet_periods.update(nested.get("balance_sheet_periods", []))
            continue
        try:
            number = float(value)
        except (TypeError, ValueError):
            continue
        if not math.isfinite(number):
            continue
        if statement == "pnl" and (
            is_explicit_interim_period(row)
            or (
                is_ambiguous_date_only_period(row)
                and not is_confirmed_annual_pnl_period(row, confirmed_annual_pnl_periods)
            )
        ):
            continue
        if statement == "pnl" and key in VALUATION_REVENUE_KEYS and number > 0:
            revenue_periods.add(period)
        if statement == "pnl" and key in VALUATION_EARNINGS_KEYS:
            earnings_periods.add(period)
        if statement == "bs" and key in VALUATION_DEBT_KEYS:
            debt_periods.add(period)
        if statement == "bs" and key in VALUATION_CASH_KEYS:
            cash_periods.add(period)
        if statement == "bs" and period:
            balance_sheet_periods.add(period)

    # Preserve source identity and exact period labels when checking the
    # earnings bridge. Grouping numeric values alone loses that evidence.
    ebitda_warnings: list[str] = []
    earnings_sources: dict[str, dict] = {}
    ebitda_periods = set(derive_ebitda_values(
        model_financial_rows, warnings=ebitda_warnings, basis_sources=earnings_sources
    ))
    common_periods = revenue_periods & ebitda_periods
    matching_valuation_periods = set()
    unresolved_revenue_periods = set()
    for period in common_periods:
        revenue_source = _valuation_revenue_source(model_financial_rows, period)
        earnings_source = earnings_sources.get(period)
        if revenue_source is None:
            unresolved_revenue_periods.add(period)
        if not revenue_source or not earnings_source:
            continue
        if (
            financial_sources_compatible([revenue_source["identity"], earnings_source["identity"]])
            and currencies_compatible([revenue_source["currency"], earnings_source["currency"]])
            and financial_period_labels_compatible(
                [revenue_source["labels"], earnings_source["labels"]], period,
                allow_annual_continuation=True,
            )
        ):
            matching_valuation_periods.add(period)
    valuation_base_period = (
        max(matching_valuation_periods, key=_period_sort_key)
        if matching_valuation_periods
        else None
    )
    depreciation_row_value, depreciation_source, depreciation_source_mismatch = (
        _valuation_depreciation_basis(model_financial_rows, valuation_base_period)
        if valuation_base_period else (None, None, False)
    )
    depreciation_reported = depreciation_row_value is not None
    requires_maintenance_capex_confirmation = bool(
        valuation_base_period and not depreciation_reported
    )

    issues: list[str] = []
    warnings: list[str] = list(ebitda_warnings)
    if unresolved_revenue_periods:
        warnings.append(
            "Revenue source lines conflict or cannot be matched for "
            + ", ".join(sorted(unresolved_revenue_periods))
            + ". Review the amounts, reporting dates, currencies and source files."
        )
    currency_review = assess_reporting_currency(financial_rows)
    issues.extend(currency_review["issues"])
    if not revenue_periods:
        issues.append("revenue")
    if not earnings_periods:
        issues.append("EBITDA or profit")
    elif not ebitda_periods:
        issues.append("EBITDA basis")
    if revenue_periods and ebitda_periods and not matching_valuation_periods:
        issues.append("same-source revenue and EBITDA" if common_periods else "same-period revenue and EBITDA")
    if interim_pnl_rows and (not revenue_periods or not earnings_periods):
        issues.append("annual P&L basis")
    if unconfirmed_ambiguous_pnl_rows:
        issues.append("annual P&L period confirmation")
    if interim_pnl_rows:
        interim_labels = sorted({
            str(row.get("period_label") or row.get("period") or "Unspecified period")
            for row in interim_pnl_rows
        })
        warnings.append(
            "Explicit interim P&L periods ("
            + "; ".join(interim_labels)
            + ") are not annualized and are excluded from the valuation cash-flow model. "
            "Provide annual P&L statements for a supportable base period."
        )
    if ambiguous_pnl_rows:
        if unconfirmed_ambiguous_pnl_rows:
            ambiguous_labels = sorted({
                str(row.get("period_label") or row.get("period") or "Unspecified date")
                for row in unconfirmed_ambiguous_pnl_rows
            })
            warnings.append(
                "Date-only P&L periods ("
                + "; ".join(ambiguous_labels)
                + ") are excluded from annual valuation calculations until confirmed as full-year figures."
            )
        else:
            confirmed_labels = sorted({
                str(row.get("period_label") or row.get("period") or "Unspecified date")
                for row in ambiguous_pnl_rows
            })
            warnings.append(
                "Owner-confirmed full-year P&L periods ("
                + "; ".join(confirmed_labels)
                + ") use date-only source labels; coverage duration is not independently verified by the statement label."
            )
    if valuation_base_period and (
        max(revenue_periods, key=_period_sort_key) != valuation_base_period
        or max(ebitda_periods, key=_period_sort_key) != valuation_base_period
    ):
        warnings.append(
            f"The valuation cash-flow model uses {valuation_base_period}, the latest period with both revenue and EBITDA; "
            "newer extracted figures are not period-matched."
        )
    if common_periods - matching_valuation_periods:
        warnings.append(
            "Revenue and EBITDA from different source files or reporting cutoffs were excluded. "
            "Use matching annual statement figures for the valuation base."
        )
    if requires_maintenance_capex_confirmation:
        if depreciation_source_mismatch:
            warnings.append(
                f"Depreciation for {valuation_base_period} was found in a different source file and was excluded from the DCF."
            )
        warnings.append(
            f"No depreciation or amortisation from the matched source was reported for the DCF base period {valuation_base_period}. "
            "Provide a supported annual maintenance-capex estimate; the model will not assume zero reinvestment."
        )
    elif depreciation_source == "cash_flow_reconciliation":
        warnings.append(
            f"Depreciation and amortisation for DCF base period {valuation_base_period} comes from a supporting cash-flow reconciliation, not a P&L line; it is used as a reinvestment proxy only."
        )
    if len(revenue_periods) == 1:
        warnings.append("Only one revenue period was extracted; the report will have limited trend analysis.")
    if len(ebitda_periods) == 1:
        warnings.append("Only one earnings period was extracted; the report will have limited earnings trend analysis.")
    latest_balance_sheet_period = (
        max(balance_sheet_periods, key=_period_sort_key)
        if balance_sheet_periods
        else None
    )
    if (
        valuation_base_period
        and latest_balance_sheet_period
        and normalise_financial_period(latest_balance_sheet_period)
        != normalise_financial_period(valuation_base_period)
    ):
        warnings.append(
            f"The DCF base uses {valuation_base_period}, while the latest balance sheet is {latest_balance_sheet_period}. "
            "Working capital is calculated from the balance-sheet period only when same-period revenue is available."
        )
    latest_balance_sheet = latest_balance_sheet_snapshot(financial_rows)
    warnings.extend(latest_balance_sheet.get("warnings", []))
    working_capital_basis = "insufficient_history_zero_assumption"
    if latest_balance_sheet["values"]:
        working_capital_basis = derive_reinvestment_assumptions(
            latest_balance_sheet["values"],
            revenue_for_balance_sheet_snapshot(financial_rows, latest_balance_sheet),
            0,
            cash_review_required="cash_and_bank" in latest_balance_sheet.get("conflicted_alias_groups", []),
        )["working_capital_source"]
        if working_capital_basis in {
            "cash_classification_review_required",
            "customer_funds_review_required",
            "combined_receivables_payables_review_required",
            "incomplete_operating_working_capital",
            "inconsistent_operating_working_capital",
            "insufficient_history_zero_assumption",
        }:
            warnings.append(
                "The balance sheet does not establish a complete operating working-capital figure. "
                "A supported forecast ratio is required in the valuation review before report preparation. "
                "Check combined captions and missing or inconsistent balances."
            )
        elif working_capital_basis == "missing_matching_revenue_period":
            warnings.append(
                "The balance-sheet working capital has no matching positive annual revenue for its "
                "reporting date. Provide a supported forecast ratio in the valuation review before report preparation."
            )
    debt_alias_conflicts = set(latest_balance_sheet.get("conflicted_alias_groups") or [])
    requires_debt_confirmation = (
        bool(debt_alias_conflicts & {"total_debt", "short_term_debt", "long_term_debt"})
        or interest_bearing_debt_from_snapshot(
            latest_balance_sheet["values"], debt_alias_conflicts
        ) is None
    )
    requires_cash_confirmation = not any(
        key in latest_balance_sheet["values"]
        for key in ("cash_and_bank", "cash_and_equivalents", "cash")
    )
    negative_cash = any(
        latest_balance_sheet["values"].get(key) is not None and latest_balance_sheet["values"][key] < 0
        for key in ("cash_and_equivalents", "cash_and_bank", "cash")
    )
    if "cash_and_bank" in debt_alias_conflicts:
        requires_cash_confirmation = True
        requires_debt_confirmation = True
        warnings.append("The latest cash source lines conflict. Confirm available cash and total debt, including any overdraft once.")
    if negative_cash:
        requires_cash_confirmation = True
        requires_debt_confirmation = True
        warnings.append(
            "The latest cash balance is negative. Confirm available cash and total interest-bearing debt "
            "against the bank reconciliation, including any overdraft once, before calculating equity value."
        )
    if requires_debt_confirmation:
        warnings.append(
            "A complete interest-bearing debt amount was not identified for the latest balance-sheet period. "
            "Provide both current and non-current debt lines, a stated total borrowings line, or confirm debt at "
            "the valuation date (enter $0 if there are no borrowings)."
        )
    if requires_cash_confirmation:
        warnings.append(
            "No cash line was identified for the latest balance-sheet period. Confirm cash at the valuation date, or enter $0 if there is no cash balance."
        )

    return {
        "ready": not issues,
        "issues": issues,
        "warnings": warnings,
        "currency_review": currency_review,
        "revenue_periods": sorted(revenue_periods),
        "earnings_periods": sorted(earnings_periods),
        "ebitda_periods": sorted(ebitda_periods, key=_period_sort_key),
        "valuation_base_period": valuation_base_period,
        "depreciation_reported": depreciation_reported,
        "depreciation_base": depreciation_row_value,
        "depreciation_source": depreciation_source,
        "requires_maintenance_capex_confirmation": requires_maintenance_capex_confirmation,
        "debt_periods": sorted(debt_periods),
        "cash_periods": sorted(cash_periods),
        "balance_sheet_periods": sorted(balance_sheet_periods, key=_period_sort_key),
        "latest_balance_sheet_period": latest_balance_sheet_period,
        "requires_debt_confirmation": requires_debt_confirmation,
        "requires_cash_confirmation": requires_cash_confirmation,
        "working_capital_review_required": working_capital_basis not in {
            "extracted_operating_line_items", "extracted_current_totals",
        },
        "annual_pnl_confirmation_periods": annual_pnl_confirmation_periods(financial_rows),
    }


def _coerce_financial_value(value: object) -> float | None:
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text:
        return None
    is_negative = text.startswith("(") and text.endswith(")")
    cleaned = (
        text.strip("()")
        .replace("$", "")
        .replace(",", "")
        .replace("%", "")
        .strip()
    )
    try:
        number = float(cleaned)
    except ValueError:
        return None
    return -number if is_negative else number


def _normalise_financial_row_input(financial_rows: list[dict]) -> dict[str, dict[str, dict[str, float]]]:
    """Convert flat DB rows or grouped prompt rows into statement/key/period maps."""
    grouped: dict[str, dict[str, dict[str, float]]] = {}

    def add_value(statement: object, key: object, period: object, value: object) -> None:
        period_text = str(period or "").strip()
        key_text = str(key or "").strip().lower()
        if not period_text or not key_text:
            return
        number = _coerce_financial_value(value)
        if number is None:
            return
        statement_text = str(statement or "pnl").strip().lower()
        grouped.setdefault(statement_text, {}).setdefault(key_text, {})[period_text] = number

    for row in financial_rows or []:
        if not isinstance(row, dict):
            continue
        statement = row.get("statement", "pnl")
        key = row.get("row_key") or row.get("canonical_key")
        values = row.get("values")
        if isinstance(values, dict):
            for period, value in values.items():
                add_value(statement, key, period, value)
        else:
            add_value(statement, key, row.get("period"), row.get("value"))

    return grouped


def _period_sort_key(period: str) -> tuple[int, int, str]:
    """Sort likely financial periods oldest-to-newest while preserving labels."""
    text = str(period)
    matches = re.findall(r"\d{2,4}", text)
    if not matches:
        return (1, 0, text.lower())
    raw_year = matches[-1]
    year = int(raw_year)
    if len(raw_year) == 2:
        year += 2000 if year < 80 else 1900
    return (0, year, text.lower())


def financial_period_display_labels(
    financial_rows: list[dict],
    statement: str | None = None,
) -> dict[str, str]:
    """Map normalized periods to retained source labels for report display."""
    labels_by_period: dict[str, set[str]] = {}
    for row in financial_rows or []:
        if not isinstance(row, dict):
            continue
        row_statement = str(row.get("statement") or "").lower()
        if statement and row_statement != statement.lower():
            continue
        values = row.get("values")
        source_periods = list(values) if isinstance(values, dict) else [row.get("period")]
        period_labels = row.get("period_labels")
        for source_period in source_periods:
            if not source_period:
                continue
            period = normalise_financial_period(source_period)
            label = (
                period_labels.get(str(source_period))
                if isinstance(period_labels, dict)
                else None
            )
            if not label and (
                not isinstance(values, dict)
                or str(source_period) == str(row.get("period") or "")
            ):
                label = row.get("period_label")
            labels_by_period.setdefault(period, set()).update(
                expand_mixed_source_period_label(label or source_period)
            )
    display_labels: dict[str, str] = {}
    for period, labels in labels_by_period.items():
        if not labels:
            continue
        if len(labels) == 1:
            display_labels[period] = next(iter(labels))
            continue

        # A statement continuation page may omit the full annual heading and
        # retain only its fiscal year. Ratio tables also combine P&L periods
        # with balance-sheet snapshots, so the shared source-period check must
        # confirm that both describe the same date before collapsing labels.
        if financial_period_labels_compatible(
            [labels], period, allow_annual_continuation=True
        ):
            display_labels[period] = max(
                labels,
                key=lambda label: (
                    financial_period_end_date(label) is not None,
                    len(label),
                    label.lower(),
                ),
            )
        else:
            display_labels[period] = f"{period} (mixed source periods)"
    return display_labels


def _latest_statement_period_labels(
    grouped: dict[str, dict[str, dict[str, float]]], statement: str
) -> list[str]:
    """Return the latest available period for each row in one statement."""
    periods = {
        normalise_financial_period(sorted(series, key=_period_sort_key)[-1])
        for series in grouped.get(statement, {}).values()
        if series
    }
    return sorted(periods, key=_period_sort_key)


def _series_for_keys(
    grouped: dict[str, dict[str, dict[str, float]]],
    statement: str,
    keys: tuple[str, ...],
) -> dict[str, float]:
    statement_rows = grouped.get(statement, {})
    for key in keys:
        series = statement_rows.get(key)
        if series:
            return dict(series)
    return {}


def _currency_cell(value: float | None) -> str:
    if value is None:
        return "Not available"
    return f"${float(value):,.0f}"


def _percentage_cell(value: float | None) -> str:
    if value is None:
        return "Not available"
    return f"{float(value):.1f}%"


def _working_capital_percentage_cell(value: float, *, precise: bool = False) -> str:
    # Preserve the precision accepted for a documented adviser assumption.
    if not precise:
        return _percentage_cell(value)
    text = f"{float(value):.2f}"
    return (text[:-1] if text.endswith("0") else text) + "%"


def _multiple_cell(value: float | None) -> str:
    if value is None:
        return "Not available"
    return f"{float(value):.2f}x"


def build_financial_performance_table(financial_rows: list[dict]) -> dict:
    """Build a report-ready summary P&L table from extracted P&L rows.

    The generated valuation report should not rely on the language model to
    decide which financial figures to present. This table uses only uploaded
    statement rows that were extracted into AccountIQ's canonical keys, and
    derives simple bridge rows where enough uploaded data exists. Expenses are
    shown as deductions so a reader can see the route from revenue to EBITDA.
    """
    period_display_labels = financial_period_display_labels(financial_rows, "pnl")
    pnl_source_lines: dict[tuple[str, str], list[dict]] = {}
    for source_row in financial_rows or []:
        if not isinstance(source_row, dict) or str(source_row.get("statement") or "pnl").lower() != "pnl":
            continue
        source_key = str(source_row.get("row_key") or source_row.get("canonical_key") or "").strip().lower()
        if not source_key:
            continue
        source_values = source_row.get("values")
        period_values = source_values.items() if isinstance(source_values, dict) else [(source_row.get("period"), source_row.get("value"))]
        source_currencies = source_row.get("currencies")
        source_period_labels = source_row.get("period_labels")
        for raw_period, raw_value in period_values:
            if not raw_period or raw_value in (None, ""):
                continue
            value = _coerce_financial_value(raw_value)
            if value is None:
                continue
            period = str(raw_period).strip()
            currency = (
                source_currencies.get(period)
                if isinstance(source_currencies, dict) and period in source_currencies
                else source_row.get("currency")
            )
            source_label = (
                source_period_labels.get(period)
                if isinstance(source_period_labels, dict)
                else None
            )
            if not source_label and (not isinstance(source_values, dict) or period == str(source_row.get("period") or "").strip()):
                source_label = source_row.get("source_period_exact") or source_row.get("period_label") or source_row.get("source_period") or period
            pnl_source_lines.setdefault((source_key, period), []).append({
                "value": value,
                "currency": str(currency or "").strip().upper() or None,
                "source_period": expand_mixed_source_period_label(source_label or period),
                "row_key": source_key,
            })

    supplemental_da_lines: dict[str, list[dict]] = {}
    for source_row in financial_rows or []:
        if not isinstance(source_row, dict):
            continue
        statement = str(source_row.get("statement") or "").strip().lower()
        source_key = str(source_row.get("row_key") or source_row.get("canonical_key") or "").strip().lower()
        if statement != "cf" or source_key != "depreciation_addback":
            continue
        source_values = source_row.get("values")
        period_values = source_values.items() if isinstance(source_values, dict) else [(source_row.get("period"), source_row.get("value"))]
        source_currencies = source_row.get("currencies")
        source_period_labels = source_row.get("period_labels")
        for raw_period, raw_value in period_values:
            if not raw_period or raw_value in (None, ""):
                continue
            value = _coerce_financial_value(raw_value)
            if value is None:
                continue
            period = str(raw_period).strip()
            currency = (
                source_currencies.get(period)
                if isinstance(source_currencies, dict) and period in source_currencies
                else source_row.get("currency")
            )
            source_label = (
                source_period_labels.get(period)
                if isinstance(source_period_labels, dict)
                else None
            )
            if not source_label and (not isinstance(source_values, dict) or period == str(source_row.get("period") or "").strip()):
                source_label = source_row.get("source_period_exact") or source_row.get("period_label") or source_row.get("source_period") or period
            supplemental_da_lines.setdefault(period, []).append({
                "value": value,
                "currency": str(currency or "").strip().upper() or None,
                "source_period": expand_mixed_source_period_label(source_label or period),
                "row_key": source_key,
                "source_label": str(source_row.get("raw_label") or source_row.get("row_label") or "depreciation / amortisation"),
                "source_filename": str(source_row.get("source_filename") or source_row.get("filename") or ""),
                "source_page": source_row.get("source_page"),
            })

    source_line_infos: dict[str, dict[str, dict | None]] = {}
    source_line_statuses: dict[str, dict[str, str]] = {}

    def resolve_series(name: str, keys: tuple[str, ...]) -> dict[str, float]:
        values: dict[str, float] = {}
        infos: dict[str, dict | None] = {}
        statuses: dict[str, str] = {}
        periods = sorted(
            {period for key in keys for candidate_key, period in pnl_source_lines if candidate_key == key},
            key=_period_sort_key,
        )
        for period in periods:
            candidates = [candidate for key in keys for candidate in pnl_source_lines.get((key, period), [])]
            if not candidates:
                continue
            reasons = financial_alias_conflict_reasons(candidates, period)
            if set(reasons) - {"reporting dates"}:
                statuses[period] = "Review source lines"
                infos[period] = {"status": "source_conflict"}
                continue
            label_sets = [set(candidate["source_period"]) for candidate in candidates]
            if (
                "reporting dates" in reasons
                or any(not financial_period_labels_compatible([labels], period, allow_annual_continuation=True) for labels in label_sets)
                or not financial_period_labels_compatible(label_sets, period, allow_annual_continuation=True)
            ):
                statuses[period] = "Not comparable"
                infos[period] = {"status": "period_mismatch"}
                continue
            selected = next(candidate for key in keys for candidate in candidates if candidate["row_key"] == key)
            values[period] = float(selected["value"])
            infos[period] = {
                "labels": set().union(*label_sets),
                "currency": selected["currency"],
                "status": None,
            }
        source_line_infos[name] = infos
        source_line_statuses[name] = statuses
        return values

    revenue = resolve_series("revenue", ("revenue", "sales", "turnover", "operating_revenue"))
    direct_costs_raw = resolve_series("direct_costs", ("cogs", "cost_of_sales", "direct_costs"))
    gross_profit = resolve_series("gross_profit", ("gross_profit",))
    other_income = resolve_series("other_income", ("other_income",))
    operating_expenses_raw = resolve_series("operating_expenses", ("operating_expenses", "total_expenses"))
    ebitda = resolve_series("ebitda", ("ebitda",))
    depreciation_raw = resolve_series("depreciation", ("depreciation_amortisation", "depreciation", "amortisation", "amortization"))
    ebit = resolve_series("ebit", ("ebit", "operating_profit"))
    interest_income = resolve_series("interest_income", ("interest_income",))
    interest_raw = resolve_series("interest_expense", ("interest_expense",))
    profit_before_tax = resolve_series("profit_before_tax", ("pbt", "profit_before_tax", "net_profit_before_tax"))
    tax_raw = resolve_series("tax", ("tax", "tax_expense", "income_tax"))
    total_taxation_raw = resolve_series("total_taxation_adjustments", ("total_taxation_adjustments",))
    net_profit = resolve_series("net_profit", ("net_profit", "net_profit_after_tax"))
    owner_remuneration = resolve_series("owner_remuneration", ("owner_remuneration",))

    supplemental_da_used: dict[str, list[dict]] = {}
    for period, candidates in supplemental_da_lines.items():
        # A P&L D&A line takes priority. The note is used only as a fallback,
        # so the same reported expense cannot be shown twice in the bridge.
        if period in depreciation_raw or period in source_line_statuses.get("depreciation", {}):
            continue
        reasons = financial_alias_conflict_reasons(candidates, period)
        if reasons:
            source_line_statuses.setdefault("depreciation", {})[period] = "Review source lines"
            source_line_infos.setdefault("depreciation", {})[period] = {"status": "source_conflict"}
            continue
        selected = candidates[0]
        earning_info = next((
            source_line_infos.get(name, {}).get(period)
            for name in ("ebit", "profit_before_tax", "net_profit")
            if source_line_infos.get(name, {}).get(period)
        ), None)
        if earning_info and earning_info.get("status"):
            source_line_statuses.setdefault("depreciation", {})[period] = str(earning_info["status"])
            source_line_infos.setdefault("depreciation", {})[period] = {"status": "period_mismatch"}
            continue
        if earning_info and (
            not financial_period_labels_compatible(
                [set(selected["source_period"]), set(earning_info["labels"])],
                period,
                allow_annual_continuation=True,
            )
            or not currencies_compatible([selected.get("currency"), earning_info.get("currency")])
        ):
            source_line_statuses.setdefault("depreciation", {})[period] = "Not comparable"
            source_line_infos.setdefault("depreciation", {})[period] = {"status": "period_mismatch"}
            continue
        depreciation_raw[period] = float(selected["value"])
        source_line_infos.setdefault("depreciation", {})[period] = {
            "labels": set(selected["source_period"]),
            "currency": selected.get("currency"),
            "status": None,
        }
        supplemental_da_used[period] = candidates

    def combination_status(period: str, *line_names: str) -> str | None:
        infos = [source_line_infos.get(name, {}).get(period) for name in line_names]
        if any(info and info.get("status") == "source_conflict" for info in infos):
            return "Review source lines"
        if any(info and info.get("status") == "period_mismatch" for info in infos):
            return "Not comparable"
        if any(info is None for info in infos):
            return "Not available"
        labels = [set(info["labels"]) for info in infos if info]
        if not financial_period_labels_compatible(labels, period, allow_annual_continuation=True):
            return "Not comparable"
        currencies = [info.get("currency") for info in infos if info]
        if not currencies_compatible(currencies):
            known = {currency for currency in currencies if currency}
            return "Currency mismatch" if len(known) > 1 else "Currency not identified"
        return None

    def expense_series(series: dict[str, float]) -> dict[str, float]:
        return {
            period: -abs(float(value))
            for period, value in series.items()
            if value is not None
        }

    def residual_expense_series(
        total_series: dict[str, float],
        component_series: list[dict[str, float]],
        component_source_names: list[str],
    ) -> dict[str, float]:
        residual: dict[str, float] = {}
        for period, total_value in total_series.items():
            contributing_sources = [
                name
                for name, series in zip(component_source_names, component_series)
                if period in series or period in source_line_statuses.get(name, {})
            ]
            if combination_status(period, "operating_expenses", *contributing_sources) is not None:
                continue
            component_total = sum(
                float(series.get(period) or 0.0)
                for series in component_series
            )
            value = float(total_value) - component_total
            if abs(value) > 0.5:
                residual[period] = value
        return residual

    def latest_abs(series: dict[str, float]) -> float:
        if not series:
            return 0.0
        latest_period = sorted(series, key=_period_sort_key)[-1]
        return abs(float(series.get(latest_period) or 0.0))

    def direct_cost_series() -> dict[str, float]:
        if direct_costs_raw:
            return expense_series(direct_costs_raw)
        if source_line_statuses.get("direct_costs"):
            return {}
        derived: dict[str, float] = {}
        for period, revenue_value in revenue.items():
            gross_value = gross_profit.get(period)
            if (
                revenue_value is not None
                and gross_value is not None
                and combination_status(period, "revenue", "gross_profit") is None
            ):
                derived[period] = float(gross_value) - float(revenue_value)
        return derived

    direct_costs = direct_cost_series()
    if gross_profit:
        gross_profit_series = dict(gross_profit)
    else:
        gross_profit_series = {
            period: float(revenue_value) + float(direct_costs[period])
            for period, revenue_value in revenue.items()
            if (
                revenue_value is not None
                and period in direct_costs
                and period in direct_costs_raw
                and combination_status(period, "revenue", "direct_costs") is None
            )
        }

    if operating_expenses_raw:
        operating_expenses = expense_series(operating_expenses_raw)
    elif source_line_statuses.get("operating_expenses"):
        operating_expenses = {}
    else:
        operating_expenses = {
            period: float(ebitda_value) - float(gross_profit_series[period])
            for period, ebitda_value in ebitda.items()
            if (
                ebitda_value is not None
                and period in gross_profit_series
                and combination_status(period, "ebitda", "gross_profit") is None
            )
        }

    opex_breakdown_candidates: list[tuple[str, str, dict[str, float], bool]] = [
        (
            "Key expense breakdown - wages and salaries",
            "wages_salaries",
            expense_series(resolve_series("wages_salaries", ("wages_salaries", "wages", "salaries"))),
            True,
        ),
        (
            "Key expense breakdown - rent and occupancy",
            "rent_occupancy",
            expense_series(resolve_series("rent_occupancy", ("rent_occupancy", "rent", "occupancy_costs"))),
            True,
        ),
        (
            "Key expense breakdown - advertising and marketing",
            "advertising_marketing",
            expense_series(resolve_series("advertising_marketing", ("advertising_marketing", "marketing", "advertising"))),
            False,
        ),
        (
            "Key expense breakdown - insurance",
            "insurance",
            expense_series(resolve_series("insurance", ("insurance",))),
            False,
        ),
        (
            "Key expense breakdown - motor vehicle expenses",
            "motor_vehicle_expenses",
            expense_series(resolve_series("motor_vehicle_expenses", ("motor_vehicle_expenses", "vehicle_costs"))),
            False,
        ),
        (
            "Key expense breakdown - repairs and maintenance",
            "repairs_maintenance",
            expense_series(resolve_series("repairs_maintenance", ("repairs_maintenance", "repairs", "maintenance"))),
            False,
        ),
        (
            "Key expense breakdown - administration and professional fees",
            "admin_professional_fees",
            expense_series(resolve_series("admin_professional_fees", ("admin_professional_fees", "admin_expenses", "professional_fees"))),
            False,
        ),
    ]
    latest_total_opex = latest_abs(operating_expenses)
    materiality_threshold = latest_total_opex * 0.10 if latest_total_opex else 0.0
    opex_breakdown: list[tuple[str, str, dict[str, float]]] = []
    for label, source_name, series, always_show in opex_breakdown_candidates:
        if not series and not source_line_statuses.get(source_name):
            continue
        if always_show or latest_abs(series) >= materiality_threshold or source_line_statuses.get(source_name):
            opex_breakdown.append((label, source_name, series))
    residual_opex = (
        residual_expense_series(
            operating_expenses,
            [series for _label, _source_name, series in opex_breakdown],
            [source_name for _label, source_name, _series in opex_breakdown],
        )
        if opex_breakdown
        else {}
    )
    explicit_other_opex = expense_series(
        resolve_series("other_operating_expenses", ("other_operating_expenses", "other_expenses"))
    )
    other_opex = (
        explicit_other_opex
        if explicit_other_opex or source_line_statuses.get("other_operating_expenses")
        else residual_opex
    )
    if other_opex or source_line_statuses.get("other_operating_expenses"):
        opex_breakdown.append(("Key expense breakdown - other operating expenses", "other_operating_expenses", other_opex))

    depreciation = expense_series(depreciation_raw)
    depreciation_label = "Less: depreciation and amortisation"
    if supplemental_da_used:
        depreciation_label = "Less: depreciation and amortisation (supporting cash-flow reconciliation where shown)"
    owner_remuneration_expenses = expense_series(owner_remuneration)
    tax_source_values = dict(tax_raw)
    tax_source_keys = {period: "tax" for period in tax_raw}
    for period, amount in total_taxation_raw.items():
        # Some compiled accounts give both a tax-expense detail and a broader
        # taxation-adjustments total used to calculate reported after-tax
        # profit. Prefer that aggregate for the bridge, so we do not count the
        # detail and total twice.
        tax_source_values[period] = amount
        tax_source_keys[period] = "total_taxation_adjustments"
    has_aggregate_tax = "total_taxation_adjustments" in tax_source_keys.values()

    def tax_source_labels(row_key: str, period: str) -> list[str]:
        labels: list[str] = []
        for row in financial_rows or []:
            if not isinstance(row, dict):
                continue
            if str(row.get("statement") or "pnl").lower() != "pnl":
                continue
            if str(row.get("row_key") or row.get("canonical_key") or "").lower() != row_key:
                continue
            values = row.get("values")
            source_periods = (
                {str(item) for item in values}
                if isinstance(values, dict)
                else {str(row.get("period") or "")}
            )
            if period not in source_periods:
                continue
            descriptions = row.get("source_labels")
            has_period_description = False
            if isinstance(descriptions, dict):
                description = descriptions.get(period)
                if isinstance(description, (list, tuple, set)):
                    labels.extend(str(item) for item in description if str(item).strip())
                    has_period_description = bool(description)
                elif description:
                    labels.append(str(description))
                    has_period_description = True
            if not has_period_description:
                label = row.get("raw_label") or row.get("row_label")
                if isinstance(label, (list, tuple, set)):
                    labels.extend(str(item) for item in label if str(item).strip())
                elif label:
                    labels.append(str(label))
        return labels

    tax_charge: dict[str, float | None] = {}
    tax_directions: set[str] = set()
    for period, amount in tax_source_values.items():
        direction = tax_adjustment_bridge_direction(
            tax_source_labels(tax_source_keys[period], period), float(amount)
        )
        if direction is None:
            tax_charge[period] = None
            tax_directions.add("unconfirmed")
        elif direction < 0:
            tax_charge[period] = abs(float(amount))
            tax_directions.add("benefit")
        else:
            tax_charge[period] = -abs(float(amount))
            tax_directions.add("expense")

    tax_source_statuses: dict[str, str] = {}
    for period in set(source_line_statuses.get("tax", {})) | set(source_line_statuses.get("total_taxation_adjustments", {})):
        preferred = (
            "total_taxation_adjustments"
            if period in total_taxation_raw or period in source_line_statuses.get("total_taxation_adjustments", {})
            else "tax"
        )
        status = source_line_statuses.get(preferred, {}).get(period)
        if status:
            tax_source_statuses[period] = status
            tax_charge[period] = None
            tax_directions.add("unconfirmed")

    if tax_directions == {"unconfirmed"}:
        tax_label = "Reported tax line (direction unconfirmed)"
    elif "unconfirmed" in tax_directions:
        tax_label = "Reported tax adjustment (source direction shown where identified)"
    elif tax_directions == {"benefit"}:
        tax_label = "Reported income tax benefit"
    elif tax_directions == {"expense", "benefit"}:
        tax_label = "Reported income tax expense / benefit"
    elif "expense" in tax_directions and has_aggregate_tax:
        tax_label = "Less: reported tax charge (aggregate where stated)"
    elif "expense" in tax_directions:
        tax_label = "Less: income tax expense"
    else:
        tax_label = "Reported tax adjustment"
    # Accountant totals differ in scope: some include depreciation, interest,
    # owner salaries or other income and some show those separately. Expose the
    # arithmetic gap instead of presenting a false gross-profit-to-EBITDA tie.
    operating_scope_bridge = {
        period: (
            float(ebitda[period])
            - float(gross_profit_series[period])
            - float(other_income.get(period, 0.0))
            - float(operating_expenses[period])
            - float(owner_remuneration_expenses.get(period, 0.0))
        )
        for period in ebitda.keys() & gross_profit_series.keys() & operating_expenses.keys()
        if combination_status(
            period,
            "ebitda",
            "gross_profit",
            "operating_expenses",
            *(line for line in ("other_income", "owner_remuneration") if period in source_line_infos.get(line, {})),
        ) is None
    }
    if not any(abs(value) > 1 for value in operating_scope_bridge.values()):
        operating_scope_bridge = {}
    if ebit:
        ebit_series = dict(ebit)
    elif source_line_statuses.get("ebit"):
        ebit_series = {}
    else:
        ebit_series = {
            period: float(ebitda_value) + float(depreciation[period])
            for period, ebitda_value in ebitda.items()
            if (
                ebitda_value is not None
                and period in depreciation
                and combination_status(period, "ebitda", "depreciation") is None
            )
        }

    metrics: list[tuple[str, dict[str, float | None]]] = [
        ("Revenue", revenue),
        ("Less: direct costs / cost of sales", direct_costs),
        ("Gross profit", gross_profit_series),
        ("Other income (reported total; source line)", other_income),
        ("Less: operating expenses before EBITDA", operating_expenses),
        ("Reconciliation to EBITDA (derived)", operating_scope_bridge),
        # This is source detail, not another deduction: owner pay is already
        # reflected in reported PBT/EBITDA and may sit outside the accountant's
        # operating-expense subtotal. Keep it out of all bridge calculations.
        ("Owner/shareholder remuneration (source detail; included in EBITDA)", owner_remuneration_expenses),
        *((label, series) for label, _source_name, series in opex_breakdown),
        ("EBITDA", ebitda),
        (depreciation_label, depreciation),
        ("EBIT", ebit_series),
        ("Interest income", interest_income),
        ("Less: interest expense", expense_series(interest_raw)),
        ("Profit before tax", profit_before_tax),
        (tax_label, tax_charge),
        ("Net profit after tax", net_profit),
    ]
    metric_source_names = {
        "Revenue": "revenue",
        "Less: direct costs / cost of sales": "direct_costs",
        "Gross profit": "gross_profit",
        "Other income (reported total; source line)": "other_income",
        "Less: operating expenses before EBITDA": "operating_expenses",
        "Owner/shareholder remuneration (source detail; included in EBITDA)": "owner_remuneration",
        "EBITDA": "ebitda",
        depreciation_label: "depreciation",
        "EBIT": "ebit",
        "Interest income": "interest_income",
        "Less: interest expense": "interest_expense",
        "Profit before tax": "profit_before_tax",
        "Net profit after tax": "net_profit",
        "Key expense breakdown - wages and salaries": "wages_salaries",
        "Key expense breakdown - rent and occupancy": "rent_occupancy",
        "Key expense breakdown - advertising and marketing": "advertising_marketing",
        "Key expense breakdown - insurance": "insurance",
        "Key expense breakdown - motor vehicle expenses": "motor_vehicle_expenses",
        "Key expense breakdown - repairs and maintenance": "repairs_maintenance",
        "Key expense breakdown - administration and professional fees": "admin_professional_fees",
        "Key expense breakdown - other operating expenses": "other_operating_expenses",
    }
    if tax_source_statuses:
        source_line_statuses["tax_status"] = tax_source_statuses
        metric_source_names[tax_label] = "tax_status"
    metrics = [
        (label, series)
        for label, series in metrics
        if series or source_line_statuses.get(metric_source_names.get(label, ""))
    ]
    periods = sorted(
        {period for _label, series in metrics for period in series},
        key=_period_sort_key,
    )
    if not periods or not metrics:
        return {"headers": [], "rows": []}

    rows = []
    source_period_details: dict[str, str] = {}
    metric_names_for_detail = [
        (label, name)
        for label, name in metric_source_names.items()
        if name in source_line_infos
    ]
    for period in periods:
        present_infos = [
            (label, source_line_infos[name].get(period))
            for label, name in metric_names_for_detail
            if source_line_infos.get(name, {}).get(period)
            and not source_line_infos[name][period].get("status")
        ]
        if len(present_infos) < 2:
            continue
        labels = [set(info["labels"]) for _label, info in present_infos if info]
        currencies = [info.get("currency") for _label, info in present_infos if info]
        if financial_period_labels_compatible(labels, period, allow_annual_continuation=True) and currencies_compatible(currencies):
            continue
        detail_items = []
        for label, info in present_infos:
            if not info:
                continue
            source_labels = sorted(
                (
                    item for item in info["labels"]
                    if not re.fullmatch(r"(?:FY\s*)?(?:19|20)\d{2}|FY\s*\d{2}", item, re.IGNORECASE)
                ),
                key=lambda item: (-len(item), item.lower()),
            )
            source_label = source_labels[0] if source_labels else period
            currency = info.get("currency")
            detail_items.append(f"{label}: {source_label}" + (f" ({currency})" if currency else " (currency not identified)"))
        if detail_items:
            source_period_details[period] = "; ".join(detail_items)

    for label, series in metrics:
        row = [label]
        for period in periods:
            value = series.get(period)
            status = source_line_statuses.get(metric_source_names.get(label, ""), {}).get(period)
            row.append(_bridge_cell(float(value)) if value is not None else (status or "Not available"))
        rows.append(row)
        if label == "EBITDA":
            margin_row = ["EBITDA margin"]
            for period in periods:
                status = combination_status(period, "ebitda", "revenue")
                if status:
                    margin_status = "Not available" if status == "Not available" else status
                    margin_row.append(margin_status)
                elif period in series and revenue.get(period) not in (None, 0):
                    margin_row.append(f"{float(series[period]) / float(revenue[period]) * 100:.1f}%")
                else:
                    margin_row.append("Not available")
            rows.append(margin_row)
    if supplemental_da_used:
        def supplemental_source_text(period: str) -> str:
            sources = supplemental_da_used.get(period)
            if not sources:
                return "Not used; P&L depreciation and amortisation was available."
            source = sources[0]
            source_period = sorted(str(label) for label in source.get("source_period", set()))
            parts = [
                "Source caption: " + str(source.get("source_label") or "depreciation / amortisation"),
                "source period: " + (" / ".join(source_period) if source_period else period),
                "supporting cash-flow reconciliation; not a P&L line or cash-flow activity",
            ]
            if source.get("source_filename"):
                parts.append("file: " + str(source["source_filename"]))
            try:
                page = int(source.get("source_page"))
            except (TypeError, ValueError):
                page = 0
            if page > 0:
                parts.append(f"PDF page {page}")
            return "; ".join(parts)

        rows.append([
            "Supplemental D&A source trail",
            *[supplemental_source_text(period) for period in periods],
        ])
    if source_period_details:
        rows.insert(0, ["Source-period detail"] + [source_period_details.get(period, "No mismatch identified") for period in periods])
    return {
        "headers": ["Metric"] + [period_display_labels.get(period, period) for period in periods],
        "rows": rows,
    }


def build_financial_ratio_table(financial_rows: list[dict]) -> dict:
    """Build report-ready profitability, liquidity and solvency ratios.

    Ratio inputs must use compatible source periods, currencies and captions.
    Incompatible dates and conflicting aliases are surfaced instead of being
    combined just because they share a normalized fiscal-year key.
    """
    period_display_labels = financial_period_display_labels(financial_rows)
    revenue_keys = ("revenue", "sales", "turnover", "operating_revenue")
    gross_profit_keys = ("gross_profit",)
    ebitda_keys = ("ebitda",)
    net_profit_keys = ("net_profit", "net_profit_after_tax")
    current_assets_keys = BALANCE_SHEET_ALIAS_GROUPS["total_current_assets"]
    current_liabilities_keys = BALANCE_SHEET_ALIAS_GROUPS["total_current_liabilities"]
    cash_keys = BALANCE_SHEET_ALIAS_GROUPS["cash_and_bank"]
    receivables_keys = BALANCE_SHEET_ALIAS_GROUPS["trade_debtors"]
    total_liabilities_keys = ("total_liabilities",)
    equity_keys = BALANCE_SHEET_ALIAS_GROUPS["shareholders_equity"]

    source_lines: dict[tuple[str, str, str], list[dict]] = {}
    for row in financial_rows or []:
        if not isinstance(row, dict):
            continue
        statement = str(row.get("statement") or "pnl").strip().lower()
        key = str(row.get("row_key") or row.get("canonical_key") or "").strip().lower()
        if not key:
            continue
        row_values = row.get("values")
        period_values = (
            row_values.items()
            if isinstance(row_values, dict)
            else [(row.get("period"), row.get("value"))]
        )
        row_currencies = row.get("currencies")
        row_period_labels = row.get("period_labels")
        for raw_period, raw_value in period_values:
            if not raw_period or raw_value in (None, ""):
                continue
            value = _coerce_financial_value(raw_value)
            if value is None:
                continue
            period = str(raw_period).strip()
            currency = (
                row_currencies.get(period)
                if isinstance(row_currencies, dict) and period in row_currencies
                else row.get("currency")
            )
            currency = str(currency or "").strip().upper() or None
            period_label = (
                row_period_labels.get(period)
                if isinstance(row_period_labels, dict)
                else None
            )
            if not period_label and (
                not isinstance(row_values, dict)
                or period == str(row.get("period") or "").strip()
            ):
                period_label = row.get("period_label") or row.get("source_period")
            period_labels = expand_mixed_source_period_label(period_label or period)
            source_lines.setdefault((statement, key, period), []).append({
                "value": value,
                "currency": currency,
                "source_period": period_labels,
                "row_key": key,
            })

    revenue_aliases = set(revenue_keys)
    relevant_balance_sheet_aliases = (
        set(current_assets_keys)
        | set(current_liabilities_keys)
        | set(cash_keys)
        | set(receivables_keys)
        | set(total_liabilities_keys)
        | set(equity_keys)
    )
    periods = sorted(
        {
            period
            for (statement, key, period) in source_lines
            if (
                statement == "pnl"
                and key in revenue_aliases | set(gross_profit_keys) | set(ebitda_keys) | set(net_profit_keys)
            )
            or (statement == "bs" and key in relevant_balance_sheet_aliases)
        },
        key=_period_sort_key,
    )
    if not periods:
        return {"headers": [], "rows": []}

    def resolve_line(statement: str, keys: tuple[str, ...], period: str) -> dict | None:
        candidates = [
            candidate
            for key in keys
            for candidate in source_lines.get((statement, key, period), [])
        ]
        if not candidates:
            return None
        reasons = financial_alias_conflict_reasons(candidates, period)
        hard_conflicts = set(reasons) - {"reporting dates"}
        if hard_conflicts:
            return {"status": "source_conflict"}
        label_sets = [set(candidate["source_period"]) for candidate in candidates]
        if (
            "reporting dates" in reasons
            or any(
                not financial_period_labels_compatible(
                    [labels], period, allow_annual_continuation=True
                )
                for labels in label_sets
            )
            or not financial_period_labels_compatible(
                label_sets, period, allow_annual_continuation=True
            )
        ):
            return {"status": "period_mismatch"}
        selected = next(
            candidate
            for key in keys
            for candidate in candidates
            if candidate["row_key"] == key
        )
        return {
            "value": float(selected["value"]),
            "currency": selected["currency"],
            "labels": set().union(*label_sets),
            "status": None,
        }

    def line_infos(statement: str, keys: tuple[str, ...]) -> dict[str, dict | None]:
        return {period: resolve_line(statement, keys, period) for period in periods}

    revenue_lines = line_infos("pnl", revenue_keys)
    gross_profit_lines = line_infos("pnl", gross_profit_keys)
    ebitda_lines = line_infos("pnl", ebitda_keys)
    net_profit_lines = line_infos("pnl", net_profit_keys)
    current_assets_lines = line_infos("bs", current_assets_keys)
    current_liabilities_lines = line_infos("bs", current_liabilities_keys)
    cash_lines = line_infos("bs", cash_keys)
    receivables_lines = line_infos("bs", receivables_keys)
    total_liabilities_lines = line_infos("bs", total_liabilities_keys)
    equity_lines = line_infos("bs", equity_keys)

    def input_status(infos: list[dict | None], period: str) -> str | None:
        if any(info and info.get("status") == "source_conflict" for info in infos):
            return "Review source lines"
        if any(info and info.get("status") == "period_mismatch" for info in infos):
            return "Not comparable"
        if any(info is None for info in infos):
            return "Not available"
        labels = [set(info["labels"]) for info in infos if info]
        if not financial_period_labels_compatible(
            labels, period, allow_annual_continuation=True
        ):
            return "Not comparable"
        currencies = [info.get("currency") for info in infos if info]
        if not currencies_compatible(currencies):
            known = {currency for currency in currencies if currency}
            return "Currency mismatch" if len(known) > 1 else "Currency not identified"
        return None

    def percentage_ratio(
        numerator: dict | None, denominator: dict | None, period: str
    ) -> str:
        status = input_status([numerator, denominator], period)
        if status:
            return status
        assert numerator is not None and denominator is not None
        numerator_value = float(numerator["value"])
        denominator_value = float(denominator["value"])
        if denominator_value <= 0:
            return "N/M"
        return _percentage_cell(numerator_value / denominator_value * 100)

    def multiple_ratio(
        numerator: dict | None,
        denominator: dict | None,
        period: str,
        *,
        absolute_numerator: bool = False,
        absolute_denominator: bool = False,
        require_positive_denominator: bool = False,
    ) -> str:
        status = input_status([numerator, denominator], period)
        if status:
            return status
        assert numerator is not None and denominator is not None
        numerator_value = float(numerator["value"])
        denominator_value = float(denominator["value"])
        if absolute_numerator:
            numerator_value = abs(numerator_value)
        if absolute_denominator:
            denominator_value = abs(denominator_value)
        if denominator_value == 0 or (
            require_positive_denominator and denominator_value < 0
        ):
            return "N/M"
        return _multiple_cell(numerator_value / denominator_value)

    def quick_ratio_value(period: str) -> str:
        infos = [
            cash_lines[period],
            receivables_lines[period],
            current_liabilities_lines[period],
        ]
        status = input_status(infos, period)
        if status:
            return status
        cash_info, receivables_info, liabilities_info = infos
        assert cash_info is not None and receivables_info is not None and liabilities_info is not None
        denominator = abs(float(liabilities_info["value"]))
        if denominator == 0:
            return "N/M"
        numerator = float(cash_info["value"]) + float(receivables_info["value"])
        return _multiple_cell(numerator / denominator)

    def annual_cutoff_signature(info: dict | None, period: str) -> tuple | None:
        if not info or info.get("status"):
            return None
        labels = set(info["labels"])
        if not labels or not all(is_explicit_annual_period(label) for label in labels):
            return None
        if not financial_period_labels_compatible(
            [labels], period, require_annual=True, allow_annual_continuation=True
        ):
            return None
        dates = {financial_period_end_date(label) for label in labels}
        dates.discard(None)
        if len(dates) > 1:
            return None
        if not dates:
            return ("annual-undated",)
        end_date = next(iter(dates))
        # A leap-year February year-end commonly rolls back to 28 February.
        day = min(end_date.day, 28) if end_date.month == 2 else end_date.day
        return ("annual-dated", end_date.month, day)

    def revenue_growth_value(
        previous: dict | None,
        current: dict | None,
        previous_period: str,
        period: str,
    ) -> str:
        status = input_status([current], period)
        if status:
            return status
        if not previous:
            return "Not available"
        if previous.get("status") == "source_conflict":
            return "Review source lines"
        if previous.get("status") == "period_mismatch":
            return "Not comparable"
        previous_currency = previous.get("currency")
        current_currency = current.get("currency") if current else None
        if not currencies_compatible([previous_currency, current_currency]):
            known = {currency for currency in (previous_currency, current_currency) if currency}
            return "Currency mismatch" if len(known) > 1 else "Currency not identified"
        if annual_cutoff_signature(previous, previous_period) != annual_cutoff_signature(current, period):
            return "Not comparable"
        previous_value = float(previous["value"])
        current_value = float(current["value"])
        if previous_value <= 0 or current_value < 0:
            return "Not available"
        return _percentage_cell((current_value / previous_value - 1) * 100)

    rows: list[list[str]] = []
    revenue_periods = [period for period in periods if revenue_lines[period] is not None]
    if len(revenue_periods) > 1:
        growth_by_period: dict[str, str] = {}
        previous_period: str | None = None
        for period in periods:
            current = revenue_lines[period]
            if current is None:
                growth_by_period[period] = "Not available"
                continue
            if previous_period is None:
                growth_by_period[period] = "Not available"
            else:
                previous_key = _period_sort_key(previous_period)
                current_key = _period_sort_key(period)
                adjacent_years = (
                    previous_key[0] == 0
                    and current_key[0] == 0
                    and current_key[1] - previous_key[1] == 1
                )
                growth_by_period[period] = (
                    revenue_growth_value(
                        revenue_lines[previous_period], current, previous_period, period
                    )
                    if adjacent_years
                    else "Not available"
                )
            previous_period = period
        rows.append(
            ["Revenue growth"]
            + [growth_by_period.get(period, "Not available") for period in periods]
        )

    margin_rows = (
        ("Gross margin", gross_profit_lines),
        ("EBITDA margin", ebitda_lines),
        ("Net profit margin", net_profit_lines),
    )
    for label, numerator_lines in margin_rows:
        values = [
            percentage_ratio(numerator_lines[period], revenue_lines[period], period)
            for period in periods
        ]
        if any(numerator_lines[period] is not None for period in periods):
            rows.append([label] + values)

    balance_sheet_ratios = (
        (
            "Current ratio",
            any(current_assets_lines[period] is not None or current_liabilities_lines[period] is not None for period in periods),
            [
                multiple_ratio(
                    current_assets_lines[period],
                    current_liabilities_lines[period],
                    period,
                    absolute_numerator=True,
                    absolute_denominator=True,
                )
                for period in periods
            ],
        ),
        (
            "Quick ratio",
            any(
                info is not None
                for period in periods
                for info in (cash_lines[period], receivables_lines[period], current_liabilities_lines[period])
            ),
            [quick_ratio_value(period) for period in periods],
        ),
        (
            "Total liabilities / equity",
            any(total_liabilities_lines[period] is not None or equity_lines[period] is not None for period in periods),
            [
                multiple_ratio(
                    total_liabilities_lines[period],
                    equity_lines[period],
                    period,
                    absolute_numerator=True,
                    require_positive_denominator=True,
                )
                for period in periods
            ],
        ),
    )
    for label, has_source, values in balance_sheet_ratios:
        if has_source:
            rows.append([label] + values)

    return {
        "headers": ["Ratio"] + [period_display_labels.get(period, period) for period in periods],
        "rows": rows,
    }


def _latest_statement_value(
    grouped: dict[str, dict[str, dict[str, float]]],
    statement: str,
    keys: tuple[str, ...],
    *,
    period: str | None = None,
) -> float | None:
    for key in keys:
        series = grouped.get(statement, {}).get(key)
        if not series:
            continue
        if period is not None:
            matching_periods = [
                value_period
                for value_period in series
                if normalise_financial_period(value_period) == normalise_financial_period(period)
            ]
            if not matching_periods:
                continue
            value_period = sorted(matching_periods, key=_period_sort_key)[-1]
            return series.get(value_period)
        latest_period = sorted(series, key=_period_sort_key)[-1]
        return series.get(latest_period)
    return None


def latest_balance_sheet_snapshot(financial_rows: list[dict]) -> dict:
    """Return only balance-sheet lines available for one latest reporting date.

    Carrying a line forward from an older balance sheet can silently combine
    unlike dates in working capital, debt and cash calculations. Missing lines
    in the latest snapshot therefore stay missing, even when they share a
    normalized fiscal-year key with a newer balance-sheet date.
    """
    grouped = _normalise_financial_row_input(financial_rows)
    balance_sheet = grouped.get("bs", {})
    periods = {
        period
        for series in balance_sheet.values()
        for period in series
    }
    if not periods:
        return {
            "period": None,
            "period_label": None,
            "values": {},
            "warnings": [],
            "conflicted_alias_groups": [],
        }
    latest_period = sorted(periods, key=_period_sort_key)[-1]
    latest_period = normalise_financial_period(latest_period)

    # Keep source-period metadata while selecting rows. The normalized fiscal
    # year is useful for ordering, but it is not precise enough to combine a
    # March balance with December debt when both normalize to FY2025.
    latest_entries: dict[str, dict[str, object]] = {}
    for row in financial_rows or []:
        if not isinstance(row, dict) or str(row.get("statement") or "").strip().lower() != "bs":
            continue
        key = str(row.get("row_key") or row.get("canonical_key") or "").strip().lower()
        if not key:
            continue
        row_values = row.get("values")
        row_period_labels = row.get("period_labels")
        row_currencies = row.get("currencies")
        period_values = (
            row_values.items()
            if isinstance(row_values, dict)
            else [(row.get("period"), row.get("value"))]
        )
        for raw_period, raw_value in period_values:
            if not raw_period or normalise_financial_period(raw_period) != latest_period:
                continue
            value = _coerce_financial_value(raw_value)
            if value is None:
                continue
            source_label = (
                row_period_labels.get(str(raw_period).strip())
                if isinstance(row_period_labels, dict)
                else None
            )
            source_label = str(
                source_label or row.get("source_period") or row.get("period_label") or raw_period
            ).strip()
            source_currency = (
                row_currencies.get(str(raw_period).strip())
                if isinstance(row_currencies, dict)
                else row.get("currency")
            )
            latest_entries[key] = {
                "value": value,
                "label": source_label,
                "currency": str(source_currency or "").strip().upper() or None,
            }

    labels = {str(entry["label"]) for entry in latest_entries.values()}
    dated_labels = {
        label: financial_period_end_date(label)
        for label in labels
        if financial_period_end_date(label) is not None
    }
    dated_values = set(dated_labels.values())
    warnings: list[str] = []
    selected_entries = latest_entries
    selected_date = None
    if len(dated_values) > 1:
        selected_date = max(dated_values)
        selected_entries = {
            key: entry
            for key, entry in latest_entries.items()
            if financial_period_end_date(str(entry["label"])) == selected_date
        }
        dates = ", ".join(value.strftime("%d %B %Y") for value in sorted(dated_values))
        warnings.append(
            f"{latest_period}: balance-sheet lines contain multiple exact source dates ({dates}); "
            f"combined calculations use only lines dated {selected_date.strftime('%d %B %Y')}. "
            "Lines from other dates or without a matching date are left unavailable."
        )
    elif len(dated_values) == 1:
        selected_date = next(iter(dated_values))
        selected_entries = {
            key: entry
            for key, entry in latest_entries.items()
            if financial_period_end_date(str(entry["label"])) == selected_date
        }
        undated_labels = sorted({
            str(entry["label"])
            for entry in latest_entries.values()
            if financial_period_end_date(str(entry["label"])) is None
        })
        if undated_labels:
            warnings.append(
                f"{latest_period}: some balance-sheet lines do not state an exact source date "
                f"({', '.join(undated_labels)}); combined calculations use only lines dated "
                f"{selected_date.strftime('%d %B %Y')}. Lines without a matching date are left unavailable."
            )
    elif not financial_period_labels_compatible(
        [{str(entry["label"])} for entry in latest_entries.values()], latest_period
    ):
        selected_entries = {}
        warnings.append(
            f"{latest_period}: balance-sheet source-period labels do not identify one compatible date; "
            "combined balance-sheet calculations were withheld until the source dates are confirmed."
        )

    selected_labels = {str(entry["label"]) for entry in selected_entries.values()}
    if selected_date is not None:
        date_labels = [
            label for label in selected_labels
            if financial_period_end_date(label) == selected_date
        ]
        period_label = max(date_labels, key=len) if date_labels else f"As at {selected_date:%d %B %Y}"
    elif len(dated_values) == 1:
        date_labels = [label for label in selected_labels if financial_period_end_date(label) in dated_values]
        period_label = max(date_labels, key=len) if date_labels else latest_period
    elif len(selected_labels) == 1:
        period_label = next(iter(selected_labels))
        if re.fullmatch(r"(?:FY\s*)?(?:19|20)\d{2}|FY\s*\d{2}", period_label, re.IGNORECASE):
            period_label = latest_period
    elif selected_labels:
        period_label = f"{latest_period} (mixed source periods)"
    else:
        period_label = latest_period

    conflicted_alias_groups: list[str] = []
    for alias_group, aliases in BALANCE_SHEET_ALIAS_GROUPS.items():
        candidates = [
            {"row_key": key, **selected_entries[key]}
            for key in aliases
            if key in selected_entries
        ]
        reasons = financial_alias_conflict_reasons(candidates, latest_period)
        if not reasons:
            continue
        conflicted_alias_groups.append(alias_group)
        for key in aliases:
            selected_entries.pop(key, None)
        warning = (
            f"{period_label}: the {BALANCE_SHEET_ALIAS_LABELS[alias_group]} figure was withheld because "
            f"recognised source aliases ({', '.join(candidate['row_key'] for candidate in candidates)}) "
            f"disagree on {', '.join(reasons)}. Review and classify the original lines before relying on combined calculations."
        )
        if warning not in warnings:
            warnings.append(warning)

    if set(conflicted_alias_groups) & {"total_debt", "short_term_debt", "long_term_debt"}:
        warning = (
            f"{period_label}: complete interest-bearing debt, net debt and leverage were not calculated "
            "because recognised debt captions conflict. Confirm the full debt schedule before relying on the bridge."
        )
        if warning not in warnings:
            warnings.append(warning)

    total_debt_entry = next(
        (selected_entries[key] for key in ("total_debt", "borrowings", "bank_debt") if key in selected_entries),
        None,
    )
    short_debt_entry = next(
        (selected_entries[key] for key in ("short_term_debt", "current_debt", "current_borrowings") if key in selected_entries),
        None,
    )
    long_debt_entry = next(
        (selected_entries[key] for key in ("long_term_debt", "non_current_debt", "noncurrent_debt", "non_current_borrowings") if key in selected_entries),
        None,
    )
    debt_entries = [total_debt_entry, short_debt_entry, long_debt_entry]
    if all(debt_entries):
        debt_period_labels = [{str(entry["label"])} for entry in debt_entries]
        debt_currencies = [entry.get("currency") for entry in debt_entries]
        if (
            financial_period_labels_compatible(debt_period_labels, latest_period)
            and currencies_compatible(debt_currencies)
        ):
            debt_check = reported_total_debt_component_check(
                total_debt_entry["value"],
                short_debt_entry["value"],
                long_debt_entry["value"],
            )
            if debt_check and debt_check["status"] == "review":
                difference = float(debt_check["difference"])
                amount = f"(${abs(difference):,.0f})" if difference < 0 else f"${difference:,.0f}"
                warning = (
                    f"{period_label}: reported total debt and current/non-current debt components differ by {amount}; "
                    "confirm the complete debt balance against the latest debt schedule before using the debt amount."
                )
                if warning not in warnings:
                    warnings.append(warning)

    return {
        "period": latest_period,
        "period_label": period_label,
        "values": {
            key: float(entry["value"])
            for key, entry in selected_entries.items()
        },
        "warnings": warnings,
        "conflicted_alias_groups": conflicted_alias_groups,
    }


def revenue_for_balance_sheet_snapshot(
    financial_rows: list[dict],
    balance_sheet_snapshot: dict,
) -> float | None:
    """Return annual revenue only when its source cutoff matches the balance sheet.

    Normalized fiscal-year keys support grouping, but an exact balance-sheet
    date cannot be paired with undated annual revenue unless the source labels
    establish a common reporting cutoff.
    """
    period = str(balance_sheet_snapshot.get("period") or "").strip()
    balance_sheet_label = str(
        balance_sheet_snapshot.get("period_label") or period
    ).strip()
    if not period or not balance_sheet_label or not balance_sheet_snapshot.get("values"):
        return None

    revenue_keys = ("revenue", "sales", "net_sales", "turnover", "operating_revenue")
    for revenue_key in revenue_keys:
        for row in financial_rows or []:
            if not isinstance(row, dict):
                continue
            if str(row.get("statement") or "").strip().lower() != "pnl":
                continue
            key = str(row.get("row_key") or row.get("canonical_key") or "").strip().lower()
            if key != revenue_key:
                continue

            values = row.get("values")
            period_labels = row.get("period_labels")
            period_values = (
                values.items()
                if isinstance(values, dict)
                else [(row.get("period"), row.get("value"))]
            )
            for source_period, raw_value in period_values:
                if not source_period or normalise_financial_period(source_period) != normalise_financial_period(period):
                    continue
                source_label = (
                    period_labels.get(str(source_period).strip())
                    if isinstance(period_labels, dict)
                    else None
                )
                source_label = str(
                    source_label or row.get("source_period") or row.get("period_label") or source_period
                ).strip()
                source_labels = expand_mixed_source_period_label(source_label)
                balance_sheet_labels = expand_mixed_source_period_label(balance_sheet_label)
                if not financial_period_labels_compatible(
                    [source_labels, balance_sheet_labels],
                    period,
                    allow_annual_continuation=True,
                ):
                    continue
                value = _coerce_financial_value(raw_value)
                if value is not None:
                    return value
    return None


def interest_bearing_debt_from_snapshot(
    balance_sheet_values: dict[str, float],
    conflicted_alias_groups: object = None,
) -> float | None:
    """Calculate debt only when the source total or component aliases are usable."""
    if set(conflicted_alias_groups or ()) & {"total_debt", "short_term_debt", "long_term_debt"}:
        return None
    stated_total = next(
        (balance_sheet_values[key] for key in ("total_debt", "borrowings", "bank_debt") if key in balance_sheet_values),
        None,
    )
    if stated_total is not None:
        short_term = next(
            (balance_sheet_values[key] for key in ("short_term_debt", "current_debt", "current_borrowings") if key in balance_sheet_values),
            None,
        )
        long_term = next(
            (balance_sheet_values[key] for key in ("long_term_debt", "non_current_debt", "noncurrent_debt", "non_current_borrowings") if key in balance_sheet_values),
            None,
        )
        debt_check = reported_total_debt_component_check(
            stated_total, short_term, long_term
        ) if short_term is not None and long_term is not None else None
        if debt_check and debt_check["status"] == "review":
            return None
        return abs(float(stated_total))
    short_term = next(
        (balance_sheet_values[key] for key in ("short_term_debt", "current_debt", "current_borrowings") if key in balance_sheet_values),
        None,
    )
    long_term = next(
        (
            balance_sheet_values[key]
            for key in ("long_term_debt", "non_current_debt", "noncurrent_debt", "non_current_borrowings")
            if key in balance_sheet_values
        ),
        None,
    )
    maturity_unspecified = next(
        (balance_sheet_values[key] for key in ("debt_maturity_unspecified",) if key in balance_sheet_values),
        None,
    )
    if maturity_unspecified is not None or (short_term is not None and long_term is not None):
        return sum(
            abs(float(value))
            for value in (short_term, long_term, maturity_unspecified)
            if value is not None
        )
    return None


def _bridge_cell(value: float) -> str:
    if value < 0:
        return f"(${abs(float(value)):,.0f})"
    return f"${float(value):,.0f}"


def _marketability_equity_bridge(equity_value_before_discount: float, rate: float) -> tuple[float, float]:
    """Return the marketability discount amount and equity value after discount.

    A marketability discount is applied to positive private-company equity value,
    after enterprise value has been bridged for debt, cash and surplus assets.
    It does not increase a negative equity value.
    """
    equity_value_before_discount = float(equity_value_before_discount or 0.0)
    discount_amount = max(equity_value_before_discount, 0.0) * max(float(rate or 0.0), 0.0)
    return discount_amount, equity_value_before_discount - discount_amount


def build_balance_sheet_summary_table(
    financial_rows: list[dict],
    *,
    gross_debt: float,
    cash: float,
    surplus_assets: float,
    midpoint_enterprise_value: float,
    illiquidity_discount: float = 0.0,
    operating_working_capital: float,
    working_capital_source: str,
    valuation_base_period: str | None = None,
    debt_override_used: bool = False,
    cash_override_used: bool = False,
    surplus_assets_supplied: bool = False,
) -> dict:
    """Build a report-ready balance sheet and EV-to-equity bridge table.

    This table keeps the valuation bridge deterministic and avoids asking the
    owner for balance-sheet facts that should come from the uploaded statements.
    If fixed assets were not extracted, the table discloses that limitation.
    """
    grouped = _normalise_financial_row_input(financial_rows)
    balance_sheet_snapshot = latest_balance_sheet_snapshot(financial_rows)
    latest_balance_sheet_period = balance_sheet_snapshot["period"]
    snapshot_values = balance_sheet_snapshot["values"]

    def snapshot_value(*keys: str) -> float | None:
        for key in keys:
            if key in snapshot_values:
                return float(snapshot_values[key])
        return None

    fixed_assets = snapshot_value("fixed_assets_net", "property_plant_equipment", "total_fixed_assets")
    right_of_use_assets = snapshot_value("right_of_use_assets")
    intangible_assets = snapshot_value("intangible_assets")
    biological_assets = snapshot_value("biological_assets")
    trade_debtors = snapshot_value("trade_debtors", "accounts_receivable")
    combined_trade_and_other_receivables = snapshot_value("trade_and_other_receivables")
    inventory = snapshot_value("inventory", "stock")
    other_current_assets = snapshot_value("other_current_assets")
    total_current_assets = snapshot_value("total_current_assets", "current_assets")
    other_noncurrent_assets = snapshot_value("other_noncurrent_assets")
    total_current_liabilities = snapshot_value("total_current_liab", "total_current_liabilities")
    trade_creditors = snapshot_value("trade_creditors", "accounts_payable")
    combined_trade_and_other_payables = snapshot_value("trade_and_other_payables")
    other_current_liabilities = snapshot_value("other_current_liab", "other_current_liabilities")
    short_term_debt = snapshot_value("short_term_debt", "current_debt", "current_borrowings")
    long_term_debt = snapshot_value(
        "long_term_debt", "non_current_debt", "noncurrent_debt", "non_current_borrowings"
    )
    total_debt_maturity_unsplit = snapshot_value("debt_maturity_unspecified")
    reported_total_debt = snapshot_value("total_debt", "borrowings", "bank_debt")
    other_noncurrent_liabilities = snapshot_value("other_noncurrent_liab")
    total_assets = snapshot_value("total_assets")
    total_liabilities = snapshot_value("total_liabilities")
    shareholders_equity = snapshot_value("shareholders_equity", "net_assets")
    operating_asset_values = [
        value
        for value in (
            trade_debtors,
            inventory,
            other_current_assets,
            fixed_assets,
        )
        if value is not None
    ]
    operating_liability_values = [
        value
        for value in (
            trade_creditors,
            other_current_liabilities,
        )
        if value is not None
    ]
    has_combined_trade_caption = (
        combined_trade_and_other_receivables is not None
        or combined_trade_and_other_payables is not None
    )
    incomplete_working_capital = has_customer_funds(snapshot_values) or working_capital_source in {
        "cash_classification_review_required",
        "customer_funds_review_required",
        "combined_receivables_payables_review_required",
        "incomplete_operating_working_capital",
        "inconsistent_operating_working_capital",
        "insufficient_history_zero_assumption",
    }
    if has_combined_trade_caption or incomplete_working_capital:
        net_tangible_operating_assets = None
    elif operating_asset_values or operating_liability_values:
        net_tangible_operating_assets = sum(abs(float(value)) for value in operating_asset_values) - sum(
            abs(float(value)) for value in operating_liability_values
        )
    elif fixed_assets is not None:
        net_tangible_operating_assets = float(operating_working_capital or 0.0) + abs(float(fixed_assets))
    else:
        net_tangible_operating_assets = None
    ntoa_treatment = (
        "Withheld because customer funds require separate treatment from operating assets and liabilities."
        if has_customer_funds(snapshot_values)
        else "Withheld because combined trade-and-other receivables/payables are present; confirm their composition before calculating NTOA."
        if has_combined_trade_caption
        else "Withheld because operating working-capital components are incomplete; review the source balances."
        if incomplete_working_capital
        else "Indicative operating asset position: receivables, stock, other operating current assets and fixed assets less operating payables and other operating current liabilities, excluding cash and interest-bearing debt."
    )
    net_debt = float(gross_debt or 0.0) - float(cash or 0.0)
    midpoint_equity_before_discount = (
        float(midpoint_enterprise_value or 0.0)
        - net_debt
        + float(surplus_assets or 0.0)
    )
    marketability_discount_amount, midpoint_equity_value = _marketability_equity_bridge(
        midpoint_equity_before_discount,
        illiquidity_discount,
    )
    bridge_row_label = "Less: net debt" if net_debt >= 0 else "Add: net cash"
    bridge_row_value = (
        f"(${net_debt:,.0f})" if net_debt >= 0 else f"${abs(net_debt):,.0f}"
    )
    debt_treatment = (
        "User-supplied debt override; verify against current source statements."
        if debt_override_used
        else "Uploaded balance sheet borrowings where extracted."
    )
    surplus_treatment = (
        "User-supplied surplus or non-operating asset amount; verify against source statements."
        if surplus_assets_supplied
        else "No user-supplied surplus or non-operating assets identified."
    )

    balance_sheet_periods = _latest_statement_period_labels(grouped, "bs")
    earnings_periods = _latest_statement_period_labels(grouped, "pnl")
    latest_balance_sheet_period = balance_sheet_periods[-1] if balance_sheet_periods else None
    latest_earnings_period = valuation_base_period or (earnings_periods[-1] if earnings_periods else None)
    earnings_period_label = "Valuation model base period" if valuation_base_period else "Latest P&L / EBITDA period"
    if latest_balance_sheet_period and latest_earnings_period:
        multiple_balance_sheet_dates = len(balance_sheet_periods) > 1
        snapshot_label = balance_sheet_snapshot.get("period_label") or latest_balance_sheet_period
        date_scope = (
            f"Latest balance-sheet item dates span {', '.join(balance_sheet_periods)}; "
            f"line items below use the {snapshot_label} snapshot only, and missing lines are left unavailable. "
            if multiple_balance_sheet_dates
            else f"Line items below use the {snapshot_label} balance-sheet snapshot only. "
        )
        if latest_balance_sheet_period == latest_earnings_period:
            period_treatment = (
                date_scope
                + f"{earnings_period_label} is also {latest_earnings_period}; the extracted debt and cash bridge is period-aligned."
            )
        elif _period_sort_key(latest_balance_sheet_period) < _period_sort_key(latest_earnings_period):
            period_treatment = (
                date_scope
                + f"{earnings_period_label} is {latest_earnings_period}; other balance-sheet context is older. "
                "The net-debt and equity bridge is provisional until a current balance sheet is confirmed."
            )
        else:
            period_treatment = (
                date_scope
                + f"{earnings_period_label} is {latest_earnings_period}, which differs from the balance-sheet period. "
                "Reconcile the debt/cash bridge to the valuation date before reliance."
            )
        if debt_override_used or cash_override_used:
            supplied_items = " and ".join(
                label
                for used, label in (
                    (debt_override_used, "debt"),
                    (cash_override_used, "cash"),
                )
                if used
            )
            period_treatment += (
                f" The bridge uses a user-supplied {supplied_items} override; verify it against current source statements."
            )
    elif latest_balance_sheet_period:
        period_treatment = (
            f"Line items below use the {latest_balance_sheet_period} balance sheet only; "
            "no P&L period was available for comparison."
        )
    elif debt_override_used or cash_override_used:
        period_treatment = (
            "No uploaded balance-sheet period was identified; user-supplied debt or cash overrides "
            "do not include a separately captured as-of date."
        )
    else:
        period_treatment = "No uploaded balance-sheet period was identified for the debt and cash bridge."
    if balance_sheet_snapshot.get("warnings"):
        period_treatment += " " + " ".join(balance_sheet_snapshot["warnings"])

    summary_rows = [
            [
                "Balance-sheet period(s)",
                ", ".join(balance_sheet_periods) if balance_sheet_periods else "Not available",
                period_treatment,
            ],
            [
                "Cash and bank",
                _currency_cell(abs(float(cash or 0.0))),
                (
                    "User-supplied cash override; verify against current source statements before reliance."
                    if cash_override_used
                    else (
                        "Uploaded cash balance where extracted; included in the enterprise-to-equity bridge. Separately identified customer funds are excluded. Confirm cash availability."
                        if has_customer_funds(snapshot_values)
                        else "Uploaded cash balance where extracted; included in the enterprise-to-equity bridge."
                    )
                ),
            ],
            *[[BALANCE_SHEET_CLASSIFICATIONS[key], _currency_cell(abs(snapshot_values[key])),
               "Customer funds are excluded from available cash and operating working capital; confirm restrictions and the cash-flow perimeter."]
              for key in sorted(CUSTOMER_FUNDS_KEYS) if key in snapshot_values],
            [
                "Accounts receivable / trade debtors",
                _currency_cell(abs(trade_debtors)) if trade_debtors is not None else "Not available",
                "Uploaded receivables where extracted; included in operating asset and NTOA context.",
            ],
            [
                "Trade and other receivables (combined)",
                _currency_cell(abs(combined_trade_and_other_receivables)) if combined_trade_and_other_receivables is not None else "Not available",
                "Combined uploaded source caption; composition is not established and is excluded from pure receivables, working-capital and NTOA calculations until a breakdown is confirmed.",
            ],
            [
                "Inventory / stock",
                _currency_cell(abs(inventory)) if inventory is not None else "Not available",
                "Uploaded stock balance where extracted; included in operating asset and NTOA context.",
            ],
            [
                "Other current assets",
                _currency_cell(abs(other_current_assets)) if other_current_assets is not None else "Not available",
                "Other operating current assets where extracted.",
            ],
            [
                "Total current assets",
                _currency_cell(abs(total_current_assets)) if total_current_assets is not None else "Not available",
                "Uploaded balance sheet current-asset total where extracted; supports working-capital context.",
            ],
            [
                "Fixed assets (net)",
                _currency_cell(abs(fixed_assets)) if fixed_assets is not None else "Not available",
                "Uploaded balance sheet where extracted; otherwise not used as a separate valuation adjustment.",
            ],
            [
                "Right-of-use assets",
                _currency_cell(abs(right_of_use_assets)) if right_of_use_assets is not None else "Not available",
                "Reported separately from owned fixed assets; this book value is not a collateral appraisal and is excluded from fixed-asset support and NTOA calculations.",
            ],
            [
                "Intangible assets and goodwill",
                _currency_cell(abs(intangible_assets)) if intangible_assets is not None else "Not available",
                "Reported balance-sheet context; book value is not an independent valuation or collateral appraisal and is excluded from NTOA calculations.",
            ],
            [
                "Biological assets",
                _currency_cell(abs(biological_assets)) if biological_assets is not None else "Not available",
                "Reported balance-sheet context; valuation and any eligible security require separate evidence and are excluded from NTOA calculations.",
            ],
            [
                "Other non-current assets",
                _currency_cell(abs(other_noncurrent_assets)) if other_noncurrent_assets is not None else "Not available",
                "Other long-term operating or investment assets where extracted.",
            ],
            [
                "Total assets",
                _currency_cell(abs(total_assets)) if total_assets is not None else "Not available",
                "Uploaded balance sheet total assets where extracted; used as financial-position context rather than the primary valuation basis.",
            ],
            [
                "Accounts payable / trade creditors",
                _currency_cell(abs(trade_creditors)) if trade_creditors is not None else "Not available",
                "Uploaded trade payables where extracted; included in operating liability and NTOA context.",
            ],
            [
                "Trade and other payables (combined)",
                _currency_cell(abs(combined_trade_and_other_payables)) if combined_trade_and_other_payables is not None else "Not available",
                "Combined uploaded source caption; composition is not established and is excluded from pure payables, working-capital and NTOA calculations until a breakdown is confirmed.",
            ],
            [
                "Other current liabilities",
                _currency_cell(abs(other_current_liabilities)) if other_current_liabilities is not None else "Not available",
                "Other operating current liabilities where extracted.",
            ],
            [
                "Current debt / borrowings",
                _currency_cell(abs(short_term_debt)) if short_term_debt is not None else "Not available",
                "Current classified debt where extracted; lease liabilities may be included when source captions are grouped. Included in the debt bridge when no override is supplied.",
            ],
            [
                "Total current liabilities",
                _currency_cell(abs(total_current_liabilities)) if total_current_liabilities is not None else "Not available",
                "Uploaded balance sheet current-liability total where extracted; supports working-capital context.",
            ],
            [
                "Non-current debt / borrowings",
                _currency_cell(abs(long_term_debt)) if long_term_debt is not None else "Not available",
                "Non-current classified debt where extracted; lease liabilities may be included when source captions are grouped. Included in the debt bridge when no override is supplied.",
            ],
            [
                "Other non-current liabilities",
                _currency_cell(abs(other_noncurrent_liabilities)) if other_noncurrent_liabilities is not None else "Not available",
                "Other long-term liabilities where extracted.",
            ],
            [
                "Total liabilities",
                _currency_cell(abs(total_liabilities)) if total_liabilities is not None else "Not available",
                "Uploaded balance sheet total liabilities where extracted; provides solvency and leverage context.",
            ],
            [
                "Shareholders' equity / net assets",
                _bridge_cell(shareholders_equity) if shareholders_equity is not None else "Not available",
                "Uploaded balance sheet net-asset position where extracted; shown for context and reconciled separately from enterprise value.",
            ],
            [
                "Net tangible operating assets (NTOA)",
                _bridge_cell(net_tangible_operating_assets) if net_tangible_operating_assets is not None else "Not available",
                ntoa_treatment,
            ],
            [
                "Operating working capital",
                "Not available" if incomplete_working_capital else _currency_cell(operating_working_capital),
                working_capital_source_label(working_capital_source),
            ],
            [
                "Interest-bearing debt",
                _currency_cell(abs(float(gross_debt or 0.0))),
                debt_treatment,
            ],
            [
                "Net debt",
                _bridge_cell(net_debt),
                "Interest-bearing debt less cash and bank.",
            ],
            [
                "Surplus / non-operating assets",
                _currency_cell(float(surplus_assets or 0.0)),
                surplus_treatment,
            ],
            [
                "Midpoint enterprise value",
                _currency_cell(float(midpoint_enterprise_value or 0.0)),
                "AccountIQ-calculated DCF midpoint enterprise value before the equity marketability adjustment.",
            ],
            [
                bridge_row_label,
                bridge_row_value,
                "Enterprise value to equity value bridge.",
            ],
            [
                "Add: surplus assets",
                _currency_cell(float(surplus_assets or 0.0)),
                "Separately identified assets not required for normal operations.",
            ],
            [
                "Midpoint equity value before marketability discount",
                _currency_cell(midpoint_equity_before_discount),
                "Midpoint enterprise value less net debt plus surplus assets; calculated before marketability discount.",
            ],
            [
                "Marketability discount",
                _currency_cell(marketability_discount_amount),
                f"{float(illiquidity_discount or 0.0):.1%} applied to positive equity value after the net-debt and surplus-asset bridge.",
            ],
            [
                "Midpoint equity value after marketability discount",
                _currency_cell(midpoint_equity_value),
                "Indicated shareholder equity value after the marketability discount.",
            ],
        ]
    if total_debt_maturity_unsplit is not None:
        other_noncurrent_index = next(
            (index for index, row in enumerate(summary_rows) if row[0] == "Other non-current liabilities"),
            len(summary_rows),
        )
        summary_rows.insert(
            other_noncurrent_index,
            [
                "Debt component (maturity not stated)",
                _currency_cell(abs(total_debt_maturity_unsplit)),
                "Extracted debt-related component whose maturity is not stated in the balance-sheet presentation; check the borrowings notes and debt schedule, including lease treatment. Included in the debt bridge when no override is supplied.",
            ],
        )
    if reported_total_debt is not None:
        total_debt_index = next(
            (index for index, row in enumerate(summary_rows) if row[0] == "Debt (maturity not split)"),
            next((index for index, row in enumerate(summary_rows) if row[0] == "Other non-current liabilities"), len(summary_rows)),
        )
        summary_rows.insert(
            total_debt_index,
            [
                "Reported total debt",
                _currency_cell(abs(reported_total_debt)),
                "Total debt explicitly reported in the source; included in the debt bridge when no override is supplied.",
            ],
        )
    return {"headers": ["Item", "Value", "Source / treatment"], "rows": summary_rows}


def _equity_value_from_enterprise_value(
    enterprise_value: float,
    *,
    gross_debt: float,
    cash: float,
    surplus_assets: float,
) -> float:
    return (
        float(enterprise_value or 0.0)
        - float(gross_debt or 0.0)
        + float(cash or 0.0)
        + float(surplus_assets or 0.0)
    )


def build_executive_summary_table(
    *,
    enterprise_values: dict[str, float],
    gross_debt: float,
    cash: float,
    surplus_assets: float,
    illiquidity_discount: float = 0.0,
) -> dict:
    """Build the headline valuation snapshot shown in the executive summary."""
    scenarios = ("high", "mid", "low")
    net_debt = float(gross_debt or 0.0) - float(cash or 0.0)
    bridge_label = "Less: net debt" if net_debt >= 0 else "Add: net cash"
    bridge_values = [
        f"(${net_debt:,.0f})" if net_debt >= 0 else f"${abs(net_debt):,.0f}"
        for _scenario in scenarios
    ]
    equity_before_discount = [
        _equity_value_from_enterprise_value(
            float(enterprise_values.get(scenario) or 0.0),
            gross_debt=gross_debt,
            cash=cash,
            surplus_assets=surplus_assets,
        )
        for scenario in scenarios
    ]
    marketability_discount_amounts = [
        _marketability_equity_bridge(value, illiquidity_discount)[0]
        for value in equity_before_discount
    ]
    equity_values = [
        _marketability_equity_bridge(value, illiquidity_discount)[1]
        for value in equity_before_discount
    ]

    return {
        "headers": ["Indicative valuation", "High valuation", "Midpoint", "Low valuation"],
        "rows": [
            [
                "Enterprise value before marketability discount",
                *[
                    _currency_cell(float(enterprise_values.get(scenario) or 0.0))
                    for scenario in scenarios
                ],
            ],
            [bridge_label, *bridge_values],
            [
                "Add: surplus assets",
                *[_currency_cell(float(surplus_assets or 0.0)) for _scenario in scenarios],
            ],
            [
                "Equity value before marketability discount",
                *[_currency_cell(value) for value in equity_before_discount],
            ],
            [
                "Marketability discount",
                *[_currency_cell(value) for value in marketability_discount_amounts],
            ],
            [
                "Indicative equity value after marketability discount",
                *[_currency_cell(value) for value in equity_values],
            ],
        ],
    }


def _enterprise_value_from_dcf(dcf: dict) -> float:
    if not isinstance(dcf, dict):
        return 0.0
    return float(
        dcf.get("enterprise_value_dcf")
        or dcf.get("enterprise_value")
        or dcf.get("ev")
        or 0.0
    )


def build_valuation_summary_table(
    *,
    dcf_scenarios: dict[str, dict],
    enterprise_values: dict[str, float],
    wacc_by_valuation_scenario_pct: dict[str, float],
    multiples_result: dict,
    gross_debt: float,
    cash: float,
    surplus_assets: float,
    illiquidity_discount: float = 0.0,
) -> dict:
    """Build the DCF and market-multiples summary table for the report."""
    rows: list[list[str]] = []
    dcf_labels = {
        "high": "DCF - high valuation",
        "mid": "DCF - midpoint",
        "low": "DCF - low valuation",
    }
    for scenario in ("high", "mid", "low"):
        enterprise_value = _enterprise_value_from_dcf(dcf_scenarios.get(scenario) or {})
        equity_before = _equity_value_from_enterprise_value(
            enterprise_value,
            gross_debt=gross_debt,
            cash=cash,
            surplus_assets=surplus_assets,
        )
        marketability_discount_amount, equity_after = _marketability_equity_bridge(
            equity_before,
            illiquidity_discount,
        )
        rows.append([
            dcf_labels[scenario],
            f"{float(wacc_by_valuation_scenario_pct.get(scenario) or 0.0):.1f}% discount rate",
            _currency_cell(enterprise_value),
            _currency_cell(equity_before),
            _currency_cell(marketability_discount_amount),
            _currency_cell(equity_after),
        ])

    multiple_rows = (
        ("low", "Multiples - low", "multiple_low", "enterprise_value_low"),
        ("mid", "Multiples - midpoint", "multiple_mid", "enterprise_value_mid"),
        ("high", "Multiples - high", "multiple_high", "enterprise_value_high"),
    )
    for _scenario, label, multiple_key, ev_key in multiple_rows:
        enterprise_value = float(multiples_result.get(ev_key) or 0.0)
        multiple = float(multiples_result.get(multiple_key) or 0.0)
        equity_before = _equity_value_from_enterprise_value(
            enterprise_value,
            gross_debt=gross_debt,
            cash=cash,
            surplus_assets=surplus_assets,
        )
        marketability_discount_amount, equity_after = _marketability_equity_bridge(
            equity_before,
            illiquidity_discount,
        )
        rows.append([
            label,
            f"{multiple:.2f}x EBITDA",
            _currency_cell(enterprise_value),
            _currency_cell(equity_before),
            _currency_cell(marketability_discount_amount),
            _currency_cell(equity_after),
        ])

    return {
        "headers": [
            "Method / scenario",
            "Scenario / input",
            "Enterprise value",
            "Equity value before marketability discount",
            "Marketability discount",
            "Indicated equity value",
        ],
        "rows": rows,
    }


def build_wacc_assumptions_table(
    *,
    risk_free_rate: float,
    erp: float,
    industry_beta: float,
    wacc_by_valuation_scenario_pct: dict[str, float],
    illiquidity_discount: float,
    private_discount: dict | None = None,
) -> dict:
    """Build a report-ready WACC assumptions table from researched inputs."""
    scenarios = ("high", "mid", "low")
    if private_discount:
        cases = private_discount["valuation_scenarios"]
        return {
            "headers": ["Component", "High valuation", "Midpoint", "Low valuation"],
            "rows": [
                ["Risk-free rate", *[f"{risk_free_rate:.2f}%" for _ in scenarios]],
                ["Equity risk premium", *[f"{erp:.2f}%" for _ in scenarios]],
                ["Industry total unlevered beta (source)", *[f"{industry_beta:.6f}" for _ in scenarios]],
                ["Scenario total unlevered beta", *[f"{cases[s]['total_unlevered_beta']:.6f}" for s in scenarios]],
                ["Target market-value debt / equity", *[f"{private_discount['target_debt_to_equity']:.2%}" for _ in scenarios]],
                ["Total levered equity beta used", *[f"{cases[s]['total_levered_beta']:.6f}" for s in scenarios]],
                ["Scenario return adjustment (percentage points)", *[f"{cases[s]['scenario_adjustment_pct']:+.2f}" for s in scenarios]],
                ["Cost of equity", *[f"{cases[s]['cost_of_equity_pct']:.2f}%" for s in scenarios]],
                ["Equity / debt weights", *[f"{private_discount['equity_weight']:.1%} / {private_discount['debt_weight']:.1%}" for _ in scenarios]],
                ["Pre-tax cost of debt", *[(f"{private_discount['cost_of_debt_pct']:.2f}%" if private_discount['debt_weight'] else "Not used (no financing assumed)") for _ in scenarios]],
                ["Tax rate used for forecasts and debt tax allowance", *[f"{private_discount['tax_rate']:.2%}" for _ in scenarios]],
                *([
                    ["Weighted cost of equity", *[f"{cases[s]['cost_of_equity_pct'] * private_discount['equity_weight']:.2f}%" for s in scenarios]],
                    ["Weighted after-tax cost of debt", *[f"{private_discount['cost_of_debt_pct'] * (1 - private_discount['tax_rate']) * private_discount['debt_weight']:.2f}%" for s in scenarios]],
                ] if private_discount["debt_weight"] else []),
                [private_discount['rate_label'], *[f"{cases[s]['discount_rate_pct']:.2f}%" for s in scenarios]],
                ["Marketability discount rate", *[f"{illiquidity_discount:.2%}" for _ in scenarios]],
            ],
        }
    return {
        "headers": ["Component", "High valuation", "Midpoint", "Low valuation"],
        "rows": [
            ["Risk-free rate", *[_percentage_cell(float(risk_free_rate or 0.0)) for _ in scenarios]],
            ["Equity risk premium", *[_percentage_cell(float(erp or 0.0)) for _ in scenarios]],
            ["Industry beta", *[f"{float(industry_beta or 0.0):.2f}" for _ in scenarios]],
            [
                "Private-company WACC",
                *[
                    _percentage_cell(float(wacc_by_valuation_scenario_pct.get(scenario) or 0.0))
                    for scenario in scenarios
                ],
            ],
            [
                "Marketability discount rate",
                *[_percentage_cell(float(illiquidity_discount or 0.0) * 100) for _ in scenarios],
            ],
        ],
    }


def build_dcf_analysis_table(
    *,
    dcf_scenarios: dict[str, dict],
    enterprise_values: dict[str, float],
    wacc_by_valuation_scenario_pct: dict[str, float],
    terminal_growth_pct: float,
    revenue: float,
    normalised_ebitda: float,
    depreciation_base: float,
    maintenance_capex: float,
    working_capital_ratio_pct: float,
    illiquidity_discount: float,
    base_period: str | None = None,
    depreciation_basis: str = "Reported depreciation and amortisation from the selected base period.",
    working_capital_period: str | None = None,
    working_capital_precise: bool = False,
    gross_debt: float = 0.0,
    cash: float = 0.0,
    surplus_assets: float = 0.0,
) -> dict:
    """Build the main DCF scenario table for the report."""
    scenarios = ("high", "mid", "low")
    basis_text = str(depreciation_basis or "")
    if "not reported" in basis_text.casefold() or "unavailable" in basis_text.casefold():
        depreciation_basis_summary = "Not reported; no tax shield"
    elif "supplemental" in basis_text.casefold() or "cash-flow reconciliation" in basis_text.casefold():
        depreciation_basis_summary = "Supplemental D&A from cash-flow reconciliation; see assumptions"
    elif base_period:
        depreciation_basis_summary = f"Reported in {base_period}; see assumptions"
    else:
        depreciation_basis_summary = "See assumption source trail"
    return {
        "headers": ["DCF item", "High valuation", "Midpoint", "Low valuation"],
        "rows": (
            [
                ["Model base period", *[str(base_period) for _ in scenarios]],
                [
                    "Working-capital source period",
                    *[str(working_capital_period or "Not available") for _ in scenarios],
                ],
            ]
            if base_period
            else []
        ) + [
            [
                "WACC",
                *[
                    _percentage_cell(float(wacc_by_valuation_scenario_pct.get(scenario) or 0.0))
                    for scenario in scenarios
                ],
            ],
            ["Terminal growth", *[_percentage_cell(float(terminal_growth_pct or 0.0)) for _ in scenarios]],
            ["Base revenue", *[_currency_cell(float(revenue or 0.0)) for _ in scenarios]],
            ["Normalised EBITDA", *[_currency_cell(float(normalised_ebitda or 0.0)) for _ in scenarios]],
            ["Base depreciation", *[_currency_cell(float(depreciation_base or 0.0)) for _ in scenarios]],
            ["Depreciation basis", *[depreciation_basis_summary for _ in scenarios]],
            ["Maintenance capex", *[_currency_cell(float(maintenance_capex or 0.0)) for _ in scenarios]],
            [
                "Operating working capital / revenue",
                *[_working_capital_percentage_cell(float(working_capital_ratio_pct or 0.0), precise=working_capital_precise) for _ in scenarios],
            ],
            ["Enterprise value", *[_currency_cell(_enterprise_value_from_dcf(dcf_scenarios.get(scenario) or {})) for scenario in scenarios]],
            [
                "Less: net debt" if float(gross_debt or 0.0) >= float(cash or 0.0) else "Add: net cash",
                *[
                    _bridge_cell(float(cash or 0.0) - float(gross_debt or 0.0))
                    for _ in scenarios
                ],
            ],
            ["Add: surplus assets", *[_currency_cell(float(surplus_assets or 0.0)) for _ in scenarios]],
            [
                "Equity value before marketability discount",
                *[
                    _currency_cell(_equity_value_from_enterprise_value(
                        float(enterprise_values.get(scenario) or 0.0),
                        gross_debt=gross_debt, cash=cash, surplus_assets=surplus_assets,
                    ))
                    for scenario in scenarios
                ],
            ],
            ["Marketability discount rate", *[_percentage_cell(float(illiquidity_discount or 0.0) * 100) for _ in scenarios]],
            [
                "Marketability discount amount",
                *[
                    _currency_cell(_marketability_equity_bridge(
                        _equity_value_from_enterprise_value(
                            float(enterprise_values.get(scenario) or 0.0),
                            gross_debt=gross_debt, cash=cash, surplus_assets=surplus_assets,
                        ), illiquidity_discount,
                    )[0])
                    for scenario in scenarios
                ],
            ],
            [
                "Indicated equity value after marketability discount",
                *[
                    _currency_cell(_marketability_equity_bridge(
                        _equity_value_from_enterprise_value(
                            float(enterprise_values.get(scenario) or 0.0),
                            gross_debt=gross_debt, cash=cash, surplus_assets=surplus_assets,
                        ), illiquidity_discount,
                    )[1])
                    for scenario in scenarios
                ],
            ],
        ],
    }


def build_multiples_crosscheck_table(multiples_result: dict) -> dict:
    """Build the market-multiples cross-check table from researched multiple range."""
    normalised_ebitda = float(multiples_result.get("normalised_ebitda") or 0.0)
    return {
        "headers": ["Input", "Low", "Mid", "High"],
        "rows": [
            [
                "EV/EBITDA multiple",
                f"{float(multiples_result.get('multiple_low') or 0.0):.2f}x",
                f"{float(multiples_result.get('multiple_mid') or 0.0):.2f}x",
                f"{float(multiples_result.get('multiple_high') or 0.0):.2f}x",
            ],
            [
                "Normalised EBITDA",
                _currency_cell(normalised_ebitda),
                _currency_cell(normalised_ebitda),
                _currency_cell(normalised_ebitda),
            ],
            [
                "Indicated enterprise value",
                _currency_cell(float(multiples_result.get("enterprise_value_low") or 0.0)),
                _currency_cell(float(multiples_result.get("enterprise_value_mid") or 0.0)),
                _currency_cell(float(multiples_result.get("enterprise_value_high") or 0.0)),
            ],
        ],
    }


_URL_PATTERN = re.compile(r"https?://[^\s\])>,]+")


def _dedupe_urls(sources: object) -> list[str]:
    if sources in (None, ""):
        return []
    candidates = sources if isinstance(sources, (list, tuple, set)) else [sources]
    urls: list[str] = []
    seen: set[str] = set()
    for item in candidates:
        text = str(item or "").strip()
        if not text:
            continue
        matches = _URL_PATTERN.findall(text) or [text]
        for match in matches:
            url = match.strip().rstrip(".")
            if not url.startswith(("http://", "https://")):
                continue
            key = url.lower()
            if key not in seen:
                seen.add(key)
                urls.append(url)
    return urls


def _source_host(url: str) -> str:
    host = urlparse(url).hostname or ""
    host = host.lower().rstrip(".")
    return host[4:] if host.startswith("www.") else host


def _source_path(url: str) -> str:
    return urlparse(url).path.lower()


def _host_matches(host: str, domain: str) -> bool:
    return host == domain or host.endswith(f".{domain}")


def _is_rbnz_source(url: str) -> bool:
    return _host_matches(_source_host(url), "rbnz.govt.nz")


def _is_damodaran_source(url: str) -> bool:
    host = _source_host(url)
    path = _source_path(url)
    if _host_matches(host, "stern.nyu.edu") and "adamodar" in path:
        return True
    return _host_matches(host, "damodaran.com")


def _is_stats_source(url: str) -> bool:
    return _host_matches(_source_host(url), "stats.govt.nz")


def _is_companies_office_source(url: str) -> bool:
    return _source_host(url) == "companies-register.companiesoffice.govt.nz"


def _is_linkedin_source(url: str) -> bool:
    return _host_matches(_source_host(url), "linkedin.com")


def _source_label(url: str) -> str:
    host = _source_host(url)
    if _is_rbnz_source(url):
        return "Reserve Bank of New Zealand"
    if _is_damodaran_source(url):
        return "Damodaran Online"
    if _is_stats_source(url):
        return "Stats NZ"
    if _is_companies_office_source(url):
        return "NZ Companies Office"
    if _is_linkedin_source(url):
        return "LinkedIn public profile"
    if host:
        return host
    return "Public source"


def _source_support(url: str) -> str:
    lowered = url.lower()
    if _is_rbnz_source(url) and "inflation" in lowered:
        return "Inflation and terminal-growth context"
    if _is_rbnz_source(url):
        return "Risk-free-rate and New Zealand macroeconomic context"
    if _is_damodaran_source(url):
        return "Equity risk premium, beta, multiples and private-company valuation inputs"
    if _is_stats_source(url):
        return "New Zealand sector and economic context"
    if _is_companies_office_source(url):
        return "Company public-profile corroboration"
    if _is_linkedin_source(url):
        return "Public business profile and market-position context"
    return "Business-profile, company-fact or market-context corroboration used for report drafting"


def _management_supplied_source_support(url: str) -> str:
    """Return professional support wording for optional management-supplied source hints."""
    if _is_companies_office_source(url):
        return "Management-supplied public record retained for company public-profile corroboration"
    if _is_linkedin_source(url):
        return "Management-supplied public profile retained for business-profile and market-position context"
    return "Management-supplied public source hint retained for company-fact, business-profile or market-context corroboration"


def _management_supplied_source_label(url: str) -> str:
    """Return a concise source label that makes optional management hints visible."""
    return f"Management-supplied {_source_label(url)}"


def build_sources_table(
    sources: object,
    *,
    management_supplied_sources: object = None,
    owner_supplied_sources: object = None,
) -> dict:
    """Build a report-ready source table using research URLs plus optional management hints."""
    research_urls = _dedupe_urls(sources)
    if management_supplied_sources is None:
        management_supplied_sources = owner_supplied_sources
    seen = {url.lower() for url in research_urls}
    rows = [
        [_source_label(url), url, _source_support(url)]
        for url in research_urls
    ]
    for url in _dedupe_urls(management_supplied_sources):
        key = url.lower()
        if key in seen:
            continue
        seen.add(key)
        rows.append([
            _management_supplied_source_label(url),
            url,
            _management_supplied_source_support(url),
        ])
    return {
        "headers": ["Source", "URL", "Supports / used for"],
        "rows": rows,
    }


def _comparable_transaction_lines(comparable_transactions: object) -> list[str]:
    if isinstance(comparable_transactions, list):
        raw_lines = [str(item or "") for item in comparable_transactions]
    else:
        text = str(comparable_transactions or "")
        raw_lines = re.split(r"(?:\n+|;\s+)", text)
    lines: list[str] = []
    for raw in raw_lines:
        cleaned = re.sub(r"^\s*[-*•\d.)]+\s*", "", str(raw or "").strip())
        if cleaned:
            lines.append(cleaned)
    return lines


def _transaction_date(line: str) -> str:
    match = re.search(r"\b(20\d{2}|19\d{2})\b", line)
    return match.group(1) if match else "Not disclosed"


def _transaction_metric(line: str) -> str:
    match = re.search(r"\b\d+(?:\.\d+)?\s*x\b", line, flags=re.IGNORECASE)
    return match.group(0).replace(" ", "") if match else "Not disclosed"


def build_comparable_evidence_table(
    *,
    comparable_transactions: object,
    sources: object,
) -> dict:
    """Build a sourced comparable-evidence table without inventing citations."""
    source_urls = _dedupe_urls(sources)
    lines = _comparable_transaction_lines(comparable_transactions)
    if not lines and source_urls:
        lines = ["Public valuation benchmark evidence identified in the research brief"]

    rows: list[list[str]] = []
    for index, line in enumerate(lines):
        urls_in_line = _dedupe_urls(line)
        source_url = urls_in_line[0] if urls_in_line else (
            source_urls[min(index, len(source_urls) - 1)] if source_urls else ""
        )
        if not source_url:
            continue
        rows.append([
            re.sub(_URL_PATTERN, "", line).strip(" -—") or "Public comparable evidence",
            _transaction_date(line),
            _transaction_metric(line),
            "Indicative public evidence; comparability depends on scale, margins, growth, customer mix, contract security and deal terms.",
            f"{_source_label(source_url)} - {source_url}",
        ])

    return {
        "headers": ["Evidence / transaction", "Date", "Metric or multiple", "Relevance and limitations", "Source"],
        "rows": rows,
    }


# ---------------------------------------------------------------------------
# WACC scenarios (D-W2, D-W6)
# ---------------------------------------------------------------------------

def compute_private_company_discount_rates(
    *, risk_free_rate: float, total_unlevered_beta: float, erp: float,
    target_debt_to_equity: float = 0.0, cost_of_debt_pct: float | None = None,
    tax_rate: float = 0.28,
) -> dict:
    """Total-risk required returns under a stated capital-structure premise.

    An all-equity operating valuation is the explicit default. Do not substitute
    book equity or existing borrowing balances for a reviewed market-value D/E.
    Rates are percentages; tax and D/E are ratios. Scenario spreads are judgement
    sensitivities, not additional observations in the Damodaran source workbook.
    """
    values = (risk_free_rate, total_unlevered_beta, erp, target_debt_to_equity, tax_rate)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Private-company discount inputs must be finite numbers")
    if total_unlevered_beta <= 0 or erp <= 0 or risk_free_rate < 0:
        raise ValueError("A sourced positive total unlevered beta and ERP are required")
    if target_debt_to_equity < 0 or not 0 <= tax_rate < 1:
        raise ValueError("Invalid target debt/equity or tax rate")
    if target_debt_to_equity and (cost_of_debt_pct is None or not math.isfinite(cost_of_debt_pct) or cost_of_debt_pct <= 0):
        raise ValueError("A reviewed cost of debt is required with non-zero target leverage")
    equity_weight = 1 / (1 + target_debt_to_equity)
    debt_weight = 1 - equity_weight
    cases = {}
    # Keep a very small valid beta positive; do not impose beta > 1.
    beta_spread = min(0.15, total_unlevered_beta / 2)
    for name, direction in (("high", -1), ("mid", 0), ("low", 1)):
        beta_u = total_unlevered_beta + direction * beta_spread
        beta_l = beta_u * (1 + (1 - tax_rate) * target_debt_to_equity)
        adjustment = direction * 0.25
        ke = risk_free_rate + beta_l * erp + adjustment
        rate = ke * equity_weight + (cost_of_debt_pct or 0) * (1 - tax_rate) * debt_weight
        if not math.isfinite(rate) or rate <= 0:
            raise ValueError("Scenario discount rate must be finite and positive; review source inputs")
        cases[name] = {"total_unlevered_beta": beta_u, "total_levered_beta": beta_l,
                       "scenario_adjustment_pct": adjustment, "cost_of_equity_pct": ke,
                       "discount_rate_pct": rate}
    return {
        "valuation_scenarios": cases, "target_debt_to_equity": target_debt_to_equity,
        "equity_weight": equity_weight, "debt_weight": debt_weight,
        "cost_of_debt_pct": cost_of_debt_pct, "tax_rate": tax_rate,
        "rate_label": "Private-company WACC" if debt_weight else "Unlevered required return (all-equity basis)",
        "basis": "market_value_weighted_wacc" if debt_weight else "unlevered_all_equity",
        "wacc_scenarios_pct": {"low": cases["high"]["discount_rate_pct"],
                               "mid": cases["mid"]["discount_rate_pct"],
                               "high": cases["low"]["discount_rate_pct"]},
    }

def compute_wacc_scenarios(
    risk_free_rate: float,
    industry_beta: float,
    erp: float,
) -> dict:
    """
    Compute High/Mid/Low WACC scenarios from researched inputs (D-W2, D-W6).

    Inputs are in PERCENT form (e.g. risk_free_rate=4.65 not 0.0465,
    erp=5.94 not 0.0594, industry_beta=1.08).

    Returns a dict {"high": float, "mid": float, "low": float} with values
    in PERCENT. Caller is responsible for dividing by 100 before passing
    to compute_dcf() which takes wacc as a decimal.

    Spread formula (per AI-SPEC Section 4b.1):
      mid  = risk_free_rate + (industry_beta * erp)
      high = mid + beta_spread * erp + erp_spread
      low  = mid - beta_spread * erp - erp_spread
    where beta_spread = 0.15 (±15% beta variation) and
          erp_spread  = 0.25 (±0.25 percentage point ERP variation).
    """
    beta_spread = 0.15
    erp_spread = 0.25
    mid = risk_free_rate + (industry_beta * erp)
    return {
        "high": round(mid + beta_spread * erp + erp_spread, 2),
        "mid":  round(mid, 2),
        "low":  round(mid - beta_spread * erp - erp_spread, 2),
    }


# ---------------------------------------------------------------------------
# DCF (Discounted Cash Flow)
# ---------------------------------------------------------------------------

def compute_dcf(
    ebitda: float,
    wacc: float,
    growth_rate: float,
    tax_rate: float,
    years: int,
    terminal_growth: float,
    capex_per_year: Optional[float] = None,
    revenue: Optional[float] = None,
    depreciation_per_year: Optional[float] = None,
    working_capital_ratio: float = 0.0,
) -> dict:
    """Validate DCF inputs and return only finite, report-safe calculations."""
    values = {
        "EBITDA": ebitda, "WACC": wacc, "growth rate": growth_rate,
        "tax rate": tax_rate, "terminal growth": terminal_growth,
        "working capital ratio": working_capital_ratio,
        "capex": capex_per_year, "revenue": revenue,
        "depreciation": depreciation_per_year,
    }
    for label, value in values.items():
        if value is None and label not in {"capex", "revenue", "depreciation"}:
            raise ValueError(f"DCF {label} must be a finite number.")
        if value is not None:
            try:
                finite = type(value) in (int, float) and math.isfinite(value)
            except (TypeError, OverflowError):
                finite = False
            if not finite:
                raise ValueError(f"DCF {label} must be a finite number.")
    if type(years) is not int or years < 1:
        raise ValueError("DCF forecast years must be a positive integer.")
    if wacc <= -1 or growth_rate < -1 or terminal_growth < -1:
        raise ValueError("DCF rates must be within a valid growth and discounting range.")
    if not 0 <= tax_rate <= 1:
        raise ValueError("DCF tax rate must be between 0 and 1.")
    if any(value is not None and value < 0 for value in (revenue, capex_per_year, depreciation_per_year)):
        raise ValueError("DCF revenue, capex and depreciation cannot be negative.")
    if working_capital_ratio and revenue is None:
        raise ValueError("DCF revenue is required to forecast working-capital movements.")
    try:
        result = _compute_dcf(
            ebitda, wacc, growth_rate, tax_rate, years, terminal_growth,
            capex_per_year, revenue, depreciation_per_year, working_capital_ratio,
        )
    except (OverflowError, ZeroDivisionError) as exc:
        raise ValueError("DCF results exceed the supported numeric range.") from exc

    def is_finite_result(value: object) -> bool:
        if isinstance(value, dict):
            return all(is_finite_result(item) for item in value.values())
        if isinstance(value, list):
            return all(is_finite_result(item) for item in value)
        return not isinstance(value, float) or math.isfinite(value)

    if not is_finite_result(result):
        raise ValueError("DCF results exceed the supported numeric range.")
    return result


def _compute_dcf(
    ebitda: float,
    wacc: float,
    growth_rate: float,
    tax_rate: float,
    years: int,
    terminal_growth: float,
    capex_per_year: Optional[float] = None,
    revenue: Optional[float] = None,
    depreciation_per_year: Optional[float] = None,
    working_capital_ratio: float = 0.0,
) -> dict:
    """
    Compute DCF enterprise value using FCFF projections and Gordon's Growth Model terminal value.

    ebitda:          normalised EBITDA (year 0 base, from Phase 3 ebitda_adjustments)
    wacc:            post-tax WACC as decimal (from compute_wacc_scenarios / 100)
    growth_rate:     annual EBITDA/revenue growth rate as decimal
    tax_rate:        corporate tax rate as decimal
    years:           forecast horizon (typically 3 or 5)
    terminal_growth: long-run sustainable CAGR as decimal (typically 0.02-0.04)
    capex_per_year:  base-year maintenance capex; defaults to 0
    revenue:          base-year revenue, used to project change in working capital
    depreciation_per_year: base-year depreciation and amortisation; defaults to 0
    working_capital_ratio: operating net working capital as a decimal of revenue

    Formulas (per year):
        ebitda[yr]   = ebitda[yr-1] x (1 + growth_rate)
        ebit[yr]     = ebitda[yr] - depreciation[yr]
        tax[yr]      = max(ebit[yr], 0) x tax_rate
        change_nwc   = (revenue[yr] - revenue[yr-1]) x working_capital_ratio
        fcff[yr]     = ebit[yr] - tax[yr] + depreciation[yr]
                       - capex[yr] - change_nwc
        dcf[yr]      = fcff[yr] / (1 + wacc)^yr

    Terminal value (Gordon's Growth Model):
        terminal_value     = terminal_fcff / (wacc - terminal_growth)
        terminal_fcff      = terminal EBIT after tax + D&A - capex - terminal change in NWC
        terminal_value_npv = terminal_value / (1 + wacc)^years

    NOTE: caller must ensure wacc > terminal_growth to avoid division by zero.

    returns: {
        'yearly': list of per-year breakdowns,
        'cumulative_dcf': float,
        'terminal_value': float,
        'terminal_value_npv': float,
        'enterprise_value_dcf': float
    }
    """
    if wacc <= terminal_growth:
        raise ValueError(
            f"WACC ({wacc:.4f}) must be greater than terminal_growth ({terminal_growth:.4f}) "
            "to avoid division by zero in Gordon's Growth Model."
        )

    if not -1.0 <= working_capital_ratio <= 1.0:
        raise ValueError("working_capital_ratio must be between -1.0 and 1.0")

    base_capex = max(float(capex_per_year or 0.0), 0.0)
    base_depreciation = max(float(depreciation_per_year or 0.0), 0.0)
    current_revenue = max(float(revenue or 0.0), 0.0)
    yearly = []
    current_ebitda = ebitda
    cumulative_dcf = 0.0

    for yr in range(1, years + 1):
        prior_revenue = current_revenue
        current_revenue = current_revenue * (1 + growth_rate) if current_revenue else 0.0
        current_ebitda = current_ebitda * (1 + growth_rate)
        depreciation = base_depreciation * ((1 + growth_rate) ** yr)
        capex = base_capex * ((1 + growth_rate) ** yr)
        ebit = current_ebitda - depreciation
        tax_charge = max(ebit, 0.0) * tax_rate
        # A fall to zero revenue can release working capital in the first
        # forecast year. Preserve the movement even when the closing balance is zero.
        change_nwc = (current_revenue - prior_revenue) * working_capital_ratio
        fcff = ebit - tax_charge + depreciation - capex - change_nwc
        discounted     = fcff / ((1 + wacc) ** yr)
        cumulative_dcf += discounted
        yearly.append({
            "year":   yr,
            "revenue": round(current_revenue, 2) if revenue is not None else None,
            "ebitda": round(current_ebitda, 2),
            "depreciation": round(depreciation, 2),
            "ebit": round(ebit, 2),
            "tax":    round(tax_charge, 2),
            "capex": round(capex, 2),
            "change_nwc": round(change_nwc, 2),
            "fcff":   round(fcff, 2),
            "dcf":    round(discounted, 2),
        })

    # Rebuild the first stable-growth year's cash flow. Growth requires net
    # reinvestment in fixed assets and operating working capital. Use the
    # scenario discount rate as the marginal return on new capital, assuming
    # no excess returns on future investment. Retain scaled maintenance capex
    # as a floor so the growth assumption cannot erase replacement spending.
    terminal_revenue = current_revenue * (1 + terminal_growth)
    terminal_ebitda = current_ebitda * (1 + terminal_growth)
    terminal_depreciation = depreciation * (1 + terminal_growth)
    maintenance_floor = capex * (1 + terminal_growth)
    terminal_ebit = terminal_ebitda - terminal_depreciation
    terminal_tax = max(terminal_ebit, 0.0) * tax_rate
    terminal_change_nwc = current_revenue * terminal_growth * working_capital_ratio
    terminal_nopat = terminal_ebit - terminal_tax
    target_reinvestment = None
    terminal_capex = maintenance_floor
    if terminal_growth > 0 and terminal_nopat > 0 and wacc > 0:
        target_reinvestment = terminal_nopat * terminal_growth / wacc
        terminal_capex = max(
            maintenance_floor,
            terminal_depreciation + target_reinvestment - terminal_change_nwc,
        )
        reinvestment_basis = "discount_rate_hurdle_with_maintenance_floor"
    elif terminal_growth > 0:
        reinvestment_basis = "scaled_capex_proxy_no_positive_nopat_or_discount_rate"
    else:
        reinvestment_basis = "scaled_capex_proxy_nonpositive_growth"
    net_reinvestment = terminal_capex - terminal_depreciation + terminal_change_nwc
    terminal_reinvestment = {
        "basis": reinvestment_basis,
        "growth_return_hurdle_pct": round(wacc * 100, 6) if target_reinvestment is not None else None,
        "nopat": round(terminal_nopat, 2),
        "target_net_reinvestment": round(target_reinvestment, 2) if target_reinvestment is not None else None,
        "maintenance_capex_floor": round(maintenance_floor, 2),
        "growth_capex": round(terminal_capex - maintenance_floor, 2),
        "net_reinvestment": round(net_reinvestment, 2),
    }
    terminal_fcff = terminal_ebit - terminal_tax + terminal_depreciation - terminal_capex - terminal_change_nwc
    terminal_year = {
        "revenue": round(terminal_revenue, 2), "ebitda": round(terminal_ebitda, 2),
        "depreciation": round(terminal_depreciation, 2), "ebit": round(terminal_ebit, 2),
        "tax": round(terminal_tax, 2), "capex": round(terminal_capex, 2),
        "change_nwc": round(terminal_change_nwc, 2), "fcff": round(terminal_fcff, 2),
    }
    terminal_value = terminal_fcff / (wacc - terminal_growth)
    terminal_npv   = terminal_value / ((1 + wacc) ** years)
    enterprise_value_dcf = cumulative_dcf + terminal_npv

    return {
        "yearly":               yearly,
        "terminal_year":        terminal_year,
        "terminal_reinvestment": terminal_reinvestment,
        "cumulative_dcf":       round(cumulative_dcf, 2),
        "terminal_value":       round(terminal_value, 2),
        "terminal_value_npv":   round(terminal_npv, 2),
        "enterprise_value_dcf": round(enterprise_value_dcf, 2),
    }


# ---------------------------------------------------------------------------
# Illiquidity discount (Damodaran bid-ask spread regression)
# ---------------------------------------------------------------------------

def compute_illiquidity_discount(
    revenues: float,
    is_profitable: bool,
    cash: float,
    ev: float,
    iterations: int = 2,
) -> float:
    """
    Compute illiquidity discount rate using Damodaran bid-ask spread regression formula.
    Returns discount as a decimal (e.g. 0.12 for 12%).

    Formula:
        illiquidity_discount = 0.145
            - 0.0022 x ln(annual_revenues)
            - 0.015  x is_profitable          (1 if NPBT > 0, else 0)
            - 0.016  x (cash / enterprise_value)
            - 0.11   x (monthly_trading_volume / enterprise_value)   [= 0 for private companies]

    For private SMEs: monthly_trading_volume = 0 (no public market).
    cash = cash and bank balance from extracted balance sheet.

    Circular dependency note (VALUATION-ALGORITHM.md Known Limitations #4):
    The discount depends on EV, but EV is what we're computing. Solved with `iterations`
    iterations starting from the initial EV estimate (typically the average of multiples and DCF).

    Result is clamped to [0%, 50%] to prevent nonsensical valuations.
    """
    if ev <= 0:
        return 0.0

    discount = 0.0
    current_ev = ev

    for _ in range(iterations):
        cash_ratio = cash / current_ev if current_ev > 0 else 0.0
        ln_rev     = math.log(revenues) if revenues > 0 else 0.0
        discount = (
            0.145
            - 0.0022 * ln_rev
            - 0.015  * (1 if is_profitable else 0)
            - 0.016  * cash_ratio
            # 0.11 * (trading_vol / ev) = 0 for private companies (no public market)
        )
        # Clamp to [0%, 50%] -- prevents negative concluded values from extreme discount rates
        discount    = max(0.0, min(discount, 0.50))
        current_ev  = ev * (1 - discount)

    return round(discount, 6)


# ---------------------------------------------------------------------------
# Comparable-multiples cross-check
# ---------------------------------------------------------------------------

def compute_multiples_range(
    normalised_ebitda: float,
    ev_ebitda_low: float,
    ev_ebitda_high: float,
) -> dict:
    """Return a transparent market range without a user scoring model.

    Public research supplies the observed low/high EV/EBITDA range. The DCF
    remains the primary method; this calculation shows the corresponding
    market range and midpoint for comparison.
    """
    if normalised_ebitda < 0:
        raise ValueError("normalised_ebitda must be non-negative")
    if ev_ebitda_low <= 0 or ev_ebitda_high <= 0:
        raise ValueError("EV/EBITDA multiples must be positive")
    if ev_ebitda_low >= ev_ebitda_high:
        raise ValueError("ev_ebitda_low must be less than ev_ebitda_high")

    multiple_mid = (ev_ebitda_low + ev_ebitda_high) / 2
    return {
        "multiple_low": round(ev_ebitda_low, 2),
        "multiple_mid": round(multiple_mid, 2),
        "multiple_high": round(ev_ebitda_high, 2),
        "enterprise_value_low": round(normalised_ebitda * ev_ebitda_low, 0),
        "enterprise_value_mid": round(normalised_ebitda * multiple_mid, 0),
        "enterprise_value_high": round(normalised_ebitda * ev_ebitda_high, 0),
        "normalised_ebitda": round(normalised_ebitda, 0),
    }


def _period_year(period: object) -> int | None:
    """Extract a financial year from a statement period label."""
    text = str(period or "")
    range_match = re.search(r"(?<!\d)((?:19|20)\d{2})\s*[/\-.]\s*(\d{2})(?!\d)", text)
    if range_match:
        start_year = int(range_match.group(1))
        end_suffix = int(range_match.group(2))
        century = start_year - (start_year % 100)
        end_year = century + end_suffix
        if end_year <= start_year:
            end_year += 100
        if 0 < end_year - start_year <= 1:
            return end_year
    four_digit_matches = re.findall(r"(?<!\d)((?:19|20)\d{2})(?!\d)", text)
    if four_digit_matches:
        return int(four_digit_matches[-1])
    two_digit_matches = re.findall(r"(?<!\d)(\d{2})(?!\d)", text)
    if not two_digit_matches:
        return None
    year = int(two_digit_matches[-1])
    return 2000 + year if year < 80 else 1900 + year


def _revenue_history_sort_key(entry: tuple[str, float]) -> tuple[int, int | str, str]:
    """Sort revenue history chronologically when period labels include years."""
    period = str(entry[0])
    year = _period_year(period)
    if year is not None:
        return (0, year, period)
    return (1, period, period)


def select_revenue_growth_assumption(
    revenue_history: list[tuple[str, float]],
    outlook: str,
    custom_growth_pct: Optional[float] = None,
    base_period: str | None = None,
) -> tuple[float, str]:
    """Translate management-friendly outlook input into a documented DCF assumption.

    Management can choose ``not_sure`` instead of estimating a technical growth
    percentage. In that case, the function uses the CAGR in uploaded revenue
    history, conservatively capped between -5% and 12%. If there is not enough
    usable history, it falls back to 2% rather than assuming high growth.
    """
    if custom_growth_pct is not None:
        return round(float(custom_growth_pct), 1), "management_custom_override"

    outlook_growth_rates = {
        "lower": -5.0,
        "steady": 2.0,
        "modest_growth": 8.0,
        "strong_growth": 15.0,
    }
    if outlook in outlook_growth_rates:
        return outlook_growth_rates[outlook], f"management_outlook_{outlook}"
    if outlook != "not_sure":
        raise ValueError(f"Unsupported revenue outlook: {outlook}")

    base_year = _period_year(base_period) if base_period else None
    if base_period and base_year is not None:
        revenue_history = [
            (period, value)
            for period, value in revenue_history
            if _period_year(period) is not None and _period_year(period) <= base_year
        ]

    by_year: dict[int, set[float]] = {}
    for period, value in revenue_history:
        year = _period_year(period)
        number = _coerce_financial_value(value)
        if year is not None and number is not None and math.isfinite(number) and number > 0:
            by_year.setdefault(year, set()).add(number)
    # Multiple captions for one year cannot establish a time series.
    usable_history = sorted(
        (str(year), next(iter(values))) for year, values in by_year.items() if len(values) == 1
    )
    if base_year is not None and base_year not in {int(period) for period, _ in usable_history}:
        return 2.0, "insufficient_history_fallback"
    if len(usable_history) < 2:
        return 2.0, "insufficient_history_fallback"

    first_year = _period_year(usable_history[0][0])
    latest_year = _period_year(usable_history[-1][0])
    first_value = usable_history[0][1]
    latest_value = usable_history[-1][1]
    years = (
        latest_year - first_year
        if first_year is not None and latest_year is not None and latest_year > first_year
        else len(usable_history) - 1
    )
    historical_cagr_pct = ((latest_value / first_value) ** (1 / years) - 1) * 100
    conservative_pct = max(-5.0, min(historical_cagr_pct, 12.0))
    return round(conservative_pct, 1), "historical_revenue_cagr_capped"


def derive_reinvestment_assumptions(
    balance_sheet_values: dict[str, float],
    revenue: float | None,
    depreciation: float,
    *,
    cash_review_required: bool = False,
) -> dict:
    """Derive DCF reinvestment inputs from extracted financial statements.

    Operating working capital excludes cash and interest-bearing debt. Detailed
    operating line items are preferred; current totals are a fallback. The
    working-capital ratio is capped to prevent extraction outliers from
    dominating the valuation.
    """
    operating_asset_keys = (
        "trade_debtors",
        "inventory",
        "other_current_assets",
    )
    operating_liability_keys = (
        "trade_creditors",
        "other_current_liab",
    )
    has_operating_assets = any(balance_sheet_values.get(key) is not None for key in operating_asset_keys)
    has_operating_liabilities = any(balance_sheet_values.get(key) is not None for key in operating_liability_keys)
    complete_operating_lines = all(
        balance_sheet_values.get(key) is not None
        for key in (*operating_asset_keys, *operating_liability_keys)
    )
    has_combined_trade_caption = any(
        balance_sheet_values.get(key) is not None
        for key in ("trade_and_other_receivables", "trade_and_other_payables")
    )
    has_complete_current_totals = all(
        balance_sheet_values.get(key) is not None
        for key in ("total_current_assets", "cash_and_bank", "total_current_liab", "short_term_debt")
    )

    def absolute_value(key: str) -> float:
        return abs(float(balance_sheet_values.get(key) or 0.0))

    detailed_totals_conflict = False
    partial_totals_unresolved = False
    if has_complete_current_totals and (has_operating_assets or has_operating_liabilities):
        current_assets = absolute_value("total_current_assets")
        current_liabilities = absolute_value("total_current_liab")
        identified_assets = absolute_value("cash_and_bank") + sum(map(absolute_value, operating_asset_keys))
        identified_liabilities = absolute_value("short_term_debt") + sum(map(absolute_value, operating_liability_keys))
        asset_tolerance = max(1.0, current_assets * 0.005)
        liability_tolerance = max(1.0, current_liabilities * 0.005)
        # Partial detail can establish a lower bound, but cannot establish
        # equality with the totals. Missing lines are not assumed to be zero.
        detailed_totals_conflict = (
            identified_assets - current_assets > asset_tolerance
            or identified_liabilities - current_liabilities > liability_tolerance
            or (complete_operating_lines and (
                abs(identified_assets - current_assets) > asset_tolerance
                or abs(identified_liabilities - current_liabilities) > liability_tolerance
            ))
        )
        partial_totals_unresolved = not complete_operating_lines and (
            abs(identified_assets - current_assets) > asset_tolerance
            or abs(identified_liabilities - current_liabilities) > liability_tolerance
        )

    # A combined caption may overlap a detailed line or contain non-operating
    # balances. Excluding it while using the remaining lines creates a
    # misleading partial working-capital estimate.
    if cash_review_required or any(balance_sheet_values.get(key) is not None and balance_sheet_values[key] < 0
           for key in ("cash_and_bank", "cash_and_equivalents", "cash")):
        operating_working_capital = 0.0
        source = "cash_classification_review_required"
    elif has_customer_funds(balance_sheet_values):
        operating_working_capital = 0.0
        source = "customer_funds_review_required"
    elif has_combined_trade_caption:
        operating_working_capital = 0.0
        source = "combined_receivables_payables_review_required"
    elif detailed_totals_conflict:
        operating_working_capital = 0.0
        source = "inconsistent_operating_working_capital"
    elif partial_totals_unresolved:
        operating_working_capital = 0.0
        source = "incomplete_operating_working_capital"
    elif complete_operating_lines:
        operating_working_capital = (
            sum(absolute_value(key) for key in operating_asset_keys)
            - sum(absolute_value(key) for key in operating_liability_keys)
        )
        source = "extracted_operating_line_items"
    elif has_complete_current_totals and (
        absolute_value("cash_and_bank") > absolute_value("total_current_assets")
        or absolute_value("short_term_debt") > absolute_value("total_current_liab")
    ):
        operating_working_capital = 0.0
        source = "inconsistent_operating_working_capital"
    elif has_complete_current_totals:
        operating_working_capital = (
            absolute_value("total_current_assets")
            - absolute_value("cash_and_bank")
            - (
                absolute_value("total_current_liab")
                - absolute_value("short_term_debt")
            )
        )
        source = "extracted_current_totals"
    elif has_operating_assets or has_operating_liabilities or any(
        balance_sheet_values.get(key) is not None
        for key in ("total_current_assets", "total_current_liab")
    ):
        operating_working_capital = 0.0
        source = "incomplete_operating_working_capital"
    else:
        operating_working_capital = 0.0
        source = "insufficient_history_zero_assumption"

    has_matching_revenue = revenue is not None and revenue > 0
    raw_ratio = operating_working_capital / revenue if has_matching_revenue else 0.0
    if not has_matching_revenue and source in {"extracted_operating_line_items", "extracted_current_totals"}:
        source = "missing_matching_revenue_period"
    capped_ratio = max(-0.10, min(raw_ratio, 0.30))
    maintenance_capex = max(float(depreciation or 0.0), 0.0)
    return {
        "depreciation_base": maintenance_capex,
        "maintenance_capex": maintenance_capex,
        "operating_working_capital": round(operating_working_capital, 2),
        "working_capital_ratio": round(capped_ratio, 6),
        "working_capital_ratio_pct": round(capped_ratio * 100, 2),
        "working_capital_source": source,
    }


def compute_dcf_sensitivity_matrix(
    *,
    ebitda: float,
    revenue: float,
    depreciation_per_year: float,
    capex_per_year: float,
    working_capital_ratio: float,
    wacc_by_valuation_scenario_pct: dict[str, float],
    base_growth_pct: float,
    tax_rate: float,
    years: int,
    terminal_growth_pct: float,
    illiquidity_discount: float,
    gross_debt: float = 0.0,
    cash: float = 0.0,
    surplus_assets: float = 0.0,
    growth_step_pct: float = 2.0,
) -> dict:
    """Compute a 3x3 indicated-equity matrix after the EV-to-equity bridge."""
    # Keep the base case in an ordered grid throughout the supported
    # management-growth range. At either boundary, use a second point on
    # the available side instead of clipping two rows to the same rate.
    if not math.isfinite(base_growth_pct) or not -50 <= base_growth_pct <= 100:
        raise ValueError("Base growth must be between -50% and 100%.")
    if not math.isfinite(growth_step_pct) or growth_step_pct < 0.01:
        raise ValueError("Growth sensitivity step must be at least 0.01 percentage points.")
    base = round(base_growth_pct, 2)
    step = min(growth_step_pct, 75.0)
    lower = round(max(-50.0, base - step), 2)
    upper = round(min(100.0, base + step), 2)
    if lower == base:
        upper = round(min(100.0, base + 2 * step), 2)
        middle = round(min(upper, base + step), 2)
        growth_rates = [base, middle, upper]
    elif upper == base:
        lower = round(max(-50.0, base - 2 * step), 2)
        middle = round(max(lower, base - step), 2)
        growth_rates = [lower, middle, base]
    else:
        growth_rates = [lower, base, upper]
    scenarios = ("high", "mid", "low")
    rows = []
    for growth_pct in growth_rates:
        values = {"growth_pct": growth_pct}
        for scenario in scenarios:
            wacc_pct = float(wacc_by_valuation_scenario_pct[scenario])
            dcf = compute_dcf(
                ebitda=ebitda,
                revenue=revenue,
                depreciation_per_year=depreciation_per_year,
                capex_per_year=capex_per_year,
                working_capital_ratio=working_capital_ratio,
                wacc=wacc_pct / 100.0,
                growth_rate=growth_pct / 100.0,
                tax_rate=tax_rate,
                years=years,
                terminal_growth=terminal_growth_pct / 100.0,
            )
            equity_before = _equity_value_from_enterprise_value(
                float(dcf["enterprise_value_dcf"]),
                gross_debt=gross_debt,
                cash=cash,
                surplus_assets=surplus_assets,
            )
            values[scenario] = round(
                _marketability_equity_bridge(equity_before, illiquidity_discount)[1],
                0,
            )
        rows.append(values)

    return {
        "growth_rates_pct": growth_rates,
        "wacc_by_valuation_scenario_pct": {
            scenario: float(wacc_by_valuation_scenario_pct[scenario])
            for scenario in scenarios
        },
        "indicated_equity_value_rows": rows,
    }


def build_sensitivity_analysis_table(
    sensitivity_matrix: dict,
    *,
    base_growth_pct: float,
) -> dict:
    """Build a report-ready sensitivity table from the computed DCF matrix."""
    wacc = sensitivity_matrix.get("wacc_by_valuation_scenario_pct") or {}
    matrix_rows = sensitivity_matrix.get("indicated_equity_value_rows") or []
    headers = [
        "Growth assumption / indicated equity value",
        f"High valuation / {_percentage_cell(float(wacc.get('high') or 0.0))} discount rate",
        f"Mid valuation / {_percentage_cell(float(wacc.get('mid') or 0.0))} discount rate",
        f"Low valuation / {_percentage_cell(float(wacc.get('low') or 0.0))} discount rate",
    ]
    rows: list[list[str]] = []
    for row in matrix_rows:
        if not isinstance(row, dict):
            continue
        growth_pct = float(row.get("growth_pct") or 0.0)
        growth_label = (_percentage_cell(growth_pct) if round(growth_pct, 1) == growth_pct
                        else f"{growth_pct:.2f}%")
        if round(growth_pct, 2) == round(float(base_growth_pct or 0.0), 2):
            growth_label = f"{growth_label} - base"
        rows.append([
            growth_label,
            _currency_cell(float(row.get("high") or 0.0)),
            _currency_cell(float(row.get("mid") or 0.0)),
            _currency_cell(float(row.get("low") or 0.0)),
        ])

    return {
        "headers": headers,
        "rows": rows,
    }


def build_terminal_cash_flow_schedule(dcf_scenario: dict) -> dict:
    """Show the terminal cash build and its modelled reinvestment assumptions."""
    terminal = dcf_scenario.get("terminal_year") or {}
    reinvestment = dcf_scenario.get("terminal_reinvestment") or {}
    if not terminal or not reinvestment:
        return {"headers": [], "rows": []}
    rows = []
    for label, value in (
        ("Revenue", terminal["revenue"]),
        ("EBITDA", terminal["ebitda"]),
        ("Depreciation", terminal["depreciation"]),
        ("EBIT", terminal["ebit"]),
        ("Tax", terminal["tax"]),
        ("Net operating profit after tax", reinvestment["nopat"]),
        ("Maintenance capex floor", reinvestment["maintenance_capex_floor"]),
        ("Additional growth capex", reinvestment["growth_capex"]),
        ("Total capital expenditure", terminal["capex"]),
        ("Additional operating working capital", terminal["change_nwc"]),
        ("Net reinvestment", reinvestment["net_reinvestment"]),
        ("Free cash flow to firm", terminal["fcff"]),
    ):
        rows.append([label, _bridge_cell(float(value))])
    return_hurdle = reinvestment.get("growth_return_hurdle_pct")
    rows.append(["Growth-investment return hurdle", _percentage_cell(return_hurdle) if return_hurdle is not None else "Not applied"])
    target = reinvestment.get("target_net_reinvestment")
    rows.append(["Target net reinvestment", _bridge_cell(float(target)) if target is not None else "Not applied"])
    return {"headers": ["First terminal year", "Midpoint"], "rows": rows}


def build_forecast_cash_flow_schedule(dcf_scenario: dict) -> dict:
    """Build a report-ready mid-case cash-flow schedule from computed DCF rows."""
    yearly = dcf_scenario.get("yearly") or []
    if not isinstance(yearly, list) or not yearly:
        return {"headers": [], "rows": []}

    def value_for(row: dict, key: str) -> float:
        try:
            return float(row.get(key) or 0.0)
        except (TypeError, ValueError):
            return 0.0

    years = [f"Year {int(value_for(row, 'year'))}" for row in yearly]
    rows = []
    for label, key in (
        ("Revenue", "revenue"),
        ("EBITDA", "ebitda"),
        ("Depreciation and amortisation", "depreciation"),
        ("EBIT", "ebit"),
        ("Tax", "tax"),
        ("Maintenance capex", "capex"),
        ("Change in operating working capital", "change_nwc"),
        ("Free cash flow to firm", "fcff"),
        ("Discounted free cash flow", "dcf"),
    ):
        rows.append([label] + [_currency_cell(value_for(row, key)) for row in yearly])

    return {
        "headers": ["Mid-case forecast"] + years,
        "rows": rows,
    }


def build_normalisation_schedule_table(
    normalisations: list[dict] | None,
    *,
    normalised_ebitda: float,
) -> dict:
    """Build a report-ready normalisation table from the earnings review.

    The self-serve wizard always submits ``normalisations`` once the customer
    reaches the earnings-review step. An explicit empty list means the customer
    confirmed no genuine add-backs for this upload; represent that as a clear
    table row rather than asking the language model to improvise.
    """
    rows: list[list[str]] = []
    for item in normalisations or []:
        if not isinstance(item, dict):
            continue
        label = str(item.get("label") or "").strip()
        if not label:
            continue
        amount = float(item.get("amount") or 0)
        rationale = str(item.get("rationale") or "").strip() or "Confirmed in the earnings review."
        # Preserve cents in the adjustment trail when an input includes them.
        amount_label = _bridge_cell(amount) if amount.is_integer() else (
            f"(${abs(amount):,.2f})" if amount < 0 else f"${amount:,.2f}"
        )
        rows.append([label, amount_label, rationale])

    if not rows:
        rows.append([
            "No adjustments confirmed",
            "$0",
            "The earnings review did not identify genuine one-off, owner-specific or non-operating items for this upload.",
        ])

    rows.append([
        "Normalised EBITDA",
        f"${float(normalised_ebitda):,.0f}",
        "Uploaded earnings basis plus the confirmed adjustments above.",
    ])

    return {
        "headers": ["Label", "Amount ($)", "Rationale"],
        "rows": rows,
    }


def build_assumption_source_trail(
    *,
    normalised_ebitda: float,
    normalisations: list[dict] | None = None,
    forecast_years: int,
    revenue_growth_pct: float,
    growth_assumption_source: str,
    terminal_growth_pct: float,
    wacc_by_valuation_scenario_pct: dict[str, float],
    maintenance_capex: float,
    working_capital_ratio_pct: float,
    working_capital_source: str,
    terminal_reinvestment_basis: str = "Return-on-capital reinvestment is not applied; review is required.",
    working_capital_evidence: dict | None = None,
    working_capital_note: str | None = None,
    gross_debt: float,
    cash: float,
    surplus_assets: float,
    owner_dependency: str = "",
    customer_concentration: str = "",
    revenue_quality: str = "",
    revenue_outlook: str = "",
    maintenance_capex_source: str = "Uploaded financial statements: depreciation proxy",
    depreciation_basis: str = "Reported depreciation and amortisation from the selected base period.",
    debt_override_used: bool = False,
    cash_override_used: bool = False,
    surplus_assets_supplied: bool = False,
) -> dict:
    """Build a report-ready assumption/source trail without new owner questions."""
    if normalisations is None:
        earnings_source = "Uploaded financial statements; earnings adjustments were not separately supplied"
    elif normalisations:
        earnings_source = "Uploaded financial statements plus recorded earnings adjustments listed in the review"
    else:
        earnings_source = "Uploaded financial statements; no earnings adjustments were confirmed in the review"
    wacc_range = (
        f"{float(wacc_by_valuation_scenario_pct.get('high', 0)):.1f}% / "
        f"{float(wacc_by_valuation_scenario_pct.get('mid', 0)):.1f}% / "
        f"{float(wacc_by_valuation_scenario_pct.get('low', 0)):.1f}%"
    )
    return {
        "headers": ["Assumption / input", "Value used", "Primary source", "Why it matters"],
        "rows": [
            [
                "Normalised EBITDA",
                f"${float(normalised_ebitda):,.0f}",
                earnings_source,
                "Sets the maintainable earnings base for DCF and multiples cross-checks.",
            ],
            [
                "Explicit forecast period",
                f"{int(forecast_years)} years",
                "AccountIQ valuation model convention",
                "Defines the period over which cash flows are forecast before terminal value.",
            ],
            [
                "Revenue and earnings growth",
                f"{float(revenue_growth_pct):.1f}%",
                growth_assumption_source_label(growth_assumption_source),
                "Drives the forecast cash-flow build and sensitivity matrix.",
            ],
            [
                "Terminal growth",
                f"{float(terminal_growth_pct):.1f}%",
                "Public research: New Zealand inflation input",
                "Anchors long-term growth and must remain below the discount rate.",
            ],
            [
                "Terminal growth reinvestment",
                terminal_reinvestment_basis,
                "AccountIQ model convention; no subject-specific terminal return on capital supplied",
                "Funds stable growth with net reinvestment when terminal operating profit is positive; scaled maintenance capex remains a floor.",
            ],
            [
                "WACC scenarios: high / mid / low valuation",
                wacc_range,
                "Public research: RBNZ risk-free rate and Damodaran ERP/beta",
                "Discounts forecast cash flows and creates the valuation range.",
            ],
            [
                "Maintenance capital expenditure",
                f"${float(maintenance_capex):,.0f}",
                maintenance_capex_source,
                "Converts EBITDA into free cash flow by allowing for asset reinvestment.",
            ],
            [
                "Depreciation and tax shield basis",
                depreciation_basis,
                "Uploaded financial statements and valuation-model treatment",
                "Depreciation reduces EBIT and determines the modelled tax shield; an unavailable value is never represented as reported zero.",
            ],
            [
                "Operating working capital ratio",
                _working_capital_percentage_cell(working_capital_ratio_pct, precise=bool(working_capital_evidence)),
                ((
                    f"{working_capital_source_label(working_capital_source)}. "
                    f"Source as at {working_capital_evidence['as_of']}: {working_capital_evidence['source']}"
                    if working_capital_evidence else working_capital_source_label(working_capital_source)
                ) + (f". {working_capital_note}" if working_capital_note else "")),
                "Captures the cash investment required to support revenue growth.",
            ],
            [
                "Debt, cash and surplus assets",
                (
                    f"Debt ${float(gross_debt):,.0f}; "
                    f"cash ${float(cash):,.0f}; "
                    f"surplus assets ${float(surplus_assets):,.0f}"
                ),
                debt_cash_surplus_source_label(
                    debt_override_used=debt_override_used,
                    cash_override_used=cash_override_used,
                    surplus_assets_supplied=surplus_assets_supplied,
                ),
                "Bridges enterprise value to indicative equity value.",
            ],
            [
                "Owner or key-person dependency",
                report_answer_label("owner_dependency", owner_dependency),
                "Management-confirmed private input",
                "Informs transition risk, key-person exposure and continuity planning.",
            ],
            [
                "Largest-customer concentration",
                report_answer_label("customer_concentration", customer_concentration),
                "Management-confirmed private input",
                "Highlights concentration risk that is not usually visible online.",
            ],
            [
                "Revenue predictability",
                report_answer_label("revenue_quality", revenue_quality),
                "Management-confirmed private input",
                "Distinguishes contracted revenue from transactional or project income.",
            ],
            [
                "Revenue outlook",
                report_answer_label("revenue_outlook", revenue_outlook),
                "Management-confirmed private input",
                "Documents the short-term outlook used to support or derive the growth assumption.",
            ],
        ],
    }


def build_specific_risk_factor_table(
    *,
    owner_dependency: str = "",
    customer_concentration: str = "",
    revenue_quality: str = "",
    revenue_outlook: str = "",
    private_context: str = "",
) -> dict:
    """Build a report-ready specific-risk table from the short management intake."""

    owner_treatment = {
        "independent": "Lower key-person risk; confirm management retention and delegated authority.",
        "shared": "Moderate transition risk; diligence should confirm responsibilities and handover depth.",
        "important": "Elevated key-person risk; transition support or retention planning may be required.",
        "critical": "High owner or key-person dependency risk; valuation should be read subject to succession and transition planning.",
        "unknown": "Uncertain key-person risk; diligence should test management depth and delegated authority.",
    }.get(owner_dependency, "Diligence should confirm owner or key-person involvement and transition requirements.")

    customer_treatment = {
        "under_10": "Diversified revenue base reduces single-customer exposure.",
        "10_to_25": "Moderate concentration risk; review top-customer retention and contract terms.",
        "over_25": "High concentration risk; value is sensitive to retention of the largest customer.",
        "consumer_or_diversified": "Broad customer base reduces named-account concentration risk.",
        "unknown": "Customer concentration is uncertain; diligence should review customer revenue analysis.",
    }.get(customer_concentration, "Diligence should confirm customer concentration.")

    revenue_treatment = {
        "mostly_contract": "Recurring or contracted income improves earnings visibility, subject to renewal terms.",
        "mixed": "Mixed recurring and project revenue creates moderate earnings visibility.",
        "mostly_one_off": "Transactional revenue increases forecast risk and may reduce cash-flow confidence.",
        "unknown": "Revenue quality is uncertain; diligence should test recurring revenue and churn.",
    }.get(revenue_quality, "Diligence should confirm revenue predictability.")

    outlook_treatment = {
        "lower": "Downside outlook is reflected in the growth assumption and should be monitored before reliance.",
        "steady": "Stable outlook supports a conservative base case, subject to maintaining current revenue.",
        "modest_growth": "Modest growth supports the base forecast, subject to delivery and customer retention.",
        "strong_growth": "Strong growth should be supported by signed pipeline, contracts or visible demand.",
        "not_sure": "Growth is derived from uploaded history rather than a management forecast; review pipeline evidence before reliance.",
    }.get(revenue_outlook, "Growth outlook should be reconciled to financial history and pipeline evidence.")

    context = str(private_context or "").strip()
    context_treatment = (
        "Management-supplied context should be confirmed and reflected in diligence, forecast cases or reliance limitations."
        if context
        else "No additional private context supplied; the report relies on the five required private-fact answers."
    )

    return {
        "headers": ["Specific risk factor", "Management input", "Valuation relevance", "Report treatment"],
        "rows": [
            [
                "Owner or key-person transition",
                report_answer_label("owner_dependency", owner_dependency),
                "Affects operating continuity, handover depth and confidence in maintainable earnings.",
                owner_treatment,
            ],
            [
                "Customer concentration",
                report_answer_label("customer_concentration", customer_concentration),
                "Large customer exposure can increase earnings volatility and diligence risk.",
                customer_treatment,
            ],
            [
                "Revenue predictability",
                report_answer_label("revenue_quality", revenue_quality),
                "Contracted or recurring revenue usually supports more reliable cash-flow forecasts.",
                revenue_treatment,
            ],
            [
                "Revenue outlook and pipeline",
                report_answer_label("revenue_outlook", revenue_outlook),
                "Growth expectations affect forecast cash flows and sensitivity cases.",
                outlook_treatment,
            ],
            [
                "Other private context",
                context if context else "Not supplied",
                "Captures risks or opportunities not normally visible in public research.",
                context_treatment,
            ],
        ],
    }
