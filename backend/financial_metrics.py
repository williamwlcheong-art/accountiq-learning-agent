"""Shared period-specific financial metrics for review and report generation."""
from __future__ import annotations

from collections.abc import Iterable
from collections import defaultdict
import math
import re

from historical_movements import historical_movements

from financial_reconciliation import (
    BALANCE_SHEET_ALIAS_GROUPS,
    BALANCE_SHEET_ALIAS_LABELS,
    EBITDA_BRIDGE_CAUTION_LABELS,
    currencies_compatible,
    expand_mixed_source_period_label,
    financial_alias_conflict_reasons,
    financial_period_labels_compatible,
    financial_source_identity,
    financial_sources_compatible,
    is_explicit_annual_period,
    normalise_financial_period,
    reported_total_debt_component_check,
)


def tax_adjustment_bridge_direction(
    source_labels: Iterable[str], tax_amount: float
) -> int | None:
    """Return the PBT adjustment sign, or None when tax direction is ambiguous.

    Expenses increase the bridge from net profit to PBT (+1); benefits reduce
    it (-1). A positive amount with a generic label is not enough to infer its
    direction, so callers must preserve the source wording and withhold a
    derived result when it is unclear.
    """
    text = " ".join(str(label) for label in source_labels if label).lower()
    benefit = bool(re.search(r"\b(?:benefit|credit|refund|recovery)\b", text))
    expense = bool(re.search(r"\b(?:expense|charge|payable|provision)\b", text))
    if benefit and expense:
        return None
    if benefit:
        return -1
    if expense or tax_amount < 0:
        return 1
    if tax_amount == 0:
        return 1
    return None


def _display_period_label(period: str, labels: set[str]) -> str:
    if not labels:
        return period
    labels = {
        candidate
        for label in labels
        for candidate in expand_mixed_source_period_label(label)
    }
    if len(labels) == 1:
        label = next(iter(labels))
        if re.fullmatch(r"(?:FY\s*)?(?:19|20)\d{2}|FY\s*\d{2}", label, re.IGNORECASE):
            return period
        return label
    if financial_period_labels_compatible(
        [labels], period, allow_annual_continuation=True
    ):
        descriptive = sorted(
            (label for label in labels if not re.fullmatch(r"(?:FY\s*)?(?:19|20)\d{2}|FY\s*\d{2}", label, re.IGNORECASE)),
            key=lambda label: (-len(label), label.lower()),
        )
        return descriptive[0] if descriptive else period
    return f"{period} (mixed source periods)"


def derive_ebitda_values(
    financial_rows: list[dict], *, warnings: list[str] | None = None,
    basis_sources: dict[str, dict] | None = None,
) -> dict[str, float]:
    """Prefer stated EBITDA, otherwise bridge operating/pre-tax/net earnings.

    Never turn a loss into a profit or replace a stated zero. Inputs may be
    grouped prompt rows or flat reconciled rows in whole currency units.
    Derived EBITDA remains unavailable when a required bridge input is missing;
    callers retain the uploaded source trail and can request clearer accounts.
    """
    values: dict[str, dict[str, float]] = {}
    currencies: dict[str, dict[str, str | None]] = {}
    source_labels: dict[str, dict[str, set[str]]] = {}
    source_descriptions: dict[str, dict[str, set[str]]] = {}
    source_identities: dict[str, dict[str, tuple[int | None, str | None]]] = {}
    conflicting_lines: dict[str, set[str]] = defaultdict(set)
    conflicting_metadata: dict[str, set[str]] = defaultdict(set)
    source_metadata: dict[tuple[str, str], list[tuple[tuple[int | None, str | None], str | None]]] = defaultdict(list)
    for row in financial_rows or []:
        if not isinstance(row, dict):
            continue
        statement = str(row.get("statement") or "").strip().lower()
        key = str(row.get("canonical_key") or row.get("row_key") or "").strip().lower()
        if statement != "pnl" and not (
            statement == "cf" and key == "depreciation_addback"
        ):
            continue
        if not key:
            continue
        row_values = row.get("values")
        row_period_labels = row.get("period_labels")
        period_values = (
            row_values.items()
            if isinstance(row_values, dict)
            else [(row.get("period"), row.get("value"))]
        )
        for period, raw_value in period_values:
            if not period or raw_value in (None, ""):
                continue
            try:
                number = float(raw_value)
            except (TypeError, ValueError):
                continue
            if math.isfinite(number):
                period_label = str(period).strip()
                key_label = str(key).lower()
                previous = values.get(key_label, {}).get(period_label)
                if previous is not None and previous != number:
                    conflicting_lines[period_label].add(key_label)
                values.setdefault(key_label, {})[period_label] = number
                identity = financial_source_identity(row, period_label)
                identities = source_identities.setdefault(key_label, {})
                prior = identities.get(period_label, (None, None))
                identities[period_label] = (prior[0] or identity[0], prior[1] or identity[1])
                row_currencies = row.get("currencies")
                raw_currency = (
                    row_currencies.get(period_label)
                    if isinstance(row_currencies, dict) and period_label in row_currencies
                    else row.get("currency")
                )
                currency = str(raw_currency or "").strip().upper() or None
                currencies.setdefault(key_label, {})[period_label] = currency
                metadata = source_metadata[(key_label, period_label)]
                # Equal amounts can still refer to different statements or
                # currencies. Keep every source so row order cannot select
                # the provenance used by an earnings bridge.
                if any(
                    not financial_sources_compatible([prior_identity, identity])
                    or not currencies_compatible([prior_currency, currency])
                    for prior_identity, prior_currency in metadata
                ):
                    conflicting_lines[period_label].add(key_label)
                    conflicting_metadata[period_label].add(key_label)
                metadata.append((identity, currency))
                details = row.get("source_details") or {}
                detail = details.get(period_label, {}) if isinstance(details, dict) else {}
                detail = detail if isinstance(detail, dict) else {}
                source_label = (
                    detail.get("source_period") or row.get("source_period")
                    or (row_period_labels.get(period_label) if isinstance(row_period_labels, dict) else None)
                    or row.get("period_label") or period
                )
                source_labels.setdefault(key_label, {}).setdefault(period_label, set()).add(str(source_label))
                row_descriptions = row.get("source_labels")
                description = (
                    row_descriptions.get(period_label)
                    if isinstance(row_descriptions, dict)
                    else None
                )
                if description is None:
                    description = row.get("raw_label") or row.get("row_label")
                if isinstance(description, (list, tuple, set)):
                    descriptions = {str(item).strip() for item in description if str(item).strip()}
                elif description:
                    descriptions = {str(description).strip()}
                else:
                    descriptions = set()
                source_descriptions.setdefault(key_label, {}).setdefault(period_label, set()).update(descriptions)
    periods = {period for entries in values.values() for period in entries}

    def value(period, *keys):
        for key in keys:
            item = values.get(key, {}).get(period)
            if item is not None:
                return float(item)
        return None

    def source_key(period, *keys):
        for key in keys:
            if values.get(key, {}).get(period) is not None:
                return key
        return None

    def source_currency(period, *keys):
        key = source_key(period, *keys)
        return currencies.get(key, {}).get(period) if key else None

    def labels_for(period, *keys):
        key = source_key(period, *keys)
        return source_labels.get(key, {}).get(period, set()) if key else set()

    def record_basis(period, key):
        if basis_sources is not None and key:
            basis_sources[period] = {
                "identity": source_identities.get(key, {}).get(period, (None, None)),
                "labels": source_labels.get(key, {}).get(period, set()),
                "currency": currencies.get(key, {}).get(period),
            }

    def alias_issue(period, label, *keys):
        candidates = [
            {
                "value": values[key][period],
                "currency": currencies.get(key, {}).get(period),
                "source_period": source_labels.get(key, {}).get(period) or {period},
            }
            for key in keys
            if values.get(key, {}).get(period) is not None
        ]
        reasons = financial_alias_conflict_reasons(candidates, period)
        if not reasons:
            return None
        return f"{label} captions conflict ({', '.join(reasons)})"

    def bridge_alignment_issue(period, component_keys):
        selected_keys = [key for key in component_keys if key]
        component_currencies = [
            source_currency(period, key) for key in selected_keys
        ]
        if not currencies_compatible(component_currencies):
            known_currencies = sorted({
                currency for currency in component_currencies if currency
            })
            if len(known_currencies) > 1:
                return f"source currencies differ ({', '.join(known_currencies)})"
            return "the source currency is not identified for every input"
        component_labels = [labels_for(period, key) for key in selected_keys]
        if not financial_period_labels_compatible(
            component_labels,
            period,
            # A narrowly matched annual cash-flow reconciliation can print
            # only the year (for example, 2025) while the income statement
            # prints its full year-end date. The helper still requires the
            # same normalized fiscal year and an explicit annual dated label.
            allow_annual_continuation="depreciation_addback" in selected_keys,
        ):
            details = sorted({
                label for label_set in component_labels for label in label_set
            })
            return (
                "source reporting periods do not match ("
                + (", ".join(details) if details else "different source periods")
                + ")"
            )
        # A reported EBITDA may be compared with a separate set of accounts.
        # The lines used to calculate the comparison must share a source.
        bridge_keys = [key for key in selected_keys if key != "ebitda"]
        if not financial_sources_compatible([
            source_identities.get(key, {}).get(period, (None, None)) for key in bridge_keys
        ]):
            return "the source statements differ or cannot be verified as the same file"
        return None

    def add_warning(period, message):
        if warnings is not None and message not in warnings:
            warnings.append(message)

    def tax_bridge_direction(period, selected_key, tax_amount):
        descriptions = source_descriptions.get(selected_key, {}).get(period, set())
        return tax_adjustment_bridge_direction(descriptions, tax_amount)

    result = {}
    depreciation_keys = (
        "depreciation_amortisation", "depreciation", "depreciation_addback"
    )
    for period in periods:
        # Flat source rows can contain the same canonical caption more than
        # once. Never let input order decide an earnings bridge.
        relevant = {
            "ebitda", "ebit", "operating_profit", "pbt", "profit_before_tax",
            "net_profit_before_tax", "net_profit", "net_profit_after_tax",
            "tax", "total_taxation_adjustments", "interest_expense",
            "interest_income", *depreciation_keys,
        }
        conflicts = conflicting_lines.get(period, set()) & relevant
        if conflicts:
            metadata_note = (
                " Check the source files and currencies as well as the amounts."
                if conflicts & conflicting_metadata.get(period, set()) else ""
            )
            stated = value(period, "ebitda")
            if stated is not None and "ebitda" not in conflicts:
                result[period] = stated
                record_basis(period, "ebitda")
                add_warning(
                    period,
                    f"{period}: reported EBITDA was retained, but its calculated bridge "
                    f"was withheld because duplicate source lines disagree for {', '.join(sorted(conflicts))}.{metadata_note}",
                )
                continue
            add_warning(
                period,
                f"{period}: EBITDA was withheld because duplicate source lines disagree "
                f"for {', '.join(sorted(conflicts))}; select the correct source figures.{metadata_note}",
            )
            continue
        stated = value(period, "ebitda")
        if stated is not None:
            result[period] = stated
            record_basis(period, "ebitda")
            pbt = value(period, "pbt", "profit_before_tax", "net_profit_before_tax")
            interest_expense = value(period, "interest_expense")
            depreciation_value = value(period, *depreciation_keys)
            if pbt is not None and interest_expense is not None and depreciation_value is not None:
                pbt_issue = alias_issue(
                    period, "profit before tax", "pbt", "profit_before_tax", "net_profit_before_tax"
                )
                if pbt_issue:
                    add_warning(
                        period,
                        f"{period}: reported EBITDA was retained, but its calculated PBT bridge was withheld because {pbt_issue}.",
                    )
                    continue
                component_keys = [
                    source_key(period, "ebitda"),
                    source_key(period, "pbt", "profit_before_tax", "net_profit_before_tax"),
                    source_key(period, "interest_expense"),
                    source_key(period, *depreciation_keys),
                ]
                if value(period, "interest_income") is not None:
                    component_keys.append(source_key(period, "interest_income"))
                issue = bridge_alignment_issue(period, component_keys)
                if issue:
                    add_warning(
                        period,
                        f"{period}: reported EBITDA was retained, but its calculated PBT bridge was withheld because {issue}.",
                    )
            continue
        depreciation_value = value(period, "depreciation_amortisation", "depreciation")
        if depreciation_value is None:
            depreciation_value = value(period, "depreciation_addback")
        ebit = value(period, "ebit", "operating_profit")
        if ebit is not None and depreciation_value is not None:
            ebit_issue = alias_issue(period, "operating profit / EBIT", "ebit", "operating_profit")
            if ebit_issue:
                add_warning(
                    period,
                    f"{period}: EBITDA was not calculated because {ebit_issue}; check the source statement before using an earnings bridge.",
                )
                continue
            component_keys = [
                source_key(period, "ebit", "operating_profit"),
                source_key(period, *depreciation_keys),
            ]
            issue = bridge_alignment_issue(period, component_keys)
            if issue:
                add_warning(
                    period,
                    f"{period}: EBITDA was not calculated from EBIT plus depreciation and amortisation because {issue}.",
                )
            else:
                result[period] = ebit + abs(depreciation_value)
                record_basis(period, source_key(period, "ebit", "operating_profit"))
                if source_key(period, "depreciation_addback") == "depreciation_addback":
                    add_warning(
                        period,
                        f"{period}: EBITDA was derived from EBIT plus depreciation and amortisation from a supporting cash-flow reconciliation; EBITDA is not reported as a P&L subtotal.",
                    )
            continue
        pbt = value(period, "pbt", "profit_before_tax", "net_profit_before_tax")
        bridge_basis = "PBT"
        pbt_issue = alias_issue(
            period, "profit before tax", "pbt", "profit_before_tax", "net_profit_before_tax"
        )
        if pbt_issue:
            add_warning(
                period,
                f"{period}: EBITDA was not calculated because {pbt_issue}; check the source statement before using an earnings bridge.",
            )
            continue
        if pbt is None:
            bridge_basis = "net profit"
            net_profit = value(period, "net_profit", "net_profit_after_tax")
            if net_profit is None:
                continue
            net_profit_issue = alias_issue(
                period, "net profit after tax", "net_profit", "net_profit_after_tax"
            )
            if net_profit_issue:
                add_warning(
                    period,
                    f"{period}: EBITDA was not calculated because {net_profit_issue}; check the source statement before using an earnings bridge.",
                )
                continue
            tax_bridge = value(period, "total_taxation_adjustments")
            tax_key = "total_taxation_adjustments"
            if tax_bridge is None:
                tax_bridge = value(period, "tax")
                tax_key = "tax"
            interest_expense = value(period, "interest_expense")
            if tax_bridge is None or interest_expense is None or depreciation_value is None:
                # Net profit is after tax. Treating an unextracted tax line as
                # zero, or omitting finance costs or depreciation, would make
                # an incomplete earnings bridge look complete in reports.
                continue
            tax_direction = tax_bridge_direction(period, tax_key, tax_bridge)
            if tax_direction is None:
                # Ambiguous "expense / benefit" wording or a positive generic
                # tax amount does not establish the adjustment direction.
                continue
            component_keys = [
                source_key(period, "net_profit", "net_profit_after_tax"),
                source_key(period, tax_key),
                source_key(period, "interest_expense"),
                source_key(period, *depreciation_keys),
            ]
            pbt = net_profit + tax_direction * abs(tax_bridge)
        else:
            interest_expense = value(period, "interest_expense")
            if interest_expense is None or depreciation_value is None:
                continue
            component_keys = [
                source_key(period, "pbt", "profit_before_tax", "net_profit_before_tax"),
                source_key(period, "interest_expense"),
                source_key(period, *depreciation_keys),
            ]
        bridge_cautions = []
        for key, description in EBITDA_BRIDGE_CAUTION_LABELS.items():
            amount = value(period, key)
            if amount is not None and abs(amount) > 1e-9:
                bridge_cautions.append(description)
        if bridge_cautions:
            add_warning(
                period,
                f"{period}: EBITDA was not calculated because the statement reports {'; '.join(bridge_cautions)}; reviewer classification is needed before using a PBT/net-profit bridge.",
            )
            continue
        interest_income = value(period, "interest_income")
        if interest_income is not None:
            component_keys.append(source_key(period, "interest_income"))
        issue = bridge_alignment_issue(period, component_keys)
        if issue:
            add_warning(
                period,
                f"{period}: EBITDA was not calculated from the {bridge_basis} bridge because {issue}.",
            )
            continue
        result[period] = pbt + abs(depreciation_value) + abs(interest_expense) - (interest_income or 0)
        record_basis(period, component_keys[0])
        if source_key(period, "depreciation_addback") == "depreciation_addback":
            add_warning(
                period,
                f"{period}: EBITDA was derived using depreciation and amortisation from a supporting cash-flow reconciliation; EBITDA is not reported as a P&L subtotal.",
            )
    return result


def build_balance_sheet_cash_flow_model(financial_rows: list[dict]) -> dict:
    """Build period-matched historical balance-sheet and cash-flow indicators.

    The model deliberately leaves a value unavailable if any required source
    line is missing. It does not project cash generation or treat investing
    cash flow as capital expenditure or free cash flow.
    """
    grouped: dict[str, dict[str, dict[str, float]]] = {}
    currency_by_line: dict[tuple[str, str, str], str | None] = {}
    source_labels_by_line: dict[tuple[str, str, str], set[str]] = defaultdict(set)
    source_identities_by_line: dict[tuple[str, str, str], list[tuple[int | None, str | None]]] = defaultdict(list)
    duplicate_lines: set[tuple[str, str, str]] = set()
    pnl_currencies_by_period: dict[str, list[str | None]] = defaultdict(list)

    for row in financial_rows or []:
        if not isinstance(row, dict):
            continue
        statement = str(row.get("statement") or "pnl").strip().lower()
        key = str(row.get("row_key") or row.get("canonical_key") or "").strip().lower()
        if not key:
            continue
        values = row.get("values")
        row_currencies = row.get("currencies")
        row_period_labels = row.get("period_labels")
        currency = str(row.get("currency") or "").strip().upper() or None
        period_values = (
            values.items()
            if isinstance(values, dict)
            else [(row.get("period"), row.get("value"))]
        )
        for raw_period, raw_value in period_values:
            if not raw_period or raw_value in (None, ""):
                continue
            try:
                number = float(raw_value)
            except (TypeError, ValueError):
                continue
            if not math.isfinite(number):
                continue
            period = normalise_financial_period(raw_period)
            previous = grouped.get(statement, {}).get(key, {}).get(period)
            if previous is not None and previous != number:
                duplicate_lines.add((statement, key, period))
            grouped.setdefault(statement, {}).setdefault(key, {})[period] = number
            source_label = (
                row_period_labels.get(str(raw_period).strip())
                if isinstance(row_period_labels, dict) and row_period_labels.get(str(raw_period).strip())
                else row.get("period_label") or raw_period
            )
            source_labels_by_line[(statement, key, period)].add(str(source_label))
            source_identities_by_line[(statement, key, period)].append(
                financial_source_identity(row, str(raw_period).strip())
            )
            raw_period_currency = (
                row_currencies.get(str(raw_period).strip())
                if isinstance(row_currencies, dict)
                and str(raw_period).strip() in row_currencies
                else currency
            )
            line_currency = str(raw_period_currency or "").strip().upper() or None
            currency_by_line[(statement, key, period)] = line_currency
            # A derived EBITDA row may intentionally have no currency metadata.
            # Infer its reporting currency from the other P&L lines below;
            # including its own missing currency here would make that valid
            # fallback look like a mixed-currency statement.
            if statement == "pnl" and key != "ebitda":
                pnl_currencies_by_period[period].append(line_currency)

    def series(statement: str, *keys: str) -> dict[str, float]:
        found: dict[str, float] = {}
        # Merge aliases across periods, with the first alias taking precedence
        # where a period is represented more than once.
        for key in reversed(keys):
            found.update(grouped.get(statement, {}).get(key, {}))
        return found

    def currency_series(statement: str, *keys: str) -> dict[str, str | None]:
        found: dict[str, str | None] = {}
        for key in reversed(keys):
            for period in grouped.get(statement, {}).get(key, {}):
                found[period] = currency_by_line.get((statement, key, period))
        return found

    def period_labels(statement: str, period: str, *keys: str) -> set[str]:
        for key in keys:
            if period in grouped.get(statement, {}).get(key, {}):
                return source_labels_by_line.get((statement, key, period), set())
        return set()

    def pnl_period_labels(period: str) -> set[str]:
        return {
            label
            for key, entries in grouped.get("pnl", {}).items()
            if period in entries
            for label in source_labels_by_line.get(("pnl", key, period), set())
        }

    def currencies_match(*currencies: str | None) -> bool:
        # Older grouped report rows can omit currency metadata altogether; in
        # that case the model retains existing behavior. Once any line carries
        # a currency, every component in a derived measure must match it.
        if "__mixed_or_incomplete_currency__" in currencies:
            return False
        known = {currency for currency in currencies if currency is not None}
        return not known or (
            len(known) == 1 and all(currency is not None for currency in currencies)
        )

    def currency_issue_status(*currencies: str | None) -> str | None:
        if currencies_match(*currencies):
            return None
        known = {
            currency
            for currency in currencies
            if currency is not None and currency != "__mixed_or_incomplete_currency__"
        }
        return "currency_mismatch" if len(known) > 1 else "currency_unidentified"

    ebitda_derivation_warnings: list[str] = []
    derived_ebitda = derive_ebitda_values(
        financial_rows, warnings=ebitda_derivation_warnings
    )
    normalized_ebitda = {
        normalise_financial_period(period): value for period, value in derived_ebitda.items()
    }
    earnings_keys = {
        "ebitda", "ebit", "operating_profit", "pbt", "profit_before_tax",
        "net_profit_before_tax", "net_profit", "net_profit_after_tax", "tax",
        "total_taxation_adjustments", "interest_expense", "interest_income",
        "depreciation_amortisation", "depreciation", "depreciation_addback",
    }
    for statement, key, period in sorted(duplicate_lines):
        if (statement == "pnl" and key in earnings_keys) or (
            statement == "cf" and key == "depreciation_addback"
        ):
            if key == "ebitda" or period not in grouped.get("pnl", {}).get("ebitda", {}):
                normalized_ebitda.pop(period, None)
            ebitda_derivation_warnings.append(
                f"{period}: duplicate {key} source lines disagree. "
                "Review the original earnings lines before using derived EBITDA."
            )
    lines = {
        "current_assets": series("bs", "total_current_assets", "current_assets"),
        "current_liabilities": series("bs", "total_current_liab", "total_current_liabilities"),
        "cash": series("bs", "cash_and_bank", "cash_and_equivalents", "cash"),
        "short_term_debt": series("bs", "short_term_debt", "current_debt", "current_borrowings"),
        "long_term_debt": series("bs", "long_term_debt", "non_current_debt", "noncurrent_debt", "non_current_borrowings"),
        "total_debt": series("bs", "total_debt", "borrowings", "bank_debt"),
        "debt_maturity_unspecified": series("bs", "debt_maturity_unspecified"),
        "ebitda": normalized_ebitda,
        "operating_cash_flow": series("cf", "operating_cashflow"),
        "investing_cash_flow": series("cf", "investing_cashflow"),
    }
    currencies = {
        "current_assets": currency_series("bs", "total_current_assets", "current_assets"),
        "current_liabilities": currency_series(
            "bs", "total_current_liab", "total_current_liabilities"
        ),
        "cash": currency_series("bs", "cash_and_bank", "cash_and_equivalents", "cash"),
        "short_term_debt": currency_series(
            "bs", "short_term_debt", "current_debt", "current_borrowings"
        ),
        "long_term_debt": currency_series(
            "bs", "long_term_debt", "non_current_debt", "noncurrent_debt",
            "non_current_borrowings",
        ),
        "total_debt": currency_series("bs", "total_debt", "borrowings", "bank_debt"),
        "debt_maturity_unspecified": currency_series("bs", "debt_maturity_unspecified"),
        "reported_ebitda": currency_series("pnl", "ebitda"),
        "operating_cash_flow": currency_series("cf", "operating_cashflow"),
        "investing_cash_flow": currency_series("cf", "investing_cashflow"),
    }
    metric_alias_groups = {
        "current_assets": "total_current_assets",
        "current_liabilities": "total_current_liabilities",
        "cash": "cash_and_bank",
        "short_term_debt": "short_term_debt",
        "long_term_debt": "long_term_debt",
        "total_debt": "total_debt",
    }
    alias_conflicts: dict[str, dict[str, list[str]]] = {}
    for metric_key, alias_group in metric_alias_groups.items():
        alias_keys = BALANCE_SHEET_ALIAS_GROUPS[alias_group]
        for period in set().union(*(
            set(grouped.get("bs", {}).get(key, {})) for key in alias_keys
        )):
            candidates = []
            for key in alias_keys:
                value = grouped.get("bs", {}).get(key, {}).get(period)
                if value is None:
                    continue
                labels = source_labels_by_line.get(("bs", key, period), set())
                candidates.append({
                    "row_key": key,
                    "value": value,
                    "currency": currency_by_line.get(("bs", key, period)),
                    "source_period": sorted(labels),
                })
            reasons = financial_alias_conflict_reasons(candidates, period)
            if any(("bs", key, period) in duplicate_lines for key in alias_keys):
                reasons = [*reasons, "duplicate source values"]
            if reasons:
                alias_conflicts.setdefault(metric_key, {})[period] = reasons
                lines[metric_key][period] = None
                currencies[metric_key][period] = None

    def period_order(period: str) -> tuple[int, int, int, str]:
        snapshot_match = re.fullmatch(r"ASAT:((?:19|20)\d{2}-\d{2}-\d{2})", period)
        if snapshot_match:
            year = int(snapshot_match.group(1)[:4])
            return (0, year, 0, snapshot_match.group(1))
        if re.fullmatch(r"FY\d{4}", period):
            return (0, int(period[2:]), 1, period)
        return (1, 0, 1, period.lower())

    periods = sorted(
        {period for by_period in lines.values() for period in by_period}
        | {period for conflict_periods in alias_conflicts.values() for period in conflict_periods},
        key=period_order,
    )
    debt_component_conflicts: dict[str, dict[str, float | str]] = {}
    for period in periods:
        reported_total = lines["total_debt"].get(period)
        short_term = lines["short_term_debt"].get(period)
        long_term = lines["long_term_debt"].get(period)
        if (
            reported_total is None
            or short_term is None
            or long_term is None
            or period in alias_conflicts.get("total_debt", {})
            or period in alias_conflicts.get("short_term_debt", {})
            or period in alias_conflicts.get("long_term_debt", {})
        ):
            continue
        debt_labels = [
            period_labels("bs", period, *keys)
            for keys in (
                ("total_debt", "borrowings", "bank_debt"),
                ("short_term_debt", "current_debt", "current_borrowings"),
                ("long_term_debt", "non_current_debt", "noncurrent_debt", "non_current_borrowings"),
            )
        ]
        debt_currencies = [
            currency_series("bs", *keys).get(period)
            for keys in (
                ("total_debt", "borrowings", "bank_debt"),
                ("short_term_debt", "current_debt", "current_borrowings"),
                ("long_term_debt", "non_current_debt", "noncurrent_debt", "non_current_borrowings"),
            )
        ]
        if (
            not financial_period_labels_compatible(debt_labels, period)
            or not currencies_match(*debt_currencies)
        ):
            continue
        check = reported_total_debt_component_check(
            reported_total, short_term, long_term
        )
        if check and check["status"] == "review":
            debt_component_conflicts[period] = check
    model_period_labels = {
        period: _display_period_label(
            period,
            {
                label
                for statement, by_key in grouped.items()
                for key, by_period in by_key.items()
                if period in by_period
                for label in source_labels_by_line.get((statement, key, period), set())
            },
        )
        for period in periods
    }

    metric_specs = [
        ("working_capital", "Net working capital", "amount"),
        ("cash", "Cash and bank", "amount"),
        ("cash_ratio", "Cash / current liabilities", "multiple"),
        ("gross_debt", "Interest-bearing debt", "amount"),
        ("net_debt", "Net debt / (net cash)", "amount"),
        ("gross_debt_to_ebitda", "Interest-bearing debt / EBITDA", "multiple"),
        ("net_debt_to_ebitda", "Net debt / EBITDA", "multiple"),
        ("operating_cash_flow", "Operating cash flow", "amount"),
        ("operating_plus_investing_cash_flow", "Operating + investing cash flow", "amount"),
        ("operating_cash_flow_to_ebitda", "Operating cash flow / EBITDA", "multiple"),
    ]
    metrics = [
        {
            "key": key,
            "label": label,
            "kind": kind,
            "values": {},
            "statuses": {},
            "currencies": {},
        }
        for key, label, kind in metric_specs
    ]
    metric_by_key = {metric["key"]: metric for metric in metrics}
    warnings: list[str] = list(ebitda_derivation_warnings)
    for statement, key, period in sorted(duplicate_lines):
        if statement == "cf" and key in {"operating_cashflow", "investing_cashflow"}:
            warnings.append(
                f"{model_period_labels.get(period, period)}: duplicate {key} source lines "
                "disagree. Cash-flow measures using that line were withheld."
            )
        if statement == "bs" and key == "debt_maturity_unspecified":
            warnings.append(
                f"{model_period_labels.get(period, period)}: duplicate debt components "
                "disagree. Gross and net debt measures were withheld."
            )
    for period, check in debt_component_conflicts.items():
        difference = float(check["difference"])
        amount = f"(${abs(difference):,.0f})" if difference < 0 else f"${difference:,.0f}"
        warnings.append(
            f"{model_period_labels.get(period, period)}: reported total debt and current/non-current debt components "
            f"differ by {amount}; gross debt, net debt and leverage ratios were withheld until the debt schedule is confirmed."
        )
    for metric_key, conflicts in alias_conflicts.items():
        alias_group = metric_alias_groups[metric_key]
        alias_keys = BALANCE_SHEET_ALIAS_GROUPS[alias_group]
        for period, reasons in conflicts.items():
            warnings.append(
                f"{model_period_labels.get(period, period)}: {BALANCE_SHEET_ALIAS_LABELS[alias_group]} "
                f"was not calculated because recognised source aliases ({', '.join(alias_keys)}) "
                f"disagree on {', '.join(reasons)}. Review and classify the original lines before relying on this analysis."
            )

    def has_alias_conflict(metric_key: str, period: str) -> bool:
        return period in alias_conflicts.get(metric_key, {})

    def warn_period_mismatch(period: str, metric_label: str, source_labels: set[str]) -> None:
        detail = ", ".join(sorted(source_labels)) if source_labels else "different source periods"
        message = (
            f"{model_period_labels.get(period, period)}: {metric_label} was not calculated because "
            f"the inputs could not be confirmed as covering the same reporting period ({detail})."
        )
        if message not in warnings:
            warnings.append(message)

    def warn_currency_issue(
        period: str, metric_label: str, currencies: tuple[str | None, ...]
    ) -> str:
        status = currency_issue_status(*currencies)
        if status == "currency_mismatch":
            source_currencies = sorted({
                currency for currency in currencies
                if currency and currency != "__mixed_or_incomplete_currency__"
            })
            reason = f"the source currencies differ ({', '.join(source_currencies)})."
        else:
            reason = "the currency is not identified for every input."
        message = (
            f"{model_period_labels.get(period, period)}: {metric_label} was not calculated because {reason}"
        )
        if message not in warnings:
            warnings.append(message)
        return status or "currency_unidentified"

    def put(
        key: str,
        period: str,
        value: float | None,
        status: str = "available",
        currency: str | None = None,
    ) -> None:
        metric_by_key[key]["values"][period] = (
            round(value, 4) if value is not None else None
        )
        metric_by_key[key]["statuses"][period] = (
            "not_available" if value is None and status == "available" else status
        )
        metric_by_key[key]["currencies"][period] = currency

    for period in periods:
        current_assets_alias_conflict = has_alias_conflict("current_assets", period)
        current_liabilities_alias_conflict = has_alias_conflict("current_liabilities", period)
        cash_alias_conflict = has_alias_conflict("cash", period)
        debt_alias_conflict = any(
            has_alias_conflict(key, period)
            for key in ("short_term_debt", "long_term_debt", "total_debt")
        ) or ("bs", "debt_maturity_unspecified", period) in duplicate_lines
        operating_cash_conflict = ("cf", "operating_cashflow", period) in duplicate_lines
        investing_cash_conflict = ("cf", "investing_cashflow", period) in duplicate_lines
        current_assets = lines["current_assets"].get(period)
        current_liabilities = lines["current_liabilities"].get(period)
        cash = lines["cash"].get(period)
        cash_needs_review = cash is not None and cash < 0
        if cash_needs_review:
            warnings.append(
                f"{model_period_labels.get(period, period)}: reported cash is negative. Confirm available cash "
                "and whether an overdraft is already included in debt before calculating cash and net-debt ratios."
            )
        short_debt = lines["short_term_debt"].get(period)
        long_debt = lines["long_term_debt"].get(period)
        total_debt = lines["total_debt"].get(period)
        ebitda = lines["ebitda"].get(period)
        operating_cash = lines["operating_cash_flow"].get(period)
        investing_cash = lines["investing_cash_flow"].get(period)
        if operating_cash_conflict:
            operating_cash = None
        if investing_cash_conflict:
            investing_cash = None
        ebitda_currency = currencies["reported_ebitda"].get(period)
        if ebitda is not None and not currencies["reported_ebitda"].get(period):
            pnl_currencies = pnl_currencies_by_period.get(period, [])
            known_pnl_currencies = {currency for currency in pnl_currencies if currency is not None}
            if len(known_pnl_currencies) > 1 or (
                known_pnl_currencies and any(currency is None for currency in pnl_currencies)
            ):
                ebitda_currency = "__mixed_or_incomplete_currency__"
            elif known_pnl_currencies:
                ebitda_currency = next(iter(known_pnl_currencies))

        current_assets_currency = currencies["current_assets"].get(period)
        current_liabilities_currency = currencies["current_liabilities"].get(period)
        cash_currency = currencies["cash"].get(period)
        short_debt_currency = currencies["short_term_debt"].get(period)
        long_debt_currency = currencies["long_term_debt"].get(period)
        total_debt_currency = currencies["total_debt"].get(period)
        unspecified_debt = lines["debt_maturity_unspecified"].get(period)
        unspecified_debt_currency = currencies["debt_maturity_unspecified"].get(period)
        operating_cash_currency = currencies["operating_cash_flow"].get(period)
        investing_cash_currency = currencies["investing_cash_flow"].get(period)
        current_asset_labels = period_labels("bs", period, "total_current_assets", "current_assets")
        current_liability_labels = period_labels(
            "bs", period, "total_current_liab", "total_current_liabilities"
        )
        cash_labels = period_labels("bs", period, "cash_and_bank", "cash_and_equivalents", "cash")
        short_debt_labels = period_labels(
            "bs", period, "short_term_debt", "current_debt", "current_borrowings"
        )
        long_debt_labels = period_labels(
            "bs", period, "long_term_debt", "non_current_debt", "noncurrent_debt",
            "non_current_borrowings",
        )
        total_debt_labels = period_labels("bs", period, "total_debt", "borrowings", "bank_debt")
        unspecified_debt_labels = period_labels("bs", period, "debt_maturity_unspecified")
        operating_cash_labels = period_labels("cf", period, "operating_cashflow")
        investing_cash_labels = period_labels("cf", period, "investing_cashflow")
        ebitda_labels = pnl_period_labels(period)

        working_capital_aligned = financial_period_labels_compatible(
            [current_asset_labels, current_liability_labels], period
        )
        if current_assets is not None and current_liabilities is not None and not working_capital_aligned:
            warn_period_mismatch(period, "Net working capital", current_asset_labels | current_liability_labels)
        working_capital_currency_status = currency_issue_status(
            current_assets_currency, current_liabilities_currency
        )
        if current_assets is not None and current_liabilities is not None and working_capital_currency_status:
            warn_currency_issue(
                period, "Net working capital",
                (current_assets_currency, current_liabilities_currency),
            )
        put(
            "working_capital", period,
            current_assets - abs(current_liabilities)
            if current_assets is not None and current_liabilities is not None
            and working_capital_aligned
            and working_capital_currency_status is None
            else None,
            "source_conflict"
            if current_assets_alias_conflict or current_liabilities_alias_conflict
            else "period_mismatch"
            if current_assets is not None and current_liabilities is not None and not working_capital_aligned
            else working_capital_currency_status or "available",
            currency=current_assets_currency,
        )
        put(
            "cash", period, cash,
            "source_conflict" if cash_alias_conflict else "available",
            currency=cash_currency,
        )
        cash_ratio_aligned = financial_period_labels_compatible([cash_labels, current_liability_labels], period)
        if cash is not None and current_liabilities is not None and not cash_ratio_aligned:
            warn_period_mismatch(period, "Cash ratio", cash_labels | current_liability_labels)
        if cash_alias_conflict or current_liabilities_alias_conflict or cash_needs_review:
            put("cash_ratio", period, None, "source_conflict")
        elif cash is None or current_liabilities is None:
            put("cash_ratio", period, None, "not_available")
        elif not cash_ratio_aligned:
            put("cash_ratio", period, None, "period_mismatch")
        elif current_liabilities == 0:
            put("cash_ratio", period, None, "not_meaningful")
        elif not currencies_match(cash_currency, current_liabilities_currency):
            currency_status = warn_currency_issue(
                period, "Cash / current liabilities",
                (cash_currency, current_liabilities_currency),
            )
            put("cash_ratio", period, None, currency_status)
        else:
            put(
                "cash_ratio", period, cash / abs(current_liabilities),
                currency=cash_currency,
            )

        debt_component_sources = [
            labels for value, labels in (
                (short_debt, short_debt_labels),
                (long_debt, long_debt_labels),
                (unspecified_debt, unspecified_debt_labels),
            ) if value is not None
        ]
        debt_component_labels = set().union(*debt_component_sources) if debt_component_sources else set()
        debt_components_aligned = financial_period_labels_compatible(
            debt_component_sources, period
        ) if debt_component_sources else True
        gross_debt_period_mismatch = False
        gross_debt_currency_status = None
        if debt_alias_conflict:
            gross_debt = None
            gross_debt_currency_status = "source_conflict"
        elif period in debt_component_conflicts:
            gross_debt = None
            gross_debt_currency_status = "source_conflict"
        elif total_debt is not None:
            gross_debt = abs(total_debt)
        elif unspecified_debt is not None or (short_debt is not None and long_debt is not None):
            debt_component_values = [
                (value, currency)
                for value, currency in (
                    (short_debt, short_debt_currency),
                    (long_debt, long_debt_currency),
                    (unspecified_debt, unspecified_debt_currency),
                ) if value is not None
            ]
            if currencies_match(*(currency for _value, currency in debt_component_values)) and debt_components_aligned:
                gross_debt = sum(abs(value) for value, _currency in debt_component_values)
            else:
                gross_debt = None
                gross_debt_period_mismatch = not debt_components_aligned
                if not currencies_match(*(currency for _value, currency in debt_component_values)):
                    gross_debt_currency_status = warn_currency_issue(
                        period, "Interest-bearing debt",
                        tuple(currency for _value, currency in debt_component_values),
                    )
        else:
            gross_debt = None
        if gross_debt_period_mismatch:
            warn_period_mismatch(period, "Interest-bearing debt", debt_component_labels)
        gross_debt_currency = total_debt_currency if total_debt is not None else next(
            (currency for _value, currency in (
                (short_debt, short_debt_currency),
                (long_debt, long_debt_currency),
                (unspecified_debt, unspecified_debt_currency),
            ) if _value is not None),
            None,
        )
        put(
            "gross_debt", period, gross_debt,
            "source_conflict"
            if debt_alias_conflict or period in debt_component_conflicts
            else "period_mismatch" if gross_debt_period_mismatch else gross_debt_currency_status or "available",
            currency=gross_debt_currency,
        )
        net_debt_aligned = financial_period_labels_compatible(
            [total_debt_labels if total_debt is not None else debt_component_labels, cash_labels],
            period,
        )
        net_debt = (
            gross_debt - cash
            if gross_debt is not None and cash is not None and not cash_needs_review
            and net_debt_aligned
            and currencies_match(gross_debt_currency, cash_currency)
            else None
        )
        net_debt_currency_status = None
        net_debt_currencies = (gross_debt_currency, cash_currency)
        if gross_debt is not None and cash is not None and not currencies_match(*net_debt_currencies):
            net_debt_currency_status = warn_currency_issue(
                period, "Net debt", net_debt_currencies
            )
        if gross_debt is not None and cash is not None and not net_debt_aligned:
            warn_period_mismatch(period, "Net debt", (total_debt_labels if total_debt is not None else debt_component_labels) | cash_labels)
        put(
            "net_debt", period, net_debt,
            "source_conflict"
            if debt_alias_conflict or period in debt_component_conflicts or cash_alias_conflict or cash_needs_review
            else "period_mismatch"
            if gross_debt is not None and cash is not None and not net_debt_aligned
            else net_debt_currency_status or "available",
            currency=gross_debt_currency,
        )
        ratio_specs = (
            ("gross_debt_to_ebitda", gross_debt),
            ("net_debt_to_ebitda", net_debt),
            ("operating_cash_flow_to_ebitda", operating_cash),
        )
        leverage_source_labels = (
            total_debt_labels if total_debt is not None else debt_component_labels
        )
        gross_debt_ebitda_aligned = (
            financial_period_labels_compatible([leverage_source_labels, ebitda_labels], period)
            and all(is_explicit_annual_period(label) for label in ebitda_labels)
        )
        net_debt_ebitda_aligned = (
            financial_period_labels_compatible(
                [leverage_source_labels, cash_labels, ebitda_labels], period
            )
            and all(is_explicit_annual_period(label) for label in ebitda_labels)
        )
        for key, numerator in ratio_specs:
            if key == "operating_cash_flow_to_ebitda" and operating_cash_conflict:
                put(key, period, None, "source_conflict")
            elif (key == "gross_debt_to_ebitda" and debt_alias_conflict) or (
                key == "net_debt_to_ebitda" and (debt_alias_conflict or cash_alias_conflict or cash_needs_review)
            ):
                put(key, period, None, "source_conflict")
            elif (
                key in {"gross_debt_to_ebitda", "net_debt_to_ebitda"}
                and period in debt_component_conflicts
            ):
                put(key, period, None, "source_conflict")
            elif numerator is None or ebitda is None:
                put(key, period, None, "not_available")
            elif ebitda <= 0:
                put(key, period, None, "not_meaningful")
            elif key == "gross_debt_to_ebitda" and not gross_debt_ebitda_aligned:
                warn_period_mismatch(
                    period, "Gross debt / EBITDA", leverage_source_labels | ebitda_labels
                )
                put(key, period, None, "period_mismatch")
            elif key == "net_debt_to_ebitda" and not net_debt_ebitda_aligned:
                warn_period_mismatch(
                    period,
                    "Net debt / EBITDA",
                    leverage_source_labels | cash_labels | ebitda_labels,
                )
                put(key, period, None, "period_mismatch")
            elif key == "operating_cash_flow_to_ebitda" and not financial_period_labels_compatible(
                [operating_cash_labels, ebitda_labels], period, require_annual=True
            ):
                warn_period_mismatch(period, "Operating cash flow / EBITDA", operating_cash_labels | ebitda_labels)
                put(key, period, None, "period_mismatch")
            elif (
                key == "gross_debt_to_ebitda"
                and not currencies_match(gross_debt_currency, ebitda_currency)
            ):
                currency_status = warn_currency_issue(
                    period, "Gross debt / EBITDA",
                    (gross_debt_currency, ebitda_currency),
                )
                put(key, period, None, currency_status)
            elif (
                key == "net_debt_to_ebitda"
                and not currencies_match(gross_debt_currency, cash_currency, ebitda_currency)
            ):
                currency_status = warn_currency_issue(
                    period, "Net debt / EBITDA",
                    (gross_debt_currency, cash_currency, ebitda_currency),
                )
                put(key, period, None, currency_status)
            elif (
                key == "operating_cash_flow_to_ebitda"
                and not currencies_match(operating_cash_currency, ebitda_currency)
            ):
                currency_status = warn_currency_issue(
                    period, "Operating cash flow / EBITDA",
                    (operating_cash_currency, ebitda_currency),
                )
                put(key, period, None, currency_status)
            else:
                put(key, period, numerator / ebitda)

        put(
            "operating_cash_flow", period, operating_cash,
            "source_conflict" if operating_cash_conflict else "available",
            currency=operating_cash_currency,
        )
        operating_investing_aligned = financial_period_labels_compatible(
            [operating_cash_labels, investing_cash_labels], period
        )
        operating_investing_sources = [
            *source_identities_by_line.get(("cf", "operating_cashflow", period), []),
            *source_identities_by_line.get(("cf", "investing_cashflow", period), []),
        ]
        operating_investing_same_source = financial_sources_compatible(operating_investing_sources)
        if operating_cash is not None and investing_cash is not None and not operating_investing_same_source:
            warnings.append(
                f"{model_period_labels.get(period, period)}: operating + investing cash flow was not "
                "calculated because the inputs come from different or unconfirmed source files."
            )
        if operating_cash is not None and investing_cash is not None and not operating_investing_aligned:
            warn_period_mismatch(period, "Operating + investing cash flow", operating_cash_labels | investing_cash_labels)
        operating_investing_currencies = (
            operating_cash_currency, investing_cash_currency
        )
        operating_investing_currency_status = currency_issue_status(
            *operating_investing_currencies
        )
        if operating_cash is not None and investing_cash is not None and operating_investing_currency_status:
            warn_currency_issue(
                period, "Operating + investing cash flow",
                operating_investing_currencies,
            )
        put(
            "operating_plus_investing_cash_flow", period,
            operating_cash + investing_cash
            if operating_cash is not None and investing_cash is not None
            and operating_investing_aligned
            and operating_investing_same_source
            and operating_investing_currency_status is None
            else None,
            "source_conflict" if operating_cash_conflict or investing_cash_conflict or not operating_investing_same_source
            else "period_mismatch"
            if operating_cash is not None and investing_cash is not None and not operating_investing_aligned
            else operating_investing_currency_status or "available",
            currency=operating_cash_currency,
        )

    # Keep unavailable calculations visible only when at least one of their
    # source lines exists, so an incomplete debt/cash-flow schedule is explicit
    # without adding unrelated empty rows to businesses that lack those inputs.
    source_lines = {
        "working_capital": ("current_assets", "current_liabilities"),
        "cash": ("cash",),
        "cash_ratio": ("cash", "current_liabilities"),
        "gross_debt": ("short_term_debt", "long_term_debt", "total_debt", "debt_maturity_unspecified"),
        "net_debt": ("short_term_debt", "long_term_debt", "total_debt", "debt_maturity_unspecified", "cash"),
        "gross_debt_to_ebitda": ("short_term_debt", "long_term_debt", "total_debt", "debt_maturity_unspecified"),
        "net_debt_to_ebitda": ("short_term_debt", "long_term_debt", "total_debt", "debt_maturity_unspecified", "cash"),
        "operating_cash_flow": ("operating_cash_flow",),
        "operating_plus_investing_cash_flow": ("operating_cash_flow", "investing_cash_flow"),
        "operating_cash_flow_to_ebitda": ("operating_cash_flow",),
    }
    metrics = [
        metric for metric in metrics
        if any(lines[key] for key in source_lines[metric["key"]])
    ]
    movement_sources = {}
    movement_documents = {}
    def document_ids(statement, period, *keys):
        for key in keys:
            if period in grouped.get(statement, {}).get(key, {}):
                return {identity[0] for identity in source_identities_by_line.get((statement, key, period), [])} or {None}
        return set()

    for period in periods:
        cash_labels = period_labels("bs", period, "cash_and_bank", "cash_and_equivalents", "cash")
        total_labels = period_labels("bs", period, "total_debt", "borrowings", "bank_debt")
        debt_labels = total_labels or set().union(
            period_labels("bs", period, "short_term_debt", "current_debt", "current_borrowings"),
            period_labels("bs", period, "long_term_debt", "non_current_debt", "noncurrent_debt", "non_current_borrowings"),
            period_labels("bs", period, "debt_maturity_unspecified"),
        )
        operating_labels = period_labels("cf", period, "operating_cashflow")
        for key, labels in {
            "working_capital": period_labels("bs", period, "total_current_assets", "current_assets") | period_labels(
                "bs", period, "total_current_liab", "total_current_liabilities"),
            "cash": cash_labels, "gross_debt": debt_labels, "net_debt": debt_labels | cash_labels,
            "operating_cash_flow": operating_labels,
            "operating_plus_investing_cash_flow": operating_labels | period_labels("cf", period, "investing_cashflow"),
        }.items():
            movement_sources.setdefault(key, {})[period] = labels
        cash_docs = document_ids("bs", period, "cash_and_bank", "cash_and_equivalents", "cash")
        total_docs = document_ids("bs", period, "total_debt", "borrowings", "bank_debt")
        debt_docs = total_docs or set().union(
            document_ids("bs", period, "short_term_debt", "current_debt", "current_borrowings"),
            document_ids("bs", period, "long_term_debt", "non_current_debt", "noncurrent_debt", "non_current_borrowings"),
            document_ids("bs", period, "debt_maturity_unspecified"),
        )
        operating_docs = document_ids("cf", period, "operating_cashflow")
        for key, docs in {
            "working_capital": document_ids("bs", period, "total_current_assets", "current_assets") | document_ids(
                "bs", period, "total_current_liab", "total_current_liabilities"),
            "cash": cash_docs, "gross_debt": debt_docs, "net_debt": debt_docs | cash_docs,
            "operating_cash_flow": operating_docs,
            "operating_plus_investing_cash_flow": operating_docs | document_ids("cf", period, "investing_cashflow"),
        }.items():
            movement_documents.setdefault(key, {})[period] = docs
    # Keep reported income lines separate from derived or adjusted EBITDA.
    # Alias agreement here is deliberately exact before a change is reported.
    income_movements = []
    income_groups = {
        "revenue": ("Revenue", ("revenue", "sales", "net_sales", "turnover", "operating_revenue")),
        "reported_ebitda": ("Reported EBITDA", ("ebitda",)),
    }
    movement_periods = set(periods)
    for metric_key, (label, aliases) in income_groups.items():
        metric = {"key": metric_key, "label": label, "kind": "amount",
                  "values": {}, "statuses": {}, "currencies": {}}
        income_periods = {period for key in aliases for period in grouped.get("pnl", {}).get(key, {})}
        movement_periods.update(income_periods)
        for period in income_periods:
            keys = [key for key in aliases if period in grouped.get("pnl", {}).get(key, {})]
            values = {grouped["pnl"][key][period] for key in keys}
            currencies_found = {currency_by_line.get(("pnl", key, period)) for key in keys}
            labels_found = set().union(*(source_labels_by_line.get(("pnl", key, period), set()) for key in keys))
            identities = [identity for key in keys for identity in source_identities_by_line.get(("pnl", key, period), [])]
            conflict = (len(values) != 1 or len(currencies_found) != 1
                        or any(("pnl", key, period) in duplicate_lines for key in keys)
                        or not financial_sources_compatible(identities)
                        or not financial_period_labels_compatible([labels_found], period))
            metric["statuses"][period] = "source_conflict" if conflict else "available"
            metric["values"][period] = next(iter(values)) if not conflict else None
            metric["currencies"][period] = next(iter(currencies_found)) if not conflict else None
            movement_sources.setdefault(metric_key, {})[period] = labels_found
            movement_documents.setdefault(metric_key, {})[period] = {identity[0] for identity in identities} or {None}
        if income_periods:
            income_movements.append(metric)
    movement_labels = dict(model_period_labels)
    for period in movement_periods - set(movement_labels):
        movement_labels[period] = _display_period_label(period, {
            label for (statement, key, source_period), labels in source_labels_by_line.items()
            if source_period == period for label in labels
        })
    movement_order = sorted(movement_periods, key=period_order)
    return {"periods": periods, "period_labels": model_period_labels, "metrics": metrics, "warnings": warnings,
            "annual_movements": historical_movements(movement_order, movement_labels, income_movements + metrics,
                                                     movement_sources, movement_documents)}
